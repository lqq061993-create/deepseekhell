"""Geometric checks in Blender metres, after station placement."""
from math import cos, sin, tau
from mathutils.bvhtree import BVHTree
import numpy as np
import station as S


def check_grips(parts, level):
    mascot = parts['01 • Mascot']
    # Source triangles come first. A rod touching the skirt or scarf is not a grip.
    with np.load(S.A / f'girl{level}.npz') as source:
        count = len(source['f'])
    body = BVHTree.FromPolygons(mascot.v, mascot.f[:count], all_triangles=True)
    scroll = BVHTree.FromPolygons(mascot.v, mascot.f[count:], all_triangles=True)
    contact = body.overlap(scroll)
    points = np.asarray(mascot.v)[[mascot.f[i] for i, _ in contact]].mean(axis=1) if contact else np.empty((0, 3))
    for x in (-9, 9.8):
        palm = (abs(points[:, 0]-x) < 1.2) & (abs(points[:, 1]+147.6) < 1.3) & (abs(points[:, 2]-18.7) < 1.2)
        assert palm.any(), (level, 'no scroll contact at palm', x)
    assert (abs(points[:, 0]) > 7).all(), (level, 'scroll penetrates torso')
    uv = np.asarray(mascot.uv[count*3:])
    assert np.count_nonzero(np.isclose(uv, S.ATLAS['fu'][:2]).all(axis=1)) >= 4, 'missing two-sided Fu'
