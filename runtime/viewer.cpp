// SPDX-License-Identifier: GPL-3.0-or-later
// Compile with ST_SDL=2 or 3 to use a software renderer. Otherwise use raylib.
#include "stitch.hpp"
#include <cstdio>
#if ST_SDL==3
#include <SDL3/SDL.h>
#elif ST_SDL==2
#define SDL_MAIN_HANDLED
#include <SDL.h>
#else
#include <raylib.h>
#endif
using namespace stitch;
static void control(Cloth& c,float zip){
    c.zip=zip;
    for(size_t i=0;i<c.buttons.size();i++) c.buttons[i]=(i+1)<=zip*c.buttons.size()?1.f:0.f;
}
#if ST_SDL
static void draw(SDL_Renderer* r,Cloth& c){
    SDL_SetRenderDrawColor(r,18,24,32,255);
    SDL_RenderClear(r);
    SDL_SetRenderDrawColor(r,79,178,172,255);
    for(auto s:c.edges){
        auto a=c.p[s.a],b=c.p[s.b];
#if ST_SDL==3
        SDL_RenderLine(r,512+a.x*800,400-a.y*800,512+b.x*800,400-b.y*800);
#else
        SDL_RenderDrawLineF(r,512+a.x*800,400-a.y*800,512+b.x*800,400-b.y*800);
#endif
    }
    SDL_RenderPresent(r);
}
#endif
int main(int argc,char** argv){
    Cloth c;
    if(argc<2||!c.read(argv[1])||c.links.empty())return 1;
    const bool test=argc>2;
#if ST_SDL
#if ST_SDL==3
    if(!SDL_Init(test?0:SDL_INIT_VIDEO))return 2;
    auto surface=SDL_CreateSurface(1024,650,SDL_PIXELFORMAT_RGBA32);
    auto window=test?nullptr:SDL_CreateWindow("Stitches \xe2\x80\x94 Atelier | mouse X controls closure",1024,650,0);
    auto renderer=test?SDL_CreateSoftwareRenderer(surface):SDL_CreateRenderer(window,nullptr);
#else
    SDL_SetMainReady();
    if(SDL_Init(test?0:SDL_INIT_VIDEO)!=0)return 2;
    auto surface=SDL_CreateRGBSurfaceWithFormat(0,1024,650,32,SDL_PIXELFORMAT_RGBA32);
    auto window=test?nullptr:SDL_CreateWindow("Stitches \xe2\x80\x94 Atelier | mouse X controls closure",100,100,1024,650,0);
    auto renderer=test?SDL_CreateSoftwareRenderer(surface):SDL_CreateRenderer(window,-1,0);
#endif
    if(!renderer)return 3;
#endif
    if(test){
        for(float t:{0.f,1.f,0.f}){
            control(c,t);
            for(int f=0;f<36;f++)c.advance(1.f/60);
            float gap=0;
            for(auto s:c.links)gap+=(c.p[s.a]-c.p[s.b]).length()/c.links.size();
            std::printf("%.2f gap %.6f\n",t,gap);
            if(!std::isfinite(gap)||(t>.5f?gap>.001f:gap<.005f))return 4;
#if ST_SDL
            draw(renderer,c);
#else
            Mesh mesh={};
            mesh.vertices=&c.p[0].x;
            mesh.vertexCount=(int)c.p.size();
            auto box=GetMeshBoundingBox(mesh);
            if(box.max.x<=box.min.x)return 5;
#endif
        }
    }else{
#if ST_SDL
        bool run=true;
        while(run){
            SDL_Event event;
            while(SDL_PollEvent(&event)){
#if ST_SDL==3
                if(event.type==SDL_EVENT_QUIT)run=false;
                if(event.type==SDL_EVENT_MOUSE_MOTION)control(c,event.motion.x/1024.f);
#else
                if(event.type==SDL_QUIT)run=false;
                if(event.type==SDL_MOUSEMOTION)control(c,event.motion.x/1024.f);
#endif
            }
            c.advance(1.f/60);
            draw(renderer,c);
            SDL_Delay(16);
        }
#else
        InitWindow(1024,650,"Stitches \xe2\x80\x94 Atelier | mouse X controls closure");
        SetTargetFPS(60);
        Camera3D cam={{0,.12f,1.6f},{0,.12f,0},{0,1,0},.84f,CAMERA_ORTHOGRAPHIC};
        while(!WindowShouldClose()){
            control(c,GetMouseX()/1024.f);
            c.advance(GetFrameTime());
            BeginDrawing();
            ClearBackground(DARKGRAY);
            BeginMode3D(cam);
            for(auto s:c.edges){
                auto a=c.p[s.a],b=c.p[s.b];
                DrawLine3D({a.x,a.y,a.z},{b.x,b.y,b.z},SKYBLUE);
            }
            EndMode3D();
            EndDrawing();
        }
        CloseWindow();
#endif
    }
#if ST_SDL
    SDL_DestroyRenderer(renderer);
    if(window)SDL_DestroyWindow(window);
#if ST_SDL==3
    SDL_DestroySurface(surface);
#else
    SDL_FreeSurface(surface);
#endif
    SDL_Quit();
#endif
    return 0;
}
