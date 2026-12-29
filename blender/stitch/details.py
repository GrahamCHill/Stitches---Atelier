# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional bound trims. These stay separate from the simulation topology."""
import bpy
from mathutils import Vector
from . import closures,tools
from .accessories import Builder,rounded

def finish(ctx,o,settings):
    ctx.view_layer.update()
    ev=o.evaluated_get(ctx.evaluated_depsgraph_get())
    b=Builder(ctx.scene.stitch_closures)
    h=o['shoulder_height']
    tone=tuple(settings.fit_trim)
    gold=(.74,.43,.13)
    mats=[('Welt',tone,0,.74),('Edge',tuple(min(1,t*1.6) for t in tone),0,.65),
          ('Piping',gold,.78,.29)]
    def attach(b,label):
        trim=b.build(ctx,name=label,materials=mats)
        trim['accessory']='BINDING'
        trim.matrix_world=o.matrix_world.copy()
        if closures.bind(ctx,trim,o,True)!='FLEX':
            bpy.data.objects.remove(trim,do_unlink=True)
            raise ValueError("Detail cannot bind to this surface")
        tools.activate(ctx,o)
    if settings.fit_collar>0 and o.get('cut') not in {'HOODIE','CARGO','SKIRT','FLUTE','BIAS'}:
        mesh=o.data
        layout=mesh.attributes['stitch_layout'].data
        # The top row of the neckline runs continuously from one facing to the other.
        ids=[v.index for v in mesh.vertices if layout[v.index].vector.y>.999 and abs(layout[v.index].vector.z)==1]
        if ids:
            max_u=max(abs(layout[i].vector.x) for i in ids)
            shoulder=[v.index for v in mesh.vertices if layout[v.index].vector.y>.999 and layout[v.index].vector.z==0]
            if shoulder:
                next_u=min(abs(layout[i].vector.x) for i in shoulder if abs(layout[i].vector.x)>max_u)
                ids.extend(i for i in shoulder if abs(abs(layout[i].vector.x)-next_u)<.001)
            from math import atan2
            points=[ev.data.vertices[i].co.copy() for i in ids]
            points.sort(key=lambda p:atan2(p.x,-p.y)%(2*3.141592653589793))
            rings=[]
            for p in points:
                out=Vector((p.x,p.y,0)).normalized()
                high=settings.fit_collar*.001
                rings.append([p+out*(.002+.002*x-.007*(z+1)/2)+Vector((0,0,high*(z+1)/2-.002))
                              for x,z in rounded(1,1,.22,2)])
            b.surface(rings,0,not o.get('split'),bool(o.get('split')))
            b.tube([r[0] for r in rings],.00125,Vector((0,0,1)),1,not o.get('split'),6)
    if settings.fit_welts and o.get('cut') in {'JACKET','HOODIE'}:
        for side in (-1,1):
            rows=[]
            for i in range(15):
                t=i/14
                line=[]
                for x,z in rounded(1,1,.14,2):
                    xx=side*(.072+.042*t+.008*x)
                    zz=-.074+.104*t-.003*x
                    ok,p,n,_=ev.ray_cast((xx,-2,zz),(0,1,0))
                    if not ok:break
                    line.append(p+Vector((0,-.004-.002*z,0)))
                if len(line)==12:rows.append(line)
            if len(rows)>2:
                b.surface(rows,0,False,True)
                b.tube([r[0] for r in rows],.0009,Vector((0,-1,0)),1,False,6)
    if b.pts:attach(b,'Bound neckline and welts')


class STITCH_OT_details(bpy.types.Operator):
    bl_idname='stitch.bound_details'
    bl_label='Attach collar and welts'
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        o=ctx.object
        if not o or not o.get('stitch_fitted') or not closures.cloth(o):
            self.report({'ERROR'},'Choose a fitted garment at the start of its simulation')
            return {'CANCELLED'}
        try:
            finish(ctx,o,ctx.scene.stitch)
        except (RuntimeError,ValueError) as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        return {'FINISHED'}
