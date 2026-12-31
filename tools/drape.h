// SPDX-License-Identifier: GPL-3.0-or-later
// World-space PBD. The only prescribed positions after initialization are
// the fitted bodice and waistband. No joint or pose data enters the solver.
#include <unordered_map>
#include <cstring>
#ifdef _MSC_VER
#include <intrin.h>
#endif
#if defined(__SSE2__) || defined(_M_X64)
#include <emmintrin.h>
#define ATELIER_PACKED
#endif
namespace drape {
struct Link { int a,b; float length,k; };
#ifdef ATELIER_PACKED
struct alignas(16) Point {float x,y,z,w;};
struct Pack {
    int a[4],b[4];
    __m128 length,k;
    void solve(Point* p)const{
        __m128 d[4];
        for(int i=0;i<4;i++)d[i]=_mm_sub_ps(_mm_load_ps(&p[b[i]].x),_mm_load_ps(&p[a[i]].x));
        auto u=d[0],v=d[1],r=d[2],s=d[3];
        _MM_TRANSPOSE4_PS(u,v,r,s);
        auto sq=_mm_add_ps(_mm_add_ps(_mm_mul_ps(u,u),_mm_mul_ps(v,v)),_mm_mul_ps(r,r));
        auto norm=_mm_sqrt_ps(_mm_max_ps(_mm_set1_ps(1e-16f),sq));
        auto amount=_mm_mul_ps(k,_mm_sub_ps(_mm_set1_ps(1.f),_mm_div_ps(length,norm)));
        auto apply=[&](int i,__m128 t){
            auto corr=_mm_and_ps(_mm_mul_ps(d[i],t),_mm_castsi128_ps(_mm_set_epi32(0,-1,-1,-1)));
            auto& A=p[a[i]];auto& B=p[b[i]];
            if(A.w)_mm_store_ps(&A.x,_mm_add_ps(_mm_load_ps(&A.x),corr));
            if(B.w)_mm_store_ps(&B.x,_mm_sub_ps(_mm_load_ps(&B.x),corr));
        };
        apply(0,_mm_shuffle_ps(amount,amount,0));
        apply(1,_mm_shuffle_ps(amount,amount,85));
        apply(2,_mm_shuffle_ps(amount,amount,170));
        apply(3,_mm_shuffle_ps(amount,amount,255));
    }
};
// Keep the original order at every vertex. Only disjoint links may share a packet.
static void schedule(vector<Pack>& packs,const vector<Link>& links,int n){
    vector<int> next(n);
    vector<vector<Link>> layers;
    for(auto e:links){
        int level=max(next[e.a],next[e.b]);
        next[e.a]=next[e.b]=level+1;
        if(level==int(layers.size()))layers.emplace_back();
        layers[level].push_back(e);
    }
    packs.clear();
    for(auto& layer:layers)for(size_t j=0;j<layer.size();j+=4){
        Pack p{};
        alignas(16) float l[4]={},k[4]={};
        for(int i=0;i<4;i++){
            if(j+i>=layer.size()){p.a[i]=p.b[i]=n;continue;}
            auto e=layer[j+i];p.a[i]=e.a;p.b[i]=e.b;l[i]=e.length;k[i]=e.k;
        }
        p.length=_mm_load_ps(l);p.k=_mm_load_ps(k);packs.push_back(p);
    }
}
#endif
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
// A face query intersects six cumulative bitsets. Binning is monotonic:
// a boundary bin may admit extra vertices, never drop one inside the box.
struct Bins {
    static constexpr int N=64;
    vector<uint64_t> bits;
    V origin,scale;
    int words;
    uint64_t* row(int axis,int j){return bits.data()+(axis*N+j)*words;}
    int bin(float x,int axis)const{
        return int(clamp((x-origin.at(axis))*scale.at(axis),0.f,float(N-1)));
    }
    void build(Box region,const vector<V>& x,const vector<int>& ids){
        origin=region.l;
        V d=region.h-region.l;
        scale={N/max(d.x,.0001f),N/max(d.y,.0001f),N/max(d.z,.0001f)};
        words=int((ids.size()+63)/64);
        bits.assign(6*N*words,0);
        for(int i=0;i<int(ids.size());i++){
            V p=x[ids[i]];
            for(int a=0;a<3;a++){
                int j=bin(p.at(a),a);
                row(a,j)[i/64]|=uint64_t(1)<<(i%64);
            }
        }
        for(int a=0;a<3;a++){
            memcpy(row(a+3,0),row(a,0),N*words*sizeof(uint64_t));
            for(int j=1;j<N;j++){
                auto* lo=row(a,j);
                auto* hi=row(a+3,N-1-j);
                for(int k=0;k<words;k++){
                    lo[k]|=lo[k-words];hi[k]|=hi[k+words];
                }
            }
        }
    }
    template<class F> void visit(Box b,F fn){
        auto x=row(0,bin(b.h.x,0)),y=row(1,bin(b.h.y,1)),z=row(2,bin(b.h.z,2));
        auto u=row(3,bin(b.l.x,0)),v=row(4,bin(b.l.y,1)),w=row(5,bin(b.l.z,2));
        for(int j=0;j<words;j++){
            auto mask=x[j]&y[j]&z[j]&u[j]&v[j]&w[j];
            while(mask){
#ifdef _MSC_VER
                unsigned long k;
                _BitScanForward64(&k,mask);
#else
                int k=__builtin_ctzll(mask);
#endif
                fn(64*j+k);
                mask&=mask-1;
            }
        }
    }
};
}
API int drape_step(V*out,const V*rest,const V*prev,V*velocity,int n,
                   const V*body,const V*last,int nb,const int*skin,int ns,
                   const int*faces,int nf,const V*acc,float waist,float dt,int*stats){
    using namespace drape;
    if(n<=0||nb<=0||nf<=0||ns<=0||nf%3||ns%3||!(dt>0&&dt<=.1f))return -1;
    for(int i=0;i<ns;i++)if(unsigned(skin[i])>=unsigned(nb))return -1;
    for(int i=0;i<nf;i++)if(unsigned(faces[i])>=unsigned(n))return -1;
    vector<V> x(prev,prev+n),start(n),mesh(nb),prior(last,last+nb);
    // Workers can switch characters. Keep a small per-thread cache keyed by
    // the entire rest surface and topology, never by temporary array addresses.
    struct Material {
        vector<V> rest;
        vector<int> faces,free_ids;
        vector<float> w;
        vector<Link> links;
#ifdef ATELIER_PACKED
        vector<Pack> packets;
#endif
        unordered_map<uint64_t,int> opposite;
        float waist=0;
    };
    thread_local Material cache[4];
    thread_local unsigned cursor=0;
    Material* found=nullptr;
    for(auto& m:cache)if(m.waist==waist&&int(m.rest.size())==n&&int(m.faces.size())==nf&&
        !memcmp(m.rest.data(),rest,n*sizeof(V))&&!memcmp(m.faces.data(),faces,nf*sizeof(int))){
        found=&m;break;
    }
    auto& mat=found?*found:cache[cursor++%4];
    auto& w=mat.w;
    auto& links=mat.links;
    auto& free_ids=mat.free_ids;
    auto& opposite=mat.opposite;
    Bins bins;
    vector<Plane> planes(n);
    vector<Fold> folds;
    vector<int> nearby;
    auto key=[](int a,int b){return (uint64_t(min(a,b))<<32)|unsigned(max(a,b));};
    if(!found){
        mat.rest.assign(rest,rest+n);
        mat.faces.assign(faces,faces+nf);
        mat.waist=waist;
        free_ids.clear();links.clear();opposite.clear();w.assign(n,0);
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
#ifdef ATELIER_PACKED
        schedule(mat.packets,links,n);
#endif
    }
#ifdef ATELIER_PACKED
    vector<Point> packed(n+1);
#endif
    int steps=max(1,int(ceilf(dt*160.f)));
    float h=dt/steps;
    const float damping=steps==8 && dt==.05f ? .963f : powf(.963f,h*160.f);
    auto integrate=[&](int step,const vector<V>& start,vector<V>& x,vector<V>& mesh,int*stats){
        x=start;
        float t=float(step)/steps;
        for(int i=0;i<n;i++){
            if(w[i])x[i]=x[i]+velocity[i]*(h*damping)+*acc*(h*h);
            else x[i]=prev[i]+(out[i]-prev[i])*t;
        }
        for(int i=0;i<nb;i++)mesh[i]=last[i]+(body[i]-last[i])*t;

        folds.clear();
        Box region{x[0],x[0]};
        for(int i:free_ids){
            V p=x[i];region.add(p);
            planes[i]={{},{},.032f*.032f};
        }
        bins.build(region,x,free_ids);
        // Nearest body surface and two-sided cloth contacts. Preserve the
        // side of each non-adjacent face from the beginning of this substep.
        for(int same=0;same<2;same++){
            const V* v=same?x.data():mesh.data();
            const int* tri=same?faces:skin;
            float r=same?.008f:.032f;
            V pad{r,r,r};
            for(int j=0;j<(same?nf:ns);j+=3){
                int a=tri[j],b=tri[j+1],c=tri[j+2];
                if(min(v[a].y,min(v[b].y,v[c].y))-r>region.h.y ||
                   max(v[a].y,max(v[b].y,v[c].y))+r<region.l.y)continue;
                V A=v[a],B=v[b],C=v[c];
                Box box{A,A};box.add(B);box.add(C);
                box.l=box.l-pad;box.h=box.h+pad;
                if(!box.overlaps(region))continue;
                V m=(B-A).cross(C-A);
                if(m.sq()<1e-18f)continue;
                V normal=m.unit();
                bins.visit(box,[&](int idx){
                    int i=free_ids[idx];
                    V p=x[i];
                    if(p.x<box.l.x||p.y<box.l.y||p.z<box.l.z||
                       p.x>box.h.x||p.y>box.h.y||p.z>box.h.z)return;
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
                });
            }
        }
        nearby.clear();
        for(int i:free_ids)if(planes[i].best<.032f*.032f)nearby.push_back(i);
        for(int pass=0;pass<9;pass++){
#ifdef ATELIER_PACKED
            for(int i=0;i<n;i++)packed[i]={x[i].x,x[i].y,x[i].z,w[i]};
            for(const auto& pack:mat.packets)pack.solve(packed.data());
            for(int i:free_ids)x[i]={packed[i].x,packed[i].y,packed[i].z};
#else
            for(auto e:links){
                V d=x[e.b]-x[e.a];
                V corr=d*(e.k*(1-e.length/sqrtf(max(1e-16f,d.sq()))));
                x[e.a]=x[e.a]+corr*w[e.a];
                x[e.b]=x[e.b]-corr*w[e.b];
            }
#endif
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
            for(int i:nearby){
                const auto& p=planes[i];
                float d=.012f-p.normal.dot(x[i]-p.point);
                if(d>0){
                    if(!pass)stats[0]++;
                    x[i]=x[i]+p.normal*d;
                }
            }
        }

    };
    // While the device certifies this substep, the CPU can predict the
    // next. Discard the entire prediction on any continuous edge contact.
    vector<V> future(n),nextMesh(nb);
    start=x;
    integrate(1,start,x,mesh,stats);
    for(int step=1;step<=steps;step++){
        int pending[3]={};
        int before=stats[2];
        bool ready=false;
        auto predict=[&]{
            if(step==steps)return;
            for(int i:free_ids)velocity[i]=(x[i]-start[i])*(1/h);
            integrate(step+1,x,future,nextMesh,pending);
            ready=true;
        };
        edge_pass(x.data(),n,start.data(),mesh.data(),prior.data(),skin,ns,faces,nf,n,stats,nb,predict);
        if(!ready||stats[2]!=before){
            for(int i:free_ids)velocity[i]=(x[i]-start[i])*(1/h);
            if(step<steps)integrate(step+1,x,future,nextMesh,stats);
        }else{
            stats[0]+=pending[0];
            stats[1]+=pending[1];
        }
        if(step<steps){
            start.swap(x);x.swap(future);
            prior.swap(mesh);mesh.swap(nextMesh);
        }
    }
    copy(x.begin(),x.end(),out);
    return 0;
}
