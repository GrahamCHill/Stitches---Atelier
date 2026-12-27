// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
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
struct Edge { int a,b; float length; };
struct Closure {int a,b,channel;};
struct Sphere {V center;float radius;};
struct Cloth {
    std::vector<V> rest,pose,p,prev;
    std::vector<float> pin,buttons;
    std::vector<int> indices;
    std::vector<Edge> edges;
    std::vector<Closure> links;
    std::vector<Sphere> colliders;
    float zip=0;
    float time=0;
    bool read(const char* file) {
        std::ifstream in(file);
        std::string id;
        int n,t,e,l;
        if(!(in>>id>>n>>t>>e>>l)||id!="STC1"||n<3||n>500000||t<1||t>4*n||e<1||e>12*n||l<0||l>n)return false;
        auto valid=[n](int i){return i>=0&&i<n;};
        rest.resize(n);pin.resize(n);indices.resize(3*t);edges.resize(e);links.resize(l);
        for(int i=0;i<n;i++){
            V& v=rest[i];
            if(!(in>>v.x>>v.y>>v.z>>pin[i])||pin[i]<0||pin[i]>1||v.length()>10000)return false;
        }
        for(auto& i:indices)if(!(in>>i)||!valid(i))return false;
        for(auto& s:edges)if(!(in>>s.a>>s.b>>s.length)||!valid(s.a)||!valid(s.b)||s.length<0)return false;
        for(auto& s:links)if(!(in>>s.a>>s.b>>s.channel)||!valid(s.a)||!valid(s.b)||s.channel< -1||s.channel>=l)return false;
        pose=p=prev=rest;
        buttons.assign(l,0);
        zip=time=0;
        return true;
    }
    // Set pose to the skinned rest positions for this tick. Coordinates in metres.
    void advance(float dt,V acceleration={0,-9.81f,0}){
        const float h=1.f/120;
        time+=std::clamp(dt,0.f,.067f);
        while(time>=h){
            time-=h;
            for(size_t i=0;i<p.size();i++){
                V v=(p[i]-prev[i])*.955f;
                prev[i]=p[i];
                p[i]=p[i]+v+acceleration*(h*h);
            }
            for(int pass=0;pass<6;pass++){
                for(size_t i=0;i<p.size();i++){
                    V delta=pose[i]-p[i];
                    float k=.006f+.994f*pin[i];
                    p[i]=p[i]+delta*k;
                }
                for(auto s:edges){
                    V d=p[s.b]-p[s.a];
                    float a=1-pin[s.a],b=1-pin[s.b];
                    if(a+b<.0001f)continue;
                    V corr=d*((1-s.length/std::max(1.e-7f,d.length()))*.72f/(a+b));
                    p[s.a]=p[s.a]+corr*a;
                    p[s.b]=p[s.b]-corr*b;
                }
                for(size_t j=0;j<links.size();j++){
                    auto s=links[j];
                    float w=std::clamp(s.channel<0?zip*links.size()-j:buttons[s.channel],0.f,1.f);
                    V d=(p[s.b]-p[s.a])*.5f;
                    V free=(pose[s.b]-pose[s.a])*.5f;
                    V corr=d*w+(d-free)*(.12f*(1-w));
                    p[s.a]=p[s.a]+corr;
                    p[s.b]=p[s.b]-corr;
                }
                for(auto& sphere:colliders)for(auto& v:p){
                    V d=v-sphere.center;
                    float r=d.length();
                    if(r<sphere.radius&&r>1.e-7f)v=sphere.center+d*(sphere.radius/r);
                }
            }
        }
    }
};
}
