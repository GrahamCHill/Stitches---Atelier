// SPDX-License-Identifier: GPL-3.0-or-later
// Swept vertex-face contact for linearly moving triangles. World units are metres.
#include <algorithm>
#include <cmath>
#include <vector>
#include <numeric>
#include <cstdint>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace std;
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float s)const{return {x*s,y*s,z*s};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    float sq()const{return dot(*this);}
    V unit()const{return *this*(1.f/sqrtf(max(1e-24f,sq())));}
    float at(int i)const{return i==0?x:i==1?y:z;}
};
struct Box {
    V l,h;
    void add(V p){
        l={min(l.x,p.x),min(l.y,p.y),min(l.z,p.z)};
        h={max(h.x,p.x),max(h.y,p.y),max(h.z,p.z)};
    }
    bool overlaps(Box b)const{
        return l.x<=b.h.x&&h.x>=b.l.x&&l.y<=b.h.y&&h.y>=b.l.y&&l.z<=b.h.z&&h.z>=b.l.z;
    }
};
struct Node{Box box;int begin,end,next;};
struct Tree {
    vector<int> ids;
    vector<Node> nodes;
    const V *p,*q;
    Tree(const V* a,const V* b,int n):ids(n),p(a),q(b){
        iota(ids.begin(),ids.end(),0);
        nodes.reserve(n);
        build(0,n);
    }
    void build(int s,int t){
        Box box{p[ids[s]],p[ids[s]]};
        for(int i=s;i<t;i++){box.add(p[ids[i]]);box.add(q[ids[i]]);}
        int j=(int)nodes.size();
        nodes.push_back({box,s,t,0});
        if(t-s>8){
            V d=box.h-box.l;
            int axis=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);
            int m=(s+t)/2;
            nth_element(ids.begin()+s,ids.begin()+m,ids.begin()+t,[&](int i,int k){return p[i].at(axis)<p[k].at(axis);});
            nodes[j].end=s;
            build(s,m);build(m,t);
        }
        nodes[j].next=(int)nodes.size();
    }
};
static bool inside(V p,V a,V b,V n){
    return a.cross(p).dot(n)>=0 && p.cross(b).dot(n)>=0 && (b-a).cross(p-a).dot(n)>=0;
}
// Coplanarity is a cubic. Its Bernstein coefficients bound the whole interval.
// Subdivision isolates crossings even if both endpoints have the same sign.
static bool swept(V p,V a,V b,V q,V e,V f,float &side,int depth=0){
    V n=a.cross(b),m=e.cross(f),k=a.cross(f)+e.cross(b);
    float d=p.dot(n),g=q.dot(m),u=q.dot(n)+p.dot(k),v=p.dot(m)+q.dot(k);
    if((d>=0&&g>=0&&u>=0&&v>=0)||(d<=0&&g<=0&&u<=0&&v<=0))return false;
    V r=(p+q)*.5f,s=(a+e)*.5f,t=(b+f)*.5f;
    if(r.dot(s.cross(t))==0 && d*g<0 && inside(r,s,t,s.cross(t))){
        side=d<0?-1.f:1.f;
        return true;
    }
    if(depth==16){
        V w=s.cross(t);
        if(d*g>0||w.sq()<1e-19f||!inside(r,s,t,w))return false;
        side=d<0?-1.f:1.f;
        return true;
    }
    return swept(p,a,b,r,s,t,side,depth+1)||swept(r,s,t,q,e,f,side,depth+1);
}
#include "edge_contact.h"
API int project(V*x,int count,const V*old,const V*body,int nb,const V*last,const int*skin,int ns,
                const int*cloth,int nc,int rigid,int*stats){
    if(count<=0||nb<=0||rigid<0||rigid>count||ns%3||nc%3)return -1;
    for(int i=0;i<ns;i++)if(unsigned(skin[i])>=unsigned(nb))return -1;
    for(int i=0;i<nc;i++)if(unsigned(cloth[i])>=unsigned(count))return -1;
    edge_pass(x,count,old,body,last,skin,ns,cloth,nc,rigid,stats);
    vector<vector<int>> neighbors(count);
    for(int k=0;k<nc;k+=3)for(int j=0;j<3;j++){
        int a=cloth[k+j],b=cloth[k+(j+1)%3];
        neighbors[a].push_back(b); neighbors[b].push_back(a);
    }
    for(int same=0;same<=1;same++){
        const int *faces=same?cloth:skin;
        const V *p=same?x:body,*q=same?old:last;
        float gap=same?.0011f:.0025f,depth=same?gap:.005f;
        V pad{depth,depth,depth};
        Tree tree(x,old,count);
        vector<V> delta(count);
        for(int k=0;k<(same?nc:ns);k+=3){
            int i=faces[k],j=faces[k+1],l=faces[k+2];
            if(same&&i>=rigid)continue;
            Box box{p[i],p[i]};
            box.add(p[j]);box.add(p[l]);box.add(q[i]);box.add(q[j]);box.add(q[l]);
            box.l=box.l-pad;box.h=box.h+pad;
            V a=p[j]-p[i],b=p[l]-p[i],e=q[j]-q[i],f=q[l]-q[i];
            V n=a.cross(b).unit();
            if(n.sq()<.9f)continue;
            for(int h=0;h<(int)tree.nodes.size();){
                auto &node=tree.nodes[h];
                if(!box.overlaps(node.box)){h=node.next;continue;}
                h++;
                for(int r=node.begin;r<node.end;r++){
                    int id=tree.ids[r];
                    Box point{x[id],x[id]};point.add(old[id]);
                    if(!box.overlaps(point))continue;
                    if(same){
                        if(id>=rigid||id==i||id==j||id==l)continue;
                        bool skip=false;
                        for(int m:neighbors[id])if(m==i||m==j||m==l){skip=true;break;}
                        if(skip)continue;
                    }
                    V rel=x[id]-p[i],prior=old[id]-q[i];
                    float d=n.dot(rel),side=1.f;
                    bool hit=swept(prior,e,f,rel,a,b,side);
                    if(!same&&hit&&side<0)hit=false;
                    if(!hit){
                        if(d>=gap||d< -depth||!inside(rel,a,b,n))continue;
                        if(same&&prior.dot(e.cross(f))<0)side=-1;
                    }else stats[2]++;
                    V corr=n*(side*gap-d);
                    if(corr.sq()>delta[id].sq())delta[id]=corr;
                    stats[same]++;
                }
            }
        }
        for(int i=0;i<count;i++)x[i]=x[i]+delta[i];
    }
    return 0;
}
API void normals(const V*x,int n,const int*faces,int nf,V*out){
    fill(out,out+n,V{});
    for(int i=0;i<nf;i+=3){
        int a=faces[i],b=faces[i+1],c=faces[i+2];
        V v=(x[b]-x[a]).cross(x[c]-x[a]);
        out[a]=out[a]+v;out[b]=out[b]+v;out[c]=out[c]+v;
    }
    for(int i=0;i<n;i++)out[i]=out[i].unit();
}
API int attach(const V*x,int n,const int*idx,const V*param,int count,V*out){
    for(int j=0;j<count;j++){
        const int* f=idx+j*3;
        for(int k=0;k<3;k++)if(unsigned(f[k])>=unsigned(n))return -1;
        V a=x[f[0]],b=x[f[1]]-a,c=x[f[2]]-a,w=param[j];
        out[j]=a+b*w.x+c*w.y+b.cross(c).unit()*w.z;
    }
    return 0;
}
// Rotate a shared set of smooth normals and positions for each camera.
API void shade(const V*x,const V*normal,const int*idx,const unsigned char*color,int count,
               int view,const V*origin,V*out,unsigned char*rgba){
    for(int i=0;i<count;i++){
        V p=x[idx[i]],n=normal[idx[i]];
        if(view==1){p={p.z,p.y,-p.x};n={n.z,n.y,-n.x};}
        if(view==2){p={-p.x,p.y,-p.z};n={-n.x,n.y,-n.z};}
        out[i]=p+*origin;
        auto tint=color+4*i;
        float light=.51f+.59f*max(0.f,n.dot({-.46f,.59f,.66f}))+.21f*max(0.f,n.dot({.84f,.26f,.2f}));
        bool metal=tint[0]>202&&tint[2]<106;
        float spec=metal?175.f*powf(max(0.f,n.dot({-.25f,.32f,.912f})),28.f):0;
        for(int j=0;j<3;j++)rgba[i*4+j]=(unsigned char)min(255.f,light*tint[j]+spec);
        rgba[i*4+3]=255;
    }
}
#include "drape.h"
#include "deform.h"
#ifdef GODOT
#include "bridge.h"
#endif
