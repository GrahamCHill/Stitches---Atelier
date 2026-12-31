# SPDX-License-Identifier: GPL-3.0-or-later
"""Animate the cloth solver's pin targets without changing topology."""
import bpy
from mathutils import Matrix
from . import closures as c
from .tools import activate

PREFIX='Stitches — Atelier | Motion '
ZIP='Zip travel'
GROUP='Stitches — Atelier | Moving pins'


def control(obj,name,value):
    obj[name]=float(value)
    obj.id_properties_ui(name).update(min=0.,max=100.,soft_min=0.,soft_max=100.,
                                      description="0 open, 100 closed")


def driven(key,obj,name,start=0,end=100):
    d=key.driver_add('value').driver
    var=d.variables.new()
    var.name='travel'
    var.type='SINGLE_PROP'
    var.targets[0].id=obj
    var.targets[0].data_path=f'["{name}"]'
    d.expression=f'max(0,min(1,(travel-{start:.8f})/{end-start:.8f}))'


def setup(ctx,obj,zipper):
    mod=c.editable(ctx,obj)
    if obj.get('stitch_motion') or obj.vertex_groups.get(GROUP):
        raise ValueError("Already animated. Use the controls on the garment")
    rows=c.pairs(obj)
    if len(set(i for p in rows for i in p))!=2*len(rows):
        raise ValueError("Match the two chain vertex counts for animation")
    if obj.data.shape_keys and not obj.data.shape_keys.use_relative:
        raise ValueError("Motion requires relative shape keys")
    if not mod.settings.vertex_group_mass:
        raise ValueError("Assign a Cloth pin group before rigging the opening")
    # Build fastener weights separately so removing a shoulder attachment
    # never discards the animated opening, regardless of setup order.
    rigid=obj.vertex_groups.get(obj.get('atelier_pin_group',''))
    previous=obj.vertex_groups.get(obj.get('atelier_previous_pins',mod.settings.vertex_group_mass))
    if not previous:
        raise ValueError("Pin group missing")
    old=c.existing(obj,c.BUTTON)
    settings=ctx.scene.stitch_closures
    if zipper:
        if old:
            raise ValueError("Release buttons first")
        amount=settings.amount
        try:
            settings.amount=0
            c.zip_set(ctx,obj)
        finally:
            settings.amount=amount
        if settings.reverse:
            rows.reverse()
        control(obj,ZIP,amount)
        pull=next(o for o in obj.children if o.get('stitch_zip') and o.get('stitch_follow')=='RIGID')
        pull.parent_type='OBJECT'
        pull.matrix_parent_inverse=Matrix.Identity(4)
        pull.matrix_basis=Matrix.Translation(obj.data.vertices[rows[0][1]].co)
        pull['stitch_follow']='GUIDE'
        pull.shape_key_add(name='Basis')
        def center(pair):
            return sum((obj.data.vertices[i].co for i in pair),obj.data.vertices[pair[0]].co*0)*.5
        first=pull.shape_key_add(name=PREFIX+'start',from_mix=False)
        for v in first.data:
            v.co+=center(rows[0])-pull.location
        driven(first,obj,ZIP,0,1)
        n=len(rows)-1
        for k in range(n):
            key=pull.shape_key_add(name=PREFIX+str(k),from_mix=False)
            delta=center(rows[k+1])-center(rows[k])
            for v in key.data:
                v.co+=delta
            driven(key,obj,ZIP,100*k/n,100*(k+1)/n)
        controls=[(p,ZIP,max(0,100*(k-2)/n),max(1,100*k/n)) for k,p in enumerate(rows)]
    else:
        if any(o.get('stitch_zip') for o in obj.children):
            raise ValueError("Remove the zip before animating buttons")
        items={tuple(sorted(o['stitch_pair'])):o for o in c.row_items(obj) if 'stitch_pair' in o}
        matched=[(p,items[tuple(sorted(p))]) for p in reversed(rows) if tuple(sorted(p)) in items]
        if not matched:
            raise ValueError("Fit a functional button row first")
        controls=[]
        for i,(p,ob) in enumerate(matched,1):
            name=f'Button {i:02d}'
            control(obj,name,100 if ob.get('fastened') else 0)
            ob['stitch_channel']=name
            if ob.get('stitch_overlap_width') or ob.get('stitch_placket_inset'):
                from .button_cap import seat
                seat(ob,obj)
            controls.append((p,name,0,100))
        c.springs(ctx,obj,c.BUTTON,[])
    pins=obj.vertex_groups.new(name=GROUP)
    for v in obj.data.vertices:
        for g in v.groups:
            if g.group==previous.index:
                pins.add([v.index],g.weight,'REPLACE')
                break
    if not rigid:
        mod.settings.vertex_group_mass=pins.name
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Basis')
    basis=obj.data.shape_keys.reference_key
    edge_ids={i for p in rows for i in p}
    supports={}
    for edge in obj.data.edges:
        a,b=edge.vertices
        if b in edge_ids:
            a,b=b,a
        if a in edge_ids and b not in edge_ids and not edge.is_loose:
            supports.setdefault(a,b)
    # Blend the edge between successive buttons. Driving isolated vertices
    # makes a scalloped opening and tilts the rigid button as its triangle folds.
    blend={pair:[(pair,1.)] for pair,_,_,_ in controls}
    inset={}
    lap={}
    if not zipper:
        indices={pair:i for i,pair in enumerate(rows)}
        for pair,ob in matched:
            inset[pair]=ob.get('stitch_placket_inset',0.)
            lap[pair]=(ob.get('stitch_overlap_side',1),
                       ob.get('stitch_overlap_width',2*abs(inset[pair])))
        ordered=sorted(indices[p] for p in blend)
        for i,step in ((ordered[0],-1),(ordered[-1],1)):
            # Back the last button to the hem when it is within two
            # segments. An unsupported corner can roll through the facing.
            end=0 if step<0 else len(rows)-1
            for j in range(i+step,end+step,step):
                if abs(j-i)>1 and abs(end-i)>2:break
                blend[rows[i]].append((rows[j],1.))
        for lo,hi in zip(ordered,ordered[1:]):
            for i in range(lo+1,hi):
                t=(i-lo)/(hi-lo)
                blend[rows[lo]].append((rows[i],1-t))
                blend[rows[hi]].append((rows[i],t))
    for k,(pair,name,start,end) in enumerate(controls):
        key=obj.shape_key_add(name=PREFIX+str(k),from_mix=False)
        for (a,b),weight in blend[pair]:
            pins.add([a,b],1.,'REPLACE')
            mid=(basis.data[a].co+basis.data[b].co)*.5
            # Keep the hardware on its original panel. Carry the opposite
            # edge beyond the shank and separate the layers in depth.
            mid.x-=inset.get(pair,0.)
            for side,i in enumerate((a,b)):
                target=mid.copy()
                if not zipper:
                    sewn,width=lap[pair]
                    if width:
                        if side==sewn:
                            target.y+=.001
                        else:
                            target.x+=width if sewn else -width
                            target.y-=.011
                delta=(target-basis.data[i].co)*weight
                key.data[i].co+=delta
                if i in supports:
                    j=supports[i]
                    pins.add([j],.85 if zipper else 1.,'REPLACE')
                    key.data[j].co+=delta*(.8 if zipper else 1.)
                    if not zipper and width:
                        # Flatten the facing across the first strip so a
                        # sloping edge cannot turn back through the shank.
                        key.data[j].co.y+=(basis.data[i].co.y-basis.data[j].co.y)*weight
        driven(key,obj,name,start,end)
    if rigid:
        weights=[(v.index,g.weight) for v in obj.data.vertices for g in v.groups if g.group==pins.index]
        for i,w in weights:
            rigid.add([i],w,'REPLACE')
        from .anchors import bindings
        for _,key in bindings(obj):
            ids=[i for i,flag in enumerate(obj.data.attributes[key].data) if flag.value]
            if ids:rigid.add(ids,1.,'REPLACE')
        obj['atelier_previous_pins']=pins.name
    obj['stitch_motion']='ZIP' if zipper else 'BUTTON'
    obj['stitch_pin_source']=previous.name
    obj['stitch_channels']=list(dict.fromkeys(t[1] for t in controls))
    obj.pop('stitch_zipped',None)
    c.protect_edges(obj)
    obj.update_tag()
    activate(ctx,obj)
    ctx.scene.frame_set(ctx.scene.frame_current)


class STITCH_OT_motion(bpy.types.Operator):
    bl_idname='stitch.motion'
    bl_label='Rig opening for animation'
    bl_options={'REGISTER','UNDO'}
    mode:bpy.props.EnumProperty(items=[('ZIP','Zip',''),('BUTTON','Buttons',''),('KEY','Key all','')])
    channel:bpy.props.StringProperty(options={'SKIP_SAVE'})

    def execute(self,ctx):
        obj=ctx.object
        try:
            if self.mode=='KEY':
                for name in obj['stitch_channels']:
                    if self.channel and name!=self.channel:
                        continue
                    obj.keyframe_insert(data_path=f'["{name}"]',frame=ctx.scene.frame_current,group='Closures')
            else:
                setup(ctx,obj,self.mode=='ZIP')
        except (ValueError,RuntimeError) as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        return {'FINISHED'}


def draw(ui,obj):
    if not obj:
        return
    if obj.get('stitch_motion'):
        ui.label(text="0 open • 100 closed")
        for name in obj['stitch_channels']:
            row=ui.row(align=True)
            row.prop(obj,f'["{name}"]',text=name,slider=True)
            op=row.operator('stitch.motion',text='',icon='KEY_HLT')
            op.mode='KEY'
            op.channel=name
        ui.operator('stitch.motion',text='Key all closures').mode='KEY'
    elif c.cloth(obj):
        ui.label(text='Convert to animated pins at start')
        row=ui.row(align=True)
        for key,label in [('ZIP','Rig zip'),('BUTTON','Rig buttons')]:
            row.operator('stitch.motion',text=label).mode=key
