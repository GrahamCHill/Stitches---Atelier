import bpy,os,numpy as np,json,struct
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
sc=bpy.context.scene
sc.frame_set(103)
dg=bpy.context.evaluated_depsgraph_get()
for index,tag in enumerate(['HOODIE','JACKET','CARGO','GOWN']):
 objs=[o.evaluated_get(dg) for o in sc.objects if o.get('game_track') and (o.name.startswith(tag) or tag=='CARGO' and o.name=='TEE')]
 def points(o):
    p=np.array([v.co[:] for v in o.data.vertices])
    p[:,0]-=(index-1.5)*1.29
    return np.column_stack([p[:,0],p[:,2],-p[:,1]])
 body=next(o for o in objs if o.name.endswith('Model'))
 skin=BVHTree.FromPolygons(points(body).tolist(),[list(q.vertices) for q in body.data.polygons],all_triangles=True)
 proxies=[];edges=set();trees={}
 for o in objs:
    if o.name not in (tag,'TEE'):continue
    p=points(o)
    _,ids=np.unique(np.round(p/.059).astype(int),axis=0,return_inverse=True)
    ids=ids.ravel()
    kd=KDTree(ids.max()+1)
    start=len(proxies)
    for i in range(ids.max()+1):
        group=p[ids==i]
        v=group[np.argmin(np.linalg.norm(group-group.mean(0),axis=1))]
        kd.insert(v,len(proxies))
        near,n,_,dist=skin.find_nearest(v)
        freedom=np.clip((1.43-v[1])*2.2,.04,1.)
        if o.name=='CARGO':freedom=.58*np.clip((1.04-v[1])*5,.04,1)
        if abs(v[0])>.22:freedom=.55
        if tag=='HOODIE' and v[2]<-.15:freedom=.85
        proxies.append([*v,*n,min(dist*.7,.05),freedom])
    kd.balance();trees[o.name]=kd
    for e in o.data.edges:
        a,b=sorted(ids[list(e.vertices)]+start)
        if a!=b:edges.add((a,b))
 with open('godot/live/'+tag+'.dat','wb') as out:
    def arr(x,dt='<f'):
        data=np.array(x,dtype=dt).tobytes()
        out.write(struct.pack('<I',len(data)));out.write(data)
    arr(proxies);arr(sorted(edges),'<i')
    out.write(struct.pack('<I',len(objs)))
    for o in objs:
        p=points(o)
        arr(np.frombuffer(o.name.encode(),dtype='u1'),'u1')
        arr(p)
        norm=np.array([v.normal[:] for v in o.data.vertices]);arr(np.c_[norm[:,0],norm[:,2],-norm[:,1]])
        data=np.zeros((len(p),8))
        if not o.name.endswith('Model') and 'Shoe' not in o.name:
            kd=trees.get(o.name,trees[tag])
            for j,v in enumerate(p):
                near=kd.find_n(v,4)
                w=1/(.00035+np.square([d for _,_,d in near]))
                data[j,:4]=[i for _,i,_ in near];data[j,4:]=w/w.sum()
        arr(data[:,:4]);arr(data[:,4:])
        colors=np.array([m.diffuse_color[:] for m in o.data.materials])
        faces=np.array([q.vertices[:] for q in o.data.polygons])
        mats=np.array([q.material_index for q in o.data.polygons])
        out.write(struct.pack('<I',len(np.unique(mats))))
        for slot in np.unique(mats):
            arr(colors[slot]);arr(faces[mats==slot,::-1],'<i')
 print(tag,len(proxies),len(edges))
