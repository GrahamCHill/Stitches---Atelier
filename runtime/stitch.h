// SPDX-License-Identifier: MIT
#ifndef STITCH_H
#define STITCH_H
#ifdef __cplusplus
extern "C" {
#endif
#if defined(_WIN32) && defined(STITCH_BUILD)
#define ST_API __declspec(dllexport)
#elif defined(_WIN32) && defined(STITCH_SHARED)
#define ST_API __declspec(dllimport)
#else
#define ST_API
#endif

typedef struct st_cloth st_cloth;
typedef struct { float x,y,z; } st_vec3;
typedef struct { int a,b; float length; } st_edge;
typedef struct { int a,b,channel; } st_closure;
typedef struct { st_vec3 center; float radius; } st_sphere;

/* STC1, local metres, Y up. Own the returned handle. No concurrent calls
   on one handle. All borrowed arrays stay valid until st_free. */
ST_API st_cloth *st_open(const char *path);
ST_API void st_free(st_cloth *c);
ST_API int st_count(const st_cloth *c);
ST_API int st_indices(const st_cloth *c);
ST_API int st_edge_count(const st_cloth *c);
ST_API int st_link_count(const st_cloth *c);
ST_API const int *st_triangles(const st_cloth *c);
ST_API const st_edge *st_edges(const st_cloth *c);
ST_API const st_closure *st_links(const st_cloth *c);
ST_API const st_vec3 *st_rest(const st_cloth *c);
ST_API const st_vec3 *st_positions(const st_cloth *c);
/* Writable targets: st_count positions and st_link_count closure weights.
   A link channel of -1 uses zip instead of a button weight. */
ST_API st_vec3 *st_pose(st_cloth *c);
ST_API float *st_buttons(st_cloth *c);
/* Returns 1 on success. Spheres and acceleration are borrowed for this call
   only. NULL acceleration selects gravity. Pass seconds, zip in [0,1]. */
ST_API int st_step(st_cloth *c,float dt,float zip,const st_vec3 *acceleration,
                   const st_sphere *spheres,int sphere_count);

/* Compatibility copy API. dst capacity is st_indices ints or st_count
   vectors respectively. pose is NULL or st_count vectors. */
ST_API void st_faces(const st_cloth *c,int *dst);
ST_API void st_tick(st_cloth *c,float dt,float zip,const float *weights,int n,
                    const st_vec3 *pose,st_vec3 *dst);
#ifdef __cplusplus
}
#endif
#endif
