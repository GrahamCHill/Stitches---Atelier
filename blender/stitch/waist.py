# SPDX-License-Identifier: GPL-3.0-or-later
"""Progressive dress ease limit measured against moving torso landmarks."""
import numpy as np


class Waist:
    def __init__(self, x, body, origin, scale):
        from mathutils.kdtree import KDTree
        p = np.asarray(body)
        # Ignore forearms passing beside the waist.
        torso = np.flatnonzero((abs(p[:, 0]-origin[0]) < .205*scale) &
                               (abs(p[:, 2]-origin[2]+.19*scale) < .25*scale))
        tree = KDTree(len(torso))
        for i in torso:
            tree.insert(p[i], int(i))
        tree.balance()
        self.ids = np.empty(0, dtype=int)
        if len(torso):
            drop = (origin[2]-x[:, 2])/scale
            t = np.clip(1-abs(drop-.19)/.192, 0, 1)
            self.ids = np.flatnonzero((t > 0) & (abs(x[:, 0]-origin[0]) < .265*scale))
            self.anchors = np.array([tree.find(x[i])[1] for i in self.ids], dtype=int)
            t = t[self.ids]
            self.weights = t*t*(3-2*t)
        self.ease = .013*scale
        self.scale = scale
        # Group the standing pose by height. Keep moving arms out of the
        # measurement and follow each side independently through the stride.
        rows = (origin[2]-p[:,2])/(.03*scale)
        self.hips = np.flatnonzero((rows>=4) & (rows<24) &
                                   (abs(p[:,0]-origin[0])<=.32*scale))
        self.bands = rows[self.hips].astype(int)
        rows = (origin[2]-x[:,2])/(.03*scale)
        self.skirt = np.flatnonzero((rows>7) & (rows<23) &
                                    (abs(x[:,0]-origin[0])<=.32*scale))
        self.rows = rows[self.skirt]-.5
        drop = rows[self.skirt]*.03

        def smooth(lo, hi):
            t = np.clip((drop-lo)/(hi-lo),0,1)
            return t*t*(3-2*t)

        self.allowance = scale*(.012+.027*smooth(.32,.62))
        self.blend = smooth(.21,.29)*(1-smooth(.46,.69))*.94

    def shape_hips(self, x, body):
        # Follow the lateral silhouette only. Leave room for a forward knee.
        if not len(self.hips) or not len(self.skirt):
            return
        lateral = body[self.hips,0]
        center = (lateral.max()+lateral.min())*.5
        for side in (-1,1):
            edge = np.zeros(24)
            np.maximum.at(edge,self.bands,side*(lateral-center))
            profile = edge.copy()
            profile[6:23] = .25*edge[5:22]+.5*edge[6:23]+.25*edge[7:24]
            hip = np.interp(self.rows,np.arange(24),profile)
            extra = side*(x[self.skirt,0]-center)-hip-self.allowance
            x[self.skirt,0] -= side*self.blend*np.where(hip>=.07*self.scale,
                                                         np.maximum(0,extra),0)

    def apply(self, x, body):
        if len(self.ids):
            delta = x[self.ids]-np.asarray(body)[self.anchors]
            length = np.linalg.norm(delta, axis=1)
            pull = self.weights*np.maximum(0, 1-self.ease/np.maximum(length, 1e-8))
            x[self.ids] -= delta*pull[:, None]
        self.shape_hips(x,np.asarray(body))
        return x
