# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable costume blocks in metres, Z up and facing -Y."""
import bpy
from math import sin,cos,pi
from mathutils import Vector
from bpy.props import FloatProperty,EnumProperty,FloatVectorProperty

class STITCH_OT_costume(bpy.types.Operator):
    bl_idname='stitch.costume'
    bl_label='Draft costume pieces'
    bl_options={'REGISTER','UNDO'}
    style:EnumProperty(name='Design',items=[(s,s.title(),'') for s in ('SOCKS','KIMONO','SURCOAT','CUIRASS','PAULDRONS','BRACERS','GREAVES')])
    height:FloatProperty(name='Stature',default=1.75,min=.3,max=4,subtype='DISTANCE')
    breadth:FloatProperty(name='Width factor',default=1,min=.65,max=1.6)
    length:FloatProperty(name='Length factor',default=1,min=.6,max=1.35)
    angle:FloatProperty(name='Arm drop',default=.78,min=0,max=1.52,subtype='ANGLE')
    cloth:FloatVectorProperty(name='Main colour',subtype='COLOR',size=3,default=(.055,.125,.21),min=0,max=1)
    border:FloatVectorProperty(name='Edge colour',subtype='COLOR',size=3,default=(.75,.415,.1),min=0,max=1)

    def invoke(self,ctx,event):
        if ctx.object and ctx.object.type=='MESH':
            self.height=ctx.object.dimensions.z
        return ctx.window_manager.invoke_props_dialog(self)

    def execute(self,ctx):
        kind=self.style
        metal=kind in ('CUIRASS','PAULDRONS','BRACERS','GREAVES')
        if kind=='SOCKS':
            bpy.ops.stitch.footwear(style='SOCKS',cuff=130+240*self.length,upper=self.cloth,accent=self.border)
            if ctx.scene.stitch.body:
                return {'FINISHED'}
            pair=list(ctx.selected_objects)
            root=bpy.data.objects.new('Socks',None)
            ctx.collection.objects.link(root)
            root.location=ctx.scene.cursor.location
            for sock in pair:
                sock.location-=root.location
                sock.parent=root
                sock.select_set(False)
            root.scale=(self.height*self.breadth/1.75,self.height/1.75,self.height/1.75)
            root.select_set(True)
            ctx.view_layer.objects.active=root
            return {'FINISHED'}
        mats=[]
        for i,col in enumerate((self.cloth,self.border)):
            m=bpy.data.materials.new(kind+(' trim' if i else ' base'))
            m.diffuse_color=(*col,1)
            m.metallic=.82 if metal else .02
            m.roughness=.32 if metal else .72
            m.use_nodes=True
            bs=m.node_tree.nodes.get('Principled BSDF')
            for key,val in [('Base Color',m.diffuse_color),('Metallic',m.metallic),('Roughness',m.roughness)]:
                bs.inputs[key].default_value=val
            mats.append(m)
        root=bpy.data.objects.new(kind.title(),None)
        ctx.collection.objects.link(root)
        root.location=ctx.scene.cursor.location
        root.empty_display_size=.08
        root.scale=(self.height*self.breadth/1.75,self.height/1.75,self.height/1.75)
        def part(label,profile,center=0,arm=0,wrap=False,split=False,gold=False):
            verts=[];faces=[];uv=[];slots=[]
            n=40;cols=n+int(wrap or split)
            for j,row in enumerate(profile):
                z,w,d,*shift=row
                for i in range(cols):
                    u=i/n
                    overlap=.54*max(0,min(1,(1.46-z)/.27))
                    a=2*pi*u+((2*u-1)*overlap if wrap else 0)
                    zz=z
                    if wrap:
                        zz-=max(0,z-1.18)*max(0,1-min(u,1-u)*6)*.60
                    if split and j<2:zz+=.115*max(0,1-min(u,1-u)*14)*(1-j)
                    x=w*sin(a)
                    y=-d*cos(a)+(shift[0] if shift else 0)
                    if wrap:y-=(.012+.038*max(0,min(1,(z-1.17)/.25)))*(1-u)*max(0,cos(a))**5
                    if arm:
                        x,zz=arm*(.185+cos(self.angle)*(-zz)+x*sin(self.angle)),1.435+sin(self.angle)*zz+x*cos(self.angle)
                    verts.append((center+x,y,zz))
                if j:
                    for i in range(n):
                        a=(j-1)*cols+i;b=(j-1)*cols+(i+1)%cols
                        f=[a,b,b+cols,a+cols]
                        tex=[(i/n,(j-1)/(len(profile)-1)),((i+1)/n,(j-1)/(len(profile)-1)),((i+1)/n,j/(len(profile)-1)),(i/n,j/(len(profile)-1))]
                        if arm<0:f.reverse();tex.reverse()
                        faces.append(f);uv.extend(tex)
                        slots.append(int(gold or j in (1,len(profile)-1) or wrap and i in (0,n-1)))
            if label=='Sock':
                faces.append(list(reversed(range(n))))
                slots.append(0)
                uv.extend((.5+.004*cos(2*pi*j/n),.5+.004*sin(2*pi*j/n)) for j in reversed(range(n)))
            mesh=bpy.data.meshes.new(label)
            mesh.from_pydata(verts,[],faces)
            mesh.update()
            for m in mats:mesh.materials.append(m)
            layer=mesh.uv_layers.new()
            for loop,value in zip(layer.data,uv):loop.uv=value
            for face,slot in zip(mesh.polygons,slots):
                face.use_smooth=True
                face.material_index=slot
            ob=bpy.data.objects.new(label,mesh)
            ctx.collection.objects.link(ob)
            ob.parent=root
            ob.modifiers.new('Thickness','SOLIDIFY').thickness=.004 if metal else .0018
            bevel=ob.modifiers.new('Rolled edge','BEVEL')
            bevel.width=.0018 if metal else .0008
            bevel.segments=2
        L=self.length
        if kind in ('SURCOAT','KIMONO','CUIRASS'):
            low=1.04-(.57 if kind=='KIMONO' else .43 if kind=='SURCOAT' else .105)*L
            r=.195 if metal else .245+.05*L
            part(kind.title(),[(low,r,.175),(low+.023,r,.175),((low+1.07)/2,(r+.19)/2,.16),(1.065,.178,.145),(1.13,.173,.14),(1.26,.198,.154),(1.365,.225,.157),(1.43,.234,.14),(1.48,.114,.104),(1.49,.104,.099)],wrap=kind=='KIMONO',split=kind=='SURCOAT')
            part('Obi' if kind=='KIMONO' else 'Waist band',[(1.062,.185,.159),(1.071,.185,.159),(1.12,.184,.157),(1.128,.184,.157)],gold=kind=='KIMONO')
        for side in (-1,1):
            if kind=='GREAVES':
                part('Shin guard',[(.11,.057,.067),(.127,.06,.071),(.24,.07,.08),(.12+.29*L,.081,.095),(.14+.29*L,.085,.098)],side*.105)
            if kind in ('BRACERS','KIMONO'):
                w=.145 if kind=='KIMONO' else .058
                end=-.31-.24*L
                part('Sleeve' if kind=='KIMONO' else 'Vambrace',[(end,w,w),(end+.022,w,w),(-.35,w*.98,w),(-.29,w*.94,w),(-.27,.063,.063)] if metal else [(end,w,w),(end+.026,w,w),(-.23,.133,.13),(-.09,.124,.118),(.035,.115,.105)],arm=side)
            if kind=='PAULDRONS':
                for j in range(3):
                    z=-.065*j*L
                    r=.139-.011*j
                    part('Shoulder lame',[(z-.06,r,r),(z-.046,r,r),(z+.018,r*.95,r*.95),(z+.09,r*.64,r*.64),(z+.118,.025,.025)],arm=side)
        bpy.ops.object.select_all(action='DESELECT')
        root.select_set(True)
        ctx.view_layer.objects.active=root
        return {'FINISHED'}

class STITCH_PT_costumes(bpy.types.Panel):
    bl_label='Costume blocks'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category = "Stitches — Atelier"
    bl_options={'DEFAULT_CLOSED'}
    def draw(self,ctx):
        self.layout.label(text='Place cursor at feet')
        for name in ('KIMONO','SURCOAT','CUIRASS','PAULDRONS','BRACERS','GREAVES'):
            self.layout.operator('stitch.costume',text=name.title()).style=name

classes=(STITCH_OT_costume,STITCH_PT_costumes)
