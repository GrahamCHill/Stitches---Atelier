// SPDX-License-Identifier: GPL-3.0-or-later
// Live pattern preview. All buffers belong to one modal operator.
#include <algorithm>
#include <cmath>
#include <vector>
#include <numeric>
#include <thread>
#include <atomic>
#include <condition_variable>
#include <mutex>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace std;
struct V {
    double x,y,z;
    double operator[](int i) const {return i==0?x:i==1?y:z;}
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(double s) const {return {x*s,y*s,z*s};}
    double dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    V cross(V b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    double sq() const {return dot(*this);}
    V unit() const {return *this*(1/max(1e-16,sqrt(sq())));}
};
struct Face {int i,j,k;};
struct Tri {
    V a,b,c;
    V normal() const {return (b-a).cross(c-a).unit();}
    V nearest(V p) const {
        V u=b-a,v=c-a,w=p-a;
        double d=u.dot(w),e=v.dot(w);
        if(d<=0 && e<=0)return a;
        double f=u.dot(p-b),g=v.dot(p-b);
        if(f>=0 && g<=f)return b;
        double z=d*g-e*f;
        if(z<=0 && d>=0 && f<=0 && d>f)return a+u*(d/(d-f));
        double h=u.dot(p-c),i=v.dot(p-c);
        if(i>=0 && h<=i)return c;
        double y=h*e-d*i;
        if(y<=0 && e>=0 && i<=0 && e>i)return a+v*(e/(e-i));
        double x=f*i-h*g;
        if(x<=0 && g>=f && h>=i && g-f+h-i>0)return b+(c-b)*((g-f)/(g-f+h-i));
        return a+(u*y+v*z)*(1/max(1e-30,x+y+z));
    }
    bool pierces(V p,V q) const {
        V u=b-a,v=c-a,d=q-p,w=p-a,t=d.cross(v);
        double det=u.dot(t);
        if(abs(det)<1e-16)return false;
        double r=w.dot(t)/det;
        if(r<0 || r>1)return false;
        V h=w.cross(u);
        double s=d.dot(h)/det,l=v.dot(h)/det;
        return s>=0 && r+s<=1 && l>=0 && l<=1;
    }
    bool hits(const Tri& t) const {
        return pierces(t.a,t.b)||pierces(t.b,t.c)||pierces(t.c,t.a)||
               t.pierces(a,b)||t.pierces(b,c)||t.pierces(c,a);
    }
};
struct Box {
    V lo,hi;
    Box(V v):lo(v),hi(v){}
    Box():Box(V{}){}
    Box(const Tri& t):Box(t.a){add(t.b);add(t.c);}
    void add(V p){
        lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};
        hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};
    }
    double dist(V p) const {
        return V{max(0.,max(lo.x-p.x,p.x-hi.x)),max(0.,max(lo.y-p.y,p.y-hi.y)),
                 max(0.,max(lo.z-p.z,p.z-hi.z))}.sq();
    }
    bool overlaps(const Box& b) const {
        return lo.x<=b.hi.x && lo.y<=b.hi.y && lo.z<=b.hi.z &&
               hi.x>=b.lo.x && hi.y>=b.lo.y && hi.z>=b.lo.z;
    }
};
// Median partitions are reusable even after large deformations. Only bounds
// are refitted. Query results never depend on the quality of the partition.
struct Tree {
    vector<int> order;
    vector<Box> boxes;
    vector<Tri> tris;
    static int slot(int l,int r){return r-l==1?2*l:2*((l+r)/2)-1;}
    void refit(int l,int r,bool init){
        int m=(l+r)/2;
        if(r-l==1){boxes[2*l]=Box(tris[order[l]]);return;}
        if(init){
            Box range(tris[order[l]].a);
            for(int i=l;i<r;i++)range.add(tris[order[i]].a);
            V d=range.hi-range.lo;
            int k=d.x>d.y?0:1;
            if(d.z>d[k])k=2;
            nth_element(order.begin()+l,order.begin()+m,order.begin()+r,
                [&](int i,int j){return tris[i].a[k]<tris[j].a[k];});
        }
        refit(l,m,init);refit(m,r,init);
        Box b=boxes[slot(l,m)],c=boxes[slot(m,r)];
        b.add(c.lo);b.add(c.hi);
        boxes[slot(l,r)]=b;
    }
    void update(int count,const Face* faces,const V* x){
        bool init=int(order.size())!=count;
        if(init){
            order.resize(count);iota(order.begin(),order.end(),0);
            boxes.resize(2*count);tris.resize(count);
        }
        for(int i=0;i<count;i++){
            Face f=faces[i];tris[i]={x[f.i],x[f.j],x[f.k]};
        }
        if(count)refit(0,count,init);
    }
    template<class Fn> void nearPoint(V p,double& radius,Fn& fn,int l,int r) const {
        if(r-l==1){fn(order[l]);return;}
        int m=(l+r)/2;
        double a=boxes[slot(l,m)].dist(p),b=boxes[slot(m,r)].dist(p);
        if(a<=b && a<=radius)nearPoint(p,radius,fn,l,m);
        if(b<=radius)nearPoint(p,radius,fn,m,r);
        if(b<a && a<=radius)nearPoint(p,radius,fn,l,m);
    }
    template<class Fn> bool overlaps(const Box& box,Fn& fn,int l,int r) const {
        if(l>=r || !boxes[slot(l,r)].overlaps(box))return false;
        if(r-l==1)return fn(order[l]);
        int m=(l+r)/2;
        return overlaps(box,fn,l,m)||overlaps(box,fn,m,r);
    }
    bool closest(V p,double range,V& q,V& n) const {
        if(order.empty())return false;
        double radius=range*range;
        int best=-1;
        auto test=[&](int j){
            V h=tris[j].nearest(p);
            double d=(p-h).sq();
            if(d<radius){best=j;radius=d;q=h;}
        };
        nearPoint(p,radius,test,0,int(order.size()));
        if(best<0)return false;
        n=tris[best].normal();return true;
    }
};
// A bounded pool lives only as long as this preview. Independent queries
// write disjoint slots. Jacobi reductions stay in deterministic index order.
class Queries {
    using Task=void(*)(void*,int);
    mutex lock;
    condition_variable start,done;
    vector<thread> workers;
    atomic<int> next{0};
    int generation=0,remaining=0,size=0;
    Task task=nullptr;
    void* data=nullptr;
    void work(){
        for(int i=next.fetch_add(32);i<size;i=next.fetch_add(32))
            for(int j=i;j<min(i+32,size);j++)task(data,j);
    }
public:
    Queries(){
        unsigned n=min(6u,thread::hardware_concurrency());
        for(unsigned k=1;k<n;k++)workers.emplace_back([this]{
            unique_lock<mutex> guard(lock);
            int last=0;
            while(true){
                start.wait(guard,[&]{return generation!=last;});
                if(!task)return;
                last=generation;
                guard.unlock();
                work();
                guard.lock();
                if(!--remaining)done.notify_one();
            }
        });
    }
    ~Queries(){
        {lock_guard<mutex> g(lock);task=nullptr;generation++;}
        start.notify_all();
        for(auto& t:workers)t.join();
    }
    template<class F> void run(int n,F fn){
        if(n<192 || workers.empty()){
            for(int i=0;i<n;i++)fn(i);
            return;
        }
        unique_lock<mutex> guard(lock);
        next=0;size=n;remaining=int(workers.size());
        task=[](void* p,int i){(*static_cast<F*>(p))(i);};
        data=&fn;generation++;
        guard.unlock();
        start.notify_all();
        work();
        guard.lock();
        done.wait(guard,[&]{return remaining==0;});
    }
};
struct Solver {
    Queries jobs;
    vector<unsigned char> crossings;
    vector<vector<pair<int,V>>> pushes;
    Tree avatar,cloth,welded;
    bool relax(int n,V* x,int nf,Face* faces,int* offsets,int* neighbors){
        vector<int> active(n);
        for(int pass=0;pass<9;pass++){
            welded.update(nf,faces,x);
            fill(active.begin(),active.end(),0);
            bool any=false;
            vector<vector<int>> hits(nf);
            jobs.run(nf,[&](int i){
                Face f=faces[i];
                const Tri& a=welded.tris[i];
                auto test=[&](int j){
                    if(j<=i)return false;
                    Face b=faces[j];
                    for(int k:{f.i,f.j,f.k})if(k==b.i || k==b.j || k==b.k)return false;
                    if(a.hits(welded.tris[j])){
                        hits[i].push_back(j);
                    }
                    return false;
                };
                welded.overlaps(Box(a),test,0,nf);
            });
            for(int i=0;i<nf;i++)for(int j:hits[i]){
                auto f=faces[i],b=faces[j];
                for(int k:{f.i,f.j,f.k,b.i,b.j,b.k})active[k]=2;
                any=true;
            }
            if(!any)return pass!=0;
            delta.resize(n);
            for(int i=0;i<n;i++)if(active[i]==2){
                for(int j=offsets[i];j<offsets[i+1];j++)
                    if(!active[neighbors[j]])active[neighbors[j]]=1;
            }
            for(int i=0;i<n;i++)if(active[i]){
                V sum{},q,h;
                for(int j=offsets[i];j<offsets[i+1];j++)sum=sum+x[neighbors[j]];
                double k=active[i]==2?.68:.26;
                V p=x[i]*(1-k)+sum*(k/max(1,offsets[i+1]-offsets[i]));
                if(avatar.closest(p,1e12,q,h)&&(p-q).dot(h)<.006)p=q+h*.007;
                delta[i]=p;
            }
            for(int i=0;i<n;i++)if(active[i])x[i]=delta[i];
        }
        return true;
    }
    vector<V> delta;
    vector<int> count;
    void reset(int n){delta.assign(n,V{});count.assign(n,0);}
    void separate(int n,V* x,int nf,const Face* faces,const int* offsets,const int* neighbors){
        reset(n);
        cloth.update(nf,faces,x);
        pushes.resize(n);
        jobs.run(n,[&](int i){
            pushes[i].clear();
            double radius=.005*.005;
            auto visit=[&](int j){
                Face f=faces[j];
                for(int s=offsets[i];s<offsets[i+1];s++){
                    int k=neighbors[s];
                    if(k==f.i || k==f.j || k==f.k)return;
                }
                V v=x[i]-cloth.tris[j].nearest(x[i]);
                double d=sqrt(v.sq());
                if(d>=.005)return;
                V dir=d>1e-8?v*(1/d):cloth.tris[j].normal()*(i<min({f.i,f.j,f.k})?1.:-1.);
                V push=dir*((.005-d)*.6);
                pushes[i].emplace_back(j,push);
            };
            cloth.nearPoint(x[i],radius,visit,0,nf);
        });
        for(int i=0;i<n;i++)for(auto [j,push]:pushes[i]){
            auto f=faces[j];
            delta[i]=delta[i]+push;count[i]++;
            for(int k:{f.i,f.j,f.k}){delta[k]=delta[k]-push*(1./3);count[k]++;}
        }
        for(int i=0;i<n;i++)if(count[i])x[i]=x[i]+delta[i]*(1./count[i]);
    }
    void resolve(int n,V* x,int nf,const Face* faces){
        V q,h;
        jobs.run(n,[&](int i){
          V q,h;
          for(int t=0;t<5;t++){
            if(!avatar.closest(x[i],.055,q,h)||(x[i]-q).dot(h)>=.003)break;
            x[i]=q+h*.012;
          }
        });
        crossings.resize(nf);
        for(int t=0;t<6;t++){
            reset(n);
            bool any=false;
            jobs.run(nf,[&](int i){
                Face f=faces[i];Tri tri{x[f.i],x[f.j],x[f.k]};
                auto hit=[&](int j){return tri.hits(avatar.tris[j]);};
                crossings[i]=avatar.overlaps(Box(tri),hit,0,int(avatar.order.size()));
            });
            for(int i=0;i<nf;i++)if(crossings[i]){
                Face f=faces[i];Tri tri{x[f.i],x[f.j],x[f.k]};
                V p=(tri.a+tri.b+tri.c)*(1./3);
                if(!avatar.closest(p,1e12,q,h))continue;
                any=true;
                V push=h*clamp(.009-(p-q).dot(h),.004,.016);
                for(int k:{f.i,f.j,f.k}){delta[k]=delta[k]+push;count[k]++;}
            }
            if(!any)break;
            for(int i=0;i<n;i++)if(count[i]){
                x[i]=x[i]+delta[i]*(1./count[i]);
                if(avatar.closest(x[i],1e12,q,h)&&(x[i]-q).dot(h)<.009)x[i]=q+h*.012;
            }
        }
    }
};
API Solver* preview_new(){return new Solver;}
API void preview_free(Solver* s){delete s;}
API void preview_body(Solver* s,int n,Face* f,V* x){s->avatar.update(n,f,x);}
API void preview_resolve(Solver* s,int n,V* x,int nf,Face* f,int* offsets,int* neighbors){
    s->resolve(n,x,nf,f);
    if(offsets && s->relax(n,x,nf,f,offsets,neighbors)){
        s->resolve(n,x,nf,f);
    }
}
struct Pair {int i,j;};
struct Constraint {double k,rest;};
API void preview_step(Solver* s,int n,V* x,int nf,Face* faces,int* offsets,int* neighbors,
    int groups,int* ends,Pair* pairs,Constraint* weights,double* inverse,
    double* pin,V* targets,double* margin,int* weld,double* scale){
    auto& d=s->delta;
    for(int t=0;t<12;t++){
        int j=0;
        for(int g=0;g<groups;g++){
            d.assign(n,V{});
            for(;j<ends[g];j++){
                auto [a,b]=pairs[j];
                V v=x[b]-x[a];
                double l=max(1e-9,sqrt(v.sq()));
                V shift=v*(weights[j].k*clamp(l-weights[j].rest,-.012,.012)/l);
                d[a]=d[a]+shift;d[b]=d[b]-shift;
            }
            for(int i=0;i<n;i++)x[i]=x[i]+d[i]*inverse[g*n+i];
        }
        if(t==11)s->separate(n,x,nf,faces,offsets,neighbors);
        for(int i=0;i<n;i++)x[i]=x[i]+(targets[i]-x[i])*pin[i];
        if(weld){
            d.assign(n,V{});
            for(int i=0;i<n;i++)d[weld[i]]=d[weld[i]]+x[i];
            for(int i=0;i<n;i++)x[i]=d[weld[i]]*scale[weld[i]];
        }
        if(t==5 || t==11)s->jobs.run(n,[&](int i){
            V q,h;
            if(s->avatar.closest(x[i],.045,q,h)&&(x[i]-q).dot(h)<margin[i])x[i]=q+h*margin[i];
        });
    }
}

// Sequential strain projection on the welded surface. Retain the original
// spring lengths, including sculpt edits. Keep slide tangent to close contacts.
API void preview_stretch(Solver* s,int n,V* x,int edges,Pair* pairs,Constraint* weights,
    int* weld,double* mobility,double scale,int iterations,double start,double end){
    vector<V> anchor(x,x+n),normal(n);
    vector<double> depth(n);
    s->jobs.run(n,[&](int i){
        V q,h;
        if(s->avatar.closest(x[i],.038*scale,q,h)){
            normal[i]=h;
            depth[i]=min(.010*scale,max(0.,(x[i]-q).dot(h)-.006*scale));
        }
    });
    for(int k=0;k<iterations;k++){
        double t=double(k)/iterations;
        double ratio=1.+start+(end-start)*t*t;
        double peak=0.;
        for(int e=0;e<edges;e++){
            const int j=(k&1)?edges-e-1:e;
            int a=weld[pairs[j].i],b=weld[pairs[j].j];
            V d=x[b]-x[a];
            double limit=weights[j].rest*ratio, d2=d.sq();
            if(d2<=limit*limit || limit<1e-9)continue;
            double length=sqrt(d2),err=length-limit;
            peak=max(peak,err);
            V corr=d*(.49*err/length);
            x[a]=x[a]+corr*mobility[a];
            x[b]=x[b]-corr*mobility[b];
        }
        for(int i=0;i<n;i++){
            const double dist=(x[i]-anchor[i]).dot(normal[i]);
            if(dist < -depth[i])x[i]=x[i]-normal[i]*(dist+depth[i]);
        }
        if(peak<.00005*scale)break;
    }
}
