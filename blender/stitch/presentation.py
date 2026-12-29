# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable hanger hardware, labels and optional studio scene."""
import math
from math import sin,cos,pi
import bpy
from mathutils import Vector
from .textiles import mat,graph


def part(ctx,parent,name,data,material,position=(0,0,0)):
    ob=bpy.data.objects.new(name,data)
    ctx.collection.objects.link(ob)
    if parent:
        ob.parent=parent
    ob.location=position
    if material:
        data.materials.append(material)
    return ob


def box(ctx,parent,name,p,size,m,r=.0006):
    mesh=bpy.data.meshes.new(name)
    points=[(x*size[0]/2,y*size[1]/2,z*size[2]/2) for z in (-1,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    mesh.from_pydata(points,[],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)])
    ob=part(ctx,parent,name,mesh,m,p)
    bevel=ob.modifiers.new("Soft edges","BEVEL")
    bevel.width=r
    bevel.segments=3
    return ob


def line(ctx,parent,name,path,r,m):
    data=bpy.data.curves.new(name,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=r
    data.bevel_resolution=4
    data.use_fill_caps=True
    sp=data.splines.new('POLY')
    sp.points.add(len(path)-1)
    for point,co in zip(sp.points,path):
        point.co=(*co,1)
    return part(ctx,parent,name,data,m)


def text(ctx,parent,name,value,loc,size,m,width):
    if not value:
        return
    data=bpy.data.curves.new(name,'FONT')
    data.body=value
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.size=min(size,width/max(1,len(value)*.74))
    ob=part(ctx,parent,name,data,m,loc)
    ob.rotation_euler.x=pi/2


def wood(s):
    m=mat('Steam bent wood',s.wood,.38)
    tree,bs=graph(m)
    def add(kind,x):
        a=tree.nodes.new('ShaderNode'+kind)
        a.location=(x,65)
        return a
    coords=add('TexCoord',-1300)
    mult=add('VectorMath',-1080)
    mult.operation='MULTIPLY'
    mult.inputs[1].default_value=(1,2.4,17)
    noise=add('TexNoise',-860)
    noise.inputs['Scale'].default_value=18
    ramp=add('ValToRGB',-550)
    for e,k,pos in zip(ramp.color_ramp.elements,(.1,2),(.18,.82)):
        e.color=(*(min(1,c*k) for c in s.wood),1)
        e.position=pos
    tree.links.new(coords.outputs['Object'],mult.inputs[0])
    tree.links.new(mult.outputs[0],noise.inputs[0])
    tree.links.new(noise.outputs[0],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bs.inputs[0])
    return m


def hanger(ctx,obj,s,top,lower):
    span=s.span/200
    clips=lower if s.hanger=='AUTO' else s.hanger=='CLIP'
    metal=mat('Hardware',s.metal,.32,.91)
    letter=mat('Deboss',(.028,.017,.011),.75)
    root=part(ctx,obj,'Hanger',None,None,(s.hanger_x/1000,0,top+s.hanger_z/1000+(.06 if clips else 0)))
    root.empty_display_size=.02
    if clips:
        box(ctx,root,'Trouser bar',(0,0,-.018),(span*2,.017,.027),wood(s),.005)
        for side in [-1,1]:
            x=side*span*.76
            for sign in [-1,1]:
                box(ctx,root,'Clip',(x,sign*.018,-.058),(.027,.004,.059),metal,.0015)
            line(ctx,root,'Spring',[(x,-.018,-.034),(x,.018,-.034)],.005,metal)
    else:
        pts=[];faces=[]
        for i in range(101):
            x=(i-50)*span/50
            z=-.018-.44*(math.sqrt(x*x+.00036)-.019)
            z-=.014*(abs(x)/span)**4
            h=.009+.015*math.exp(-(x/.052)**2)
            for y,dz in [(-.007,-h),(-.007,h),(.007,h),(.007,-h)]:
                pts.append((x,y,z+dz))
            if i:
                for k in range(4):
                    a=4*i+k;b=4*i+(k+1)%4
                    faces.append([a-4,b-4,b,a])
        faces.extend([(3,2,1,0),(400,401,402,403)])
        data=bpy.data.meshes.new('Walnut')
        data.from_pydata(pts,[],faces)
        ob=part(ctx,root,'Shaped shoulders',data,wood(s))
        bevel=ob.modifiers.new('Roundover','BEVEL')
        bevel.width=.004
        bevel.segments=5
    text(ctx,root,'Stamp',s.stamp,(0,-.009 if clips else -.0074,-.018),.008,letter,.075)
    line(ctx,root,'Hook',[(0,0,-.01),(0,0,.036),(-.004,0,.044),(-.019,0,.056)]+
         [(.024*cos(a),0,.071+.024*sin(a)) for a in [pi+.53-i*.054 for i in range(81)]],.0027,metal)
    line(ctx,root,'Ferrule',[(0,0,-.005),(0,0,.011)],.005,metal)
    if s.peg:
        line(ctx,root,'Wall peg',[(0,-.012,.082),(0,.23,.082)],.010,metal)
        line(ctx,root,'Cap',[(0,-.018,.082),(0,-.012,.082)],.014,metal)


def labels(ctx,obj,s,top,lower):
    ev=obj.evaluated_get(ctx.evaluated_depsgraph_get())
    verts=ev.data.vertices
    if s.label:
        z=top-(.027 if lower else .071)+s.label_z/1000
        x=s.label_x/1000
        hit=ev.ray_cast((x,2,z),(0,-1,0))
        p=hit[1].copy() if hit[0] else min((v.co.copy() for v in verts),key=lambda q:(q.x-x)**2+(q.z-z)**2)
        p.y+=s.label_y/1000-.005
        tag=box(ctx,obj,'Woven label',p,(.045,.0012,.018),mat('Tape',s.tape,.9))
        ink=mat('Type',s.ink,.8)
        text(ctx,tag,'Brand',s.brand,(0,-.0008,.002),.0058,ink,.04)
        text(ctx,tag,'Size',s.size_text,(0,-.0008,-.004),.0038,ink,.04)
    if s.tab:
        layout=ev.data.attributes.get('stitch_layout')
        candidates=[v.co.copy() for v in verts if not layout or lower or abs(layout.data[v.index].vector.z)<1.1]
        if not candidates:
            candidates=[v.co.copy() for v in verts]
        z=min(p.z for p in candidates)+s.tab_z/1000
        sign=-1 if s.tab_side=='LEFT' else 1
        p=max(candidates,key=lambda p:p.x*sign-3*abs(p.z-z))
        box(ctx,obj,'Side tab',p+Vector((sign*.002,0,0)),(.015,.002,.017),mat('Tab',s.tab_color,.86))


def studio(ctx,obj,s):
    # Snapshot the evaluated garment and props without changing the working scene.
    graph=ctx.evaluated_depsgraph_get()
    objects=[obj,*obj.children_recursive]
    sc=bpy.data.scenes.new("Atelier | "+obj.name)
    sc.render.engine='CYCLES'
    sc.cycles.samples=s.samples
    sc.cycles.use_denoising=True
    sc.render.resolution_x=1350
    sc.render.resolution_y=1512
    sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new('Day')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.21,.23,.29,1)
    sc.view_settings.look='AgX - Medium High Contrast'
    bounds=[]
    local=obj.matrix_world.inverted_safe()
    for src in objects:
        if src.type not in {'MESH','CURVE','FONT'} or src.hide_render:
            continue
        data=bpy.data.meshes.new_from_object(src.evaluated_get(graph))
        copy=bpy.data.objects.new(src.name,data)
        sc.collection.objects.link(copy)
        copy.matrix_world=local@src.matrix_world
        bounds.extend(copy.matrix_world@Vector(p) for p in copy.bound_box)
    ctx.window.scene=sc
    lo=Vector([min(p[i] for p in bounds) for i in range(3)])
    hi=Vector([max(p[i] for p in bounds) for i in range(3)])
    center=(lo+hi)/2
    center.y=0
    scale=max((hi.x-lo.x)/.76,(hi.z-lo.z)/.86,.2)
    box(ctx,None,'Plaster',(center.x,max(.23,hi.y+.01),center.z),(scale*6,.02,scale*6),mat('Wall',s.wall,.9))
    for pos,power,size,color in [((-.93,-.69,.96),43,.33,(1,.85,.72)),((1,-1,.34),14,1.1,(.76,.87,1))]:
        data=bpy.data.lights.new("Softbox","AREA")
        data.energy=power*scale**2*s.light
        data.size=size*scale
        data.color=color
        ob=part(ctx,None,'Softbox',data,None,center+Vector(pos)*scale)
        ob.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam=part(ctx,None,'Portrait',bpy.data.cameras.new("Portrait"),None,center+Vector((.33,-2.06,.12))*scale)
    sc.camera=cam
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=71
    cam.data.clip_start=.01
    cam.data.dof.use_dof=True
    cam.data.dof.focus_distance=2.05*scale
    cam.data.dof.aperture_fstop=7
    for area in ctx.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
    return sc
