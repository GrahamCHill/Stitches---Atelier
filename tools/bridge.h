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
    if(nb==-1){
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
