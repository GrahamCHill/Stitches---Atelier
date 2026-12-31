# SPDX-License-Identifier: GPL-3.0-or-later
import math
from mathutils import Vector

SLEEVES = {'HOODIE', 'TEE', 'JACKET', 'GOWN'}
EXTRA = SLEEVES | {'CARGO'}


def sleeve_radius(cut, relaxed, cuff, length, t):
    r = {'TEE': .095+.005*t, 'GOWN': .088-.021*t}.get(cut, .091-.028*t)
    if cut in {'TEE','HOODIE','JACKET'} and not relaxed:
        r *= 1 - (.25 if cut=='TEE' else .13)*t*t*(3-2*t)
    if cut in {'HOODIE','JACKET','GOWN'} or length>.36:
        r *= 1-(1-cuff)*min(1,max(0,(t-.84)*20))
    return r


def sleeve_panels(points, faces, s, n, arm, length):
    """Lay each sleeve flat with a duplicated underarm seam and a shaped cap."""
    columns=2*arm
    steps=max(5,round(length*n/.52))
    outside=max(abs(p[0]) for p in points)+.39
    for sign in (-1,1):
        for j in range(steps+1):
            t=j/steps
            r=sleeve_radius(s.style,s.relaxed_cut,s.cuff,length,t)
            for i in range(columns+1):
                u=i/columns
                cap=.068*math.sin(math.pi*u)**2*(1-t)**3
                k=len(points)
                points.append((sign*outside+2*math.pi*r*(u-.5),0,s.height/100-.068+cap-t*length))
                if i and j:
                    faces.append((k-columns-2,k-1,k,k-columns-1))
    return steps


def extend(src, points, faces, uv, grid, n, rows, arm, neck, layout, grain, panels=None, strips=None):
    """Grow sleeve, hood and leg surfaces directly from panel boundary loops."""
    cut = src.get("cut")
    if cut not in EXTRA:
        return
    uv[:] = [(u, .48*v) for u, v in uv]
    pi = math.pi

    def strip(edge, steps, sample, slot, closed=True):
        width = len(edge) if closed else len(edge)-1
        prev = edge
        if strips is not None:
            strips[slot]=[edge]
        for j in range(1, steps+1):
            t = j/steps
            ring = []
            for i, index in enumerate(edge):
                ring.append(len(points))
                point=Vector(sample(points[index], t, i/width))
                if panels and slot==2 and slot in panels:
                    dx,dz=panels[2][j][i]
                    angle=pi*(i/width-.5)
                    point.x+=dx*math.cos(angle)
                    point.y-=dx*math.sin(angle)+dz*t*.45
                    point.z+=dz
                elif panels and slot<2:
                    # Use the actual pattern row. The two selvages share one
                    # sewn vertex, so average their displacement at the seam.
                    row=panels[slot][j]
                    dx,dz=row[i]
                    if i==0:
                        dx=(dx+row[-1][0])*.5
                        dz=(dz+row[-1][1])*.5
                    radial=(row[-1][0]-row[0][0])/(2*pi)
                    # Interior edits redistribute fabric around the ring.
                    u=i/width
                    tangent=0 if i==0 else dx-(1-u)*row[0][0]-u*row[-1][0]
                    if cut=='CARGO':
                        angle=2*pi*(u-1/3)
                        point.x+=sign*(radial*math.cos(angle)-tangent*math.sin(angle))
                        point.y+=1.12*(radial*math.sin(angle)+tangent*math.cos(angle))
                        point.z+=dz
                    else:
                        angle=2*pi*u
                        cross=tangent*math.sin(angle)-radial*math.cos(angle)
                        point.x-=sign*dz*math.cos(drop)
                        point.z+=dz*math.sin(drop)+cross*math.cos(drop)
                        point.x+=sign*cross*math.sin(drop)
                        point.y-=radial*math.sin(angle)+tangent*math.cos(angle)
                points.append(point)
                if cut == 'CARGO':
                    layout.append((t,i/width,6+slot))
                    grain.append((i/width*span*math.pi,0,-.29-length*t))
                elif slot==2:
                    layout.append((t,i/width,5))
                    grain.append((points[-1].x,0,points[-1].z))
                else:
                    layout.append((t,i/width,3+slot))
                    grain.append((i/width*.59,0,.25-length*t))
            for i in range(width):
                k = (i+1) % len(edge)
                faces.append([prev[i], prev[k], ring[k], ring[i]])
                for a, b in ((i,j-1),(i+1,j-1),(i+1,j),(i,j)):
                    uv.append((.01 + slot*.33 + .31*a/width, .51+.48*b/steps))
            if strips is not None:
                strips[slot].append(ring)
            prev = ring

    if cut in SLEEVES:
        for slot, sign in enumerate((-1, 1)):
            col = 0 if sign < 0 else n
            edge = [grid[-1,j,col] for j in range(rows-arm, rows+1)]
            edge += [grid[1,j,col] for j in range(rows-1, rows-arm, -1)]
            span = abs(points[edge[-arm]].x)
            center = (points[edge[0]].z+points[edge[arm]].z)/2
            length = src.get('sleeve_length',{'TEE': .235, 'GOWN': .31}.get(cut, .54))
            drop = src.get("angle",0)
            def sleeve(p, t, u):
                blend = min(1, t*length/.135)
                blend = blend*blend*(3-2*blend)
                r=sleeve_radius(cut,src.get('relaxed_cut',True),src.get('cuff',.79),length,t)
                if cut in {'HOODIE','JACKET','GOWN'} or length>.36:
                    elbow = math.exp(-((t-.55)/.125)**2)
                    r *= 1 + src.get("fullness",0)*.065*math.sin(41*t+3*math.cos(2*pi*u))*elbow
                cross = -r*math.cos(2*pi*u)
                dx = length*t*math.cos(drop)+(cross+.071)*math.sin(drop)*blend
                dz = (cross+.071)*math.cos(drop)-.071
                return (p.x*(1-blend)+sign*(span*blend+dx),
                        p.y*(1-blend)-r*math.sin(2*pi*u)*blend-.038*max(0,length/.54)*max(0,(t-.43)/.57)**2,
                        p.z*(1-blend)+(center+dz)*blend-length*t*math.sin(drop)-.024*t)
            strip(edge, len(panels[slot])-1 if panels else max(5, round(length*n/.52)), sleeve, slot)
        if cut == 'HOODIE':
            mid=n//2
            edge = [grid[-1,rows,i] for i in range(mid-1,mid-neck,-1)]
            edge += [grid[1, rows, i] for i in range(mid-neck, mid+neck+1)]
            edge += [grid[-1,rows,i] for i in range(mid+neck-1,mid,-1)]
            def hood(p, t, u):
                a = (u-.5)*pi
                rim = math.sin(t*pi/2)
                x = .145*math.sin(1.66*a)*(.98+.11*math.cos(a))
                y = -.154+.04*math.cos(a)
                z = src.get("height",.44)-.048+.322*math.cos(a)**.68
                return (p.x*(1-rim)+x*rim,
                        p.y*(1-t)+y*t+.158*math.sin(pi*t)*math.cos(a),
                        p.z*(1-rim)+z*rim)
            strip(edge, n, hood, 2, False)
        return

    # A shared saddle connects the inseams under the pelvis.
    mid = n//2
    bridge = [grid[-1,0,mid]]
    for k in range(1, mid):
        p = points[bridge[0]].lerp(points[grid[1,0,mid]], k/mid)
        p.z -= .035*math.sin(pi*k/mid)
        bridge.append(len(points))
        points.append(p)
        layout.append((0,k/mid,8))
        grain.append(tuple(p))
    bridge.append(grid[1,0,mid])
    for slot, sign in enumerate((-1,1)):
        edge = [grid[-1,0,mid+sign*k] for k in range(mid+1)]
        edge += [grid[1,0,mid+sign*k] for k in range(mid-1,0,-1)]
        edge += bridge[:0:-1]
        span = abs(points[edge[mid]].x)
        length = src.get("inseam", .74)
        def leg(p, t, u):
            a = 2*pi*(u-1/3)
            mix = min(1, t*4)
            radius = span*(.49-.09*t)
            radius *= 1+.026*src.get("fullness",0)*math.sin(36*t+2*math.cos(a))*math.exp(-((t-.53)/.15)**2)
            if t > .92:
                radius *= .85
            return (p.x*(1-mix)+sign*(span*.54+radius*math.cos(a))*mix,
                    p.y*(1-mix)+radius*1.12*math.sin(a)*mix,
                    p.z*(1-mix)-.29*mix-length*t)
        strip(edge, max(18, round(length*n/.46)), leg, slot)


def shape(src, points, grid, rows, n):
    """Broad gravity folds and smaller compression ripples near a gathered hem."""
    from math import sin, cos, atan2, exp
    strength = src.get("fullness",0)
    cut = src.get("cut")
    if not strength:
        return
    lower = cut in {'SKIRT','FLUTE','BIAS','CARGO'}
    bottom=max(.12,-min(p.z for p in points))
    for p in points:
        x,y,z = p
        a = atan2(y,x)
        if lower:
            weight = min(1, max(0,-z/.42))
        else:
            weight = min(1,max(0,(.32-z)/.46))
        if cut=='CARGO':
            weight *= .35
        phase = .52*sin(7*z+2*a)+.37*sin(4*a-3*z)
        ripple = sin(9*a+phase)+.44*sin(15*a+2*phase)+.27*cos(6*a-z)
        amount = strength*.008*weight*ripple
        if cut in {'SKIRT','FLUTE','BIAS','DRESS','HIGHLOW','GOWN'}:
            amount+=src.get("gathers",0)*min(1,max(0,-z/bottom))**.72*cos(2*src.get('pleats',6)*a+.18*sin(4*a))
        p.x += amount*cos(a)
        p.y += amount*sin(a)
        p.z += strength*weight*(.008*sin(4*a+.9)+.005*cos(3*a+z))
