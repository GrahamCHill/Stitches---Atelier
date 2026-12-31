// SPDX-License-Identifier: MIT
#define _CRT_SECURE_NO_WARNINGS
#include "stitch.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef st_vec3 V;
struct st_cloth {
    int n, ni, ne, nl;
    V *rest, *pose, *p, *prev;
    float *pin, *buttons, time;
    int *indices;
    st_edge *edges;
    st_closure *links;
};

static V add(V a,V b){return (V){a.x+b.x,a.y+b.y,a.z+b.z};}
static V sub(V a,V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};}
static V mul(V a,float k){return (V){a.x*k,a.y*k,a.z*k};}
static float length(V a){return sqrtf(a.x*a.x+a.y*a.y+a.z*a.z);}
static int valid(V v){return isfinite(v.x)&&isfinite(v.y)&&isfinite(v.z);}
static float clamp01(float v){return fminf(1,fmaxf(0,v));}

void st_free(st_cloth *c){
    if(!c)return;
    free(c->rest);free(c->pose);free(c->p);free(c->prev);
    free(c->pin);free(c->buttons);free(c->indices);
    free(c->edges);free(c->links);free(c);
}

st_cloth *st_open(const char *path){
    FILE *in=path?fopen(path,"rb"):NULL;
    if(!in)return NULL;
    st_cloth *c=calloc(1,sizeof *c);
    char magic[8];
    int n,t,e,l;
    if(!c||fscanf(in,"%7s%d%d%d%d",magic,&n,&t,&e,&l)!=5||strcmp(magic,"STC1")
       ||n<3||n>500000||t<1||t>4*n||e<1||e>12*n||l<0||l>n)goto fail;
    c->n=n;c->ni=3*t;c->ne=e;c->nl=l;
#define ALLOC(field,count) if(!(c->field=calloc(count,sizeof *c->field)))goto fail
    ALLOC(rest,n);ALLOC(pose,n);ALLOC(p,n);ALLOC(prev,n);ALLOC(pin,n);
    ALLOC(indices,3*t);ALLOC(edges,e);ALLOC(links,l?l:1);ALLOC(buttons,l?l:1);
#undef ALLOC
    for(int i=0;i<n;i++){
        V *v=c->rest+i;
        float *w=c->pin+i;
        if(fscanf(in,"%f%f%f%f",&v->x,&v->y,&v->z,w)!=4||!valid(*v)||length(*v)>10000
           ||!isfinite(*w)||*w<0||*w>1)goto fail;
    }
    for(int i=0;i<c->ni;i++){
        int *k=c->indices+i;
        if(fscanf(in,"%d",k)!=1||*k<0||*k>=n)goto fail;
    }
    for(int i=0;i<e;i++){
        st_edge *s=c->edges+i;
        if(fscanf(in,"%d%d%f",&s->a,&s->b,&s->length)!=3||s->a<0||s->a>=n||
           s->b<0||s->b>=n||!isfinite(s->length)||s->length<0)goto fail;
    }
    for(int i=0;i<l;i++){
        st_closure *s=c->links+i;
        if(fscanf(in,"%d%d%d",&s->a,&s->b,&s->channel)!=3||s->a<0||s->a>=n||
           s->b<0||s->b>=n||s->channel< -1||s->channel>=l)goto fail;
    }
    memcpy(c->pose,c->rest,n*sizeof(V));
    memcpy(c->prev,c->rest,n*sizeof(V));
    memcpy(c->p,c->rest,n*sizeof(V));
    fclose(in);
    return c;
fail:
    fclose(in);
    st_free(c);
    return NULL;
}

int st_count(const st_cloth *c){return c?c->n:0;}
int st_indices(const st_cloth *c){return c?c->ni:0;}
int st_edge_count(const st_cloth *c){return c?c->ne:0;}
int st_link_count(const st_cloth *c){return c?c->nl:0;}
const int *st_triangles(const st_cloth *c){return c?c->indices:NULL;}
const st_edge *st_edges(const st_cloth *c){return c?c->edges:NULL;}
const st_closure *st_links(const st_cloth *c){return c?c->links:NULL;}
const V *st_rest(const st_cloth *c){return c?c->rest:NULL;}
const V *st_positions(const st_cloth *c){return c?c->p:NULL;}
V *st_pose(st_cloth *c){return c?c->pose:NULL;}
float *st_buttons(st_cloth *c){return c?c->buttons:NULL;}

static void constrain(st_cloth *c,float zip,const st_sphere *spheres,int count){
    V *p=c->p;
    for(int i=0;i<c->n;i++)
        p[i]=add(p[i],mul(sub(c->pose[i],p[i]),.006f+.994f*c->pin[i]));
    for(int i=0;i<c->ne;i++){
        st_edge s=c->edges[i];
        V d=sub(p[s.b],p[s.a]);
        float a=1-c->pin[s.a],b=1-c->pin[s.b];
        if(a+b<.0001f)continue;
        V corr=mul(d,(1-s.length/fmaxf(1.e-7f,length(d)))*.72f/(a+b));
        p[s.a]=add(p[s.a],mul(corr,a));
        p[s.b]=sub(p[s.b],mul(corr,b));
    }
    for(int j=0;j<c->nl;j++){
        st_closure s=c->links[j];
        float w=clamp01(s.channel<0?zip*c->nl-j:c->buttons[s.channel]);
        V d=mul(sub(p[s.b],p[s.a]),.5f);
        V gap=mul(sub(c->pose[s.b],c->pose[s.a]),.5f);
        V corr=add(mul(d,w),mul(sub(d,gap),.12f*(1-w)));
        p[s.a]=add(p[s.a],corr);
        p[s.b]=sub(p[s.b],corr);
    }
    for(int j=0;j<count;j++)for(int i=0;i<c->n;i++){
        V d=sub(p[i],spheres[j].center);
        float r=length(d);
        if(r<spheres[j].radius&&r>1.e-7f)
            p[i]=add(spheres[j].center,mul(d,spheres[j].radius/r));
    }
}

int st_step(st_cloth *c,float dt,float zip,const V *acceleration,const st_sphere *spheres,int count){
    const float h=1.f/120;
    V g=acceleration?*acceleration:(V){0,-9.81f,0};
    if(!c||!isfinite(dt)||dt<0||!isfinite(zip)||!valid(g)||count<0||(count&&!spheres))return 0;
    for(int i=0;i<count;i++)
        if(!valid(spheres[i].center)||!isfinite(spheres[i].radius)||spheres[i].radius<0)return 0;
    for(int i=0;i<c->n;i++)if(!valid(c->pose[i]))return 0;
    for(int i=0;i<c->nl;i++)if(!isfinite(c->buttons[i]))return 0;
    c->time+=fminf(dt,.067f);
    while(c->time>=h){
        c->time-=h;
        for(int i=0;i<c->n;i++){
            V v=mul(sub(c->p[i],c->prev[i]),.955f);
            c->prev[i]=c->p[i];
            c->p[i]=add(add(c->p[i],v),mul(g,h*h));
        }
        for(int pass=0;pass<6;pass++)constrain(c,zip,spheres,count);
    }
    return 1;
}

void st_faces(const st_cloth *c,int *dst){
    if(c&&dst)memmove(dst,c->indices,c->ni*sizeof(int));
}
void st_tick(st_cloth *c,float dt,float zip,const float *weights,int n,const V *pose,V *dst){
    if(!c||!dst||n<0)return;
    if(weights)memmove(c->buttons,weights,(n<c->nl?n:c->nl)*sizeof(float));
    if(pose)memmove(c->pose,pose,c->n*sizeof(V));
    st_step(c,dt,zip,NULL,NULL,0);
    memmove(dst,c->p,c->n*sizeof(V));
}
