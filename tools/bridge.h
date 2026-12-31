// SPDX-License-Identifier: GPL-3.0-or-later
// Godot 4.5 standard precision, one packed byte buffer per call.
#include "gdextension_interface.h"
static GDExtensionInterfaceGetProcAddress lookup;
static GDExtensionClassLibraryPtr library;
#define FN(type,key) reinterpret_cast<GDExtensionInterface##type>(lookup(key))
static uint64_t cls,parent_name,method_name,sz,blank;
static void call(void*,void*,const void*const*args,int64_t argc,void*ret,GDExtensionCallError*err){
    constexpr auto bytes=GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY;
    err->error=GDEXTENSION_CALL_ERROR_INVALID_ARGUMENT;
    if(argc!=1||FN(VariantGetType,"variant_get_type")(args[0])!=bytes)return;
    auto ptr=FN(GetVariantGetInternalPtrFunc,"variant_get_ptr_internal_getter");
    uint64_t result[6]={};
    FN(VariantCall,"variant_call")(const_cast<void*>(args[0]),&sz,nullptr,0,result,err);
    int64_t size=*static_cast<int64_t*>(ptr(GDEXTENSION_VARIANT_TYPE_INT)(result));
    FN(VariantDestroy,"variant_destroy")(result);
    err->error=GDEXTENSION_CALL_ERROR_INVALID_ARGUMENT;
    if(size<32)return;
    FN(VariantDuplicate,"variant_duplicate")(args[0],ret,false);
    int *data=(int*)FN(PackedByteArrayOperatorIndex,"packed_byte_array_operator_index")(ptr(bytes)(ret),0);
    int n=data[0],nb=data[1],nf=data[2],ns=data[3];
    if(nb==-5){
        // Expand UV seam duplicates from the solved position and normal buffers.
        if(n<=0||nf<=0||size!=32+24LL*n+28LL*nf)return;
        V*points=(V*)(data+8);
        int*ids=(int*)(points+2*n);
        V*dest=(V*)(ids+nf);
        for(int i=0;i<nf;i++){
            if(unsigned(ids[i])>=unsigned(n))return;
            dest[i]=points[ids[i]];
            dest[i+nf]=points[n+ids[i]];
        }
        err->error=GDEXTENSION_CALL_OK;
        return;
    }
    if(nb==-4){
        int count=data[4];
        if(n<=0||count<=0||nf<=0||ns<=0||size!=52+48LL*n+24LL*count+4LL*nf+4LL*ns)return;
        V*x=(V*)(data+8),*rest=x+n,*prev=rest+n,*vel=prev+n,*body=vel+n,*last=body+count;
        int*skin=(int*)(last+count),*cloth=skin+ns;
        V*acc=(V*)(cloth+nf);
        float*params=(float*)(acc+1);
        if(!drape_step(x,rest,prev,vel,n,body,last,count,skin,ns,cloth,nf,acc,params[0],params[1],data+5))
            err->error=GDEXTENSION_CALL_OK;
        return;
    }
    if(nb==-3){
        // Target, last, prior, output, offset, velocity, mobility and edges.
        if(n<=0||ns<=0||ns>n||nf<0||nf%2||size!=44+48LL*n+28LL*ns+4LL*nf)return;
        V*target=(V*)(data+8),*last=target+n,*prior=last+n,*x=prior+n;
        V*offset=x+n,*velocity=offset+ns;
        auto mobility=(float*)(velocity+ns);
        auto edge=(int*)(mobility+ns);
        V accel=*(V*)(edge+nf);
        auto limit=[](V v,float length){return v*min(1.f,length/max(1e-10f,sqrtf(v.sq())));};
        for(int i=0;i<ns;i++){
            V inertia=limit(last[i]*2.f-prior[i]-target[i],.04f);
            velocity[i]=velocity[i]*.71f-offset[i]*.33f+(accel*.055f+inertia*.19f)*mobility[i];
            x[i]=target[i]+(offset[i]+velocity[i]);
        }
        for(int pass=0;pass<2;pass++)for(int j=0;j<nf;j+=2){
            int a=edge[j],b=edge[j+1];
            if(unsigned(a)>=unsigned(ns)||unsigned(b)>=unsigned(ns))return;
            V delta=x[b]-x[a];
            V corr=delta*(.29f*(1.f-sqrtf((target[a]-target[b]).sq())/max(1e-6f,sqrtf(delta.sq()))));
            x[a]=x[a]+corr*mobility[a];
            x[b]=x[b]-corr*mobility[b];
        }
        for(int i=0;i<ns;i++){
            V d=limit(x[i]-target[i],.014f*mobility[i]);
            velocity[i]=d-offset[i];offset[i]=d;x[i]=target[i]+d;
        }
        err->error=GDEXTENSION_CALL_OK;
        return;
    }
    if(nb==-2){
        // Cached sparse bone weights, 13 row-major global skin transforms.
        if(n<=0||nf<=0||size!=32+24LL*n+12LL*nf+13*64)return;
        auto src=(V*)(data+8);
        auto map=(Influence*)(src+n);
        for(int j=0;j<nf;j++)if(unsigned(map[j].index)>=unsigned(n)||unsigned(map[j].bone)>=13)return;
        auto poses=(float*)(map+nf);
        auto out=(V*)(poses+13*16);
        fill(out,out+n,V{});
        skin_points(src,map,nf,poses,out);
        // Use spare header space for the exact floor of the skinned body.
        // A positive flag lets older libraries fall back to a script scan.
        if(ns==1){
            float low=out[0].y;
            for(int i=1;i<n;i++)low=min(low,out[i].y);
            memcpy(data+4,&low,sizeof(low));
            data[5]=1;
        }
        err->error=GDEXTENSION_CALL_OK;
        return;
    }else if(nb==-1){
        if(n<=0||nf<=0||size!=32+12LL*n+36LL*nf)return;
        V*src=(V*)(data+8);
        V*params=src+n+nf;
        if(attach(src,n,(int*)(src+n),params,nf,params+nf))return;
        err->error=GDEXTENSION_CALL_OK;
        return;
    }
    if(n<=0||nb<0||nf<0||ns<0||nf%3||ns%3||size!=32+4LL*(6LL*n+6LL*nb+nf+ns))return;
    V*x=(V*)(data+8),*old=x+n,*body=old+n,*last=body+nb;
    int*faces=(int*)(last+nb),*skin=faces+nf;
    if(nb==0){
        for(int j=0;j<nf;j++)if(unsigned(faces[j])>=unsigned(n))return;
        normals(x,n,faces,nf,old);
    }else if(project(x,n,old,body,nb,last,skin,ns,faces,nf,data[4],data+5))return;
    err->error=GDEXTENSION_CALL_OK;
}
static void init(void*,GDExtensionInitializationLevel level){
    if(level!=GDEXTENSION_INITIALIZATION_SCENE)return;
    auto name=FN(StringNameNewWithLatin1Chars,"string_name_new_with_latin1_chars");
    name(&cls,"AtelierKernel",false);name(&parent_name,"Object",false);
    name(&method_name,"compute",false);name(&sz,"size",false);name(&blank,"",false);
    GDExtensionClassCreationInfo4 info{};
    info.is_abstract=true;info.is_exposed=true;
    FN(ClassdbRegisterExtensionClass4,"classdb_register_extension_class4")(library,&cls,&parent_name,&info);
    GDExtensionPropertyInfo output{};
    output.type=GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY;
    output.name=&blank;output.class_name=&blank;
    uint64_t hint=0;
    FN(StringNewWithLatin1Chars,"string_new_with_latin1_chars")(&hint,"");
    output.hint_string=&hint;
    GDExtensionClassMethodInfo method{};
    method.name=&method_name;method.call_func=call;method.has_return_value=true;
    method.return_value_info=&output;
    method.method_flags=GDEXTENSION_METHOD_FLAG_VARARG|GDEXTENSION_METHOD_FLAG_STATIC;
    FN(ClassdbRegisterExtensionClassMethod,"classdb_register_extension_class_method")(library,&cls,&method);
    FN(VariantGetPtrDestructor,"variant_get_ptr_destructor")(GDEXTENSION_VARIANT_TYPE_STRING)(&hint);
}
static void shutdown_kernel(void*,GDExtensionInitializationLevel level){
    if(level!=GDEXTENSION_INITIALIZATION_SCENE)return;
    FN(ClassdbUnregisterExtensionClass,"classdb_unregister_extension_class")(library,&cls);
    for(auto p:{&cls,&parent_name,&method_name,&sz,&blank})
        FN(VariantGetPtrDestructor,"variant_get_ptr_destructor")(GDEXTENSION_VARIANT_TYPE_STRING_NAME)(p);
}
API GDExtensionBool atelier_init(GDExtensionInterfaceGetProcAddress get,GDExtensionClassLibraryPtr lib,GDExtensionInitialization*cfg){
    lookup=get;library=lib;
    cfg->minimum_initialization_level=GDEXTENSION_INITIALIZATION_SCENE;
    cfg->initialize=init;cfg->deinitialize=shutdown_kernel;
    return true;
}
