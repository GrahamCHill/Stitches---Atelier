// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "../stitch.hpp"
#include <cstdio>
#include <cstdlib>

// Metres, Y up. Replace the sample shoulder motion with skinned vertex
// positions or object-to-garment transformed attachment points each tick.
struct Outfit {
    stitch::Cloth cloth;
    stitch::V center{};
    float span = .001f, seconds = 0;
    int frames = 0;
    bool simulate = true;

    bool load(int argc, char** argv) {
        if (argc < 2 || !cloth.read(argv[1])) {
            std::fprintf(stderr, "Usage: %s garment.stc [--static] [--frames N]\n", argv[0]);
            return false;
        }
        for (int i=2; i<argc; ++i) {
            std::string flag(argv[i]);
            if (flag=="--static") simulate=false;
            else if (flag=="--frames" && i+1<argc) frames=std::atoi(argv[++i]);
            else return false;
        }
        for (auto v:cloth.rest) center=center+v;
        center=center*(1.f/cloth.rest.size());
        for (auto v:cloth.rest) span=std::max(span,2*(v-center).length());
        return true;
    }
    void update(float dt) {
        if (!simulate) return;
        seconds+=dt;
        float lift=.04f*span*std::sin(3*seconds);
        for (size_t i=0;i<cloth.pose.size();++i) {
            auto v=cloth.rest[i];
            cloth.pose[i]=v+stitch::V{0,lift*(.5f+(v.x-center.x)/span),0};
        }
        cloth.colliders={{center+stitch::V{0,lift*.5f,0},.12f*span}};
        cloth.zip=.5f-.5f*std::cos(2*seconds);
        for (size_t i=0;i<cloth.buttons.size();++i)
            cloth.buttons[i]=(i+.5f)<cloth.zip*cloth.buttons.size()?1.f:0.f;
        cloth.advance(dt);
    }
    bool valid() const {
        for (auto v:cloth.p) if (!std::isfinite(v.length())) return false;
        return simulate || (cloth.p.front()-cloth.rest.front()).length()==0;
    }
};
