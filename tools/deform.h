// SPDX-License-Identifier: GPL-3.0-or-later
struct Influence {int index,bone;float weight;};
API void skin_points(const V*x,const Influence*map,int count,const float*pose,V*out){
    for(int i=0;i<count;i++){
        auto w=map[i];
        V p=x[w.index];
        auto m=pose+16*w.bone;
        V v={m[0]*p.x+m[1]*p.y+m[2]*p.z+m[3],
             m[4]*p.x+m[5]*p.y+m[6]*p.z+m[7],
             m[8]*p.x+m[9]*p.y+m[10]*p.z+m[11]};
        out[w.index]=out[w.index]+v*w.weight;
    }
}
API void seat(V*x,int n,int trim,const int*faces,int nf,float clearance){
    int stride=(n-trim)/6;
    if(stride<22)return;
    for(int j=0;j<6;j++){
        int start=trim+j*stride;
        V center=x[start+stride-2];
        float lift=-1.f;
        for(int k=0;k<nf;k+=3){
            if(faces[k]>=trim)continue;
            V a=x[faces[k]];
            if(a.z<=0||fabsf(a.x-center.x)>=.09f||fabsf(a.y-center.y)>=.075f)continue;
            V e=x[faces[k+1]]-a,f=x[faces[k+2]]-a;
            float det=e.x*f.y-e.y*f.x;
            if(fabsf(det)<=1e-7f)continue;
            for(int t=0;t<=20;t+=2){
                V p=(t==20?center:x[start+t])-a;
                float u=(p.x*f.y-p.y*f.x)/det,v=(e.x*p.y-e.y*p.x)/det;
                if(u>=0&&v>=0&&u+v<=1)lift=max(lift,u*e.z+v*f.z-p.z);
            }
        }
        if(lift>-.99f)for(int i=start;i<start+stride;i++)x[i].z+=lift+clearance;
    }
}
API void relax(V*x,const V*target,const int*a,const int*b,const float*free_weight,int count,int n){
    vector<V> delta(n);
    for(int pass=0;pass<2;pass++){
        fill(delta.begin(),delta.end(),V{});
        for(int k=0;k<count;k++){
            int i=a[k],j=b[k];
            V d=x[j]-x[i];
            float scale=sqrtf((target[i]-target[j]).sq())/max(1e-6f,sqrtf(d.sq()));
            V corr=d*(.22f*(1.f-scale));
            delta[i]=delta[i]+corr*free_weight[i];
            delta[j]=delta[j]-corr*free_weight[j];
        }
        for(int i=0;i<n;i++)x[i]=x[i]+delta[i];
    }
}
