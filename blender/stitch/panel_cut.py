# SPDX-License-Identifier: GPL-3.0-or-later
"""Construction grids for the preset blocks, in the cutting table's XZ plane."""
import math
from mathutils import Vector
from .patterns import SLEEVES, sleeve_panels


def extras(points, faces, s, n, rows, arm, length, split):
    stride=n+1
    size=stride*(rows+1)
    groups={'Back':range(size,2*size)}
    info={}
    if split:
        # The original centre column belongs to the left front. Duplicate it
        # for the other front, retaining the canonical indices for sewing.
        info['front_copy']=len(points)
        left,right=[],[]
        for j in range(rows+1):
            mid=j*stride+n//2
            points.append(points[mid])
            for i in range(j*stride,(j+1)*stride):
                x,y,z=points[i]
                points[i]=(x+(-.02 if i<=mid else .02),y,z)
                (left if i<=mid else right).append(i)
            right.append(len(points)-1)
            x,y,z=points[-1]
            points[-1]=(x+.02,y,z)
            if j:
                k=(j-1)*n+n//2
                _,b,c,_=faces[k]
                faces[k]=(len(points)-2,b,c,len(points)-1)
        groups.update({'Left front':left,'Right front':right})
    else:
        groups['Front']=range(size)

    if s.style in SLEEVES:
        base=len(points)
        info['sleeve_steps']=sleeve_panels(points,faces,s,n,arm,length)
        mid=(base+len(points))//2
        groups['Left sleeve']=range(base,mid)
        groups['Right sleeve']=range(mid,len(points))

    def grid(name,steps,width,sample):
        start=len(points)
        for j in range(steps+1):
            for i in range(width+1):
                points.append(sample(j/steps,i/width))
                k=len(points)-1
                if i and j:
                    faces.append((k-width-2,k-width-1,k,k-1))
        groups[name]=range(start,len(points))

    if s.style=='HOODIE':
        # Two mirrored side panels. Outer edge is the face opening, inner
        # edge is the shared crown. Bottom row registers to the neckline.
        info['hood_start']=len(points)
        half=2*max(2,round(n*.15))-1
        base=max(p[2] for p in points)+.055
        for sign,name in ((-1,'Left hood'),(1,'Right hood')):
            def hood(t,u):
                depth=.19+.145*math.sin(math.pi*t*.87)
                return (sign*(.035+depth*(1-u)),0,
                        base+t*(.365-.062*u**4)+.025*math.sin(math.pi*u)*t)
            grid(name,n,half,hood)
    elif s.style=='CARGO':
        info['leg_start']=len(points)
        steps=max(18,round(s.inseam/100*n/.46))
        info['leg_steps']=steps
        span=(points[n][0]-points[0][0])/math.pi
        for sign,name in ((-1,'Left leg'),(1,'Right leg')):
            def leg(t,u):
                radius=span*(.49-.09*t)*(.85 if t>.92 else 1.)
                return (sign*(.04+1.7*span)+2*math.pi*radius*(u-.5),0,
                        -.34-s.inseam/100*t)
            grid(name,steps,3*n//2,leg)
    return groups,info


def unpack(src,flat,n,rows,arm):
    """Return canonical torso, strip offsets and the second placket edge."""
    size=(n+1)*(rows+1)
    rest=src.data.attributes.get('panel_rest')
    if not rest:
        if len(flat)!=2*size or 'pattern_count' in src:
            raise ValueError('Keep the original pattern topology and rest coordinates')
        return flat,{},[]
    if len(flat)!=src.get('pattern_count',len(flat)):
        raise ValueError('Keep the original pattern vertex count and order')
    delta=[p-r.vector for p,r in zip(flat,rest.data)]
    torso=flat[:2*size]
    right=[]
    start=2*size
    if 'front_copy' in src:
        for i in range(size):
            torso[i]=flat[i]+Vector((.02 if i%(n+1)<=n//2 else -.02,0,0))
        for j in range(rows+1):
            right.append(delta[start+j]-delta[j*(n+1)+n//2])
        start+=rows+1
    panels={}
    def read(start,steps,width,anchor):
        out=[]
        origin=delta[start+anchor]
        for j in range(steps+1):
            k=start+j*(width+1)
            row=[d-origin for d in delta[k:k+width+1]]
            if len(row)!=width+1:
                raise ValueError('Incomplete pattern row')
            out.append([(d.x,d.z) for d in row])
        return out

    if 'sleeve_steps' in src or 'leg_steps' in src:
        leg='leg_steps' in src
        steps=src['leg_steps' if leg else 'sleeve_steps']
        width=3*n//2 if leg else 2*arm
        for side in range(2):
            for j in range(steps+1):
                k=start+j*(width+1)
                if flat[k+width].x<=flat[k].x:
                    raise ValueError('Pattern rows must run left to right')
            panels[side]=read(start,steps,width,width//2)
            start+=(steps+1)*(width+1)
    if 'hood_start' in src:
        half=2*max(2,round(n*.15))-1
        a=read(start,n,half,half)
        b=read(start+(n+1)*(half+1),n,half,half)
        panels[2]=[]
        for left,right_half in zip(a,b):
            crown=tuple((x+y)*.5 for x,y in zip(left[-1],right_half[-1]))
            panels[2].append(left[:-1]+[crown]+right_half[-2::-1])
    return torso,panels,right
