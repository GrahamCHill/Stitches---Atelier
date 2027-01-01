# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional native backend for the live custom pattern editor."""
import ctypes as ct
from pathlib import Path
import sys
import numpy as np

P=ct.c_void_p
I=ct.c_int
try:
    lib=ct.CDLL(str(Path(__file__).with_name('pattern_preview.dll' if sys.platform=='win32' else 'pattern_preview.so')))
    lib.preview_new.restype=P
    lib.preview_new.argtypes=[]
    lib.preview_free.argtypes=[P]
    lib.preview_body.argtypes=[P,I,P,P]
    lib.preview_step.argtypes=[P,I,P,I,P,P,P,I]+[P]*9
    if hasattr(lib,'preview_stretch'):
        D=ct.c_double
        lib.preview_stretch.argtypes=[P,I,P,I,P,P,P,P,D,I,D,D]
        lib.preview_stretch.restype=None
    lib.preview_resolve.argtypes=[P,I,P,I,P,P,P]
    for func in (lib.preview_free,lib.preview_body,lib.preview_step,lib.preview_resolve):
        func.restype=None
except (OSError,AttributeError):
    lib=None


def packed(values,dtype=np.int32):
    return np.ascontiguousarray(values,dtype=dtype)


def adjacency(rows):
    return (packed(np.cumsum([0]+[len(row) for row in rows])),
            packed([i for row in rows for i in row]))


def ptr(a):
    return None if a is None else a.ctypes.data


class Preview:
    def __init__(self,sim):
        self.body=self.weld=None
        self.dynamic=getattr(sim,"dynamic_relax",False)
        self.faces=packed(sim.faces)
        self.exclusions=adjacency(sim.exclude)
        self.ends=packed(np.cumsum([len(row[0]) for row in sim.groups]))
        self.pairs=packed(np.vstack([np.column_stack(row[:2]) for row in sim.groups]))
        self.weights=packed(np.vstack([np.column_stack(row[2:4]) for row in sim.groups]),float)
        self.inverse=packed([1./row[4] for row in sim.groups],float)
        self.handle=lib.preview_new()

    def __del__(self):
        if getattr(self,'handle',None) and lib:
            lib.preview_free(self.handle)

    def solve(self,sim):
        x=sim.x
        if self.body is not sim.collider:
            body=sim.collider
            points=packed(body.xyz-np.asarray(sim.origin),float)
            lib.preview_body(self.handle,len(body.tris),ptr(body.tris),ptr(points))
            self.body=body
        w=sim.weld
        if w is not self.weld:
            self.index=packed(w.index)
            self.scale=packed(1./w.size,float)
            self.joined=packed(w.faces)
            self.neighbors=adjacency(w.neighbors)
            self.weld=w
        margin=.015+sim.clearance+sim.relief
        if sim.sculpt_rest is not None:margin+=sim.sculpt_rest.margin
        pin=packed(sim.pin,float)
        targets=packed(sim.targets,float)
        lib.preview_step(self.handle,len(x),ptr(x),len(self.faces),ptr(self.faces),
            *map(ptr,self.exclusions),len(self.ends),ptr(self.ends),ptr(self.pairs),
            ptr(self.weights),ptr(self.inverse),ptr(pin),ptr(targets),ptr(margin),
            ptr(self.index) if w else None,ptr(self.scale) if w else None)
        surface=w.reduce(x) if w else x
        faces=self.joined if w else self.faces
        def resolve():
            lib.preview_resolve(self.handle,len(surface),ptr(surface),len(faces),ptr(faces),
                                *map(ptr,self.neighbors if w else (None,None)))

        if w and getattr(sim,"dynamic_relax",False) and hasattr(lib,'preview_stretch'):
            # Use the least mobile endpoint at each sewn vertex. Recompute the
            # contact planes between passes and finish on full triangle contact.
            mobility=np.ones(len(surface))
            np.minimum.at(mobility,w.index,1-sim.pin)
            for iterations,start,end in ((52,.14,.19),(48,.18,.205)):
                lib.preview_stretch(self.handle,len(surface),ptr(surface),int(self.ends[0]),
                    ptr(self.pairs),ptr(self.weights),ptr(self.index),ptr(mobility),sim.scale,
                    iterations,start,end)
                resolve()
        else:
            if w and hasattr(sim,"relax_faces"):
                from .relax import limit
                limit(sim,surface)
            resolve()
        if w:x[:]=surface[self.index]
