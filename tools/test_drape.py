# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the actual native integrator without a skeleton or a renderer."""
import numpy as np
from live_cloth import lib


def solve(prev, target, surface, current, gravity=-9.81, waist=1., dt=.05):
    prev, target, surface, current = [np.array(p,'f') for p in (prev,target,surface,current)]
    vel=np.zeros_like(prev)
    tris=np.arange(len(prev),dtype='i')
    body=np.arange(3,dtype='i')
    accel=np.array([0,gravity,0],'f')
    stats=np.zeros(3,'i')
    assert lib.drape_step(target.ctypes.data,prev.ctypes.data,prev.ctypes.data,
        vel.ctypes.data,len(prev),current.ctypes.data,surface.ctypes.data,3,
        body.ctypes.data,3,tris.ctypes.data,len(tris),accel.ctypes.data,waist,dt,stats.ctypes.data)==0
    return target,stats


def plane(y):
    return [[-1,y,-1],[0,y,1],[1,y,-1]]


def check():
    patch=np.array([[-.02,0,-.01],[0,0,.02],[.02,0,-.01]],'f')
    empty=plane(-2)
    free,_=solve(patch,patch,empty,empty)
    altered,_=solve(patch,patch+80,empty,empty)
    stationary,_=solve(patch,patch,empty,empty,gravity=0)
    assert np.array_equal(free,altered)
    assert np.all(free[:,1]<-.009) and np.allclose(stationary,patch,atol=1e-6)
    supported,contacts=solve(patch,patch,plane(-.02),plane(.04))
    assert contacts[0]>0 and supported[:,1].min()>.05
    for hz in (60,120):
        dt=1/hz
        falling,_=solve(patch,patch,empty,empty,dt=dt)
        # Integrate the analytic recurrence with the time-normalized drag.
        steps=int(np.ceil(dt*160))
        h=dt/steps
        displacement=speed=0.
        for _ in range(steps):
            speed=speed*.963**(160*h)-9.81*h
            displacement+=speed*h
        assert np.allclose(falling[:,1],displacement,atol=1e-7)
        carried,hits=solve(patch,patch,plane(-.02),plane(.012),dt=dt)
        assert hits[0]>0 and carried[:,1].min()>.022
    # A smaller independent patch approaches a fixed sheet from below.
    layers=np.vstack([patch, np.array(plane(.005))*.1])
    folded,hits=solve(layers,layers,empty,empty,gravity=9.81,waist=.00025)
    assert hits[1]>0 and folded[:3,1].max()<-.001
    # Cross two edges with no endpoint hitting a face. More than 128
    # vertices exercises the GPU candidate list on supported machines.
    blade=np.array([[-.05,0,.031],[.05,0,.031],[0,.002,.05]])
    barrier=np.array([[0,-.05,0],[0,.05,0],[.002,0,-.05]])
    start=np.vstack([blade]+[patch+[i,0,0] for i in range(1,43)])
    end=start.copy()
    end[:2,2]=-.03
    for same in [False,True]:
        first=np.vstack([start,barrier]) if same else start
        last=np.vstack([end,barrier]) if same else end
        obstacle=empty if same else barrier
        _,crossings=solve(first,last,obstacle,obstacle,gravity=0,waist=-1.)
        assert crossings[2]>0 and crossings[int(same)]>0, crossings
    print('Drape gravity, free target independence, moving surface and self-contact passed')


if __name__=='__main__':
    check()
