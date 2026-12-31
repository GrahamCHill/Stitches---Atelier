// SPDX-License-Identifier: GPL-3.0-or-later
// Moving segments. A relative-speed bound makes the interval tests independent
// of common translation, including fast root motion in a game.
struct Edge { int a,b; };
struct MotionBox {
    Box first,last;
    bool overlaps(const MotionBox &r) const {
        // If both endpoints separate along the same axis the linear bounds
        // separate throughout the interval.
        return !((first.h.x<r.first.l.x && last.h.x<r.last.l.x) ||
                 (first.h.y<r.first.l.y && last.h.y<r.last.l.y) ||
                 (first.h.z<r.first.l.z && last.h.z<r.last.l.z) ||
                 (r.first.h.x<first.l.x && r.last.h.x<last.l.x) ||
                 (r.first.h.y<first.l.y && r.last.h.y<last.l.y) ||
                 (r.first.h.z<first.l.z && r.last.h.z<last.l.z));
    }
    void add(const MotionBox &r){
        first.add(r.first.l); first.add(r.first.h);
        last.add(r.last.l); last.add(r.last.h);
    }
};
static MotionBox bounds(const V *old,const V *x,Edge e){
    MotionBox r={{old[e.a],old[e.a]},{x[e.a],x[e.a]}};
    r.first.add(old[e.b]);r.last.add(x[e.b]);
    return r;
}
struct EdgeNode {MotionBox box;int start,end,next;};
struct EdgeTree {
    vector<Edge> edges;
    vector<MotionBox> boxes;
    vector<EdgeNode> nodes;
    vector<int> ids;
    // Do not assume manifold winding. Include the open boundaries too.
    vector<int> topology;
    int vertices=-1;
    void refit(const int *f,int n,const V *old,const V *x,int count){
        if(vertices==count && (int)topology.size()==n && equal(topology.begin(),topology.end(),f)){
            for(size_t j=0;j<edges.size();j++)boxes[j]=bounds(old,x,edges[j]);
            for(int j=int(nodes.size())-1;j>=0;j--){
                auto &node=nodes[j];
                if(node.start==node.end){
                    node.box=nodes[j+1].box;
                    node.box.add(nodes[nodes[j+1].next].box);
                }else{
                    node.box=boxes[ids[node.start]];
                    for(int k=node.start+1;k<node.end;k++)node.box.add(boxes[ids[k]]);
                }
            }
            return;
        }
        vertices=count;
        topology.assign(f,f+n);
        edges.clear();boxes.clear();nodes.clear();

        vector<vector<int>> seen(count);
        for(int k=0;k<n;k+=3)for(int j=0;j<3;j++){
            int a=f[k+j],b=f[k+(j+1)%3];
            if(a>b)swap(a,b);
            if(b>=count||a==b)continue;
            auto &v=seen[a];
            if(find(v.begin(),v.end(),b)!=v.end())continue;
            v.push_back(b);
            edges.push_back({a,b});
            boxes.push_back(bounds(old,x,{a,b}));
        }
        ids.resize(edges.size());
        iota(ids.begin(),ids.end(),0);
        nodes.reserve(ids.size());
        if(!ids.empty())build(0,(int)ids.size());
    }
    void build(int s,int t){
        auto b=boxes[ids[s]];
        for(int j=s+1;j<t;j++)b.add(boxes[ids[j]]);
        int k=(int)nodes.size();
        nodes.push_back({b,s,t,0});
        if(t-s>6){
            V d=b.last.h-b.last.l;
            int axis=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);
            int m=(s+t)/2;
            auto pos=[&](int j){auto &r=boxes[j].last;return r.l.at(axis)+r.h.at(axis);};
            nth_element(ids.begin()+s,ids.begin()+m,ids.begin()+t,[&](int i,int j){return pos(i)<pos(j);});
            nodes[k].end=s;
            build(s,m); build(m,t);
        }
        nodes[k].next=(int)nodes.size();
    }
};
struct Pair {V a,b,c,d;};
struct Closest {float s,t;V gap;};
static Closest closest(Pair p){
    V u=p.b-p.a,v=p.d-p.c,w=p.a-p.c;
    float a=max(u.sq(),1e-20f),b=u.dot(v),c=max(v.sq(),1e-20f),d=u.dot(w),e=v.dot(w);
    float det=a*c-b*b;
    float s=det>1e-7f*a*c?clamp((b*e-c*d)/det,0.f,1.f):0.f;
    float t=clamp((e+b*s)/c,0.f,1.f);
    s=clamp((b*t-d)/a,0.f,1.f);
    return {s,t,w+u*s-v*t};
}
static V at(Pair p,Closest r){return p.a+(p.b-p.a)*r.s-p.c-(p.d-p.c)*r.t;}
static bool edge_hit(Pair p,Pair q,Closest &hit,V &normal){
    auto a=q.a-p.a,b=q.b-p.b,c=q.c-p.c,d=q.d-p.d;
    float speed=sqrtf(max(max((a-c).sq(),(a-d).sq()),max((b-c).sq(),(b-d).sq())));
    if(speed<1e-7f)return false;
    constexpr float tolerance=1e-5f;
    float time=0;
    for(int k=0;k<36;k++){
        auto r=closest({p.a+a*time,p.b+b*time,p.c+c*time,p.d+d*time});
        float dist=sqrtf(r.gap.sq());
        if(dist>speed*(1-time)+tolerance)return false;
        if(dist<=tolerance){
            V n=at(p,r);
            if(n.sq()<1e-15f)n=(p.b-p.a).cross(p.d-p.c);
            if(n.sq()<1e-18f)return false;
            normal=n.unit();
            hit=r;
            return at(q,r).dot(normal)<tolerance;
        }
        // A separating plane projected along the current closest direction
        // can rule out the entire remaining interval for grazing pairs.
        V n=r.gap*(1.f/dist);
        float end=min(q.a.dot(n),q.b.dot(n))-max(q.c.dot(n),q.d.dot(n));
        if(end>tolerance)return false;
        time+=max(dist/speed,(1-time)*dist/(dist-min(end,0.f)));
        time=min(time,1.f);
    }
    return false;
}
#include <functional>
#include "edge_gpu.h"
static void edge_pass(V*x,int count,const V*old,const V*body,const V*last,const int*skin,int ns,
                      const int*cloth,int nc,int rigid,int*stats,int nb=0, const std::function<void()>& predict={}){
    if(nc==0)return;
    thread_local EdgeTree tree;
    tree.refit(cloth,nc,old,x,rigid);
    if(tree.nodes.empty())return;
    vector<pair<int,int>> candidates;
    bool filtered=false;
#ifdef _WIN32
    if(nb>0&&rigid==count&&count>128&&ns>0){
        static edge_gpu::Device gpu;
        if(gpu.ready){
            thread_local edge_gpu::Batch batch(gpu);
            filtered=batch.run(tree,x,count,old,body,nb,last,skin,ns,cloth,nc,predict);
            if(filtered){
                for(int i=0;i<batch.result[0];i++)
                    candidates.emplace_back(batch.result[1+2*i],batch.result[2+2*i]);
                sort(candidates.begin(),candidates.end());
            }
        }
    }
#endif
    if(filtered&&candidates.empty())return;
    size_t pos=0;
    vector<V> delta(count);
    for(int self=0;self<2;self++){
        const V *p=self?old:last,*q=self?x:body;
        const int *faces=self?cloth:skin;
        int length=self?nc:ns;
        for(int k=0;k<length;k+=3){
            if(filtered&&(pos>=candidates.size()||candidates[pos].first!=k+(self?ns:0)))continue;
            int i=faces[k],j=faces[k+1],l=faces[k+2];
            auto box=bounds(p,q,{i,j});
            box.first.add(p[l]);box.last.add(q[l]);
            if(!box.overlaps(tree.nodes[0].box))continue;
            auto test=[&](int r){
                    int idx=tree.ids[r];
                    auto &bb=tree.boxes[idx];
                    if(!bb.overlaps(box))return;
                    auto [a,b]=tree.edges[idx];
                    if(self&&((a==i||a==j||a==l)&&(b==i||b==j||b==l)))return;
                    for(int z=0;z<3;z++){
                        int c=faces[k+z],d=faces[k+(z+1)%3];
                        if(self&&(c>=rigid||d>=rigid||a==c||a==d||b==c||b==d||min(c,d)<a))continue;
                        if(!bb.overlaps(bounds(p,q,{c,d})))continue;
                        Pair before{old[a],old[b],p[c],p[d]},after{x[a],x[b],q[c],q[d]};
                        Closest hit;V normal;
                        if(!edge_hit(before,after,hit,normal))continue;
                        float u=hit.s,v=hit.t;
                        float denom=u*u+(1-u)*(1-u)+(self?v*v+(1-v)*(1-v):0);
                        float dist=at(after,hit).dot(normal);
                        V push=normal*(((self?.0011f:.0025f)-dist)/denom);
                        auto apply=[&](int id,V d){if(d.sq()>delta[id].sq())delta[id]=d;};
                        apply(a,push*(1-u));apply(b,push*u);
                        if(self){apply(c,push*(v-1));apply(d,push*(-v));}
                        stats[self]++;stats[2]++;
                    }
            };
            if(filtered){
                while(pos<candidates.size()&&candidates[pos].first==k+(self?ns:0))
                    test(candidates[pos++].second);
                continue;
            }
            for(int h=0;h<(int)tree.nodes.size();){
                auto &node=tree.nodes[h];
                if(!box.overlaps(node.box)){h=node.next;continue;}
                h++;
                for(int r=node.start;r<node.end;r++){
                    test(r);
                }
            }
        }
    }
    for(int i=0;i<count;i++)x[i]=x[i]+delta[i];
}
