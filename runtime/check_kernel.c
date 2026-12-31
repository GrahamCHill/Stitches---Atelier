// SPDX-License-Identifier: MIT
#include "atelier_kernel.h"
int main(void){
    st_vec3 x[3]={{0,0,0},{1,0,0},{0,1,0}},out[3];
    int faces[]={0,1,2};
    normals(x,3,faces,3,out);
    if(out[1].z<.999f)return 1;
    st_vec3 param={.25f,.5f,.01f};
    if(attach(x,3,faces,&param,1,out)||out[0].z<.009f)return 2;
    int stats[3]={0};
    st_vec3 body[3]={{0,0,-1},{1,0,-1},{0,1,-1}};
    st_vec3 old[3]={x[0],x[1],x[2]};
    return project(x,3,old,body,3,body,faces,3,faces,3,0,stats)!=0;
}
