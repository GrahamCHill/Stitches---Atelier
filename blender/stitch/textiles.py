# SPDX-License-Identifier: GPL-3.0-or-later
"""Rest-space fabric coordinates and editable procedural materials."""
import bpy
from .finishing import seam_distance

def mat(name,color,rough=.58,metallic=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    for key,value in [('Base Color',(*color,1)),('Roughness',rough),('Metallic',metallic)]:
        b.inputs[key].default_value=value
    return m
def graph(m):
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    return tree,bs


def cotton(s):
    m=mat("Atelier | "+s.pattern.title(),s.base,s.rough)
    tree,bs=graph(m)
    def node(name,x,y):
        ob=tree.nodes.new('ShaderNode'+name)
        ob.location=(x,y)
        return ob
    def setv(input,val):
        if isinstance(val,bpy.types.NodeSocket):
            tree.links.new(val,input)
        else:
            input.default_value=val
    def mathnode(op,a,b,x,y):
        k=node('Math',x,y)
        k.operation=op
        setv(k.inputs[0],a)
        setv(k.inputs[1],b)
        return k.outputs[0]
    def colorramp(inp,colors,x,y):
        k=node('ValToRGB',x,y)
        setv(k.inputs[0],inp)
        ramp=k.color_ramp
        ramp.elements.remove(ramp.elements[1])
        for i,(t,c) in enumerate(colors):
            e=ramp.elements.new(t) if i else ramp.elements[0]
            e.color=(*c,1)
        return k.outputs[0]
    def noise(scale,x,y,coord=None):
        k=node('TexNoise',x,y)
        k.inputs['Scale'].default_value=scale
        k.inputs['Detail'].default_value=3
        if coord is not None:setv(k.inputs[0],coord)
        return k.outputs[0]
    def bump(inp,h,strength,x,y,normal=None):
        k=node('Bump',x,y)
        k.inputs['Strength'].default_value=strength
        k.inputs['Distance'].default_value=h
        setv(k.inputs['Height'],inp)
        if normal is not None:setv(k.inputs['Normal'],normal)
        return k.outputs[0]
    def mix(f,a,b,x,y,mode='MIX'):
        k=node('MixRGB',x,y)
        k.blend_type=mode
        for i,v in enumerate([f,a,b]):setv(k.inputs[i],v)
        return k.outputs[0]
    def attr(name,x,y):
        k=node('Attribute',x,y)
        k.attribute_name=name
        return k.outputs['Fac']

    bs.inputs['Sheen Weight'].default_value=.07
    bs.inputs['Specular IOR Level'].default_value=.16
    bs.inputs['Sheen Roughness'].default_value=.68
    ink=s.base
    cream=s.accent
    course=attr('atelier_course',-2700,850)
    wale=attr('atelier_wale',-2700,-200)
    hem=attr('atelier_hem_distance',-2700,0)
    neck=attr('atelier_neck',-2700,250)
    original=course
    if s.pattern=='VERTICAL':
        course,wale=wale,course
    course=mathnode('ADD',course,s.offset/1000,-2710,1040)
    cycles=mathnode('MULTIPLY',course,1000/s.repeat,-2500,850)
    frac=mathnode('FRACT',cycles,0,-2300,850)
    stripe=mathnode('LESS_THAN',frac,s.duty,-2080,850)
    if s.pattern=='CHECK':
        vertical=mathnode('FRACT',mathnode('MULTIPLY',wale,1000/s.repeat,-2460,1270),0,-2210,1270)
        vertical=mathnode('LESS_THAN',vertical,s.duty,-2000,1250)
        stripe=mathnode('MULTIPLY',mathnode('ADD',stripe,vertical,-1800,1250),.5,-1600,1250)
    if s.pattern=='PLAIN':stripe=0
    stripe=mathnode('MULTIPLY',stripe,mathnode('LESS_THAN',original,s.limit/100 if s.yoke else 99,-2250,650),-1800,820)
    stripe=mathnode('MULTIPLY',stripe,mathnode('GREATER_THAN',hem,s.binding/1000,-2270,420),-1540,815)
    base=mix(stripe,(*ink,1),(*cream,1),-1250,800)
    grain=noise(s.grain,-1240,-530)
    slub=noise(89,-1200,-900)
    tone=colorramp(grain,[(.17,(.14,.13,.12)),(.82,(1,1,.98))],-900,370)
    base=mix(s.texture,base,tone,-620,670,'MULTIPLY')
    base=mix(.45*s.texture,base,slub,-410,620,'MULTIPLY')
    edge=mathnode('DIVIDE',hem,s.binding/1000,-1940,255)
    inner=[(.45,(.8,)*3),(.51,(.1,)*3),(.58,(.8,)*3)] if s.stitch_count=='DOUBLE' else []
    profile=colorramp(edge,[(0,(.8,)*3),*inner,(.7,(.82,)*3),(.77,(.12,)*3),(.84,(.79,)*3),(1,(.36,)*3)],-1600,120)
    stitching=mathnode('FRACT',mathnode('MULTIPLY',attr('atelier_stitch',-2700,-450),1000/s.pitch,-2450,-210),0,-2230,-210)
    stitching=mathnode('LESS_THAN',stitching,.75,-2010,-210)
    thread=mathnode('MULTIPLY',stitching,mathnode('LESS_THAN',profile,.23,-1230,70),-1020,70)
    if not s.stitches:thread=0
    if s.knit_band:
        dist=attr('atelier_band',-2750,-1150)
        zone=mathnode('LESS_THAN',dist,s.knit_band*.001,-2540,-1150)
        phase=mathnode('MULTIPLY',attr('atelier_wale',-2720,-1390),6283.1853/s.rib_pitch,-2460,-1390)
        relief=mathnode('SINE',phase,0,-2220,-1390)
        relief=mathnode('MULTIPLY',relief,zone,-1980,-1390)
        shade=colorramp(relief,[(0,(.54,)*3),(1,(.91,)*3)],-1700,-1350)
        base=mix(zone,base,shade,-375,880,'MULTIPLY')
    setv(bs.inputs['Base Color'],mix(thread,base,(*s.thread,1),-220,470))
    rib=mathnode('SINE',mathnode('MULTIPLY',wale,6283.1853/s.rib_pitch,-2100,-540),0,-1860,-540)
    rib=mathnode('MULTIPLY',rib,mathnode('LESS_THAN',edge,.64,-1860,-760),-1560,-680)
    rib=mathnode('MULTIPLY',rib,neck,-1320,-810)
    normal=bump(grain,.0014,s.texture,-880,-420)
    if s.knit_band:
        normal=bump(relief,.00032,.8,-900,-1140,normal)
        normal=bump(zone,.001,.8,-660,-1140,normal)
    normal=bump(rib,.00019,.6 if s.rib else 0,-640,-620,normal)
    normal=bump(profile,.0018,.94 if s.stitches else 0,-600,-170,normal)
    setv(bs.inputs['Normal'],bump(thread,.00038,.84,-300,-190,normal))

    return m


def prepare(mesh,obj=None):
    seam_distance(mesh)
    grain=mesh.attributes.get("stitch_grain")
    if grain is None:
        grain=mesh.attributes.get("pattern_xy")
    xyz=[tuple(d.vector) for d in grain.data] if grain else [tuple(v.co) for v in mesh.vertices]
    top=max(p[2] for p in xyz)
    band=[1.]*len(xyz)
    layout=mesh.attributes.get('stitch_layout')
    if obj and layout and 'panels' not in obj:
        coords=[tuple(d.vector) for d in layout.data]
        bottom=min((p[2] for p,(_,_,part) in zip(xyz,coords) if abs(part)<=1),default=0)
        length=obj.get('sleeve_length',0)
        for i,(u,_,part) in enumerate(coords):
            if part in (3,4) and length>.36:
                band[i]=(1-u)*length
            elif abs(part)<=1 and obj.get('cut') in {'JACKET','HOODIE'}:
                band[i]=xyz[i][2]-bottom
    values={
        'band':band,
        'course':[p[2] for p in xyz],
        'wale':[p[0] for p in xyz],
        'neck':[float(p[2]>top-.13) for p in xyz],
        'hem_distance':[i.value for i in mesh.attributes['hem_distance'].data],
        'stitch':[x+.53*z for x,y,z in xyz],
    }
    for name,data in values.items():
        key='atelier_'+name
        layer=mesh.attributes.get(key) or mesh.attributes.new(key,'FLOAT','POINT')
        layer.data.foreach_set('value',data)
    mesh.update()
