// SPDX-License-Identifier: GPL-3.0-or-later
#include "outfit.hpp"
#include <numeric>
#define SDL_MAIN_HANDLED
#if ST_SDL == 3
#include <SDL3/SDL.h>
#else
#include <SDL.h>
#endif

int main(int argc, char** argv) {
    Outfit model;
    if (!model.load(argc,argv)) return 1;
    const auto flags=model.frames?SDL_WINDOW_HIDDEN:0;
#if ST_SDL == 3
    if (!SDL_Init(SDL_INIT_VIDEO)) return 2;
    auto window=SDL_CreateWindow("Atelier | SDL3",900,900,flags);
    auto renderer=window?SDL_CreateRenderer(window,nullptr):nullptr;
#else
    SDL_SetMainReady();
    if (SDL_Init(SDL_INIT_VIDEO)!=0) return 2;
    auto window=SDL_CreateWindow("Atelier | SDL2",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,900,900,flags);
    auto renderer=window?SDL_CreateRenderer(window,-1,0):nullptr;
#endif
    if (!renderer) { std::fprintf(stderr,"%s\n",SDL_GetError()); return 2; }
    const auto& src=model.cloth.indices;
    const auto& p=model.cloth.p;
    std::vector<SDL_Vertex> vertices(p.size());
    std::vector<int> order(src.size()/3), indices(src.size());
    std::iota(order.begin(),order.end(),0);
    auto depth=[&](int f){return p[src[3*f]].z+p[src[3*f+1]].z+p[src[3*f+2]].z;};
    auto last=SDL_GetPerformanceCounter();
    bool done=false, ok=true;
    for (int frame=0; !done && (!model.frames || frame<model.frames); ++frame) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
#if ST_SDL == 3
            if (event.type==SDL_EVENT_QUIT) done=true;
#else
            if (event.type==SDL_QUIT) done=true;
#endif
        }
        auto now=SDL_GetPerformanceCounter();
        model.update(model.frames?1.f/60:float(now-last)/SDL_GetPerformanceFrequency());
        last=now;
        // SDL_RenderGeometry is 2D. Project and draw distant triangles first.
        for (size_t i=0;i<p.size();++i) {
            auto v=(p[i]-model.center)*(1.f/model.span);
            float t=std::clamp(.76f+v.z,.25f,1.f);
            vertices[i].position={450+750*v.x,450-750*v.y};
#if ST_SDL == 3
            vertices[i].color={.32f*t,.82f*t,.8f*t,1.f};
#else
            vertices[i].color={Uint8(82*t),Uint8(209*t),Uint8(204*t),255};
#endif
        }
        std::sort(order.begin(),order.end(),[&](int a,int b){return depth(a)<depth(b);});
        for (size_t i=0;i<order.size();++i)
            std::copy_n(src.data()+3*order[i],3,indices.data()+3*i);
        SDL_SetRenderDrawColor(renderer,24,30,42,255);
        SDL_RenderClear(renderer);
        auto result=SDL_RenderGeometry(renderer,nullptr,vertices.data(),int(vertices.size()),indices.data(),int(indices.size()));
#if ST_SDL == 3
        ok=result;
#else
        ok=result==0;
#endif
        if (!ok) { std::fprintf(stderr,"%s\n",SDL_GetError()); break; }
        SDL_RenderPresent(renderer);
        if (!model.frames) SDL_Delay(8);
    }
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return ok && model.valid()?0:3;
}
