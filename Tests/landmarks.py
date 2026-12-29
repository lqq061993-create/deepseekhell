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


def check_clock(parts, level):
    # Cast from the street through actual triangles, including large faces whose
    # corners lie outside the dial. Ignore only the clock's own decoration.
    clock = parts['20 • Clock portal']
    dial = BVHTree.FromPolygons(clock.v, clock.f, all_triangles=True)
    z = .95*91.6+12
    for name, part in parts.items():
        if not name.startswith(('10 ', '13 ', '20 ')) or part is clock:
            continue
        blocker = BVHTree.FromPolygons(part.v, part.f, all_triangles=True)
        for x in np.arange(-12.6, 12.61, .3):
            for h in np.arange(-12.6, 12.61, .3):
                if x*x+h*h <= 12.6**2:
                    hit = blocker.ray_cast((x, -126, z+h), (0, 1, 0), 6.1)[0]
                    assert hit is None, (level, 'clock obscured', name, hit)
    for i in range(12):
        a = i*tau/12
        # Check the twelve raised marks and the face just inside them.
        for r, front in ((9.2, -120.28), (7.2, -120.0)):
            p, normal, _, _ = dial.ray_cast((r*sin(a), -126, z+r*cos(a)), (0, 1, 0))
            assert p and -120.9 < p.y < front and normal.y < -.9, (level, 'dial/mark', i, r, p, normal)
    assert z - .95*13.4 > max(v[2] for v in clock.v if v[1] < -120.95), 'clock overlaps plaque'


def check_tower(parts, level):
    v = np.asarray(parts['05 • Metro entries'].v)
    d = np.hypot(v[:, 0]-111, v[:, 1]+226)
    height = v[d < 18, 2].max()
    assert 36.7 <= height <= 36.9, (level, 'metro finial height', height)
    for radius, z in ((14.2, 8.6), (11.4, 18.2), (8.8, 26.4)):
        eaves = v[(abs(d-radius) < .05) & (abs(v[:, 2]-z) < 2.1)]
        assert len(np.unique(eaves[:, :2].round(2), axis=0)) >= 8, (level, 'missing eaves', radius)
    # Check the actual emissive atlas faces and their winding, not the sign box.
    metro = parts['05 • Metro entries']
    uv = np.asarray(metro.uv).reshape(-1, 3, 2)
    first = np.isclose(uv[:, 0], S.ATLAS['metro'][:2]).all(axis=1)
    verts = v[np.asarray(metro.f)[first]]
    signs = verts[verts[:, :, 2].min(axis=1) > 29.6]
    assert len(signs) == 8, (level, 'expected four metro signs')
    normals = np.cross(signs[:, 1]-signs[:, 0], signs[:, 2]-signs[:, 0])
    offsets = signs.mean(axis=1) - (111, -226, 31.58)
    assert ((normals*offsets).sum(axis=1) > 0).all(), (level, 'inward metro sign')
    for axis in (0, 1):
        for side in (-1, 1):
            assert (normals[:, axis]*side > 1).sum() == 2, (level, 'missing metro sign', axis, side)
