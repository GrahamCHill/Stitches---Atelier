// SPDX-License-Identifier: GPL-3.0-or-later
// World-space PBD. The only prescribed positions after initialization are
// the fitted bodice and waistband. No joint or pose data enters the solver.
#include <unordered_map>
namespace drape {
struct Link { int a,b; float length,k; };
struct Plane { V normal,point; float best; };
struct Fold { int i,a,b,c; V normal; float u,v; };
static V closest(V p,V a,V b,V c) {
    V ab=b-a,ac=c-a,ap=p-a;
    float d1=ab.dot(ap),d2=ac.dot(ap);
    if(d1<=0 && d2<=0)return a;
    float d3=ab.dot(p-b),d4=ac.dot(p-b);
    if(d3>=0 && d4<=d3)return b;
    float vc=d1*d4-d3*d2;
    if(vc<=0 && d1>=0 && d3<=0)return a+ab*(d1/max(1e-18f,d1-d3));
    float d5=ab.dot(p-c),d6=ac.dot(p-c);
    if(d6>=0 && d5<=d6)return c;
    float vb=d5*d2-d1*d6;
    if(vb<=0 && d2>=0 && d6<=0)return a+ac*(d2/max(1e-18f,d2-d6));
    float va=d3*d6-d5*d4;
    if(va<=0 && d4>=d3 && d5>=d6)return b+(c-b)*((d4-d3)/max(1e-18f,d4-d3+d5-d6));
    return a+(ab*vb+ac*vc)*(1.f/max(1e-22f,va+vb+vc));
}
static int cell(int i,int j,int k){
    return ((unsigned)i*73856093u^(unsigned)j*19349663u^(unsigned)k*83492791u)&8191;
}
static int grid(float x){return int(floorf(24*x));}
}
API int drape_step(V*out,const V*rest,const V*prev,V*velocity,int n,
                   const V*body,const V*last,int nb,const int*skin,int ns,
                   const int*faces,int nf,const V*acc,float waist,float dt,int*stats){
    using namespace drape;
    if(n<=0||nb<=0||nf<=0||ns<=0||nf%3||ns%3||!(dt>0&&dt<=.1f))return -1;
    for(int i=0;i<ns;i++)if(unsigned(skin[i])>=unsigned(nb))return -1;
    for(int i=0;i<nf;i++)if(unsigned(faces[i])>=unsigned(n))return -1;
    vector<V> x(prev,prev+n),start(n),mesh(nb),prior(last,last+nb);
    vector<int> free_ids,next(n),head(8192);
    vector<float> w(n);
    vector<Link> links;
    vector<Plane> planes(n);
    vector<Fold> folds;
    unordered_map<uint64_t,int> opposite;
    auto key=[](int a,int b){return (uint64_t(min(a,b))<<32)|unsigned(max(a,b));};
    for(int i=0;i<n;i++)if(rest[i].y<waist){w[i]=1;free_ids.push_back(i);}
    auto link=[&](int a,int b,float k){
        if(w[a]+w[b]>0)links.push_back({a,b,sqrtf((rest[a]-rest[b]).sq()),k/(w[a]+w[b])});
    };
    for(int j=0;j<nf;j+=3)for(int k=0;k<3;k++){
        int a=faces[j+k],b=faces[j+(k+1)%3],c=faces[j+(k+2)%3];
        auto entry=opposite.emplace(key(a,b),c);
        if(entry.second)link(a,b,.92f);
        else link(entry.first->second,c,.28f);
    }
    // Longitudinal second-neighbour springs resist folding flat in a landing.
    vector<vector<int>> ring(n);
    for(auto e:links)if(e.k>=.45f){ring[e.a].push_back(e.b);ring[e.b].push_back(e.a);}
    for(int i:free_ids)for(int a:ring[i])for(int b:ring[i])if(a<b){
        V u=rest[a]-rest[i],v=rest[b]-rest[i];
        if(u.dot(v)<-.88f*sqrtf(u.sq()*v.sq()))link(a,b,.35f);
    }
    int steps=max(1,int(ceilf(dt*160.f)));
    float h=dt/steps;
    for(int step=1;step<=steps;step++){
        float t=float(step)/steps;
        start=x;
        for(int i=0;i<n;i++){
            if(w[i])x[i]=x[i]+velocity[i]*(h*.963f)+*acc*(h*h);
            else x[i]=prev[i]+(out[i]-prev[i])*t;
        }
        for(int i=0;i<nb;i++)mesh[i]=last[i]+(body[i]-last[i])*t;
        fill(head.begin(),head.end(),-1);
        folds.clear();
        Box region{x[0],x[0]};
        for(int i:free_ids){
            V p=x[i];region.add(p);
            int slot=cell(grid(p.x),grid(p.y),grid(p.z));
            next[i]=head[slot];head[slot]=i;
            planes[i]={{},{},.032f*.032f};
        }
        // Nearest body surface and two-sided cloth contacts. Preserve the
        // side of each non-adjacent face from the beginning of this substep.
        for(int same=0;same<2;same++){
            const V* v=same?x.data():mesh.data();
            const int* tri=same?faces:skin;
            float r=same?.008f:.032f;
            V pad{r,r,r};
            for(int j=0;j<(same?nf:ns);j+=3){
                int a=tri[j],b=tri[j+1],c=tri[j+2];
                V A=v[a],B=v[b],C=v[c];
                Box box{A,A};box.add(B);box.add(C);
                box.l=box.l-pad;box.h=box.h+pad;
                if(!box.overlaps(region))continue;
                V m=(B-A).cross(C-A);
                if(m.sq()<1e-18f)continue;
                V normal=m.unit();
                for(int u=grid(box.l.x);u<=grid(box.h.x);u++)
                for(int z=grid(box.l.z);z<=grid(box.h.z);z++)
                for(int l=grid(box.l.y);l<=grid(box.h.y);l++)
                for(int i=head[cell(u,l,z)];i>=0;i=next[i]){
                    V p=x[i];
                    if(p.x<box.l.x||p.y<box.l.y||p.z<box.l.z||
                       p.x>box.h.x||p.y>box.h.y||p.z>box.h.z)continue;
                    if(!same){
                        V q=closest(p,A,B,C);
                        float dist=(p-q).sq();
                        if(dist<planes[i].best)planes[i]={normal,q,dist};
                    }else if(i!=a&&i!=b&&i!=c&&fabsf((p-A).dot(normal))<r&&
                             inside(p-A,B-A,C-A,normal)&&!opposite.count(key(i,a))&&
                             !opposite.count(key(i,b))&&!opposite.count(key(i,c))){
                        V old=(start[b]-start[a]).cross(start[c]-start[a]);
                        float side=(start[i]-start[a]).dot(old)<0?-1.f:1.f;
                        folds.push_back({i,a,b,c,normal*side,
                            (p-A).cross(C-A).dot(m)/m.sq(),(B-A).cross(p-A).dot(m)/m.sq()});
                    }
                }
            }
        }
        for(int pass=0;pass<9;pass++){
            for(auto e:links){
                V d=x[e.b]-x[e.a];
                V corr=d*(e.k*(1-e.length/sqrtf(max(1e-16f,d.sq()))));
                x[e.a]=x[e.a]+corr*w[e.a];
                x[e.b]=x[e.b]-corr*w[e.b];
            }
            for(auto f:folds){
                float a=1-f.u-f.v;
                V p=x[f.a]*a+x[f.b]*f.u+x[f.c]*f.v;
                float gap=.003f-(x[f.i]-p).dot(f.normal);
                if(gap<=0)continue;
                if(!pass)stats[1]++;
                V d=f.normal*(gap/(1+a*a*w[f.a]+f.u*f.u*w[f.b]+f.v*f.v*w[f.c]));
                x[f.i]=x[f.i]+d;
                x[f.a]=x[f.a]-d*(a*w[f.a]);
                x[f.b]=x[f.b]-d*(f.u*w[f.b]);
                x[f.c]=x[f.c]-d*(f.v*w[f.c]);
            }
            for(int i:free_ids){
                auto p=planes[i];
                float d=.012f-p.normal.dot(x[i]-p.point);
                if(d>0 && p.best<.032f*.032f){
                    if(!pass)stats[0]++;
                    x[i]=x[i]+p.normal*d;
                }
            }
        }

        edge_pass(x.data(),n,start.data(),mesh.data(),prior.data(),skin,ns,faces,nf,n,stats);
        prior=mesh;
        for(int i:free_ids)velocity[i]=(x[i]-start[i])*(1/h);
    }
    copy(x.begin(),x.end(),out);
    return 0;
}
