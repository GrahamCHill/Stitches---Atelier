# SPDX-License-Identifier: GPL-3.0-or-later
"""Progressive zipper constraints for the two front panels."""
import numpy as np


class Zipper:
    def __init__(self,rest,ids,scale):
        self.scale=scale
        self.closed=1.
        self.edges=[]
        for slot in (0,2):
            row=np.flatnonzero((np.asarray(ids)==slot)&(abs(rest[:,0])<1e-6))
            self.edges.append(row[np.argsort(rest[row,2])])
        a,b=self.edges
        if len(a)<2 or len(a)!=len(b) or not np.allclose(rest[a,2],rest[b,2],atol=.0001):
            raise ValueError("Keep matching zip edges on the front centreline")
        self.t=np.linspace(0,1,len(a))

    def constrain(self,x):
        # Closed pairs share an attachment line. Released pairs can separate
        # and drape freely beyond the opening allowance.
        a,b=self.edges
        mid=(x[a]+x[b])*.5
        axis=np.gradient(mid,axis=0)
        across=np.column_stack((axis[:,2],np.zeros(len(a)),-axis[:,0]))
        across/=np.maximum(np.linalg.norm(across,axis=1)[:,None],1e-8)
        released=np.clip((self.t-self.closed)*len(a),0.,1.)
        spread=(.00065+.080*np.maximum(self.t-self.closed,0)**.8)*self.scale
        gap=x[a]-x[b]
        want=across*spread[:,None]
        guided=gap+.24*np.maximum(spread-(gap*across).sum(axis=1),0)[:,None]*across
        diff=want+(guided-want)*released[:,None]
        x[a]=mid+diff*.5
        x[b]=mid-diff*.5
