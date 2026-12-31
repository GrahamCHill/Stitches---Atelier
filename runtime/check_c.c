// SPDX-License-Identifier: MIT
#include "stitch.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static int check(const char *file){
    st_cloth *c=st_open(file);
    if(!c||!st_count(c)||!st_link_count(c)||!st_indices(c))return 1;
    if(st_step(c,NAN,0,NULL,NULL,0)||st_step(c,.01f,0,NULL,NULL,1))return 2;
    const st_vec3 *p=st_positions(c);
    const st_vec3 *r=st_rest(c);
    st_sphere sphere={{0,.1f,0},.03f};
    for(int frame=0;frame<120;frame++){
        float w=frame>=60?1.f:0.f;
        for(int j=0;j<st_link_count(c);j++)st_buttons(c)[j]=w;
        for(int j=0;j<st_count(c);j++)st_pose(c)[j].y=r[j].y+.01f*sinf(.05f*frame);
        if(!st_step(c,1.f/60,w,NULL,&sphere,1))return 3;
        for(int j=0;j<st_count(c);j++)if(!isfinite(p[j].x+p[j].y+p[j].z))return 4;
    }
    for(int i=0;i<st_link_count(c);i++){
        st_closure pair=st_links(c)[i];
        st_vec3 a=p[pair.a],b=p[pair.b];
        if(fabsf(a.x-b.x)+fabsf(a.y-b.y)+fabsf(a.z-b.z)>.002f)return 5;
    }
    st_free(c);
    return 0;
}
int main(void){
    if(st_open(NULL)||st_open("bad-file.stc"))return 6;
    int n=check("buttons.stc");
    return n?n:check("zip.stc");
}
