// SPDX-License-Identifier: MIT
#ifndef STITCH_ATELIER_KERNEL_H
#define STITCH_ATELIER_KERNEL_H
#include "stitch.h"
/* Optional atelier library. Same triangle contact and drape functions as the
   Godot extension. Arrays are caller-owned. Face lengths count indices, in
   multiples of three. stats points at three zeroed ints per frame. */
#ifdef __cplusplus
extern "C" {
#endif
int project(st_vec3 *x,int n,const st_vec3 *old,const st_vec3 *body,int nb,
            const st_vec3 *last,const int *skin,int ns,const int *cloth,int nc,
            int rigid,int *stats);
int drape_step(st_vec3 *out,const st_vec3 *rest,const st_vec3 *prev,
               st_vec3 *velocity,int n,const st_vec3 *body,const st_vec3 *last,
               int nb,const int *skin,int ns,const int *faces,int nf,
               const st_vec3 *acc,float waist,float dt,int *stats);
void normals(const st_vec3 *x,int n,const int *faces,int nf,st_vec3 *out);
int attach(const st_vec3 *x,int n,const int *triangles,const st_vec3 *params,
           int count,st_vec3 *out);
#ifdef __cplusplus
}
#endif
#endif
