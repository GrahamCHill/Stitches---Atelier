// SPDX-License-Identifier: GPL-3.0-or-later
// Optional OpenCL broad phase. Only reject pairs with a separating plane
// throughout the linear substep. All unresolved pairs use edge_hit on CPU.
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace edge_gpu {
static const char* source=R"CLC(
typedef struct { float lo[3],hi[3],endlo[3],endhi[3]; int start,end,next; } Node;
int separate(float3 l,float3 h,float3 u,float3 v,float3 a,float3 b,float3 c,float3 d){
    return any((h<a & v<c) | (l>b & u>d));
}
float gap(float3 a,float3 b,float3 c,float3 d,float3 n){
    return fmin(dot(a-c,n),dot(b-c,n))-fmax(0.f,dot(d-c,n));
}
// Any axis is safe if both endpoint intervals are strictly separated in
// the same order. Project relative coordinates to retain translation invariance.
int safe(float3 a,float3 b,float3 c,float3 d,float3 A,float3 B,float3 C,float3 D){
    float3 u=b-a,v=d-c,w=a-c;
    float f=dot(u,u),g=dot(v,v),j=dot(u,v),k=dot(u,w),m=dot(v,w);
    float s=clamp((j*m-g*k)/fmax(1.e-18f,f*g-j*j),0.f,1.f);
    float t=clamp((m+j*s)/fmax(1.e-18f,g),0.f,1.f);
    s=clamp((j*t-k)/fmax(1.e-18f,f),0.f,1.f);
    float3 n=w+s*u-t*v;
    float tol=0.00005f*length(n);
    return gap(a,b,c,d,n)>tol && gap(A,B,C,D,n)>tol;
}
kernel void pairs(global const int* data,global int* results){
    int k=get_global_id(0)*3;
    int ns=data[0],nf=data[1],n=data[2],nb=data[3],nodes=data[4],ne=data[5];
    if(k>=ns+nf)return;
    int self=k>=ns;
    global const float* x=(global const float*)(data+8);
    global const float* old=x+3*n;
    global const float* body=old+3*n;
    global const float* last=body+3*nb;
    global const int* f=(global const int*)(last+3*nb);
    global const Node* tree=(global const Node*)(f+ns+nf);
    global const int* ids=(global const int*)(tree+nodes);
    global const int* edges=ids+ne;
    global const float* p=self?old:last;
    global const float* q=self?x:body;
    int i=f[k],j=f[k+1],l=f[k+2];
    float3 a=vload3(i,p),b=vload3(j,p),c=vload3(l,p);
    float3 A=vload3(i,q),B=vload3(j,q),C=vload3(l,q);
    float3 lo=fmin(a,fmin(b,c)),hi=fmax(a,fmax(b,c));
    float3 L=fmin(A,fmin(B,C)),H=fmax(A,fmax(B,C));
    for(int h=0;h<nodes;){
        global const Node* node=tree+h;
        if(separate(lo,hi,L,H,vload3(0,node->lo),vload3(0,node->hi),
                    vload3(0,node->endlo),vload3(0,node->endhi))){h=node->next;continue;}
        h++;
        for(int r=node->start;r<node->end;r++){
            int id=ids[r];
            int u=edges[2*id],v=edges[2*id+1];
            if(self&&((u==i||u==j||u==l)&&(v==i||v==j||v==l)))continue;
            float3 e=vload3(u,old),g=vload3(v,old),E=vload3(u,x),G=vload3(v,x);
            float3 el=fmin(e,g),eh=fmax(e,g),eL=fmin(E,G),eH=fmax(E,G);
            if(separate(lo,hi,L,H,el,eh,eL,eH))continue;
            for(int z=0;z<3;z++){
                int m=f[k+z],nxt=f[k+(z+1)%3];
                if(self&&(m==u||m==v||nxt==u||nxt==v||min(m,nxt)<u))continue;
                float3 s=vload3(m,p),t=vload3(nxt,p),S=vload3(m,q),T=vload3(nxt,q);
                if(separate(fmin(s,t),fmax(s,t),fmin(S,T),fmax(S,T),el,eh,eL,eH))continue;
                if(safe(e,g,s,t,E,G,S,T))continue;
                int slot=atomic_inc((volatile global unsigned int*)results);
                if(slot<1024){results[1+2*slot]=k;results[2+2*slot]=r;}
                break;
            }
        }
    }
}
)CLC";

using Handle=void*;
struct Device {
    HMODULE module=nullptr;
#define CL(name,ret,...) using name##Type=ret (WINAPI*)(__VA_ARGS__); name##Type name=nullptr
    CL(GetPlatformIDs,int,unsigned,Handle*,unsigned*);
    CL(GetDeviceIDs,int,Handle,uint64_t,unsigned,Handle*,unsigned*);
    CL(CreateContext,Handle,void*,unsigned,Handle*,void*,void*,int*);
    CL(CreateProgramWithSource,Handle,Handle,unsigned,const char**,size_t*,int*);
    CL(BuildProgram,int,Handle,unsigned,Handle*,const char*,void*,void*);
    CL(GetProgramBuildInfo,int,Handle,Handle,unsigned,size_t,void*,size_t*);
    CL(CreateCommandQueue,Handle,Handle,Handle,uint64_t,int*);
    CL(CreateKernel,Handle,Handle,const char*,int*);
    CL(CreateBuffer,Handle,Handle,uint64_t,size_t,void*,int*);
    CL(SetKernelArg,int,Handle,unsigned,size_t,void*);
    CL(EnqueueWriteBuffer,int,Handle,Handle,unsigned,size_t,size_t,const void*,unsigned,void*,void*);
    CL(EnqueueNDRangeKernel,int,Handle,Handle,unsigned,size_t*,size_t*,size_t*,unsigned,void*,void*);
    CL(EnqueueReadBuffer,int,Handle,Handle,unsigned,size_t,size_t,void*,unsigned,void*,void*);
    CL(Flush,int,Handle);
    CL(Finish,int,Handle);
    CL(ReleaseMemObject,int,Handle);
    CL(ReleaseCommandQueue,int,Handle);
    CL(ReleaseKernel,int,Handle);
    CL(ReleaseContext,int,Handle);
    CL(ReleaseProgram,int,Handle);
#undef CL
    Handle gpu=nullptr,context=nullptr,program=nullptr;
    bool ready=false;
    Device(){
        if(getenv("ATELIER_CPU_ONLY"))return;
        module=LoadLibraryExW(L"OpenCL.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
        if(!module)return;
#define LOAD(name) name=reinterpret_cast<name##Type>(GetProcAddress(module,"cl" #name));if(!name)return
        LOAD(GetPlatformIDs);LOAD(GetDeviceIDs);LOAD(CreateContext);LOAD(CreateProgramWithSource);
        LOAD(BuildProgram);LOAD(GetProgramBuildInfo);LOAD(CreateCommandQueue);LOAD(CreateKernel);
        LOAD(CreateBuffer);LOAD(SetKernelArg);LOAD(EnqueueWriteBuffer);LOAD(EnqueueReadBuffer);
        LOAD(EnqueueNDRangeKernel);LOAD(ReleaseMemObject);LOAD(ReleaseKernel);LOAD(ReleaseCommandQueue);
        LOAD(Flush);LOAD(Finish);LOAD(ReleaseContext);LOAD(ReleaseProgram);
#undef LOAD
        Handle list[16];unsigned num=0;
        if(GetPlatformIDs(16,list,&num))return;
        for(unsigned i=0;i<min(16u,num);i++)if(!GetDeviceIDs(list[i],4,1,&gpu,nullptr))break;
        if(!gpu)return;
        context=CreateContext(nullptr,1,&gpu,nullptr,nullptr,nullptr);
        if(!context)return;
        program=CreateProgramWithSource(context,1,&source,nullptr,nullptr);
        if(!program)return;
        if(BuildProgram(program,1,&gpu,"",nullptr,nullptr)){
            char log[4096]={};
            GetProgramBuildInfo(program,gpu,0x1183,sizeof(log)-1,log,nullptr);
            fprintf(stderr,"Atelier OpenCL build failed: %s\n",log);
            return;
        }
        ready=true;
    }
    ~Device(){
        if(program)ReleaseProgram(program);
        if(context)ReleaseContext(context);
    }
};
struct Batch {
    Device& api;
    Handle queue=nullptr,kernel=nullptr,input=nullptr,output=nullptr;
    vector<unsigned char> host;
    size_t capacity=0;
    int result[2049];
    Batch(Device& d):api(d){
        queue=api.CreateCommandQueue(api.context,api.gpu,0,nullptr);
        kernel=api.CreateKernel(api.program,"pairs",nullptr);
        output=api.CreateBuffer(api.context,1,sizeof(result),nullptr,nullptr);
    }
    ~Batch(){
        if(input)api.ReleaseMemObject(input);
        if(output)api.ReleaseMemObject(output);
        if(kernel)api.ReleaseKernel(kernel);
        if(queue)api.ReleaseCommandQueue(queue);
    }
    bool run(const EdgeTree& tree,const V*x,int n,const V*old,const V*body,int nb,const V*last,
             const int*skin,int ns,const int*cloth,int nf,const std::function<void()>& predict){
        if(!queue||!kernel||!output)return false;
        static_assert(sizeof(EdgeNode)==60 && sizeof(Edge)==8 && sizeof(V)==12);
        int header[8]={ns,nf,n,nb,int(tree.nodes.size()),int(tree.ids.size())};
        size_t size=32+24ull*(n+nb)+4ull*(ns+nf)+60*tree.nodes.size()+12*tree.ids.size();
        if(size>capacity){
            if(input)api.ReleaseMemObject(input);
            input=api.CreateBuffer(api.context,4,size,nullptr,nullptr);
            capacity=input?size:0;
            if(!input||api.SetKernelArg(kernel,0,sizeof(input),&input)||
                api.SetKernelArg(kernel,1,sizeof(output),&output)){capacity=0;return false;}
        }
        host.resize(size);
        auto dest=host.data();
        auto put=[&](const auto* p,size_t count){memcpy(dest,p,count*sizeof(*p));dest+=count*sizeof(*p);};
        put(header,8);put(x,n);put(old,n);put(body,nb);put(last,nb);put(skin,ns);put(cloth,nf);
        put(tree.nodes.data(),tree.nodes.size());put(tree.ids.data(),tree.ids.size());put(tree.edges.data(),tree.edges.size());
        size_t work=(ns+nf)/3;
        static const int zero=0;
        if(api.EnqueueWriteBuffer(queue,input,0,0,size,host.data(),0,nullptr,nullptr)
            || api.EnqueueWriteBuffer(queue,output,0,0,4,&zero,0,nullptr,nullptr)
            || api.EnqueueNDRangeKernel(queue,kernel,1,nullptr,&work,nullptr,0,nullptr,nullptr)
            || api.EnqueueReadBuffer(queue,output,0,0,sizeof(result),result,0,nullptr,nullptr)
            || api.Flush(queue)){
            api.Finish(queue);
            return false;
        }
        if(predict)predict();
        return !api.Finish(queue) && unsigned(result[0])<=1024;
    }
};
}
#endif
