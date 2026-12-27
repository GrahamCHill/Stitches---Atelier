// SPDX-License-Identifier: GPL-3.0-or-later
#include "stitch.hpp"
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C" __attribute__((visibility("default")))
#endif
using namespace stitch;
API Cloth* st_open(const char* path){
    auto c=new Cloth;
    if(path && c->read(path))return c;
    delete c;return nullptr;
}
API void st_free(Cloth* c){delete c;}
API int st_count(Cloth* c){return int(c->p.size());}
API int st_indices(Cloth* c){return int(c->indices.size());}
API void st_faces(Cloth* c,int* dst){std::copy(c->indices.begin(),c->indices.end(),dst);}
API void st_tick(Cloth* c,float dt,float zip,float* weights,int n,V* pose,V* dst){
    c->zip=zip;
    if(weights)std::copy_n(weights,std::min(n,int(c->buttons.size())),c->buttons.begin());
    if(pose)std::copy_n(pose,c->pose.size(),c->pose.begin());
    c->advance(dt);
    std::copy(c->p.begin(),c->p.end(),dst);
}
