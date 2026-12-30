# SPDX-License-Identifier: GPL-3.0-or-later
"""UV-locked textile shading and paired lockstitches along cut edges."""
import numpy as np


def topstitch(c, pts, lo, span, style):
    size = c.shape[1]
    density = np.array([size,c.shape[0]])/span
    for a,b in zip(pts,np.roll(pts,-1,axis=0)):
        # Work in a narrow strip so cost follows the perimeter.
        low = np.maximum(0,np.floor((np.minimum(a,b)-lo-.025)*density).astype(int))
        high = np.minimum([size,c.shape[0]],np.ceil((np.maximum(a,b)-lo+.025)*density).astype(int))
        u,v = low
        r,s = high
        if r<=u or s<=v:
            continue
        x = (np.arange(u,r)[None,:]+.5)/density[0]+lo[0]-a[0]
        y = (np.arange(v,s)[:,None]+.5)/density[1]+lo[1]-a[1]
        length = np.linalg.norm(b-a)
        if length < .005:
            continue
        dx,dy = (b-a)/length
        along = dx*x+dy*y
        d = abs(dx*y-dy*x)
        valid = (along>=0)&(along<length)
        area = c[v:s,u:r]
        # Folded edge, rolled piping and the shadow of a recessed seam.
        relief = 1-.25*np.exp(-((d-.003)/.002)**2)+.10*np.exp(-((d-.006)/.002)**2)
        if style in ('HOODIE','DRESS'):
            rib = np.clip((.020-d)/.004,0,1)
            relief *= 1+rib*(-.22+.095*np.cos(2*np.pi*along/.0034))
        area *= np.where(valid,relief,1.)[:,:,None]
        for inset in (.008,.014):
            thread = np.maximum(0,1-abs(d-inset)/.0013)
            dash = np.clip((.39-abs((along/.0055)%1-.5))*9,0,1)
            strength = (thread*dash*valid)[:,:,None]
            area[:] += strength*(.23+.28*area)
            area *= 1-.2*(thread*(1-dash)*valid)[:,:,None]


def yarn(mat, shader, atlas):
    nodes,links = mat.node_tree.nodes,mat.node_tree.links
    uv = nodes.new('ShaderNodeTexCoord')
    uv.location=(-1080,-420)
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location=(-850,-420)
    noise.inputs['Scale'].default_value=1450
    noise.inputs['Detail'].default_value=2.5
    links.new(uv.outputs['UV'],noise.inputs['Vector'])
    for index,(source,output,depth) in enumerate(((atlas,'Color',.0014),(noise,'Fac',.00042))):
        bump = nodes.new('ShaderNodeBump')
        bump.location=(-570+index*230,-420)
        bump.inputs['Strength'].default_value=.55
        bump.inputs['Distance'].default_value=depth
        links.new(source.outputs[output],bump.inputs['Height'])
        if index:
            links.new(previous.outputs['Normal'],bump.inputs['Normal'])
        previous=bump
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    shader.inputs['Sheen Weight'].default_value=.19
    nodes.active=atlas
