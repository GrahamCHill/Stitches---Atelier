# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable starting patterns for the live simulator. Coordinates in metres."""
from .draft_solver import build, Cloth
from .seam_join import Weld
import numpy as np

STYLES = ('HOODIE','JACKET','CARGO','DRESS')


def draft(style,height):
    k = height/1.81
    panels,seams = [],[]
    def add(pts,side=False,dz=0):
        points = [[x*k,y*k] for x,y in pts]
        panels.append(dict(points=points,handles={},lines=[],depth=(.14 if side else .19)*k,
                           angle=0,warp=.96,weft=.72,side_plane=side,offset=[0,dz*k]))
    def pair(edges,a=0,b=1):
        seams.extend([[a,i],[b,i],False] for i in edges)
    if style=='CARGO':
        half = [(0,.15),(.238,.15),(.273,-.046),(.265,-.32),(.282,-.57),(.278,-.81),
                (.125,-.81),(.068,-.57),(.016,-.32),(0,-.184)]
        for _ in range(2):
            add(half+[(-x,z) for x,z in half[-2:0:-1]],dz=-.35)
        pair([1,2,3,4,6,7,8,9,10,11,13,14,15,16])
    else:
        for back in (False,True):
            half=[(0,-.32),(.226,-.32),(.221,-.047),(.383,-.201),(.490,-.081),
                  (.234,.230),(.098,.26),(0,.239 if back else .155)]
            if style=='JACKET':
                half=[(0,-.295),(.207,-.295),(.23,-.035),(.409,-.22),(.51,-.114),
                      (.235,.232),(.091,.275),(0,.252 if back else .201)]
            if style=='DRESS':
                half=[(0,-.735),(.365,-.735),(.254,-.376),(.184,-.167),(.213,-.025),
                      (.285,-.083),(.389,.037),(.211,.225),(.095,.257),(0,.232 if back else .145)]
            add(half+[(-x,z) for x,z in half[-2:0:-1]])
        pair([1,2,3,4,6,7,10,11,13,14,15,16] if style=='DRESS' else [1,2,4,5,8,9,11,12])
        if style=='JACKET':
            full=panels[0]['points']
            panels[0]['points']=full[:8]
            panels.append(dict(panels[0],points=[full[0]]+full[7:],handles={},lines=[]))
            for left,right,flip in seams:
                if left[1]>=8:
                    left[:]=[2,left[1]-6]
        if style=='HOODIE':
            for i in range(2):
                add([(-.15,-.202),(.01,-.10),(.135,-.12),(.154,.096),(.11,.175),
                     (.015,.208),(-.215,.185),(-.205,.105),(-.125,-.06)],True,.4)
            pair([2,3,4,5],2,3)
            seams.extend([[[0,6],[3,0],True],[[0,7],[2,0],False],
                          [[1,6],[3,1],False],[[1,7],[2,1],True]])
    return dict(pieces=panels,seams=seams,spacing=.027*k,cut=style)


def settle(data,body,origin):
    ids=[]
    geom=build(data,data["spacing"],ids)
    sim=Cloth(geom,body,origin)
    sim.arrange(data,ids)
    k=data["spacing"]/.027
    cut=data["cut"]
    rest=sim.x.copy()/k
    if cut=='JACKET':
        from .live_zip import Zipper
        from .placket import ButtonFront
        sim.zip=(ButtonFront if data.get("front")=="BUTTONS" else Zipper)(rest,ids,k)
    if cut in {'JACKET','HOODIE','DRESS'}:
        pts=(np.asarray(body.points)-np.asarray(origin))/k
        outer=pts[(abs(abs(pts[:,0])-.32)<.013)&(pts[:,2]>-.2)]
        if len(outer):
            lift=max(0,min(.065,outer[:,2].max()-.073))
            sim.x[:,2]+=k*lift*np.clip((abs(rest[:,0])-.13)/.13,0.,1.)
            sim.old[:]=sim.x
    if cut=="DRESS":
        # Keep the bodice suspended while the lower envelope settles.
        z=rest[:,2]
        top=(z>.19)&(abs(rest[:,0])>.1)&(abs(rest[:,0])<.23)
        sim.pin[top]=.13
        sim.targets[top,1]=np.sign(rest[top,1])*.06*k
    if cut=='CARGO':
        waist=rest[:,2]>-.225
        angle=sim.x[waist,0]/(.238*k)*1.54
        points=(np.asarray(body.points)-np.asarray(origin))/k
        band=points[(abs(points[:,2]+.207)<.022)&(abs(points[:,0])<.25)]
        if len(band):
            width=max(abs(band[:,0]))+.015
            low,high=band[:,1].min(),band[:,1].max()
        else:
            width,low,high=.195,-.13,.13
        sim.targets[waist,0]=width*k*np.sin(angle)
        sim.targets[waist,1]=k*((low+high)*.5+np.sign(sim.x[waist,1])*((high-low)*.5+.017)*np.cos(angle))
        # Offset the underlying thigh area before attaching the gussets.
        u=abs(rest[:,0])
        z=rest[:,2]+.35
        sim.relief[:]=k*np.clip((u-.15)/.024,0,1)*np.clip(np.minimum(z+.317,-.104-z)/.02,0,1)*np.where(z>-.178,.020,.011)
        sim.pin[waist]=.15
    if cut=='DRESS':
        from .skirt import Skirt
        sim.skirt=Skirt(sim,rest,k)
        sim.skirt.guide(sim,body)
    for _ in range(45):
        sim.advance()
    if cut=='CARGO':
        sim.pin[:]=0
        sim.pin[waist]=.85
    else:
        x,y,z=(sim.x/k).T
        sim.pin[(z>.19)&(abs(x)<.20)&(abs(x)>.08)]=.55
        if cut=='HOODIE':
            # Side cuts use Y as the drafting axis. Keep the crown free
            # while supporting the leading edge above the brow.
            hood=np.array(ids)>=2
            rim=hood & (rest[:,1]<-.155) & (rest[:,2]>.465)
            head=pts[(pts[:,2]>.405)&(pts[:,2]<.48)]
            brow=head[:,1].min() if len(head) else -.15
            sim.x[rim,2]=np.maximum(sim.x[rim,2],(.471+.014*np.clip(1-abs(x[rim])/.08,0,1))*k)
            sim.x[rim,1]=np.maximum(sim.x[rim,1],(brow-.024)*k)
            sim.old[rim]=sim.x[rim]
            sim.pin[rim]=.96
    sim.targets=sim.x.copy()
    sim.weld=Weld(len(sim.x),sim.links,sim.faces)
    sim.weld.project(sim.x)
    sim.weld.project(sim.old)
    for _ in range(4):
        sim.advance()
    if cut=='HOODIE':
        sim.crown = (np.asarray(ids)[sim.weld.corners].reshape(-1,3)>=2).all(axis=1)
    sim.scale=k
    sim.cut=cut
    sim.pocket_open=.25
    if cut in {'CARGO','JACKET'}:
        from .attachments import Attachments
        if data.get("front")=="BUTTONS" and cut=="JACKET":
            from .placket import Placket
            sim.trim=Placket(sim)
        else:
            sim.trim=Attachments(sim,geom[0])
    return sim,geom
