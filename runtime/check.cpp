// SPDX-License-Identifier: GPL-3.0-or-later
#include "stitch.hpp"
#include <cstdio>
int main(){
    for(auto file:{"zip.stc","buttons.stc"}){
        stitch::Cloth c;
        if(!c.read(file)||c.links.size()<4)return 1;
        for(float fraction:{0.f,.5f,1.f,0.f}){
            c.zip=fraction;
            for(size_t i=0;i<c.links.size();i++)c.buttons[i]=(i%2==0||fraction==1)?float(fraction>0):0.f;
            for(int i=0;i<30;i++){
                for(size_t j=0;j<c.p.size();j++)
                    c.pose[j]=c.rest[j]+stitch::V{.02f*std::sin(i*.1f),0,0};
                c.advance(1.f/60);
            }
            for(auto p:c.p)if(!std::isfinite(p.length()))return 2;
            int closed=0;
            for(size_t i=0;i<c.links.size();i++){
                auto l=c.links[i];
                float gap=(c.p[l.a]-c.p[l.b]).length();
                if(gap<.001)closed++;
                if(l.channel>=0&&bool(c.buttons[l.channel])!=(gap<.001))return 3;
            }
            std::printf("%s %.1f closed %d/%zu\n",file,fraction,closed,c.links.size());
            if(std::abs(closed-fraction*c.links.size())>.51f)return 4;
        }
    }
}
