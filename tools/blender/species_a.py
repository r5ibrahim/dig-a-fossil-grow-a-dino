"""Unique models for the first ten species (Common to Epic).

Run headless:
  blender --background --factory-startup --python tools/blender/species_a.py
Optional, after `--`:
  --inspect DIR   also render large front, side and back views into DIR
  --only A,B      build only these species ids (skips the preview sheet)
  --no-export     render only

Same contract as dinos_eggs.py: 1 unit = 1 stud, faces +Y, feet at z=0, one
object per limb with its origin at the joint. Colours come from one palette
texture shared by all ten, so each dino has a single material.
"""
import math
import os
import random
import re
import sys
import types

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def load_base():
    """dinos_eggs.py as a private module, without running its main()."""
    path = os.path.join(HERE, "dinos_eggs.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    src = re.sub(r"(?m)^main\(\)\s*$", "", src).replace("DinoEggPalette", "SpeciesAPalette")
    mod = types.ModuleType("dinos_eggs_base")
    mod.__file__ = path
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


B = load_base()
B.PALETTE.update({
    # pebble
    "peb": "A3A5AD", "peb_d": "6F717C", "peb_l": "CDD0D6", "peb_w": "EFEAE0", "peb_t": "C2AE93",
    # moss
    "mos": "6EAF50", "mos_d": "3F7A33", "mos_l": "A9DB62", "shroom": "EE4B45", "wood": "8C6038", "wood_d": "64421F",
    # amber
    "amb_s": "BC6420", "amb_sd": "7A3C14", "amb_g": "FFB52E", "amb_h": "FFE07A", "bug": "3B2014",
    # fern
    "frn": "46B95A", "frn_d": "1F7F3E", "frn_l": "9BE36A", "frn_y": "FFD246", "frn_b": "F3F5C4",
    # swift
    "swf": "32AFC8", "swf_d": "17698C", "swf_l": "A5F0F2", "swo": "FF783C", "swo_l": "FFC07A",
    # shield
    "shb": "5078E6", "shb_d": "3048A6", "shb_l": "8FB0FF", "steel": "C3CDE0", "steel_d": "7F8CAA", "ivory": "FFEBC8",
    # sunset
    "sun_v": "6B3A8E", "sun_m": "B63C74", "sun_r": "EB6450", "sun_o": "FF9445", "sun_y": "FFC83C", "sun_l": "FFF0A0",
    # sky
    "sky": "78C8FF", "sky_d": "3C8FE0", "sky_l": "C9ECFF", "cloud": "FFFFFF", "cloud_s": "D5E6F8", "sky_o": "FFA03C",
    # river
    "riv": "288C96", "riv_d": "155A6B", "riv_l": "7ADCCB", "coral": "FF5A5A", "coral_d": "C9354E", "foam": "EFFFFF",
    "wave": "3FA9E8", "wave_l": "8EDCF8", "lily": "62C552", "lily_d": "35934A",
    # tyrant
    "tyr": "825A3C", "tyr_d": "4F3222", "tyr_l": "E6C88C", "iron": "4C4957", "iron_l": "80798C", "ruby": "E8213F",
    "cape": "B01C35", "cape_d": "7A1129", "scar": "F0A08C",
})
B.NAMES[:] = list(B.PALETTE)
B.GRID = 16

Part, loft, horn, ell, leaf, eye, lid = B.Part, B.loft, B.horn, B.ell, B.leaf, B.eye, B.lid
fin, fan, shield, torus, star, crystal = B.fin, B.fan, B.shield, B.torus, B.star, B.crystal
skin, skull, jawskin, teeth, arm = B.skin, B.skull, B.jawskin, B.teeth, B.arm
biped_leg, quad_leg = B.biped_leg, B.quad_leg
X, Y, Z, PI = B.X, B.Y, B.Z, B.PI
SIDES = (("L", -1), ("R", 1))
V = Vector


# --------------------------------------------------------------- extra shapes
_g = (1 + 5 ** .5) / 2
ICO_V = [V(q).normalized() for q in ((-1, _g, 0), (1, _g, 0), (-1, -_g, 0), (1, -_g, 0), (0, -1, _g), (0, 1, _g),
                                     (0, -1, -_g), (0, 1, -_g), (_g, 0, -1), (_g, 0, 1), (-_g, 0, -1), (-_g, 0, 1))]
ICO_F = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))


def rock(p, c, r, col, seed=0, flat=(1, 1, 1), jit=.2):
    """Chunky 20-sided stone."""
    rnd = random.Random(seed)
    p.add([V(c) + V((q.x * flat[0], q.y * flat[1], q.z * flat[2])) * r * rnd.uniform(1 - jit, 1 + jit) for q in ICO_V], ICO_F, col)


def bit(p, a, b, w, col, nrm=X, th=.06, at=.45):
    """Cheap pointed blade (leaf, petal, ray): widest at `at`, flat face along nrm."""
    a, b = V(a), V(b)
    t = (b - a).normalized()
    s = t.cross(V(nrm)).normalized()
    n = s.cross(t)
    m = a.lerp(b, at)
    p.add([a, m + s * w, b, m - s * w, m + n * th, m - n * th],
          [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 0, 5)], col)


def frond(p, spine, side, w, col, tip, th=.06, sweep=.45):
    """Serrated fern leaf along a spine; colours alternate by leaflet."""
    S = [V(q) for q in spine]
    m = len(S) - 1
    side = V(side).normalized()
    for k in range(m):
        a, b = S[k], S[k + 1]
        t = (b - a).normalized()
        sd = (side - t * side.dot(t)).normalized()
        n = sd.cross(t) * th
        u = (k + .5) / m
        ww = w * (min(1, .55 + 1.6 * u) * (1 - u) ** .6 + .06)
        mid = a.lerp(b, .5) + t * ww * sweep
        if k:
            a = a - (b - a) * .75  # overlap the leaflet below so the leaf reads as one piece
        p.add([a + n, b + n * .8, a - n, b - n * .8, mid + sd * ww, mid - sd * ww],
              [(0, 1, 4), (0, 1, 5), (2, 3, 4), (2, 3, 5), (0, 2, 4), (0, 2, 5), (1, 3, 4), (1, 3, 5)], tip if k == m - 1 or k % 2 else col)


def on(ring, a, off=0.0):
    """Point and normal on an XZ ellipse (y, z, rx, rz); a = 0 is the top, + is +X."""
    y, z, rx, rz = ring
    n = V((math.sin(a) / rx, 0, math.cos(a) / rz)).normalized()
    return V((math.sin(a) * rx, y, z + math.cos(a) * rz)) + n * off, n


def drape(p, rings, spans, n, th, col):
    """Blanket or armour plate lying over the back, following XZ ellipses."""
    m = len(rings)
    verts = []
    for o in (th, -.04):
        for r, (a0, a1) in zip(rings, spans):
            for i in range(n + 1):
                verts.append(on(r, a0 + (a1 - a0) * i / n, o)[0])
    w, h = n + 1, m * (n + 1)
    faces, tags = [], []
    for k in range(m - 1):
        for i in range(n):
            a = k * w + i
            faces += [(a, a + 1, a + w + 1, a + w), (h + a, h + a + 1, h + a + w + 1, h + a + w)]
            tags += [(k, i)] * 2
        for i in (0, n):
            a = k * w + i
            faces.append((a, a + w, h + a + w, h + a))
            tags.append((k, i))
    for k in (0, m - 1):
        for i in range(n):
            a = k * w + i
            faces.append((a, a + 1, h + a + 1, h + a))
            tags.append((k, i))
    p.add(verts, faces, col, tags)


def slab(p, c, nrm, pts, thick, dome, col, rim, up=Z, inset=.82):
    """Shield of any outline (2D points) with a raised rim colour and domed face."""
    nrm = V(nrm).normalized()
    u = (V(up) - nrm * V(up).dot(nrm)).normalized()
    s = u.cross(nrm)
    c, n = V(c), len(pts)
    verts = []
    for f, h in ((1, -thick / 2), (1, thick / 2), (inset, thick / 2 + .05)):
        verts += [c + (s * x + u * y) * f + nrm * h for x, y in pts]
    verts += [c - nrm * (thick / 2 + .05), c + nrm * (thick / 2 + dome)]
    faces, tags = [], []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, 3 * n), (i, j, n + j, n + i), (n + i, n + j, 2 * n + j, 2 * n + i), (2 * n + i, 2 * n + j, 3 * n + 1)]
        tags += [(0, i), (1, i), (1, i), (2, i)]
    p.add(verts, faces, lambda ce, no, k, i: (col(i) if callable(col) else col) if k == 2 else rim, tags)
    return lambda x, y, h=0.0: c + s * x + u * y + nrm * (thick / 2 + h)


def flower(p, c, nrm, r, petal, mid, n=5, lift=.35):
    nrm = V(nrm).normalized()
    q = nrm.to_track_quat("Z", "Y")
    c = V(c)
    for i in range(n):
        a = 2 * PI * i / n
        d = q @ V((math.cos(a), math.sin(a), lift))
        bit(p, c, c + d * r, r * .42, petal, nrm, .04, .6)
    ell(p, c + nrm * r * .15, (r * .28, r * .28, r * .22), mid, 5, 3, nrm)


def mushroom(p, base, d, h, r, cap="shroom", dots=True):
    base, d = V(base), V(d).normalized()
    top = base + d * h
    loft(p, [(*(base - d * .1), r * .42, r * .42), (*top, r * .3, r * .3)], "cream", 5, 2, cap=(0, 0))
    q = d.to_track_quat("Z", "Y")
    n, verts = 7, []
    for rr, zz in ((1, -.12), (.95, .16), (.58, .5)):
        verts += [top + q @ V((r * rr * math.cos(2 * PI * i / n), r * rr * math.sin(2 * PI * i / n), r * zz)) for i in range(n)]
    verts += [top - d * r * .02, top + d * r * .66]
    faces, tags = [], []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, 3 * n), (i, j, n + j, n + i), (n + i, n + j, 2 * n + j, 2 * n + i), (2 * n + i, 2 * n + j, 3 * n + 1)]
        tags += [(0, i), (1, i), (1, i), (2, i)]
    p.add(verts, faces, lambda c, no, k, i: "cream" if k == 0 else cap, tags)
    if dots:
        for a in (.6, 2.7, 4.6):
            o = q @ V((math.cos(a) * .74, math.sin(a) * .74, .38))
            ell(p, top + o * r, (r * .2, r * .2, r * .1), "white", 5, 2, o)


def spiral(p, c, r0, r1, a0, turns, w, col, n=5, steps=9, x=0.0, wx=None, end=.4):
    """Curled tube in the YZ plane; angle 0 is +Y and grows towards +Z."""
    pts = []
    for k in range(steps):
        f = k / (steps - 1)
        a, r = a0 + turns * 2 * PI * f, r0 + (r1 - r0) * f
        ww = w * (1 - f * (1 - end))
        pts.append((c[0] + x * f, c[1] + r * math.cos(a), c[2] + r * math.sin(a), (wx or w) * (1 - f * (1 - end)), ww))
    loft(p, pts, col, n, 2, cap=(0, .5))


def face_eyes(h, x, y, z, r, iris, lidcol, drop=.9, tilt=.08, out=(.88, .47, .12)):
    for s in (-1, 1):
        o = (s * out[0], out[1], out[2])
        eye(h, (s * x, y, z), o, r, iris)
        lid(h, (s * x, y, z), o, r, lidcol, drop, tilt)


def nostrils(h, x, y, z, r=.07):
    for s in (-1, 1):
        ell(h, (s * x, y, z), (r, r, r * .7), "black", 5, 3, (s * .3, .6, 1))


# --------------------------------------------------------------- Common
def pebble_raptor():
    """Chubby, upright, boulder-tailed: scales are loose stones."""
    S = lambda c, n, k, i: "peb_w" if n.z < -.45 or (n.y > .45 and n.z < .3 and abs(c.x) < .62) else "peb"
    b = Part("Body", (0, -.05, 1.75))
    R = [(-.6, 1.75, .95, .9), (0, 1.8, 1.12, 1.1), (.5, 2.1, .95, .95)]
    loft(b, [(0, -1.0, 1.75, .5, .5), (0, -.6, 1.75, .95, .9), (0, 0, 1.8, 1.12, 1.1), (0, .5, 2.1, .95, .95), (0, .75, 2.65, .68, .68), (0, .8, 3.1, .56, .56)], S, 10)
    for i, (k, a, r) in enumerate(((0, 0, .42), (0, .85, .3), (0, -.8, .34), (1, .42, .42), (1, -.45, .46), (1, 1.2, .3), (1, -1.25, .28), (2, .1, .4), (2, .95, .27), (2, -.9, .3))):
        c, n = on(R[k], a, -.02)
        rock(b, c, r, ("peb_d", "peb_l", "peb_t")[i % 3], i, (1, 1, .8))
    t = Part("Tail", (0, -.85, 1.8))
    loft(t, [(0, -.65, 1.8, .62, .6), (0, -1.25, 1.72, .46, .44), (0, -1.85, 1.8, .32, .3), (0, -2.25, 1.98, .28, .28)], S, 8)
    for i, (x, y, z, r) in enumerate(((0, -2.6, 2.2, .58), (.36, -2.45, 2.0, .34), (-.38, -2.5, 2.38, .36), (0, -1.2, 2.14, .28), (0, -1.75, 2.12, .22))):
        rock(t, (x, y, z), r, ("peb_d", "peb_t", "peb_l", "peb_l", "peb_d")[i], 20 + i)
    h = Part("Head", (0, .75, 3.0))
    loft(h, [(0, .2, 3.65, .62, .6), (0, .6, 3.7, 1.04, 1.0), (0, 1.25, 3.66, 1.08, 1.0), (0, 1.85, 3.5, .84, .72), (0, 2.22, 3.42, .58, .46)], skull("peb"), 10, 2.5, lo=.5)
    face_eyes(h, .84, 1.4, 3.92, .39, "black", "peb_d", 1.0, .04)
    nostrils(h, .22, 2.24, 3.72)
    for i, (x, y, z, r) in enumerate(((0, .75, 4.72, .46), (.52, .55, 4.5, .33), (-.5, .62, 4.52, .36), (.12, .2, 4.4, .36), (-.12, 1.3, 4.62, .28))):
        rock(h, (x, y, z), r, ("peb_l", "peb_d", "peb_t", "peb_d", "peb_d")[i], 30 + i, (1, 1, .8))
    j = Part("Jaw", (0, .9, 3.2))
    loft(j, [(0, .65, 3.15, .66, .3), (0, 1.25, 3.08, .74, .34), (0, 1.95, 3.0, .5, .25)], jawskin("peb_w"), 8, 2.6, hi=.3)
    parts = [b, h, j, t]
    for n, s in SIDES:
        a = Part("Arm" + n, (s * .82, .55, 2.35))
        arm(a, s, (.88, .55, 2.35), .85, "peb", "peb_w", 2)
        rock(a, (s * 1.02, .6, 2.42), .26, "peb_d", 40 + s)
        l = Part("Leg" + n, (s * .66, -.1, 1.6))
        biped_leg(l, s, .7, -.1, 1.55, .98, "peb", "peb_d", "peb_w")
        rock(l, (s * 1.1, .12, 1.3), .27, "peb_t", 50 + s)
        parts += [a, l]
    return parts, 6


def moss_trike():
    """Low, wide and sleepy: a walking forest floor."""
    S = skin("mos", "ivory", None)
    b = Part("Body", (0, 0, 1.55))
    loft(b, [(0, -1.6, 1.5, .62, .6), (0, -1.1, 1.55, 1.15, 1.0), (0, -.2, 1.62, 1.4, 1.16), (0, .6, 1.6, 1.28, 1.05), (0, 1.2, 1.72, .9, .85), (0, 1.5, 1.85, .62, .6)], S, 10, 2.4)
    drape(b, [(-1.35, 1.55, .98, .95), (-.8, 1.6, 1.3, 1.12), (-.2, 1.62, 1.44, 1.22), (.35, 1.62, 1.4, 1.18), (.9, 1.68, 1.14, 1.02)],
          [(-.8, .9), (-1.35, 1.15), (-1.0, 1.45), (-1.45, 1.05), (-.9, 1.0)], 7, .1, lambda c, n, k, i: "mos" if (k * 2 + i) % 5 == 0 else "mos_d")
    for x, y, z, r in ((-.55, -.75, 2.62, .42), (.62, .3, 2.62, .44), (-.45, .75, 2.55, .34), (.45, -1.15, 2.35, .34)):
        ell(b, (x, y, z), (r, r, r * .62), "mos_l" if x > 0 else "mos", 6, 4)
    mushroom(b, (.25, -.45, 2.75), (.15, -.1, 1), .5, .5)
    mushroom(b, (-.3, -.05, 2.8), (-.25, 0, 1), .32, .33, "sun_o")
    mushroom(b, (.62, -.95, 2.4), (.5, -.2, 1), .3, .27)
    flower(b, (-.72, .55, 2.6), (-.6, .3, 1), .34, "pink_l", "yellow")
    t = Part("Tail", (0, -1.45, 1.55))
    loft(t, [(0, -1.2, 1.55, .74, .66), (0, -1.8, 1.4, .52, .48), (0, -2.3, 1.3, .32, .3), (0, -2.65, 1.38, .16, .15)], S, 8)
    for s in (-1, 0, 1):
        bit(t, (0, -2.5, 1.36), (s * .55, -3.2 + .12 * abs(s), 1.6 + .2 * (s == 0)), .2, "mos_l" if s else "mos_d", Z, .06)
    ell(t, (0, -1.55, 1.92), (.36, .36, .2), "mos_d", 6, 4)
    h = Part("Head", (0, 1.35, 1.9))
    n = V((0, .86, .36)).normalized()
    c = V((0, 1.5, 2.65))
    q = shield(h, c, 1.35, 1.18, n, "mos_l", "mos_d", 11, .26, .16)
    for i in range(9):
        a = PI * (i / 8 * 1.3 - .15)
        d = q @ V((math.cos(a), math.sin(a), 0))
        e = c + q @ V((1.18 * math.cos(a), 1.02 * math.sin(a), 0))
        bit(h, e, e + d * (.78 if i % 2 else .62), .3, "mos" if i % 2 else "mos_d", n, .08)
    loft(h, [(0, 1.2, 1.95, .62, .6), (0, 1.65, 2.02, .98, .88), (0, 2.25, 1.98, .98, .84), (0, 2.75, 1.86, .74, .64), (0, 3.05, 1.78, .46, .42)], skull("mos", "mos_d"), 10, 2.5, lo=.7)
    face_eyes(h, .82, 2.25, 2.22, .35, "black", "mos_d", .78, 0)
    nostrils(h, .24, 3.06, 2.06)
    for s in (-1, 1):
        horn(h, [(s * .48, 2.0, 2.6), (s * .66, 2.3, 3.0), (s * .6, 2.75, 3.25)], .2, "wood", 5)
        bit(h, (s * .64, 2.45, 3.08), (s * .98, 2.5, 3.4), .13, "mos_l", Y, .04)
    mushroom(h, (0, 2.8, 2.38), (0, .25, 1), .22, .25)
    j = Part("Jaw", (0, 1.8, 1.55))
    loft(j, [(0, 1.55, 1.54, .6, .32), (0, 2.2, 1.44, .7, .34), (0, 2.85, 1.42, .42, .24)], jawskin("ivory"), 8, 2.6, hi=.4)
    for x in (-.25, 0, .25):  # little moss beard
        horn(j, [(x, 2.55 - abs(x), 1.25), (x, 2.6 - abs(x), .86 + abs(x) * .5)], .15, "mos_d", 4)
    parts = [b, h, j, t]
    for nme, s, y in (("FL", -1, .8), ("FR", 1, .8), ("BL", -1, -.95), ("BR", 1, -.95)):
        l = Part("Leg" + nme, (s * .9, y, 1.25))
        quad_leg(l, s, .98, y, 1.25, .47, "mos", "ivory")
        torus(l, (s * .98, y, .62), .47, .09, "wood", 7, 3, (s * .25, .2, 1), .5)
        bit(l, (s * 1.44, y + .1, .56), (s * 1.62, y + .3, .95), .15, "mos_l", X, .04)
        parts.append(l)
    return parts, 6


def amber_raptor():
    """Long-necked and slim, carrying a big amber lump with a bug inside."""
    S = lambda c, n, k, i: "cream" if n.z < -.45 else "amb_sd" if k in (1, 3) and n.z > .2 else "amb_s"
    G = lambda c, n, k, i: "amb_h" if (i + 2 * k) % 3 == 0 else "amb_g"
    b = Part("Body", (0, -.1, 2.4))
    loft(b, [(0, -1.1, 2.35, .46, .46), (0, -.5, 2.4, .76, .74), (0, .2, 2.45, .84, .84), (0, .8, 2.65, .68, .68), (0, 1.2, 3.05, .46, .5), (0, 1.4, 3.6, .38, .4), (0, 1.45, 4.05, .36, .38)], S, 9)
    dome = V((0, -.2, 3.3))
    ell(b, dome, (.72, .8, .72), G, 8, 5)
    for s in (-1, 1):  # the bug shows on both faces of the lump
        n = V((s, .1, .42)).normalized()
        c = dome + V((n.x * .72, n.y * .8, n.z * .72)) * .96
        ell(b, c, (.15, .26, .09), "bug", 6, 3, n)
        ell(b, c + V((-s * .02, .3, .0)), (.12, .12, .08), "bug", 5, 3, n)
        for dy in (-.14, .02, .18):
            for u in (-1, 1):
                e = c + V((-s * .13 * u * (u > 0), dy * 1.7, .3 * u)) + n * .04
                horn(b, [c + V((0, dy, 0)) + n * .03, e], .035, "bug", 3)
        horn(b, [(s * .6, -.3, 3.0), (s * .86, -.32, 2.55), (s * .84, -.3, 2.05)], .22, "amb_g", 5)
        horn(b, [(s * .5, .25, 3.0), (s * .8, .3, 2.7), (s * .84, .32, 2.35)], .17, "amb_h", 5)
    crystal(b, (0, .72, 3.15), (0, -.1, 1), .5, .2, "amb_g", "amb_h")
    t = Part("Tail", (0, -.95, 2.35))
    loft(t, [(0, -.7, 2.36, .52, .5), (0, -1.4, 2.3, .38, .36), (0, -2.1, 2.36, .26, .24), (0, -2.75, 2.62, .17, .16)], S, 8)
    ell(t, (0, -3.05, 2.85), (.32, .32, .42), G, 7, 5, (0, -.7, .7))
    horn(t, [(0, -3.25, 3.05), (0, -3.6, 3.4)], .2, "amb_h", 5)
    for y, z, r in ((-1.25, 2.68, .24), (-1.85, 2.6, .2)):
        crystal(t, (0, y, z - .08), (0, -.4, 1), .42, r, "amb_g", "amb_h")
    h = Part("Head", (0, 1.42, 3.95))
    loft(h, [(0, .95, 4.42, .44, .44), (0, 1.35, 4.5, .74, .74), (0, 1.95, 4.42, .74, .68), (0, 2.5, 4.2, .5, .42), (0, 3.0, 4.1, .34, .28)], skull("amb_s", "amb_sd"), 9, 2.4, lo=.55)
    face_eyes(h, .56, 1.95, 4.62, .33, "yellow", "amb_sd", .85, .15)
    nostrils(h, .15, 2.96, 4.34, .06)
    ell(h, (0, 1.15, 5.15), (.3, .3, .5), G, 7, 5, (0, -.75, .65))
    horn(h, [(0, .85, 5.35), (0, .4, 5.75)], .22, "amb_h", 6)
    teeth(h, .36, 2.35, 2.85, 3.95, 3, .13, .06, True, .08)
    j = Part("Jaw", (0, 1.7, 4.1))
    loft(j, [(0, 1.4, 4.08, .5, .26), (0, 2.0, 3.96, .52, .28), (0, 2.8, 3.8, .3, .17)], jawskin("cream"), 8, 2.6, hi=.3)
    parts = [b, h, j, t]
    for n, s in SIDES:
        a = Part("Arm" + n, (s * .6, .85, 2.7))
        arm(a, s, (.66, .85, 2.7), .85, "amb_s", "amb_h")
        l = Part("Leg" + n, (s * .6, -.2, 2.3))
        biped_leg(l, s, .62, -.2, 2.2, .82, "amb_s", "amb_sd", "amb_h")
        ell(l, (s * .98, -.02, 1.75), (.2, .24, .3), G, 6, 4)
        parts += [a, l]
    return parts, 6


# --------------------------------------------------------------- Uncommon
def fern_stego():
    """High-arched back carrying fern fronds, with a fiddlehead tail."""
    def S(c, n, k, i):
        if n.z < -.38:
            return "frn_b"
        return "frn_d" if n.z > .72 else "frn"
    b = Part("Body", (0, -.2, 1.8))
    loft(b, [(0, -1.7, 1.7, .5, .5), (0, -1.2, 1.95, .95, .98), (0, -.4, 2.3, 1.12, 1.3), (0, .4, 2.15, 1.05, 1.15), (0, 1.0, 1.75, .78, .8), (0, 1.45, 1.6, .52, .52)], S, 10, 2.3)
    top = [(1.1, 2.35, 1.05), (.55, 3.0, 1.55), (-.1, 3.42, 1.95), (-.75, 3.3, 1.85), (-1.3, 2.6, 1.35)]
    for i, (y, z, l) in enumerate(top):
        for s in (-1, 1):
            lean = V((s * .42, .12 - .16 * i, 1)).normalized()
            a = V((s * .2, y, z - .15))
            sp = [a + lean * l * u + V((s * .3, -.12, -.16)) * l * u * u for u in (0, .24, .46, .66, .84, 1)]
            # turned a little outwards so the leaf face reads from the front too
            frond(b, sp, V((-s * .5, 1, 0)), .5 + l * .2, ("frn_l", "frn_d")[i % 2], ("frn_y", "frn_l")[i % 2], .1, .25)
    flower(b, (0, 1.3, 2.36), (0, .5, 1), .34, "frn_y", "orange")
    t = Part("Tail", (0, -1.45, 1.7))
    loft(t, [(0, -1.15, 1.75, .7, .7), (0, -1.8, 1.5, .48, .46), (0, -2.4, 1.42, .33, .31), (0, -2.9, 1.55, .24, .24)], S, 8)
    spiral(t, (0, -2.95, 2.13), .6, .1, -PI / 2, -1.45, .22, lambda c, n, k, i: "frn_l" if k % 2 else "frn_d", 5, 11, end=.55)
    for i, (y, z) in enumerate(((-1.75, 1.85), (-2.3, 1.68))):
        for s in (-1, 1):
            a = V((s * .1, y, z))
            d = V((s * .8, -.3, .75)).normalized()
            frond(t, [a + d * u * .8 - Z * .25 * u * u for u in (0, .33, .66, 1)], Y, .26, "frn_d", "frn_l", .05)
    h = Part("Head", (0, 1.4, 1.65))
    loft(h, [(0, 1.2, 1.8, .5, .48), (0, 1.6, 1.88, .8, .76), (0, 2.2, 1.82, .84, .74), (0, 2.75, 1.68, .66, .54), (0, 3.1, 1.6, .46, .38)], skull("frn", None), 10, 2.5, lo=.62)
    face_eyes(h, .66, 2.2, 2.08, .36, "amber", "frn_d", .95, .05)
    nostrils(h, .2, 3.1, 1.86)
    for s in (-1, 1):
        ell(h, (s * .7, 2.62, 1.68), (.14, .14, .06), "pink", 6, 3, (s, .3, 0))
        spiral(h, (s * .24, 1.68, 3.02), .36, .08, -PI * .6, 1.25, .1, "frn_l", 4, 8, x=s * .12, end=.7)
        a = V((s * .7, 1.5, 1.95))  # leafy cheeks
        frond(h, [a + V((s * .55, -.35, .12)) * u for u in (0, .33, .66, 1)], Z, .26, "frn_d", "frn_l", .05)
    horn(h, [(0, 1.5, 2.5), (0, 1.32, 2.72)], .2, "frn_l", 5)
    j = Part("Jaw", (0, 1.7, 1.45))
    loft(j, [(0, 1.45, 1.42, .52, .28), (0, 2.15, 1.35, .62, .3), (0, 2.95, 1.28, .38, .2)], jawskin("frn_b"), 8, 2.6, hi=.4)
    parts = [b, h, j, t]
    for nme, s, y, z in (("FL", -1, .8, 1.2), ("FR", 1, .8, 1.2), ("BL", -1, -.95, 1.6), ("BR", 1, -.95, 1.6)):
        l = Part("Leg" + nme, (s * .72, y, z))
        quad_leg(l, s, .8, y, z + .05, .41, "frn", "frn_y")
        for i in range(5):  # leaf cuffs
            a = 2 * PI * i / 5 + .3
            d = V((math.cos(a), math.sin(a), 0))
            c = V((s * .8, y, .62)) + d * .33
            bit(l, c + Z * .06, c + d * .24 - Z * .34, .17, "frn_d", d, .05)
        parts.append(l)
    return parts, 6


def swift_raptor():
    """Racing lean, needle snout, everything swept backwards."""
    def S(c, n, k, i):
        if n.z < -.5:
            return "swf_l"
        return "swf_d" if n.z > .55 else "swf"
    b = Part("Body", (0, -.1, 2.45))
    loft(b, [(0, -1.2, 2.55, .34, .34), (0, -.6, 2.5, .62, .62), (0, .2, 2.5, .72, .74), (0, .95, 2.66, .58, .6), (0, 1.5, 3.0, .42, .44), (0, 1.85, 3.4, .36, .38)], S, 9)
    for s in (-1, 1):  # speed flashes on the flanks
        for z, y0, y1 in ((2.72, .95, -.9), (2.42, .75, -.55)):
            bit(b, (s * .62, y0, z), (s * .56, y1, z + .06), .13, "swo", X, .12, .3)
    for i, y in enumerate((1.3, .8, .25, -.3)):
        z = (3.25, 3.15, 3.15, 3.05)[i]
        bit(b, (0, y, z), (0, y - 1.05, z + .42), .17, "swo" if i % 2 else "swo_l", X, .1, .35)
    t = Part("Tail", (0, -1.05, 2.55))
    loft(t, [(0, -.8, 2.55, .42, .4), (0, -1.6, 2.62, .28, .26), (0, -2.5, 2.78, .15, .14), (0, -3.1, 2.88, .09, .09)], S, 7)
    for s in (-1, 1):
        for y, l, w, c in ((-1.9, .95, .17, "swf"), (-2.35, 1.1, .2, "swo_l"), (-2.75, 1.2, .22, "swo")):
            leaf(t, (0, y, 2.68), (s * .62, y - l, 2.92), w, c, .05)
    leaf(t, (0, -2.95, 2.85), (0, -4.2, 3.15), .26, "swf_d", .06)
    h = Part("Head", (0, 1.8, 3.4))
    loft(h, [(0, 1.4, 3.8, .42, .42), (0, 1.8, 3.88, .7, .7), (0, 2.35, 3.8, .68, .62), (0, 2.95, 3.6, .42, .36), (0, 3.5, 3.48, .25, .22), (0, 3.85, 3.42, .14, .13)], skull("swf", "swf_d"), 9, 2.4, lo=.5)
    face_eyes(h, .5, 2.35, 3.98, .33, "yellow", "swo", .62, .4)
    nostrils(h, .1, 3.55, 3.63, .05)
    for i, (x, dz, l, c) in enumerate(((0, .95, 1.75, "swo"), (-.2, .62, 1.6, "swo_l"), (.2, .62, 1.6, "swo_l"), (-.36, .25, 1.35, "swf_d"), (.36, .25, 1.35, "swf_d"))):
        a = V((x * .9, 1.85, 4.45 - abs(x) * .5))
        leaf(h, a, a + V((x * 1.3, -l, dz)), .19, c, .06, X, .1)
    j = Part("Jaw", (0, 2.05, 3.5))
    loft(j, [(0, 1.75, 3.5, .46, .25), (0, 2.4, 3.38, .46, .24), (0, 3.1, 3.26, .26, .15), (0, 3.6, 3.22, .13, .1)], jawskin("swf_l"), 7, 2.5, hi=.3)
    parts = [b, h, j, t]
    for n, s in SIDES:
        a = Part("Arm" + n, (s * .55, 1.0, 2.75))
        arm(a, s, (.6, 1.0, 2.75), .8, "swf", "swo_l", 2)
        for i, c in enumerate(("swo", "swo_l", "swf_d", "swf")):
            o = V((s * (.78 - .02 * i), 1.35 - .24 * i, 2.18 + .14 * i))
            leaf(a, o, o + V((s * (.55 - .04 * i), -1.35 + .1 * i, .1 + .16 * i)), .17, c, .05, Z)
        l = Part("Leg" + n, (s * .52, -.2, 2.4))
        biped_leg(l, s, .54, -.2, 2.35, .74, "swf", "swf_d", "swo_l")
        for dx in (-1, 1):  # heel feathers
            leaf(l, (s * .54 + dx * .08, -.32, .75), (s * .54 + dx * .22, -1.05, 1.12 + .1 * dx), .15, "swo" if dx > 0 else "swo_l", .05)
        parts += [a, l]
    return parts, 6


# --------------------------------------------------------------- Rare
def heater(w, h):
    """Knight's-shield outline: three-peaked top, sides tapering to a lower point."""
    half = [(0, .92 * h), (.34 * w, .8 * h), (.72 * w, 1.0 * h), (1.0 * w, .78 * h), (.98 * w, .2 * h), (.78 * w, -.34 * h), (.42 * w, -.74 * h)]
    return half + [(0, -.98 * h)] + [(-x, y) for x, y in half[:0:-1]]


def shield_trike():
    """Walking fortress: a knight's shield for a frill and plated flanks."""
    S = skin("shb", "ivory", "shb_d")
    b = Part("Body", (0, 0, 1.9))
    loft(b, [(0, -1.6, 1.9, .62, .62), (0, -1.15, 1.95, 1.08, 1.04), (0, -.3, 2.0, 1.28, 1.24), (0, .55, 2.0, 1.22, 1.15), (0, 1.1, 2.1, .92, .92), (0, 1.4, 2.2, .66, .66)], S, 10, 2.5)
    for y0, y1, r in ((-1.45, -.72, (1.12, 1.1)), (-.66, .06, (1.36, 1.3)), (.12, .8, (1.32, 1.22))):
        zc = 2.0
        drape(b, [(y0, zc, r[0], r[1]), ((y0 + y1) / 2, zc, r[0] + .08, r[1] + .08), (y1, zc, r[0], r[1])], [(-1.2, 1.2)] * 3, 6, .1,
              lambda c, n, k, i: "steel" if 0 < i < 5 else "steel_d")
        for a in (-.95, 0, .95):
            c, n = on(((y0 + y1) / 2, zc, r[0] + .08, r[1] + .08), a, .1)
            if a:
                ell(b, c, (.13, .13, .12), "gold", 5, 3, n)
            else:
                horn(b, [c - n * .1, c + V((0, -.16, .55))], .24, "gold", 5)
    t = Part("Tail", (0, -1.4, 1.95))
    loft(t, [(0, -1.15, 1.95, .74, .68), (0, -1.75, 1.8, .52, .48), (0, -2.3, 1.72, .32, .3), (0, -2.7, 1.8, .2, .2)], S, 8)
    torus(t, (0, -1.8, 1.79), .43, .13, "steel", 8, 3, (0, -1, -.1))
    mace = V((0, -3.0, 1.9))
    ell(t, mace, (.42, .42, .42), "steel", 8, 5)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0), (.6, -.5, .6), (-.6, -.5, .6)):
        d = V(d).normalized()
        horn(t, [mace + d * .32, mace + d * .74], .16, "gold", 4)
    h = Part("Head", (0, 1.3, 2.25))
    n = V((0, .86, .4)).normalized()
    at = slab(h, (0, 1.5, 3.2), n, heater(1.62, 1.55), .3, .16, lambda i: "shb_d" if i in (0, 13, 5, 6, 7, 8, 1, 12) else "shb", "steel", inset=.8)
    for x, y in ((.55, 1.36), (1.4, 1.18), (1.43, .3), (1.12, -.5)):
        for s in (-1, 1):
            ell(h, at(s * x, y, .04), (.14, .14, .12), "gold", 5, 3, n)
    star(h, at(0, .78, .13), n, .5, .16, "gold", 5, .45)  # crest emblem
    for s in (-1, 1):
        bit(h, at(s * .55, .3, .12), at(s * 1.12, 1.02, .02), .16, "gold_l", n, .08)
        horn(h, [at(s * 1.12, 1.46, -.1), at(s * 1.3, 2.05, 0)], .2, "gold", 4)
        horn(h, [at(s * 1.55, .75, -.1), at(s * 2.1, 1.0, 0)], .18, "gold", 4)
    horn(h, [at(0, 1.36, -.1), at(0, 2.05, 0)], .22, "gold", 4)
    loft(h, [(0, 1.2, 2.35, .62, .62), (0, 1.7, 2.4, .92, .88), (0, 2.3, 2.35, .9, .82), (0, 2.8, 2.2, .68, .62)], skull("shb", "shb_d"), 10, 2.5, lo=.75)
    loft(h, [(0, 2.65, 2.18, .7, .62), (0, 3.1, 2.08, .5, .5), (0, 3.38, 1.8, .2, .26)], "steel", 8, 2.4, lo=.8)
    drape(h, [(1.95, 2.4, .9, .86), (2.35, 2.36, .9, .84), (2.72, 2.24, .74, .68)], [(-.62, .62)] * 3, 4, .1, "steel_d")
    face_eyes(h, .77, 2.3, 2.5, .33, "gold", "shb_d", .72, .22)
    for s in (-1, 1):
        nose = [(s * .44, 2.05, 3.0), (s * .6, 2.55, 3.4), (s * .56, 3.2, 3.95)]
        horn(h, nose, .27, lambda c, no, k, i: "gold" if k else "ivory", 6)
        ell(h, (s * .38, 3.08, 2.3), (.08, .08, .06), "black", 5, 3, (s, 0, .3))
    horn(h, [(0, 2.85, 2.6), (0, 3.05, 3.0), (0, 3.3, 3.2)], .23, lambda c, no, k, i: "gold" if k else "ivory", 6)
    j = Part("Jaw", (0, 1.8, 1.85))
    loft(j, [(0, 1.55, 1.82, .58, .34), (0, 2.2, 1.72, .64, .36), (0, 2.75, 1.6, .5, .28), (0, 3.1, 1.6, .24, .17)], lambda c, no, k, i: "tongue" if no.z > .7 else "steel_d" if k == 2 else "ivory", 8, 2.6, hi=.4)
    parts = [b, h, j, t]
    for nme, s, y in (("FL", -1, .8), ("FR", 1, .8), ("BL", -1, -.95), ("BR", 1, -.95)):
        l = Part("Leg" + nme, (s * .85, y, 1.6))
        quad_leg(l, s, .92, y, 1.65, .47, "shb", "gold_l")
        torus(l, (s * .92, y + .02, .42), .5, .12, "steel", 8, 3, Z, .53, .16)
        shield(l, (s * 1.46, y, 1.3), .42, .46, (s, 0, .1), "shb_l", "steel", 6, .14, .14)
        ell(l, (s * 1.66, y, 1.32), (.12, .12, .12), "gold", 5, 3, (s, 0, 0))
        parts.append(l)
    return parts, 6


def sunset_stego():
    """The sun setting on its back: disc, rays, and a dusk gradient down the body."""
    def dusk(c, n, k=0, i=0):
        z = c.z + .12 * ((k * 5 + i * 3) % 3 - 1)
        return "sun_v" if z < .95 else "sun_m" if z < 1.55 else "sun_r" if z < 2.35 else "sun_o"

    def S(c, n, k, i):
        return "sun_l" if n.z < -.5 and c.z > .9 else dusk(c, n, k, i)
    b = Part("Body", (0, -.15, 1.75))
    loft(b, [(0, -1.75, 1.75, .5, .5), (0, -1.25, 1.85, .92, .92), (0, -.4, 1.95, 1.1, 1.1), (0, .45, 1.9, 1.04, 1.02), (0, 1.15, 1.85, .76, .76), (0, 1.6, 2.0, .54, .54)], S, 11, 2.3)
    c = V((0, -.3, 2.95))
    ell(b, c, (1.02, 1.02, .34), lambda ce, n, k, i: "sun_l" if k in (0, 3) else "sun_y", 14, 4, X)
    for i in range(9):
        a = PI * (i / 8 * 1.12 - .06)
        d = V((0, math.cos(a), math.sin(a)))
        big = i % 2 == 0
        for col, l0, l1, w, th in ((("sun_r", "sun_m")[not big], .85, 2.35 if big else 1.85, .34, .13), ("sun_y" if big else "sun_o", .8, 1.95 if big else 1.55, .22, .2)):
            bit(b, c + d * l0, c + d * l1, w, col, X, th, .22)
    for i, (y, z, l) in enumerate(((1.25, 2.55, .75), (.98, 2.72, .85))):
        for s in (-1, 1):
            bit(b, (s * .14, y, z - .15), (s * .5, y + .12, z + l), .24, "sun_o" if i else "sun_y", X, .1, .35)
    t = Part("Tail", (0, -1.5, 1.75))
    loft(t, [(0, -1.2, 1.75, .7, .68), (0, -1.9, 1.62, .5, .47), (0, -2.6, 1.62, .33, .31), (0, -3.2, 1.8, .2, .2)], S, 9)
    for i, (y, z, l) in enumerate(((-1.6, 2.2, .85), (-2.1, 1.98, .7), (-2.6, 1.86, .55))):
        for s in (-1, 1):
            bit(t, (s * .08, y, z - .12), (s * .36, y - .3, z + l), .22, ("sun_y", "sun_o", "sun_r")[i], X, .09, .35)
    e = V((0, -3.3, 1.86))
    ell(t, e, (.3, .3, .3), "sun_y", 7, 4)
    for i in range(8):
        a = 2 * PI * i / 8
        d = V((math.cos(a), -.25, math.sin(a))).normalized()
        horn(t, [e + d * .2, e + d * (.85 if i % 2 == 0 else .6)], .13, "sun_o" if i % 2 == 0 else "sun_r", 4)
    h = Part("Head", (0, 1.5, 2.05))
    loft(h, [(0, 1.35, 2.3, .5, .5), (0, 1.75, 2.42, .8, .78), (0, 2.4, 2.4, .8, .72), (0, 3.0, 2.22, .58, .48), (0, 3.4, 2.15, .42, .34)],
         lambda ce, n, k, i: "mouth" if n.z < -.75 else "sun_o" if n.z > .7 else "sun_r", 10, 2.5, lo=.62)
    face_eyes(h, .62, 2.35, 2.66, .36, "purple", "sun_m", .92, .1)
    nostrils(h, .18, 3.4, 2.38)
    for i in range(7):  # half-sun tiara
        a = PI * (i / 6)
        d = V((math.cos(a), -.25, math.sin(a) * 1.05 + .12)).normalized()
        o = V((0, 1.72, 2.85))
        bit(h, o + d * .3, o + d * (1.15 if i % 2 else .9), .17, "sun_y" if i % 2 else "sun_o", Y, .08, .4)
    ell(h, (0, 1.76, 3.02), (.36, .36, .16), "sun_l", 8, 3, Y)
    j = Part("Jaw", (0, 1.8, 1.98))
    loft(j, [(0, 1.6, 1.94, .5, .28), (0, 2.3, 1.88, .58, .31), (0, 2.95, 1.8, .42, .23), (0, 3.3, 1.8, .28, .16)], jawskin("sun_l"), 8, 2.6, hi=.4)
    parts = [b, h, j, t]
    for nme, s, y, z in (("FL", -1, .9, 1.35), ("FR", 1, .9, 1.35), ("BL", -1, -.95, 1.5), ("BR", 1, -.95, 1.5)):
        l = Part("Leg" + nme, (s * .72, y, z))
        quad_leg(l, s, .8, y, z + .05, .4, dusk, "sun_y")
        parts.append(l)
    return parts, 6


def sky_ptero():
    """Bird-like flier on cloud puffs with layered feather wings."""
    S = skin("sky", "cloud", "sky_d", -.3)
    P = lambda c, n, k, i: "cloud_s" if n.z < -.15 else "cloud"

    def puffs(p, lst, rings=3):
        for x, y, z, r in lst:
            ell(p, (x, y, z), (r, r, r * .85), P, 6, rings)
    b = Part("Body", (0, 0, 1.95))
    loft(b, [(0, -1.0, 1.6, .38, .38), (0, -.55, 1.75, .7, .68), (0, .05, 1.95, .84, .84), (0, .5, 2.35, .66, .68), (0, .7, 2.9, .44, .46)], S, 10)
    puffs(b, [(math.sin(a) * .52, .68 + math.cos(a) * .42, 2.72 + .1 * (i % 2), .36 if i % 2 else .3) for i, a in enumerate([2 * PI * q / 7 for q in range(7)])], 4)
    t = Part("Tail", (0, -.85, 1.65))
    loft(t, [(0, -.6, 1.7, .42, .4), (0, -1.15, 1.6, .26, .24), (0, -1.6, 1.62, .16, .16)], S, 7)
    for i, (x, c) in enumerate(((-.62, "sky_o"), (-.31, "yellow"), (0, "cloud"), (.31, "sky_l"), (.62, "sky_d"))):
        leaf(t, (x * .2, -1.45, 1.62), (x * 1.25, -2.85 - .25 * (2 - abs(i - 2)), 1.75 + .1 * (2 - abs(i - 2))), .21, c, .06)
    puffs(t, [(0, -1.5, 1.72, .32), (.24, -1.38, 1.6, .22), (-.24, -1.38, 1.6, .22)])
    h = Part("Head", (0, .72, 2.95))
    loft(h, [(0, .35, 3.4, .45, .46), (0, .72, 3.5, .78, .78), (0, 1.25, 3.46, .78, .74), (0, 1.65, 3.3, .52, .48)], skull("sky", "sky"), 10, 2.4, lo=.62)
    loft(h, [(0, 1.5, 3.28, .46, .42), (0, 2.05, 3.2, .32, .3), (0, 2.6, 3.02, .18, .18), (0, 2.9, 2.75, .06, .08)], lambda c, n, k, i: "mouth" if n.z < -.75 else "sky_o" if k < 2 else "orange_d", 8, 2.4, lo=.5)
    face_eyes(h, .6, 1.2, 3.66, .36, "sky_d", "sky_d", 1.0, .05)
    for i, (x, l, dz, c) in enumerate(((0, 1.7, .95, "sky_o"), (-.18, 1.45, .55, "yellow"), (.18, 1.45, .55, "yellow"), (0, 1.25, .25, "sky_d"))):
        a = V((x, .85, 4.1 - .08 * i))
        leaf(h, a, a + V((x * 1.5, -l, dz)), .24, c, .07, X, .16)
    puffs(h, [(0, .95, 4.2, .28), (.26, .8, 4.08, .22), (-.26, .8, 4.08, .22)])
    j = Part("Jaw", (0, .95, 3.1))
    loft(j, [(0, .8, 3.06, .44, .24), (0, 1.35, 2.96, .44, .25), (0, 1.95, 2.84, .26, .16), (0, 2.4, 2.74, .1, .08)], lambda c, n, k, i: "tongue" if n.z > .7 else "orange_l", 8, 2.5, hi=.35)
    parts = [b, h, j, t]
    for n, s in SIDES:
        w = Part("Wing" + n, (s * .55, .3, 2.25))

        def W(x, y, dz=0.0):
            return V((s * x, y, 2.2 + .42 * x - .035 * x * x + dz))
        up = V((-s * .32, 0, 1))
        loft(w, [(*W(.35, .35), .27, .26), (*W(1.15, .72), .24, .22), (*W(2.1, .78), .2, .18), (*W(3.0, .42), .1, .1)], "sky", 7, ref=Y)
        for i in range(7):  # long flight feathers, fanning outwards
            f = i / 6
            a = W(.55 + 2.35 * f, .55 - .08 * f)
            e = W(.55 + 3.75 * f, -1.35 - .25 * math.sin(PI * f) + 1.05 * f * f, -.05)
            leaf(w, a, e, .27, "sky_d" if i % 2 else "sky", .05, X if i < 5 else Y)
        for i in range(5):  # white coverts on top
            f = i / 4
            a = W(.6 + 2.0 * f, .62, .12)
            leaf(w, a, W(.62 + 2.75 * f, -.42 + .28 * f, .14), .25, "cloud" if i % 2 else "sky_l", .05, X)
        puffs(w, [(s * .62, .42, 2.62, .3), (s * 2.1, .82, 3.0, .24)])
        l = Part("Leg" + n, (s * .4, -.2, 1.5))
        x = s * .42
        loft(l, [(x, -.2, 1.65, .26, .3), (x, -.12, 1.15, .28, .32), (x, -.2, .55, .15, .16), (x, -.15, .2, .15, .16)], "sky", 6)
        for i in (-1, 0, 1):
            horn(l, [(x + i * .08, -.12, .14), (x + i * .24, .25, .1), (x + i * .3, .52, .02)], .13, "sky_o", 5)
        puffs(l, [(x + s * .1, -.1, .72, .25), (x - s * .12, -.22, .66, .22), (x, .06, .64, .22)])
        parts += [w, l]
    return parts, 6


# --------------------------------------------------------------- Epic
def river_spino():
    """Low river hunter: the sail is a breaking wave, the tail a paddle."""
    S = skin("riv", "riv_l", "riv_d")
    W = lambda c, n, k, i: "riv_d" if c.z < 3.05 else "wave" if c.z < 4.3 else "wave_l"
    b = Part("Body", (0, -.1, 2.05))
    loft(b, [(0, -1.35, 2.1, .5, .48), (0, -.75, 2.1, .84, .8), (0, .1, 2.1, .98, .92), (0, .85, 2.2, .84, .8), (0, 1.35, 2.5, .58, .56), (0, 1.65, 2.85, .46, .46)], S, 10)
    ys = [-1.4, -1.0, -.55, -.1, .35, .75, 1.05]
    bz = [2.4, 2.7, 2.8, 2.88, 2.86, 2.82, 2.75]
    ty = [-1.75, -1.35, -.8, -.15, .5, 1.05, 1.4]
    tz = [2.75, 3.4, 4.2, 5.0, 5.55, 5.45, 4.95]
    mid = [((a + c) / 2 - .12, (d + e) / 2) for a, c, d, e in zip(ys, ty, bz, tz)]
    fin(b, [(0, y, z - .12) for y, z in zip(ys, bz)], [(0, y, z) for y, z in mid], .34, W)
    fin(b, [(0, y, z - .02) for y, z in mid], [(0, y, z) for y, z in zip(ty, tz)], .24, W)
    # the crest curls over towards the head
    spiral(b, (0, 1.05, 4.92), .74, .14, PI * .62, -1.25, .24, lambda c, n, k, i: "foam" if k > 1 else "wave_l", 6, 10, wx=.3, end=.6)
    for i, (y, z, r) in enumerate(((-1.62, 2.95, .17), (-1.28, 3.45, .21), (-.92, 4.0, .24), (-.5, 4.55, .28), (0, 5.12, .31), (.45, 5.55, .35), (.95, 5.72, .33))):
        ell(b, (.05 * (-1) ** i, y, z), (r, r, r * .85), "foam", 6, 4)
    for i in range(1, 6):
        a, m, e = V((0, ys[i], bz[i] - .15)), V((0, *mid[i])), V((0, ty[i], tz[i]))
        horn(b, [a, m, m.lerp(e, .72)], .21, "coral", 5)
    t = Part("Tail", (0, -1.15, 2.1))
    loft(t, [(0, -.9, 2.1, .62, .58), (0, -1.7, 1.98, .46, .46), (0, -2.5, 1.95, .3, .33), (0, -3.3, 2.1, .17, .2), (0, -3.9, 2.3, .08, .09)], S, 8)
    F = lambda c, n, k, i: "coral" if k % 2 else "wave"
    fin(t, [(0, -1.7, 2.3), (0, -2.3, 2.15), (0, -2.9, 2.15), (0, -3.45, 2.2), (0, -3.95, 2.3)], [(0, -1.95, 2.6), (0, -2.65, 3.0), (0, -3.3, 3.15), (0, -3.95, 3.1), (0, -4.45, 2.75)], .16, F)
    fin(t, [(0, -2.2, 1.75), (0, -2.8, 1.8), (0, -3.4, 2.0), (0, -3.95, 2.25)], [(0, -2.45, 1.5), (0, -3.1, 1.2), (0, -3.75, 1.35), (0, -4.35, 1.9)], .16, F)
    # lily pad and bloom riding on the tail root
    pad = V((0, -1.35, 2.66))
    fan(t, pad, [pad + V((.52 * math.cos(a), .52 * math.sin(a), .05)) for a in [PI * (.62 + 1.76 * i / 8) for i in range(9)]], .09, lambda c, n, k, i: "lily_d" if k % 3 == 0 else "lily")
    flower(t, pad + V((.0, -.1, .06)), Z, .44, "pink_l", "yellow", 7, .75)
    h = Part("Head", (0, 1.6, 2.8))
    loft(h, [(0, 1.1, 3.15, .48, .44), (0, 1.5, 3.22, .78, .7), (0, 2.05, 3.16, .78, .64), (0, 2.6, 2.98, .5, .38), (0, 3.3, 2.92, .38, .28), (0, 3.75, 2.93, .46, .34), (0, 4.05, 2.9, .34, .25)], skull("riv", "riv_d"), 10, 2.5, lo=.5)
    face_eyes(h, .54, 1.95, 3.52, .33, "yellow", "riv_d", .66, .32, (.84, .42, .3))
    nostrils(h, .2, 3.86, 3.2, .08)
    fin(h, [(0, 1.25, 3.75), (0, 1.7, 3.8), (0, 2.3, 3.6)], [(0, .75, 4.25), (0, 1.4, 4.3), (0, 2.2, 3.85)], .2, F)
    for s in (-1, 1):  # ear fins
        r = V((s * .66, 1.45, 3.25))
        fan(h, r, [r + V((s * x, y, z)) for x, y, z in ((.25, -.1, .75), (.72, -.42, .72), (.66, -.5, .3), (.98, -.72, .1), (.62, -.55, -.12), (.6, -.6, -.45))], .1,
            lambda c, n, k, i: "coral" if k % 2 else "coral_d", (s * .3, 1, .1))
        ell(h, (s * .66, 2.4, 2.98), (.08, .08, .05), "riv_l", 5, 2, (s, .2, 0))
    teeth(h, .34, 2.7, 3.9, 2.8, 5, .19, .07, True, -.04)
    j = Part("Jaw", (0, 1.8, 2.85))
    loft(j, [(0, 1.5, 2.82, .52, .28), (0, 2.1, 2.7, .54, .3), (0, 2.9, 2.55, .34, .22), (0, 3.55, 2.5, .36, .2), (0, 3.9, 2.5, .24, .15)], jawskin("riv_l"), 8, 2.6, hi=.3)
    teeth(j, .27, 3.0, 3.7, 2.55, 3, .15, .06, False)
    parts = [b, h, j, t]
    for n, s in SIDES:
        a = Part("Arm" + n, (s * .74, .95, 2.25))
        arm(a, s, (.8, .95, 2.25), 1.15, "riv", "foam")
        o = V((s * 1.0, 1.05, 1.95))
        fan(a, o, [o + V((s * x, y, z)) for x, y, z in ((.1, -.05, .35), (.35, -.55, .35), (.22, -.45, .05), (.32, -.7, -.15), (.1, -.35, -.35))], .09, lambda c, no, k, i: "coral" if k % 2 else "wave", (s, .4, 0))
        l = Part("Leg" + n, (s * .72, -.2, 1.95))
        biped_leg(l, s, .78, -.2, 1.85, .95, "riv", "riv_d", "foam")
        x = s * .78
        fan(l, (x, .1, .12), [(x - .42, .75, .06), (x - .18, .62, .07), (x, .84, .06), (x + .18, .62, .07), (x + .42, .75, .06)], .08, "coral")
        o = V((x, -.55, .85))
        fan(l, o + Y * .2, [o + V((0, 0, .4)), o + V((0, -.5, .5)), o + V((0, -.32, .1)), o + V((0, -.42, -.2))], .1, "coral", X)
        parts += [a, l]
    return parts, 6


def tyrant_rex():
    """Scarred old king: crown, cape, iron plate and spikes."""
    S = skin("tyr", "tyr_l", "tyr_d", -.42)
    gold = lambda c, n, k, i: "gold_l" if n.z > .5 else "gold"
    b = Part("Body", (0, -.2, 3.2))
    loft(b, [(0, -1.7, 3.25, .8, .8), (0, -1.0, 3.25, 1.35, 1.3), (0, 0, 3.35, 1.58, 1.55), (0, 1.0, 3.75, 1.5, 1.5), (0, 1.55, 4.4, 1.15, 1.2), (0, 1.7, 5.0, .95, .95)], S, 10)
    # ragged cape over the back
    drape(b, [(-2.35, 3.2, 1.02, 1.0), (-1.75, 3.3, 1.22, 1.15), (-1.0, 3.35, 1.52, 1.42), (-.2, 3.5, 1.72, 1.62), (.55, 3.85, 1.68, 1.68)],
          [(-1.0, 1.25), (-1.65, 1.35), (-1.3, 1.75), (-1.75, 1.4), (-1.35, 1.5)], 6, .12, lambda c, n, k, i: "cape_d" if i % 2 else "cape")
    for i, (y, z, k) in enumerate(((.35, 5.42, 1.05), (-.45, 5.05, 1.1), (-1.2, 4.68, 1.0))):
        horn(b, [(0, y, z - .25), (0, y - .25 * k, z + .45 * k), (0, y - .62 * k, z + .95 * k)], .34 * k, lambda c, n, q, r: "iron_l" if q else "iron", 5)
    # spiked iron collar with a ruby
    nv = V((0, .52, .86)).normalized()
    cc = V((0, 1.5, 4.62))
    torus(b, cc, 1.12, .24, lambda c, n, k, i: "gold" if i % 4 == 1 else "iron", 12, 4, nv, 1.12)
    q = nv.to_track_quat("Z", "Y")
    for i in range(8):
        a = 2 * PI * (i + .5) / 8
        d = q @ V((math.cos(a), math.sin(a), .1))
        horn(b, [cc + d * 1.22, cc + d * 1.78], .19, "iron_l", 4)
    fr = cc + q @ V((0, 1.3, 0))
    if fr.y < cc.y:
        fr = cc + q @ V((0, -1.3, 0))
    ell(b, fr + V((0, .12, -.02)), (.26, .26, .18), "ruby", 6, 3, (0, 1, -.3))
    t = Part("Tail", (0, -1.5, 3.25))
    loft(t, [(0, -1.1, 3.25, 1.05, 1.0), (0, -2.1, 3.15, .86, .82), (0, -3.1, 3.2, .62, .58), (0, -4.0, 3.45, .42, .4), (0, -4.6, 3.75, .3, .3)], S, 9)
    for y, z, r in ((-2.75, 3.18, .74), (-3.65, 3.35, .55)):
        torus(t, (0, y, z), r - .04, .17, "iron", 8, 3, (0, -1, .15))
        for a in (-1.1, 0, 1.1):
            d = V((math.sin(a), 0, math.cos(a)))
            horn(t, [V((0, y, z)) + d * (r - .02), V((0, y - .15, z)) + d * (r + .5)], .17, "gold", 4)
    m = V((0, -4.75, 3.85))  # war-mace tip
    ell(t, m, (.54, .54, .58), "iron", 7, 4, (0, -.85, .5))
    for d in ((1, -.1, 0), (-1, -.1, 0), (.1, 0, 1), (0, -.4, -1), (0, -1, .5), (.7, -.7, .6), (-.7, -.7, .6)):
        d = V(d).normalized()
        horn(t, [m + d * .4, m + d * 1.02], .2, "iron_l", 4)
    h = Part("Head", (0, 1.65, 4.9))
    loft(h, [(0, .75, 5.75, .85, .9), (0, 1.3, 5.85, 1.42, 1.42), (0, 2.25, 5.75, 1.48, 1.36), (0, 3.05, 5.5, 1.2, 1.02), (0, 4.0, 5.4, 1.08, .86), (0, 4.5, 5.32, .82, .62)], lambda c, n, k, i: "mouth" if n.z < -.75 else "tyr_d" if n.z > .8 or (k in (1, 3) and n.z > -.1) else "tyr", 11, 2.7, lo=.5)
    for s in (-1, 1):
        eye(h, (s * 1.14, 2.4, 6.15), (s * .88, .47, .12), .5, "ruby")
        lid(h, (s * 1.14, 2.4, 6.15), (s * .88, .47, .12), .52, "tyr_d", .6, .5, 6)
    nostrils(h, .38, 4.46, 5.8, .13)
    for s in (-1, 1):
        horn(h, [(s * 1.0, 2.75, 6.62), (s * 1.3, 2.6, 7.1), (s * 1.28, 2.95, 7.5)], .3, "tyr_l", 5)
        horn(h, [(s * 1.32, 1.4, 5.5), (s * 1.85, 1.0, 5.45), (s * 2.1, .5, 5.7)], .3, "tyr_l", 5)
    # scars: three claw marks through one eye, one on the snout
    for i in range(3):
        bit(h, (1.33 - .04 * i, 2.98 + .22 * i, 6.3 - .14 * i), (1.28 - .02 * i, 2.72 + .26 * i, 5.12), .08, "scar", X, .1, .5)
    bit(h, (-.75, 3.7, 6.18), (.35, 3.95, 6.2), .1, "scar", Z, .1, .5)
    for y, z, k in ((3.75, 6.28, .75), (3.2, 6.5, .9)):
        horn(h, [(0, y, z - .15), (0, y - .2 * k, z + .45 * k)], .26 * k, "tyr_l", 4)
    cr, cn = V((0, 1.5, 7.28)), V((0, -.12, 1)).normalized()  # crown
    q = cn.to_track_quat("Z", "Y")
    torus(h, cr, .92, .2, gold, 12, 3, cn, .92, .3)
    ell(h, cr - cn * .05, (.86, .86, .46), "cape", 8, 3, cn)
    for i in range(7):
        a = PI / 2 + 2 * PI * i / 7
        d = q @ V((math.cos(a), math.sin(a), 0))
        big = 1.25 if i == 0 else 1.0
        o = cr + d * .95 + cn * .1
        horn(h, [o, o + cn * .55 * big + d * .1, o + cn * .98 * big + d * .24], .27, gold, 4, .8)
        ell(h, o + cn * 1.0 * big + d * .24, (.15, .15, .17), "ruby" if i % 2 else "cyan", 4, 2)
        ell(h, cr + d * 1.1, (.17, .17, .14), "cyan" if i % 2 else "ruby", 4, 2, d)
    teeth(h, 1.02, 2.95, 4.25, 5.06, 5, .36, .15, True, .3)
    for x in (-.3, .3):
        horn(h, [(x, 4.45, 5.14), (x, 4.47, 4.7)], .13, "white", 4)
    j = Part("Jaw", (0, 1.95, 5.05))
    loft(j, [(0, 1.4, 4.92, 1.02, .52), (0, 2.5, 4.68, 1.14, .62), (0, 3.5, 4.4, .96, .54), (0, 4.2, 4.28, .66, .4)], jawskin("tyr_l"), 9, 2.7, hi=.3)
    teeth(j, .84, 3.05, 4.0, 4.5, 3, .28, .13, False, .2)
    horn(j, [(0, 4.1, 4.05), (0, 4.5, 3.8), (0, 4.75, 3.95)], .2, "iron_l", 5)
    parts = [b, h, j, t]
    for n, s in SIDES:
        a = Part("Arm" + n, (s * 1.3, 1.3, 3.85))
        arm(a, s, (1.42, 1.3, 3.85), 1.2, "tyr", "tyr_l", 2)
        shield(a, (s * 1.62, 1.25, 4.05), .62, .66, (s, .1, .45), "iron_l", "gold", 8, .18, .24)  # pauldron
        d = V((s, .1, .55)).normalized()
        horn(a, [V((s * 1.68, 1.25, 4.1)), V((s * 1.68, 1.25, 4.1)) + d * .85], .22, "gold_l", 5)
        l = Part("Leg" + n, (s * 1.15, -.25, 3.0))
        biped_leg(l, s, 1.2, -.25, 2.9, 1.55, "tyr", "tyr_d", "tyr_l")
        torus(l, (s * 1.2, -.42, .95), .5, .16, "gold", 8, 3, Z, .52)
        loft(l, [(s * 1.2, .74, 1.95, .36, .12), (s * 1.2, .52, 1.42, .5, .2), (s * 1.2, .14, .82, .42, .16)], "iron", 6, 2.4)
        horn(l, [(s * 1.2, .6, 1.6), (s * 1.2, 1.3, 1.98)], .22, "gold", 4)
        parts += [a, l]
    return parts, 9


SPECIES = [("PebbleRaptor", pebble_raptor), ("MossTrike", moss_trike), ("AmberRaptor", amber_raptor), ("FernStego", fern_stego),
           ("SwiftRaptor", swift_raptor), ("ShieldTrike", shield_trike), ("SunsetStego", sunset_stego), ("SkyPtero", sky_ptero),
           ("RiverSpino", river_spino), ("TyrantRex", tyrant_rex)]
MAX_TRIS = 2800


def main():
    args = B.ARGS
    only = args[args.index("--only") + 1].split(",") if "--only" in args else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(B.OUT, exist_ok=True)
    mat = B.make_material()
    made, over = [], []
    for sid, fn in SPECIES:
        if only and sid not in only:
            continue
        name = "Dino_" + sid
        parts, length = fn()
        objs = B.realise(parts, mat, length)
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        for o in objs:
            o.parent = root
        assert root.name == name and [o.name for o in objs] == [p.name for p in parts], [o.name for o in objs]
        total = sum(B.tris(o) for o in objs)
        pts = [o.location + v.co for o in objs for v in o.data.vertices]
        dims = [max(q[a] for q in pts) - min(q[a] for q in pts) for a in range(3)]
        print(f"BUILT {name} tris={total} size={[round(d, 2) for d in dims]} parts={[(o.name, B.tris(o)) for o in objs]}")
        if total > MAX_TRIS:
            over.append((name, total))
        elif B.EXPORT:
            B.export(name, [root] + objs)
        for o in objs:  # free the exact names for the next model
            o.name = o.data.name = name + "." + o.name
        made.append((re.sub(r"(?<=[a-z])(?=[A-Z])", " ", sid), root, dims))
    cam = B.setup_render(1600, 1300)
    R = [m[1] for m in made]
    if not only:
        B.sheet(made, cam, os.path.join(B.OUT, "preview_species_a.png"), 40,
                [(R[:4], 8.4, 8.2), (R[4:7], .8, 9.5), (R[7:], -10.2, 11)], 1700, 1500, 34)
    if B.INSPECT:
        for tag, yaw in (("front", 40), ("side", 90), ("back", 215)):
            for i in range(0, len(R), 4):
                g = R[i:i + 4]
                rows = [(g[:2], 1.6, 9.5), (g[2:], -6.8, 9.5)] if len(g) > 2 else [(g, -3.2, 10.5)]
                sub = "_".join(only) if only else str(i // 4)
                B.sheet(made, cam, os.path.join(B.INSPECT, f"{tag}_{sub}.png"), yaw, rows, 1500, 1300 if len(g) > 2 else 900, 20, 14, False)
    assert not over, f"over {MAX_TRIS} triangles: {over}"
    print("DONE")


if __name__ == "__main__":
    main()
