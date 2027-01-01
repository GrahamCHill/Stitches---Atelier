# SPDX-License-Identifier: GPL-3.0-or-later
"""Transport fixed-topology sculpt edits in the material frame of each vertex."""
import hashlib
import json
import bpy
from .sculpt_field import Field
import numpy as np
from mathutils.bvhtree import BVHTree

KEY="atelier_live_sculpt"
EDIT="atelier_sculpt_edit"
START=".atelier_session_start"
BASE=".atelier_unsculpted"


def coordinates(mesh):
    x=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get("co",x.ravel())
    return x.astype(float)


def signature(mesh):
    # Hash face corners as well as vertex counts. A weld or a new cut can
    # reuse an index for an entirely different piece.
    h=hashlib.sha256(str(len(mesh.vertices)).encode())
    for rows,field in ((mesh.loops,'vertex_index'),(mesh.polygons,'loop_start')):
        values=np.empty(len(rows),dtype=np.int32)
        rows.foreach_get(field,values)
        h.update(values.tobytes())
    return h.hexdigest()


def base_attribute(mesh,x,name=BASE):
    attr=mesh.attributes.get(name)
    if attr is None:
        attr=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',np.asarray(x,dtype='f').ravel())


def original(mesh,name=BASE):
    attr=mesh.attributes.get(name)
    if attr is None:return coordinates(mesh)
    x=np.empty((len(mesh.vertices),3),dtype='f')
    attr.data.foreach_get('vector',x.ravel())
    return x.astype(float)


class Layer(Field):
    def __init__(self,obj):
        mesh=obj.data
        self.key=signature(mesh)
        self.tris=np.empty((len(mesh.loop_triangles),3),dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices',self.tris.ravel())
        self.indices=np.empty(0,dtype=int)
        self.compatible=True
        if KEY in obj:
            record=json.loads(obj[KEY])
            self.compatible=record['topology']==self.key
            if self.compatible:
                self.indices=np.asarray(record['indices'],dtype=int)
                self.tri=np.asarray(record['tri'],dtype=int)
                self.coeff=np.asarray(record['offset'],dtype=float)

    def store(self,obj,x,delta):
        self.encode(x,delta)
        self.persist(obj,x)

    def persist(self,obj,x):
        if not len(self.indices):
            if KEY in obj:del obj[KEY]
            return
        obj[KEY]=json.dumps(dict(topology=self.key,indices=self.indices.tolist(),
                                tri=self.tri.tolist(),offset=self.coeff.tolist()),separators=(',',':'))
        base_attribute(obj.data,x)

    def apply(self,mesh,x):
        if not len(self.indices):return x
        base_attribute(mesh,x)
        return self.deform(x)

    def stroke(self,obj,start,ray,radius,invert,erase):
        if not self.compatible:raise ValueError("Topology changed. Clear the previous sculpt first")
        mesh=obj.data
        current=coordinates(mesh)
        x=original(mesh) if len(self.indices) else current
        tree=BVHTree.FromPolygons(current.tolist(),self.tris.tolist(),all_triangles=True)
        hit,normal,j,_=tree.ray_cast(start,ray)
        if hit is None:return
        # Accumulate only authored strokes. Projecting the generated collar
        # and obi back into the next dab would amplify their displacement.
        self.dab(x,self.deform(x),hit,normal,j,ray,radius,invert,erase)
        self.persist(obj,x)
        return self.deform(x)


class STITCH_OT_live_sculpt(bpy.types.Operator):
    bl_idname="stitch.live_sculpt"
    bl_label="Sculpt live garment"
    bl_description="Sculpt the original garment, then save the offsets for live playback"
    bl_options={'REGISTER','UNDO'}
    action:bpy.props.EnumProperty(items=[('START','Sculpt',''),('SAVE','Save',''),
                                          ('CLEAR','Clear',''),('CANCEL','Discard','')])

    @classmethod
    def poll(cls,ctx):
        return ctx.object is not None and ctx.object.type=='MESH' and 'atelier_design' in ctx.object

    def execute(self,ctx):
        obj=ctx.object
        mesh=obj.data
        if self.action=='START':
            if EDIT in obj or ctx.mode!='OBJECT':return {'CANCELLED'}
            layer=Layer(obj)
            if not layer.compatible:
                self.report({'ERROR'},"Restore the previous topology or clear the sculpt first")
                return {'CANCELLED'}
            if KEY not in obj:base_attribute(mesh,coordinates(mesh))
            base_attribute(mesh,coordinates(mesh),START)
            obj[EDIT]=layer.key
            bpy.ops.object.mode_set(mode='SCULPT')
            return {'FINISHED'}
        if ctx.mode=='SCULPT':bpy.ops.object.mode_set(mode='OBJECT')
        if self.action=='CLEAR':
            if BASE in mesh.attributes and (EDIT in obj or Layer(obj).compatible):
                mesh.vertices.foreach_set('co',original(mesh).astype('f').ravel())
                mesh.update()
            if KEY in obj:del obj[KEY]
        else:
            if obj.get(EDIT)!=signature(mesh) or BASE not in mesh.attributes:
                self.report({'ERROR'},"Mesh changed. Undo remeshing or dynamic topology before saving")
                return {'CANCELLED'}
            layer=Layer(obj)
            x=original(mesh)
            before=original(mesh,START)
            if self.action=='SAVE':
                change=coordinates(mesh)-before
                if np.any(change):layer.store(obj,x,layer.deform(x)-x+change)
            else:
                mesh.vertices.foreach_set('co',before.astype('f').ravel())
            mesh.update()
        if START in mesh.attributes:mesh.attributes.remove(mesh.attributes[START])
        if EDIT in obj:del obj[EDIT]
        if KEY not in obj and BASE in mesh.attributes:mesh.attributes.remove(mesh.attributes[BASE])
        return {'FINISHED'}

