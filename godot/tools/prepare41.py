import bpy,os,numpy as np,json,struct
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
# Reduce excess ease against the actual posed mesh before binding particles.
# Keep the original drape available via STITCH_FIT=0.
fit=float(np.clip(float(os.getenv("STITCH_FIT","1")),0,1))

def tailor(o,p,skin):
    # A smoothed offset field keeps neighbouring panels and trims together.
    nearest=[skin.find_nearest(v) for v in p]
    gap=np.array([hit[3] for hit in nearest])
    direction=np.array([hit[0][:] for hit in nearest])-p
    allowance=.012 if o.name=="TEE" else .016
    amount=np.minimum(.036,.65*np.maximum(gap-allowance,0))
    # Keep the bell of the skirt and the hood volume.
    if o.name=="GOWN":
        amount*=np.clip((p[:,1]-.78)/.22,0,1)
    if o.name=="HOODIE":
        amount*=np.clip((1.53-p[:,1])/.16,0,1)
    direction*= (amount/np.maximum(gap,1e-6))[:,None]
    tree=KDTree(len(p))
    for i,v in enumerate(p):tree.insert(v,i)
    tree.balance()
    def sample(q):
        nearby=[tree.find_n(v,32) for v in q]
        ids=np.array([[h[1] for h in row] for row in nearby])
        w=np.array([[h[2] for h in row] for row in nearby])
        w=np.exp(-(w/.034)**2)*np.maximum(0,1-(w/np.maximum(w[:,-1:],1e-8))**2)**2
        return np.sum(direction[ids]*w[:,:,None],axis=1)/np.maximum(w.sum(1,keepdims=True),1e-10)
    shift=sample(p)
    limit=np.maximum(gap-.007,0)
    shift*=np.minimum(1,limit/np.maximum(np.linalg.norm(shift,axis=1),1e-9))[:,None]
    direction=shift
    faces=[list(q.vertices) for q in o.data.polygons]
    def contacts(q):
        bv=BVHTree.FromPolygons(q.tolist(),faces,all_triangles=True)
        return bv.overlap(skin)+[(a,b) for a,b in bv.overlap(bv) if set(faces[a]).isdisjoint(faces[b])]
    initial=len(contacts(p))
    strength=fit
    # Restore clearance locally instead of loosening the whole tee at one tight armhole.
    for step in range(10):
        hits=contacts(p+strength*shift)
        if not hits: break
        affected={v for face,_ in hits for v in faces[face]}
        weights=np.ones(len(p))
        for v in affected:
            for _,j,dist in tree.find_range(p[v],.045):
                weights[j]=min(weights[j],.42+.58*(dist/.045)**2)
        shift*=weights[:,None]
    if initial or contacts(p+strength*shift):
        raise ValueError(f"Unresolved contacts on {o.name}")
    print(o.name,"fit",strength,"body overlaps",initial,len(contacts(p+strength*shift)),"max reduction mm",round(strength*1000*np.linalg.norm(shift,axis=1).max()),flush=True)
    return p+strength*shift,lambda q:q+strength*sample(q)

def relax_edges(o,p):
    """Round folded cap edges without changing mesh indices or attachment weights."""
    name=o.name
    rate=0.
    if 'Pocket_construction' in name:
        rate=.46 if name.startswith('HOODIE') else .22
    elif 'Bound_neckline' in name or name.endswith(('_right','_left')):
        rate=.12
    elif name=='JACKET':
        # Localised fold between the rear sleeve and armhole on the stock pose.
        radius=np.linalg.norm((p-[0,1.21,-.054])[:,1:]/[.065,.038],axis=1)
        radius=np.hypot(radius,(np.abs(p[:,0])-.172)/.032)
        rate=(.68*np.clip(2.-radius*1.7,0,1))[:,None]
    else:
        return p
    t=np.array([face.vertices[:] for face in o.data.polygons])
    i,j=t.ravel(),np.roll(t,1,axis=1).ravel()
    count=np.maximum(1,np.bincount(i,minlength=len(p)))
    center=np.stack([np.bincount(i,p[j,k],minlength=len(p))/count for k in range(3)],axis=1)
    return p+rate*(center-p)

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
 fitted={}
 for o in objs:
    if o.name in (tag,'TEE'):
        fitted[o.name],transfer=tailor(o,points(o),skin)
        if o.name==tag:trim_fit=transfer
 for o in objs:
    if o.name not in fitted:
        q=points(o)
        fitted[o.name]=q if o==body or 'Shoe' in o.name else trim_fit(q)
 proxies=[];edges=set();trees={}
 for o in objs:
    if o.name not in (tag,'TEE'):continue
    p=fitted[o.name]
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
 with open(os.path.join(os.getenv('STITCH_DATA','godot/live'),tag+'.dat'),'wb') as out:
    def arr(x,dt='<f'):
        data=np.array(x,dtype=dt).tobytes()
        out.write(struct.pack('<I',len(data)));out.write(data)
    arr(proxies);arr(sorted(edges),'<i')
    out.write(struct.pack('<I',len(objs)))
    for o in objs:
        p=fitted[o.name]
        arr(np.frombuffer(o.name.encode(),dtype='u1'),'u1')
        surface=relax_edges(o,p)
        arr(surface)
        norm=np.array([v.normal[:] for v in o.data.vertices])
        normals=np.c_[norm[:,0],norm[:,2],-norm[:,1]]
        if (o.name in (tag,'TEE') and fit) or surface is not p:
            mesh=o.data.copy()
            mesh.vertices.foreach_set("co",surface.astype("f").ravel())
            mesh.update()
            normals=np.array([v.normal[:] for v in mesh.vertices])
            bpy.data.meshes.remove(mesh)
        arr(normals)
        data=np.zeros((len(p),8))
        if not o.name.endswith('Model') and 'Shoe' not in o.name:
            kd=trees.get(o.name,trees[tag])
            for j,v in enumerate(p):
                # Weight falls continuously to zero as a neighbour leaves the stencil.
                neighbours=kd.find_n(v,5)
                near=neighbours[:4]
                w=1/(.00035+np.square([d for _,_,d in near]))
                w*=np.maximum(0,1-np.array([d for _,_,d in near])/neighbours[4][2])**2
                if w.sum()<1e-12:w[:]=1.
                data[j,:4]=[i for _,i,_ in near]
                gap=skin.find_nearest(v)[3]
                # Encode travel allowance in the sum of the four attachment weights.
                # The neckline and shoulder seams carry the weight of the cloth.
                support=np.clip((1.36-v[1])/.16,0,1)
                data[j,4:]=w/w.sum()*np.clip((gap-.007)*.38/.05,0,1)*support
            # Use a shared support patch across both the pocket and its backing.
            # Independent nearest-neighbour stencils can shear closed borders
            # and drive the leg through a pocket on a sudden change in velocity.
            if tag in ('CARGO','HOODIE') and ('Pocket_construction' in o.name or o.name==tag):
                pocket=next(q for name,q in fitted.items() if 'Pocket_construction' in name)
                for side in ((-1,1) if tag=='CARGO' else (0,)):
                    panel=pocket if not side else pocket[pocket[:,0]*side>0]
                    axes=[2 if side else 0,1]
                    if o.name==tag:
                        if not side:continue
                        low=panel.min(0)-[.026,.018,.018]
                        high=panel.max(0)+[.026,.018,.018]
                        group=np.flatnonzero(((p>=low)&(p<=high)).all(1))
                    else:
                        group=np.flatnonzero(p[:,0]*side>0) if side else np.arange(len(p))
                    def weights(points):
                        u,v=np.clip((points[:,axes]-panel[:,axes].min(0))/np.ptp(panel[:,axes],axis=0),0,1).T
                        return np.stack([(1-u)*(1-v),u*(1-v),(1-u)*v,u*v],1)
                    corners=panel[weights(panel).argmax(0)]
                    data[group,:4]=[kd.find(c)[1] for c in corners]
                    # Keep the patch within the leg clearance on both layers.
                    allowance=.10 if side else np.median(data[group,4:].sum(1))
                    budget=np.minimum(allowance,data[group,4:].sum(1)) if o.name==tag else allowance
                    data[group,4:]=weights(p[group])*np.asarray(budget).reshape(-1,1)
        arr(data[:,:4]);arr(data[:,4:])
        colors=np.array([m.diffuse_color[:] for m in o.data.materials])
        faces=np.array([q.vertices[:] for q in o.data.polygons])
        mats=np.array([q.material_index for q in o.data.polygons])
        out.write(struct.pack('<I',len(np.unique(mats))))
        for slot in np.unique(mats):
            arr(colors[slot]);arr(faces[mats==slot,::-1],'<i')
 print(tag,len(proxies),len(edges))
