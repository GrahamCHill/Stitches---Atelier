# SPDX-License-Identifier: GPL-3.0-or-later
"""Local corrections on the welded display mesh without feeding impulses back to cloth."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def audit(points,faces,body):
    tree = BVHTree.FromPolygons(points,faces,all_triangles=True)
    intersections = tree.overlap(body)
    self_pairs = [(i,j) for i,j in tree.overlap(tree) if i<j and set(faces[i]).isdisjoint(faces[j])]
    clearance = []
    for p in points:
        q,n,_,d = body.find_nearest(p)
        signed=(p-q).dot(n)
        # At a ridge the closest triangle normal may point across the
        # surface. Check ambiguous signs by ray parity in three directions.
        if signed<0:
            inside=0
            for direction in ((.47,.78,.36),(-.82,.13,.44),(.16,-.46,-.94)):
                ray=Vector(direction).normalized()
                start=p
                crossings=0
                for _ in range(80):
                    hit,_,_,_=body.ray_cast(start,ray)
                    if hit is None:
                        break
                    crossings+=1
                    start=hit+ray*.00001
                inside+=crossings%2
            if inside<2:
                signed=d
        clearance.append(signed)
    return intersections,self_pairs,clearance


def correct(x,weld,body,origin):
    """Repair residual face crossings after pinning, especially between moving thighs."""
    pts=[Vector(p)+origin for p in x]
    best=None
    for it in range(20):
        pairs,folds,gaps=audit(pts,weld.faces,body)
        bad={i for i,gap in enumerate(gaps) if gap<.003}
        if not pairs and not folds and not bad:
            return np.asarray([p-origin for p in pts])
        cost=(len(pairs)+len(folds),len(bad),-min(gaps))
        if best is None or cost<best[0]:
            best=cost,[p.copy() for p in pts]
        if it==1 and pairs:
            from .game_fit import fit
            repaired,_=fit(np.array(pts),weld.faces,body)
            pts=[Vector(p) for p in repaired]
            continue
        if it>2 and pairs:
            # Resolve crossings of long edges when the end points lie
            # outside opposite sides of a thin body part.
            shift={}
            for t,_ in pairs:
                face=weld.faces[t]
                center=sum((pts[v] for v in face),Vector())/3
                hit,n,_,_=body.find_nearest(center)
                for v in face:
                    shift.setdefault(v,[]).append(n)
            for v,normals in shift.items():
                pts[v]=pts[v]+sum(normals,Vector()).normalized()*.008
        zones={i for i,_ in pairs}
        zones.update(i for f in folds for i in f)
        active={v for i in zones for v in weld.faces[i]}
        for _ in range(2):
            active.update(j for i in list(active) for j in weld.neighbors[i])
        for _ in range(3 if it<3 else 1):
            updates={}
            for i in active:
                ring=weld.neighbors[i]
                updates[i]=pts[i].lerp(sum((pts[j] for j in ring),Vector())/len(ring),.55)
            for i,p in updates.items():
                pts[i]=p
        for i in sorted(active|bad):
            p=pts[i]
            h,n,_,d=body.find_nearest(p)
            if (p-h).dot(n)>=.004:
                continue
            # The nearest face can switch between opposing surfaces. Search
            # nearby directions for an exterior point clear of both.
            candidates=[h+n*.006]
            if it:
                for a in range(32):
                    z=(a+.5)/16-1
                    r=(1-z*z)**.5
                    t=a*2.399963
                    candidates.append(p+Vector((r*np.cos(t),r*np.sin(t),z))*min(.045,.005*it))
            for q in candidates:
                hit,no,_,_=body.find_nearest(q)
                if (q-hit).dot(no)>.0045 and (q-hit).length>.005:
                    pts[i]=q
                    break
    return np.asarray([p-origin for p in best[1]])


def clearance_pass(x,faces,tree):
    # Repair individual low-clearance samples without changing simulation
    # velocity. Accept a candidate only after checking the full triangle mesh.
    points=[Vector(v) for v in x]
    hits,folds,gaps=audit(points,faces,tree)
    if hits or folds:
        return x
    for i,old in enumerate(gaps):
        if old>=.003:
            continue
        start=points[i]
        done=False
        for distance in (.004,.007,.011,.017,.025):
            for a in range(96):
                z=(a+.5)/48-1
                r=(1-z*z)**.5
                t=a*2.399963
                point=start+Vector((r*np.cos(t),r*np.sin(t),z))*distance
                q,n,_,_=tree.find_nearest(point)
                if (point-q).dot(n)<.0035:
                    continue
                points[i]=point
                test=BVHTree.FromPolygons(points,faces,all_triangles=True)
                if test.overlap(tree):
                    continue
                if any(a<b and set(faces[a]).isdisjoint(faces[b]) for a,b in test.overlap(test)):
                    continue
                done=True
                break
            if done:
                break
        if not done:
            points[i]=start
    return np.asarray(points)
