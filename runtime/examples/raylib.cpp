// SPDX-License-Identifier: GPL-3.0-or-later
#include "outfit.hpp"
#include <raylib.h>

int main(int argc, char** argv) {
    Outfit model;
    if (!model.load(argc,argv)) return 1;
    if (model.frames) SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(900,900,"Atelier | raylib");
    if (!IsWindowReady()) return 2;
    if (!model.frames) SetTargetFPS(60);
    Camera3D camera={{0,0,2},{0,0,0},{0,1,0},1.2f,CAMERA_ORTHOGRAPHIC};
    const auto& ids=model.cloth.indices;
    auto point=[&](int i){
        auto v=(model.cloth.p[i]-model.center)*(1.f/model.span);
        return Vector3{v.x,v.y,v.z};
    };
    for (int frame=0; !WindowShouldClose() && (!model.frames || frame<model.frames); ++frame) {
        model.update(model.frames ? 1.f/60 : GetFrameTime());
        BeginDrawing();
        ClearBackground({24,30,42,255});
        BeginMode3D(camera);
        for (size_t j=0;j<ids.size();j+=3) {
            auto a=point(ids[j]), b=point(ids[j+1]), c=point(ids[j+2]);
            Color color=ColorBrightness({64,168,165,255},std::clamp(a.z,-.5f,.5f));
            DrawTriangle3D(a,b,c,color);
            DrawTriangle3D(c,b,a,color);
        }
        EndMode3D();
        EndDrawing();
    }
    CloseWindow();
    return model.valid()?0:3;
}
