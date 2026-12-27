// SPDX-License-Identifier: GPL-3.0-or-later
using UnityEngine;
using System;
using System.Runtime.InteropServices;

[RequireComponent(typeof(MeshFilter),typeof(MeshRenderer))]
public class StitchCloth : MonoBehaviour {
    const string DLL = "stitch_native";
    [DllImport(DLL, CallingConvention=CallingConvention.Cdecl)] static extern IntPtr st_open(string path);
    [DllImport(DLL, CallingConvention=CallingConvention.Cdecl)] static extern void st_free(IntPtr c);
    [DllImport(DLL, CallingConvention=CallingConvention.Cdecl)] static extern int st_count(IntPtr c);
    [DllImport(DLL, CallingConvention=CallingConvention.Cdecl)] static extern int st_indices(IntPtr c);
    [DllImport(DLL, CallingConvention=CallingConvention.Cdecl)] static extern void st_faces(IntPtr c,[Out] int[] dst);
    [DllImport(DLL, CallingConvention=CallingConvention.Cdecl)] static extern void st_tick(IntPtr c,float dt,float zip,float[] buttons,int count,Vector3[] pose,[Out] Vector3[] dst);
    public string source="zip.stc";
    [Range(0,1)] public float zip;
    public float[] buttons=new float[6];
    [NonSerialized] public Vector3[] pose;
    IntPtr handle;
    Vector3[] points;
    Mesh mesh;
    void Start(){
        handle=st_open(System.IO.Path.Combine(Application.streamingAssetsPath,source));
        if(handle==IntPtr.Zero){Debug.LogError("Cannot open cloth asset");enabled=false;return;}
        points=new Vector3[st_count(handle)];
        int[] faces=new int[st_indices(handle)];
        st_faces(handle,faces);
        mesh=new Mesh();
        mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
        mesh.MarkDynamic();
        mesh.vertices=points;
        mesh.triangles=faces;
        GetComponent<MeshFilter>().mesh=mesh;
        UpdateMesh(0);
    }
    void LateUpdate(){UpdateMesh(Time.deltaTime);}
    void UpdateMesh(float dt){
        if(pose!=null && pose.Length!=points.Length)throw new ArgumentException("Pose length must match cloth vertex count");
        st_tick(handle,dt,zip,buttons,buttons.Length,pose,points);
        mesh.vertices=points;
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
    }
    void OnDestroy(){
        if(handle!=IntPtr.Zero)st_free(handle);
        if(mesh)Destroy(mesh);
    }
}
