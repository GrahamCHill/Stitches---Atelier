// SPDX-License-Identifier: MIT
#pragma once
#include "stitch.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <memory>
#include <string>
#include <vector>

namespace stitch {
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float k)const{return {x*k,y*k,z*k};}
    float length()const{return std::sqrt(x*x+y*y+z*z);}
};
using Edge=st_edge;
using Closure=st_closure;
struct Sphere {V center;float radius;};

// Owning C++ adapter for the C runtime. Simulation state belongs to the handle.
class Cloth {
    std::unique_ptr<st_cloth,decltype(&st_free)> handle{nullptr,st_free};
    std::vector<st_sphere> spheres;
public:
    std::vector<V> rest,pose,p;
    std::vector<float> buttons;
    std::vector<int> indices;
    std::vector<Edge> edges;
    std::vector<Closure> links;
    std::vector<Sphere> colliders;
    float zip=0;

    bool read(const char* file){
        auto c=st_open(file);
        if(!c)return false;
        handle.reset(c);
        rest.resize(st_count(c));
        for(size_t i=0;i<rest.size();++i){
            auto v=st_rest(c)[i];
            rest[i]={v.x,v.y,v.z};
        }
        pose=p=rest;
        indices.assign(st_triangles(c),st_triangles(c)+st_indices(c));
        edges.assign(st_edges(c),st_edges(c)+st_edge_count(c));
        links.assign(st_links(c),st_links(c)+st_link_count(c));
        buttons.assign(links.size(),0);
        colliders.clear();
        zip=0;
        return true;
    }
    bool advance(float dt,V acceleration={0,-9.81f,0}){
        auto c=handle.get();
        if(!c||pose.size()!=size_t(st_count(c))||buttons.size()!=size_t(st_link_count(c)))return false;
        auto dst=st_pose(c);
        for(size_t i=0;i<pose.size();i++){
            auto v=pose[i];
            dst[i]={v.x,v.y,v.z};
        }
        std::copy(buttons.begin(),buttons.end(),st_buttons(c));
        spheres.clear();
        for(auto s:colliders)spheres.push_back({{s.center.x,s.center.y,s.center.z},s.radius});
        st_vec3 g{acceleration.x,acceleration.y,acceleration.z};
        if(!st_step(c,dt,zip,&g,spheres.data(),int(spheres.size())))return false;
        auto points=st_positions(c);
        p.resize(pose.size());
        for(size_t i=0;i<p.size();i++)p[i]={points[i].x,points[i].y,points[i].z};
        return true;
    }
};
}
