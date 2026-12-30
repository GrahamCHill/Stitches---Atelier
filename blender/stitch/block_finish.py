# SPDX-License-Identifier: GPL-3.0-or-later
"""UV finishes for editable live pattern blocks."""
import bpy
import numpy as np
from .textile import topstitch, yarn

PALETTE={'HOODIE':(.085,.158,.222),'JACKET':(.49,.194,.084),
         'CARGO':(.258,.316,.185),'DRESS':(.49,.101,.19)}


def finish(obj,data):
    style=data['cut']
    mat=obj.active_material
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    node=nodes.new('ShaderNodeTexImage')
    node.name='Atelier print'
    node.location=(shader.location.x-340,shader.location.y)
    nodes.active=node
    mat.node_tree.links.new(node.outputs['Color'],shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=.82
    size=int(data.get("atlas_size",2048))
    rows=(len(data['pieces'])+1)//2
    canvas=np.ones((size,size,4),dtype='f')
    base=np.asarray(mat.diffuse_color[:3])
    ink=np.array([.81,.627,.375])
    for i,p in enumerate(data['pieces']):
        w,h=size//2,size//rows
        # Recover the local cutting plane from the packed UV tile.
        pts=np.asarray(p['points'])*(.027/data['spacing'])
        lo=pts.min(axis=0)
        span=(pts.max(axis=0)-lo).max()/.94
        x=lo[0]+(np.arange(w,dtype='f')[None,:]+.5)*span/w
        z=lo[1]+(np.arange(h,dtype='f')[:,None]+.5)*span/h
        u=np.abs(x)
        c=canvas[h*(i//2):h*(i//2+1),w*(i%2):w*(i%2+1),:3]
        c[:]=base
        def dye(mask,color):
            c[np.broadcast_to(mask,(h,w))]=color
        def band(distance,width,color):
            dye(np.abs(distance)<width,color)
        def hardware(cx,cz,r):
            d=(u-cx)**2+(z-cz)**2
            dye(d<r*r,base*.34)
            dye(d<(.72*r)**2,ink)
        if style=='CARGO':
            dye(z>.099,base*.64)
            band(z-.10,.002,base*.47)
            dye((z>.093)&(abs(u-.127)<.012),base*1.12)
            dye(z<-.757,base*.58)
            band(z+.45-.11*u,.002,base*.73)
            band(z+.466-.11*u,.001,base*.73)
            if i==0:
                band(x,.003,base*.5)
                dye((z<.085)&(z>-.06)&(abs(u+.6*z-.19)<.01),base*.54)
            else:
                dye((abs(u-.116)<.063)&(abs(z-.025)<.009),base*.54)
        elif style=='DRESS':
            dye(z<-.665,base*.65)
            band(z+.666,.003,ink)
            band(z+.684,.0015,ink)
            if not data.get("mesh_trim"):
                dye(abs(z+.164)<.027,base*.45)
                band(abs(z+.164)-.023,.0018,ink)
            if not i:
                if not data.get("mesh_trim"):
                    dye((u<.033)&(abs(z+.164)<.019),ink)
                    dye((u<.026)&(abs(z+.164)<.013),base*.46)
                band(z-.145-.112*u/.095,.004,ink)
            sleeve=(u>.24)&(z<.10)&(z>-.096)
            dye(sleeve&(u-.866*z>.326),base*.6)
            dye(sleeve&(abs(u-.866*z-.327)<.003),ink)
        elif style=='JACKET':
            dye(z<-.24,base*.47)
            band(z+.243,.002,ink)
            band(z+.269,.002,ink)
            dye(z>.181-.25*u,base*.6)
            if i!=1:
                if data.get("front")=="BUTTONS":
                    dye(u<.033,base*.73)
                    band(u-.031,.0014,base*.34)
                    dye((abs(u-.028)<.001)&((z%.005)<.0035),base*1.42)
                else:
                    dye(u<.014,base*.26)
                    dye((u<.004)&((z%.005)<.003),ink)

                welt=(z>-.21)&(z<-.05)&(abs(u-.17-.46*z)<.011)
                dye(welt,base*.38)
                dye(welt&(abs(u-.17-.46*z)<.006),base*.65)
                if not data.get("mesh_trim"):
                    dye((x>.055)&(x<.155)&(abs(z-.075)<.006),base*.45)
                    dye((x>.056)&(x<.154)&(abs(z-.072)<.001),ink*.8)
            cuff=(u>.30)&(z>-.23)
            dye(cuff&(u-.72*z>.514),base*.42)
            dye(cuff&(abs(u-.72*z-.515)<.004),ink)
        elif i<2:
            dye(z<-.276,base*.62)
            dye((u>.31)&(z>-.215)&(u-.8*z>.497),base*.63)
            if not i:
                mask=(z>-.26)&(z<-.112)&(u<.093-.36*(z+.112))
                dye(mask,base*.77)
                dye(mask&(u<.089-.36*(z+.112))&(z<-.116),base*1.1)
                if not data.get("mesh_trim"):
                    # Curved braided drawcords, inset eyelets and aglets.
                    d=u-.064-.003*np.sin((z-.19)*39)
                    fall=(z>.066)&(z<.19)
                    c*=1-(.56*fall*np.exp(-((d-.0015)/.005)**2))[:,:,None]
                    cord=(abs(d)<.0033)&fall
                    braid=.76+.16*np.cos((z+d)*2030)+.08*np.sin((z-d)*2330)
                    shade=(.43+.57*np.sqrt(np.maximum(0,1-(d/.0034)**2)))*braid
                    c[cord]=(shade[:,:,None]*np.array([.57,.63,.64]))[cord]
                    dye((abs(d)<.0036)&(z>.064)&(z<.075),ink*.74)
                    hardware(.064,.19,.008)
                    dye((u-.064)**2+(z-.19)**2<.004**2,base*.38)
        topstitch(c,pts,lo,span,style)
        c *= (1+.016*np.sin((x+z)*1550)+.012*np.sin(x*205)*np.cos(z*122))[:,:,None]
        if data.get("mesh_trim"):
            # Garment-space fibre and yarn variation. Keep these frequencies
            # anchored to the UVs when the cloth stretches in the renderer.
            rng=np.random.default_rng(591+i)
            grain=rng.standard_normal(c.shape[:2])
            coarse=sum(np.roll(grain,d,axis=ax) for ax in (0,1) for d in (-1,1))*.5
            twill=np.sin((x*1.4+z)*2490+.45*np.sin(z*730))
            fleck=.037*grain+.018*coarse+.021*twill
            c*=np.clip(1+fleck,.64,1.36)[:,:,None]
    node.image=bpy.data.images.new("Atelier | "+style,size,size,alpha=True)
    node.image.pixels.foreach_set(np.clip(canvas,0,1).ravel())
    node.image.update()
    node.image.pack()
    yarn(mat,shader,node)
