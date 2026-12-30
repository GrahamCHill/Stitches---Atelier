"""Render the Godot probe meshes in native raylib or SDL + desktop OpenGL.
Run from repo root. Requires numpy, Pillow, raylib, PyOpenGL and the SDL DLLs.
"""
# SPDX-License-Identifier: GPL-3.0-or-later
import io, sys, zlib, ctypes as ct
from pathlib import Path
import numpy as np
from PIL import Image
W,H=2400,1200
cuts=['HOODIE','JACKET','CARGO','DRESS']
root=Path('godot/live')


def arrays(index, metadata=None):
    stream=io.BytesIO(zlib.decompress((root/f'block{index}.dat').read_bytes()[4:]))
    def read(dtype='<i4'):
        return np.frombuffer(stream.read(int.from_bytes(stream.read(4),'little')),dtype)
    if metadata is None:
        metadata={}
    metadata["joints"]=read('<f4').reshape(13,3)
    for k in range(5):
        faces=read().reshape(-1,3)
        rest=read('<f4').reshape(-1,3)
        if k==0:
            yield rest,faces,np.arange(len(rest)),np.zeros((len(rest),2)),faces,len(rest)
            continue
        if k==4:
            metadata["waist"]=read(),read(),read('<f4')
        ids,uv,tri,n=read(),read('<f4').reshape(-1,2),read().reshape(-1,3)[:,::-1],read()[0]
        yield rest,faces,ids,uv,tri,n
    metadata["buttons"]=read("<f4").reshape(-1,6)


def draw_data(data,points,index,cut,skin,angle,base):
    rest,faces,ids,uv,tri,n=data
    a,b,c=points[faces].transpose(1,0,2)
    normal=np.zeros_like(points)
    face=np.cross(b-a,c-a)
    for ix in faces.T:np.add.at(normal,ix,face)
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1.e-8)
    s,c=np.sin(angle),np.cos(angle)
    rot=np.array([[c,0,-s],[0,1,0],[s,0,c]],dtype='f')
    normals=normal[ids]@rot
    color=np.full((len(ids),4),255,dtype='u1')
    uv=uv.copy()
    uv[:,1]=1-uv[:,1]
    if skin:
        color[:,:3]=[(188,136,106),(146,86,56),(216,162,129),(223,167,136)][index]
        x,y,z=(rest/[1.81,1.68,1.87,1.6][index]).T
        covered=(y>.056)&(y<.563)&(abs(x)<.17)
        if cut==2:covered=(y>.49)&(y<.847)&(abs(x)<.25)
        if cut==3:covered=(y>.46)&(y<.56)&(abs(x)<.12)
        color[covered,:3]=[44,55,67]
    else:
        uv[ids>=n]=.001
        if cut==1:color[ids>=n,:3]=[213,165,86]
        if cut==2:
            row=(ids-n)%169
            color[ids>=n,:3]=[110,122,75]
            color[(ids>=n)&((row>=144)|(row%13==0)|(row%13==12)),:3]=[73,84,46]
    light=.61+.45*np.maximum(0,normals@[-.46,.59,.66])+.14*np.maximum(0,normals@[.84,.26,.2])
    color[:,:3]=np.clip(color[:,:3]*light[:,None],0,255)
    return (np.ascontiguousarray(points[ids]@rot+np.array(base,'f')),np.ascontiguousarray(uv,'f'),
            color,np.ascontiguousarray(tri,'u2'))


class Ray:
    def __init__(self,hidden=True):
        import raylib as r
        self.r=r
        r.SetTraceLogLevel(r.LOG_WARNING)
        r.SetConfigFlags((r.FLAG_WINDOW_HIDDEN if hidden else 0)|r.FLAG_MSAA_4X_HINT)
        r.InitWindow(W,H,b'Atelier raylib')
        self.mat=r.LoadMaterialDefault()
        self.matrix=r.MatrixIdentity()
        self.white=self.mat.maps[0].texture.id
        self.tex=[]
        for name in cuts:
            raw=(root/(name+'_block.dat')).read_bytes()
            image=r.LoadImageFromMemory(b'.png',raw,len(raw))
            r.ImageDrawRectangle(r.ffi.addressof(image),0,0,12,12,(255,255,255,255))
            texture=r.LoadTextureFromImage(image)
            r.UnloadImage(image)
            r.GenTextureMipmaps(r.ffi.addressof(texture))
            r.SetTextureFilter(texture,r.TEXTURE_FILTER_TRILINEAR)
            self.tex.append(texture)

    def start(self):
        r=self.r
        r.BeginDrawing()
        r.ClearBackground((225,227,222,255))
        r.BeginMode3D(((0,2.07,6),(0,2.07,0),(0,1,0),4.4,r.CAMERA_ORTHOGRAPHIC))
        r.rlDisableBackfaceCulling()

    def draw(self,k,points,uv,color,tri):
        r=self.r
        mesh=r.ffi.new("Mesh *")
        mesh.vertexCount=len(points)
        mesh.triangleCount=len(tri)
        for name,value,kind in [('vertices',points,'float'),('texcoords',uv,'float'),
                                ('colors',color,'unsigned char'),('indices',tri,'unsigned short')]:
            setattr(mesh,name,r.ffi.cast(kind+' *',value.ctypes.data))
        r.UploadMesh(mesh,False)
        self.mat.maps[0].texture.id=self.white if k<0 else self.tex[k].id
        r.DrawMesh(mesh[0],self.mat,self.matrix)
        # Mesh buffers belong to NumPy. Only release GPU resources.
        mesh.vertices=mesh.texcoords=mesh.colors=mesh.indices=r.ffi.NULL
        r.UnloadMesh(mesh[0])

    def finish(self,path):
        r=self.r
        r.EndMode3D()
        im=r.LoadImageFromScreen()
        assert r.ExportImage(im,str(path).encode())
        r.UnloadImage(im)
        r.EndDrawing()

    def close(self):
        self.r.CloseWindow()


class SDL:
    def __init__(self,version,path,hidden=True):
        self.s=ct.CDLL(str(Path(path).resolve()))
        def call(name,types,ret,*values):
            fn=getattr(self.s,'SDL_'+name)
            fn.argtypes=types
            fn.restype=ret
            return fn(*values)
        self.call=call
        ptr,i,u=ct.c_void_p,ct.c_int,ct.c_uint32
        call('Init',[u],i,32)
        if version==2:
            self.win=call('CreateWindow',[ct.c_char_p,i,i,i,i,u],ptr,b'Atelier SDL2',0,0,W,H,10 if hidden else 2)
        else:
            self.win=call('CreateWindow',[ct.c_char_p,i,i,ct.c_uint64],ptr,b'Atelier SDL3',W,H,10 if hidden else 2)
        self.context=call('GL_CreateContext',[ptr],ptr,self.win)
        if not self.context:raise RuntimeError(call('GetError',[],ct.c_char_p))
        self.version=version
        from OpenGL import GL as gl
        self.gl=gl
        print('SDL',version,gl.glGetString(gl.GL_RENDERER))
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glViewport(0,0,W,H)
        gl.glOrtho(-4.4,4.4,-.13,4.27,-4,4)
        for key in [gl.GL_VERTEX_ARRAY,gl.GL_TEXTURE_COORD_ARRAY,gl.GL_COLOR_ARRAY]:gl.glEnableClientState(key)
        self.tex=gl.glGenTextures(4)
        for t,cut in zip(self.tex,cuts):
            im=Image.open(root/(cut+'_block.dat')).convert('RGBA')
            im.paste((255,255,255,255),(0,0,12,12))
            gl.glBindTexture(gl.GL_TEXTURE_2D,int(t))
            gl.glTexImage2D(gl.GL_TEXTURE_2D,0,gl.GL_RGBA,*im.size,0,gl.GL_RGBA,gl.GL_UNSIGNED_BYTE,im.tobytes())
            gl.glGenerateMipmap(gl.GL_TEXTURE_2D)

    def start(self):
        g=self.gl
        g.glClearColor(.88,.89,.87,1)
        g.glClear(g.GL_COLOR_BUFFER_BIT|g.GL_DEPTH_BUFFER_BIT)

    def draw(self,k,points,uv,color,tri):
        g=self.gl
        if k>=0:
            g.glEnable(g.GL_TEXTURE_2D)
            g.glBindTexture(g.GL_TEXTURE_2D,int(self.tex[k]))
        else:g.glDisable(g.GL_TEXTURE_2D)
        g.glVertexPointer(3,g.GL_FLOAT,0,points)
        g.glTexCoordPointer(2,g.GL_FLOAT,0,uv)
        g.glColorPointer(4,g.GL_UNSIGNED_BYTE,0,color)
        g.glDrawElements(g.GL_TRIANGLES,tri.size,g.GL_UNSIGNED_SHORT,tri)

    def finish(self,path):
        g=self.gl
        rgb=g.glReadPixels(0,0,W,H,g.GL_RGB,g.GL_UNSIGNED_BYTE)
        Image.frombytes('RGB',(W,H),rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(path)

    def close(self):
        self.call('GL_DeleteContext' if self.version==2 else 'GL_DestroyContext',[ct.c_void_p],None,self.context)
        self.call('DestroyWindow',[ct.c_void_p],None,self.win)
        self.s.SDL_Quit()


if __name__=='__main__':
    Path('artifacts').mkdir(exist_ok=True)
    backend,folder=sys.argv[1:3]
    engine=Ray() if backend=='raylib' else SDL(int(backend[-1]),sys.argv[3])
    models=[list(arrays(i)) for i in range(4)]
    try:
        for cut,style in enumerate(cuts):
            engine.start()
            for i in range(4):
                for layer,kind in enumerate([0,cut+1]):
                    path=f'body_{i}_073.pose' if not layer else f'{style}_{i}_073.bin'
                    xyz=np.fromfile(Path(folder)/path,'<f4').reshape(-1,3)[:len(models[i][kind][0])]
                    for j,angle in enumerate([0,np.pi/2,np.pi]):
                        base=(-3.43+4.11*(i%2)+1.36*j,2.05*(1-i//2)+.043,0)
                        engine.draw(cut if layer else -1,*draw_data(models[i][kind],xyz,i,cut,not layer,angle,base))
            engine.finish(Path('artifacts')/f'{backend}-{style}.png')
    finally:
        engine.close()
