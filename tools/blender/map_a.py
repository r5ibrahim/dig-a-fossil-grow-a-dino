"""Builds the dig-zone scenery Map_Zone_1 .. Map_Zone_9 for "Dig a Fossil and Grow a Dino".

Run headless from the project root:
  blender --background --factory-startup --python tools/blender/map_a.py
Args after `--`: zone numbers to build only those (no contact sheet), `noexport`, `sheet` (restitch only).

1 unit = 1 stud, Z up. Blender (x, y, z) becomes game (x, z, -y), as in plot_props.py,
so the hub-facing side of a zone (game +Z) is Blender -Y.
The game pivots a model at its bounding-box centre, so every piece fills exactly 440 x 120 from z = 0.
Meshes: CliffsL/R, LandmarkL/R, Ground, and Glow (every glowing-colour face, handy for Neon).
"""
import math
import os
import sys
import tempfile
from contextlib import contextmanager

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

import plot_props as pp
from plot_props import TAU, polar, rotm

WORK = os.environ.get("MAP_A_TMP") or os.path.join(tempfile.gettempdir(), "map_a")
os.makedirs(WORK, exist_ok=True)
tempfile.tempdir = WORK

HX, HY = 220.0, 60.0
STRIP = 140.0          # solid-looking things stay outside |x| = STRIP
MAX_MESH, MAX_ZONE = 9000, 16000

pp.COLORS.update({
    "g1": "78C850", "g2": "6E5A46", "g3": "3CA050", "g4": "5A3C3C", "g5": "BEE6FF", "g6": "785A6E",
    "g7": "6450AA", "g8": "2D283C", "g9": "F0CD82",
    "clay": "B0713F", "claydk": "84503A", "mesa": "EDA552", "mesadk": "D07C42", "water": "38BDF5",
    "foam": "E4FBFF", "ash": "3E2F3C", "hollow": "6E5AC8", "hot": "FF4FC4", "void": "B24CFF",
    "g2hi": "836C55", "g4hi": "6E4A48", "g6hi": "8C6C82", "g8hi": "3F3560",
})
pp.CNAMES[:] = list(pp.COLORS)
assert len(pp.CNAMES) <= 64

NAMES = ["Amber Meadow", "Tar Pits", "Fern Valley", "Volcano Ridge", "Glacier Cavern", "Meteor Crater",
         "Crystal Hollow", "Obsidian Abyss", "Bone Desert"]
GLOW = [{"amber", "gold"}, {"tarhi"}, {"glow", "gold"}, {"lava", "lavahot"}, {"glow"}, {"hot", "lavahot", "pink"},
        {"glow", "pink", "crystal"}, {"void", "pink", "hot"}, {"amber", "gold", "glow"}]


# ------------------------------------------------------------------ builder
class Map(pp.Build):
    """pp.Build plus nested placement and an optional fixed shade per part."""

    def __init__(self, name):
        super().__init__(name)
        self.bm.faces.layers.int.new("s")
        self.c, self.s = self.bm.faces.layers.int["c"], self.bm.faces.layers.int["s"]
        self.shade = None

    def add(self, verts, faces, color, recalc=True):
        vs = super().add(verts, faces, color, recalc)
        if self.shade is not None:
            for f in {f for v in vs for f in v.link_faces}:
                f[self.s] = self.shade + 1
        return vs

    @contextmanager
    def at(self, pos, scale=1.0, rotz=0.0, tilt=(0, 0)):
        n = len(self.bm.verts)
        yield self
        k = scale if isinstance(scale, tuple) else (scale,) * 3
        m = Matrix.Translation(V(pos)) @ rotm((tilt[0], tilt[1], rotz)).to_4x4() @ Matrix.Diagonal((*k, 1))
        self.bm.verts.ensure_lookup_table()
        for v in self.bm.verts[n:]:
            v.co = m @ v.co

    def blob(self, r, pos, color, sub=2, jit=0.07, flat=0.8):
        self.ico((r, r, r * flat), pos, color, sub, jit)


def finish_zone(num, parts, mat):
    """Turns builders into objects under one empty; glowing colours are moved to the Glow mesh."""
    glow = {pp.CNAMES.index(c) for c in GLOW[num - 1]}
    out = {k: ([], [], []) for k in [*parts, "Glow"]}  # verts, faces, uvs
    for key, b in parts.items():
        bm = b.bm
        for v in bm.verts:
            v.co = V((max(-HX, min(HX, v.co.x)), max(-HY, min(HY, v.co.y)), max(0.0, v.co.z)))
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        maps = {}
        for f in bm.faces:
            if f.calc_area() < 1e-5:
                continue
            if f[b.s]:
                s = f[b.s] - 1
            else:
                nz = f.normal.z
                s = 1.75 + (0.75 if nz > 0.55 else 0) - (1.0 if nz < -0.35 else 0) + b.u(-0.7, 0.7)
            k = f[b.c] * pp.SHADES + max(0, min(pp.SHADES - 1, round(s)))
            cx, cy = (k % pp.GRID + 0.5) / pp.GRID, 1 - (k // pp.GRID + 0.5) / pp.GRID
            dest = "Glow" if f[b.c] in glow else key
            verts, faces, uvs = out[dest]
            idx = maps.setdefault(dest, {})
            face = []
            for v in f.verts:
                if v not in idx:
                    idx[v] = len(verts)
                    verts.append(tuple(v.co))
                face.append(idx[v])
            faces.append(face)
            for j in range(3):
                a = TAU * j / 3
                uvs += [cx + 0.2 / pp.GRID * math.cos(a), cy + 0.2 / pp.GRID * math.sin(a)]
        bm.free()
    root = bpy.data.objects.new("Map_Zone_%d" % num, None)
    bpy.context.scene.collection.objects.link(root)
    for key, (verts, faces, uvs) in out.items():
        if not faces:
            continue
        me = bpy.data.meshes.new(key)
        me.from_pydata(verts, [], faces)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs)
        me.materials.append(mat)
        ob = bpy.data.objects.new(key, me)
        ob.parent = root
        bpy.context.scene.collection.objects.link(ob)
    return root


# ------------------------------------------------------------------ flat ground paint
L_PATCH, L_POOL, L_CORE, L_SHINE, L_DOT, L_CRACK, L_HOT = 0.06, 0.085, 0.11, 0.135, 0.15, 0.17, 0.195


def flat(g, pts, color, z, shade=2):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    g.shade = shade
    g.add([(p[0], p[1], z) for p in pts], [list(range(len(pts)))], color, recalc=False)
    g.shade = None


def disc(g, x, y, r, color, z, shade=2, n=14, jit=0.12, sq=1.0):
    ph = g.u(0, TAU)
    pts = [polar(r * (1 + g.u(-jit, jit)), ph + TAU * j / n) for j in range(n)]
    flat(g, [(x + p.x, y + p.y * sq) for p in pts], color, z, shade)


def pool(g, x, y, r, rim, col, shine, shades=(1, 2, 3), n=16):
    disc(g, x, y, r * 1.18, rim, L_POOL, shades[0], n, 0.07)
    disc(g, x, y, r, col, L_CORE, shades[1], n, 0.07)
    disc(g, x - r * 0.22, y + r * 0.2, r * 0.5, shine, L_SHINE, shades[2], 11, 0.12, 0.7)


def ribbon(g, pts, w, color, z, shade=2, ends=0.12):
    """Tapered flat band along pts, as separate quads so sharp bends stay clean."""
    pts = [V((p[0], p[1])) for p in pts]
    left, right, m = [], [], len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized()
        k = w / 2 * (ends + (1 - ends) * math.sin(math.pi * i / (m - 1)) ** 0.6)
        nrm = V((-d.y, d.x)) * k
        left.append(p + nrm)
        right.append(p - nrm)
    for i in range(m - 1):
        flat(g, [left[i], left[i + 1], right[i + 1], right[i]], color, z, shade)


def zigzag(g, x, y, ang, length, seg=6, wob=0.55):
    pts, p = [(x, y)], V((x, y))
    for i in range(seg):
        a = ang + (wob if i % 2 else -wob) * g.u(0.5, 1.2)
        p = p + V((math.cos(a), math.sin(a))) * length / seg
        pts.append((max(-203, min(203, p.x)), max(-59, min(59, p.y))))
    return pts


def crack(g, x, y, ang, length, w, color, core=None, branches=2, shades=(1, 2)):
    main = zigzag(g, x, y, ang, length, 7)
    lines = [(main, w)]
    for k in range(branches):
        q = main[2 + 2 * k]
        lines.append((zigzag(g, *q, ang + (0.95 if k % 2 else -0.95), length * 0.4, 4), w * 0.6))
    for pts, ww in lines:
        ribbon(g, pts, ww, color, L_CRACK, shades[0])
        if core:
            ribbon(g, pts, ww * 0.5, core, L_HOT, shades[1])


class Spots:
    """Non-overlapping circles that keep off the lane and off the zone edges."""

    def __init__(self, g):
        self.g, self.used = g, []

    def get(self, n, rmin, rmax, xmax=200, gap=2, lane=17, ymax=58):
        out = []
        for _ in range(n * 40):
            if len(out) == n:
                break
            r = self.g.u(rmin, rmax)
            side = 1 if (len(out) % 2) else -1
            x, y = side * self.g.u(lane + r, xmax - r), self.g.u(-ymax + r, ymax - r)
            if all(math.hypot(x - a, y - b) > r + c + gap for a, b, c in self.used):
                self.used.append((x, y, r))
                out.append((x, y, r))
        return out


def base_ground(g, num, lane_col, lane_shade=3, edge=None, edge_shade=1, patches=16):
    """Soft tonal patches and the centre lane, all on the lowest layer."""
    gc = "g%d" % num
    sp = Spots(g)
    for i, (x, y, r) in enumerate(sp.get(patches, 9, 21, xmax=205)):
        light = i // 2 % 2 == 1
        hi = gc + "hi"  # the dark zones have their own light tone; the ramp's would look grey
        disc(g, x, y, r / 1.13, hi if light and hi in pp.COLORS else gc, L_PATCH,
             (2 if hi in pp.COLORS else 3) if light else 1, 13, 0.12)
    ys = [-60 + 10 * i for i in range(13)]
    wob = [0 if abs(y) == 60 else g.u(-1.4, 1.4) for y in ys]
    wob2 = [0 if abs(y) == 60 else g.u(-1.4, 1.4) for y in ys]
    strip = lambda w, z, c, s: flat(g, [(-w + d, y) for d, y in zip(wob, ys)] + [(w + d, y) for d, y in zip(wob2[::-1], ys[::-1])], c, z, s)
    if edge:
        strip(15.2, L_PATCH, edge, edge_shade)
    strip(13.6, L_POOL, lane_col, lane_shade)
    return Spots(g)


def lane_stones(g, color, shade=2, n=9, r=(1.8, 3.2)):
    for i in range(n):
        y = -54 + 108 * i / (n - 1)
        disc(g, (6 if i % 2 else -6) + g.u(-2, 2), y + g.u(-2, 2), g.u(*r), color, L_CORE, shade, 7, 0.14)


def dots(g, spots, count, size, colors, z=L_DOT, shade=2, n=6, spread=1.0):
    for x, y, r in spots:
        for _ in range(count):
            p = polar(r * math.sqrt(g.u(0, 1)) * spread, g.u(0, TAU))
            disc(g, x + p.x, y + p.y, g.u(*size), colors[g.rnd.randrange(len(colors))], z, shade, n, 0.1)


# ------------------------------------------------------------------ cliffs
def wall(b, s, heights, bands, cap, foot=208.5, depth=5.0, jag=1.2, steps=3, sub=2):
    """Terraced cliff along one X edge. bands: colours bottom to top; heights: control values from -Y to +Y."""
    n = (len(heights) - 1) * sub
    rows = []
    for k in range(steps):  # each terrace: steep face, then a small ledge
        rows += [(k / steps, k / steps), ((k + 0.86) / steps, (k + 0.3) / steps)]
    rows.append((1.0, (steps - 0.25) / steps))
    rings = []
    for i in range(n + 1):
        t = i / sub
        a = min(int(t), len(heights) - 2)
        h = heights[a] + (heights[a + 1] - heights[a]) * (t - a) + (b.u(-1, 1) if 0 < i < n else 0)
        y = -HY + 2 * HY * i / n
        yy = y + (b.u(-1.6, 1.6) if 0 < i < n else 0)
        push = b.u(-jag, jag)
        ring = []
        for zt, xt in rows:
            ring.append(V((s * min(218, foot + push + xt * depth + b.u(-0.5, 0.5) * jag), yy,
                           0 if zt == 0 else h * zt + b.u(-0.4, 0.4))))
        ring += [V((s * HX, y, h * 0.93)), V((s * HX, y, 0))]
        rings.append(ring)
    last = len(rows) - 1

    def col(i, j):
        if j >= last:
            return cap if j == last else bands[0]
        if j % 2 and j < last - 1:
            return bands[min(j // 2 + 1, len(bands) - 1)]
        return cap if j == last - 1 else bands[min(j // 2, len(bands) - 1)]

    b.loft(rings, col)
    return lambda y: heights[0] if y <= -HY else heights[-1] if y >= HY else np.interp(
        y, np.linspace(-HY, HY, len(heights)), heights)


def fall(b, s, y, w, h, col, hi, foot=206.0):
    """Liquid pouring over the cliff edge down to the ground."""
    prof = [(215, h + 0.3), (211.5, h + 0.9), (foot + 1.0, h * 0.9), (foot + 0.4, h * 0.5), (foot, 0.0)]
    for dy, ww, th, c, out in ((0, w, 0.9, col, 0), (-w * 0.25, w * 0.16, 0.5, hi, 0.75), (w * 0.2, w * 0.2, 0.5, hi, 0.75)):
        b.tube([(s * (x - out), y + dy, z + out * 0.3) for x, z in prof],
               [(ww * 0.71, th)] * 4 + [(ww * 0.85, th * 1.3)], 4, c, side=(0, 1, 0), phase=TAU / 8)
    for k in range(5):
        r = b.u(1.3, 2.0)
        b.ico((r, r, r * 0.8), (s * (foot - 0.3 + b.u(-0.8, 0.8)), y + (k - 2) * w * 0.25, 0.5), hi, 1, 0.1)


def boulders(b, s, count, size, color, x=(206.5, 210)):
    for i in range(count):
        r = b.u(*size)
        y = -56 + 112 * (i + b.u(0.2, 0.8)) / count
        b.ico((r, r * b.u(0.9, 1.3), r * b.u(0.8, 1.2)), (s * b.u(*x), y, r * 0.35), color, 1, 0.14)


def inward(s, up=1.0, yy=0.0):
    return (-s, yy, up)


FACE = {-1: -112, 1: 112}  # turns a +Y front towards the lane and a little towards the hub


# ------------------------------------------------------------------ zones
def zone1(C, L, g):
    for s in (-1, 1):
        b = C[s]
        h = wall(b, s, [13, 17, 22, 18, 24, 20, 14] if s < 0 else [15, 21, 17, 23, 19, 24, 16],
                 ["claydk", "clay", "clay"], "leaf")
        for i in range(11):  # rounded hedges along the rim and foot
            y = -54 + 10.8 * i
            b.blob(b.u(3.6, 5.6), (s * 213.5, y, h(y) + 0.6), ("leaf", "leafdk", "lime")[i % 3])
        for i in range(7):
            b.blob(b.u(2.4, 3.8), (s * 208.5, -50 + 17 * i + b.u(-3, 3), 1.0), ("leafdk", "leaf")[i % 2])
        for y, r in ((-34, 5.6), (6, 7.0), (43, 5.2)):  # amber trees on the rim
            z = h(y)
            b.tube([(s * 213, y, z - 1), (s * 212.6, y + 0.5, z + 7), (s * 213, y, z + 11)], [1.3, 0.9, 0.7], 6, "wooddk")
            b.blob(r, (s * 213, y, z + 12.5), "amber")
            b.blob(r * 0.62, (s * 211, y - r * 0.7, z + 9.5), "amberdk")
        for y in (-46, -14, 24, 52):  # raw amber in the cliff face
            for k in range(3):
                b.crystal((s * 210.5, y + k * 1.7 - 1.7, 5 + k % 2 * 2), (-s, (k - 1) * 0.5, 0.6), 1.1, 4.6, "amber", "gold", 5)
    b = L[-1]
    with b.at((-172, 4, 0), 1, FACE[-1]):  # the grandfather amber tree
        b.lathe([(25, 0), (20, 2.2), (12, 3.8), (0, 4.4)], 16, "leaf", jit=0.07)
        b.tube([(0, 0, 2), (0.6, 0, 9), (-1.2, 0.4, 18), (0.8, 0, 28)], [6.6, 4.2, 3.4, 2.6], 9, "wooddk")
        for k in range(6):
            a = TAU * k / 6 + 0.3
            b.tube([polar(2, a, 9), polar(6.5, a, 5), polar(12.5, a, 2.2)], [2.2, 1.7, 0.4], 6, "wooddk")
        tips = [(13, 2, 27, 8.6), (-13, 3, 25, 8.4), (2, -12, 28, 8.2), (1, 11, 30, 8.0), (0, 0, 36, 11.5)]
        for i, (x, y, z, r) in enumerate(tips):
            b.tube([(0, 0, 16), (x * 0.5, y * 0.5, 21), (x, y, z)], [2.0, 1.6, 1.0], 6, "wooddk")
            b.blob(r, (x, y, z), ("amber", "gold", "amberdk", "amber", "amber")[i], 2, 0.08, 0.76)
        for a in (0.3, 1.2, 1.9, 2.8, 4.0, 5.2):  # hanging sap lanterns
            x, y, _ = polar(12.5, a)
            b.tube([(x, y, 14.5), (x, y, 23)], [0.18, 0.18], 4, "wooddk")
            b.lathe([(0, -2.2), (1.5, -0.6), (1.2, 0.9), (0, 2.4)], 7, "gold", (x, y, 13.5))
        pp.flower(b, (9, 14, 4.4), 2.4, "pink", (-18, 0, 0))
        pp.flower(b, (-8, 15, 4.2), 2.0, "white", (-18, 0, 0))
    b = L[1]
    with b.at((172, 6, 0), 1, FACE[1]):  # amber monolith with a fossil shell
        b.lathe([(26, 0), (21, 2.6), (13, 4.6), (0, 5.4)], 16, "leaf", jit=0.07)
        b.crystal((0, -2, 3), (0.05, 0, 1), 8.0, 33, "amber", "gold", 7, 0.72, 0.9)
        for x, y, d, r, h in ((9, 0, (0.45, 0, 1), 4.2, 20), (-9, 1, (-0.4, 0.1, 1), 4.6, 23), (4, -9, (0.2, -0.5, 1), 4, 19),
                              (-13, 5, (-0.8, 0.4, 1), 2.6, 12), (13, 6, (0.7, 0.5, 1), 2.6, 11)):
            b.crystal((x, y, 3), d, r, h, "amberdk" if r > 4 else "amber", "gold", 6)
        pts, rad = [], []
        for i in range(27):
            t = i / 26
            r = 5.0 * 0.14 ** t
            pts.append((r * math.cos(-0.6 - 13 * t), 7.0, 14 + r * math.sin(-0.6 - 13 * t)))
            rad.append(2.0 * 0.16 ** t)
        b.tube(pts, rad, 6, lambda i, j: "bonedk" if i % 2 else "bone")
        for x, y, c in ((15, 13, "pink"), (-15, 13, "white"), (0, 19, "pink")):
            b.blob(3.4, (x, y, 3), "leafdk", 2)
            pp.flower(b, (x, y + 1.6, 5.8), 2.2, c, (-28, 0, 0))
    sp = base_ground(g, 1, "sand", 2, "clay", 2)
    lane_stones(g, "cream", 1)
    for x, y, r in sp.get(6, 6, 10, 135):
        pool(g, x, y, r / 1.2, "clay", "amber", "gold", (2, 2, 3))
    dots(g, sp.get(16, 3.5, 6, 200), 6, (0.6, 1.0), ["white", "pink", "star"], n=5)
    dots(g, sp.get(8, 3, 5, 200), 3, (1.2, 2.0), ["lime"], shade=2, n=6)


def zone2(C, L, g):
    for s in (-1, 1):
        b = C[s]
        h = wall(b, s, [16, 24, 18, 27, 21, 28, 17] if s < 0 else [18, 27, 22, 17, 28, 21, 18],
                 ["claydk", "g2", "clay", "g2"], "bonedk", steps=4, depth=6)
        for y in (-47, -19, 15, 45):  # tar running over the rim
            b.shade = 1
            fall(b, s, y + b.u(-3, 3), b.u(4, 7), h(y) * 0.97, "tar", "tarhi")
            b.shade = None
        for y, a in ((-33, 0.4), (1, -0.5), (31, 0.3)):  # huge bones poking out of the face
            p, q = V((s * 213, y, 9)), V((s * 200.5, y + a * 9, 14))
            b.tube([p, (p + q) / 2, q], [1.5, 1.15, 1.35], 7, "bone")
            for k in (-1, 1):
                b.ico(1.8, q + V((0, k * 1.3, 0.2)), "bone", 1)
        for y in (-55, -26, 8, 24, 38, 56):  # dead stumps on the rim
            z = h(y)
            b.tube([(s * 214, y, z - 1), (s * 213.6, y, z + 6), (s * 212, y + 1.5, z + 10)], [1.1, 0.8, 0.1], 5, "wooddk")
            b.tube([(s * 213.7, y, z + 4), (s * 213.5, y - 3, z + 8)], [0.6, 0.08], 4, "wooddk")
        boulders(b, s, 8, (1.6, 3.2), "clay")
    b = L[-1]
    with b.at((-172, 2, 0), 1, 0):  # long-neck skeleton sinking in a tar lake
        b.lathe([(29, 0), (27, 0.9), (24, 1.1), (0, 1.1)], 18, lambda i, j: "claydk" if i == 0 else "tar", jit=0.06, squash=(1, 1.15))
        with b.at((0, 6, -5), 3.6, 180):
            pp.Prop_BoneRibs(b)
        neck = [V((0, -10, 13)), V((0, -16, 15)), V((2, -21, 21)), V((7, -23, 28)), V((13, -22, 33)), V((18, -20, 34.5))]
        for i in range(16):
            t = i / 15 * (len(neck) - 1)
            k = min(int(t), len(neck) - 2)
            p = neck[k].lerp(neck[k + 1], t - k)
            r = 1.9 - 0.05 * i
            b.ico((r, r, r), p, "bone" if i % 2 else "bonedk", 1, 0.05)
            b.cone(p + V((0, 0, r * 0.4)), p + V((-0.9, 0.4, r + 1.7)), 0.7, 4, "bone")
        with b.at((21, -20, 29), 1.75, -95):
            pp.Prop_DinoSkull(b)
        for x, y, r in ((13, 10, 3.6), (-13, -6, 4.4), (-10, 20, 3.0), (17, -4, 2.4), (-18, 12, 2.4)):
            b.lathe([(r, 0.9), (r * 0.94, r * 0.5 + 0.9), (r * 0.6, r * 0.9 + 0.9), (0, r * 1.08 + 0.9)], 10,
                    lambda i, j: "tar" if i == 0 else "tarhi", (x, y, 0))
    b = L[1]
    with b.at((172, 4, 0), 1, FACE[1]):  # tar derrick
        b.lathe([(25, 0), (22, 1.6), (0, 2.2)], 15, "claydk", jit=0.07)
        b.box((22, 22, 2), (0, 0, 3), "wood", bevel=0.3)
        lo, hi, zt = 9.5, 2.6, 33
        leg = lambda sx, sy, t: V((sx * (lo + (hi - lo) * t), sy * (lo + (hi - lo) * t), 3 + (zt - 3) * t))
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for c in corners:
            b.tube([leg(*c, 0), leg(*c, 1)], [1.05, 0.8], 5, "wooddk")
        for i in range(4):
            c, d = corners[i], corners[(i + 1) % 4]
            for t0, t1 in ((0.02, 0.36), (0.36, 0.68), (0.68, 0.97)):
                b.tube([leg(*c, t0), leg(*d, t1)], [0.5, 0.5], 4, "wood")
                b.tube([leg(*d, t0), leg(*c, t1)], [0.5, 0.5], 4, "wood")
                b.tube([leg(*c, t1), leg(*d, t1)], [0.6, 0.6], 4, "rope")
        b.box((8, 8, 1.4), (0, 0, 33), "wood", bevel=0.25)
        b.tube([(0, 0, 3), (0, 0, 34), (0, 0, 40)], [1.5, 1.5, 2.4], 7, "tar")
        for k in range(7):
            a = TAU * k / 7
            b.tube([(0, 0, 38), polar(3.6, a, 42.5), polar(7.0, a, 39), polar(8.0, a, 33.5)], [1.7, 1.6, 1.2, 0], 6, "tar")
        b.blob(3.8, (0, 0, 41), "tarhi", 2)
        for x, y in ((14, 11), (17.5, 7), (15.5, 14.8), (-15, 11)):
            b.lathe([(1.9, 0), (2.2, 1.9), (1.9, 3.8), (1.5, 3.8), (0, 3.5)], 9, lambda i, j: "tar" if i > 2 else "red",
                    (x, y, 1.6))
    sp = base_ground(g, 2, "clay", 3, "claydk", 1)
    lane_stones(g, "bonedk", 2)
    for x, y, r in sp.get(9, 7, 12, 138):
        pool(g, x, y, r / 1.2, "claydk", "tar", "tarhi", (0, 1, 2))
    for i, (x, y, r) in enumerate(sp.get(10, 7, 9, 200)):
        crack(g, x - r * 0.8, y, g.u(-0.6, 0.6), r * 1.7, 1.3, "g2", branches=2, shades=(0, 0))
    dots(g, sp.get(12, 3, 5, 200), 4, (0.8, 1.6), ["bonedk", "clay"], n=6)


def temple_step(b, w, z, h, col="stone"):
    b.box((w, w, h), (0, 0, z + h / 2), col, bevel=0.5)


def zone3(C, L, g):
    for s in (-1, 1):
        b = C[s]
        h = wall(b, s, [22, 30, 27, 35, 30, 36, 24] if s < 0 else [24, 35, 30, 27, 36, 29, 23],
                 ["stonedk", "stone", "leafdk", "leaf"], "leaf", steps=4, depth=6)
        fy = 26 if s < 0 else -30
        fall(b, s, fy, 11, h(fy), "water", "foam")
        for i in range(12):
            y = -55 + 10 * i
            if abs(y - fy) > 8:
                b.blob(b.u(3.8, 6), (s * 213.5, y, h(y) + 0.5), ("leaf", "leafdk", "lime")[i % 3])
                r = b.u(2.6, 4)
                b.blob(r, (s * 209.5, y + 3, h(y) * b.u(0.3, 0.7)), ("leafdk", "leaf")[i % 2], 1)
        for i in range(9):  # hanging vines
            y = -52 + 13 * i + b.u(-2, 2)
            if abs(y - fy) > 9:
                z = h(y)
                b.tube([(s * 211, y, z), (s * 206.8, y, z * 0.8), (s * 206.4, y + 0.6, z * b.u(0.25, 0.5))], [0.5, 0.5, 0.35], 4, "lime")
        for y in (-44, 8, 48):
            with b.at((s * 212, y, h(y) - 1), 1.35, s * 90):
                pp.Prop_GiantFern(b)
        pool(g, s * 196, fy, 7, "stone", "water", "foam")
        river = [(s * 193, fy), (s * 165, fy * 1.35), (s * 140, fy * 1.6), (s * 112, fy * 1.75), (s * 84, fy * 1.95)]
        ribbon(g, river, 9, "stone", L_POOL, 1, 0.55)
        ribbon(g, river, 6.4, "water", L_CORE, 2, 0.55)
        ribbon(g, river, 1.6, "foam", L_SHINE, 2, 0.1)
        disc(g, s * 82, fy * 1.92, 7, "stone", L_POOL, 1)
        disc(g, s * 82, fy * 1.92, 5.6, "water", L_CORE)
    b = L[-1]
    with b.at((-172, -10, 0), 1, FACE[-1]):  # jungle giant
        b.lathe([(20, 0), (17, 1.6), (0, 3)], 14, "leafdk", jit=0.08)
        b.tube([(0, 0, 0), (0.6, 0, 10), (-1, 0.6, 22), (0.6, 0, 36)], [6.4, 4.6, 4.0, 3.2], 9, "wood")
        for k in range(6):
            a = TAU * k / 6 + 0.2
            b.tube([polar(2.4, a, 13), polar(6.6, a, 5.5), polar(13, a, 0.5)], [(1.2, 3.2), (1.3, 3.2), (0.8, 0.8)], 4, "wood",
                   side=polar(1, a + math.pi / 2))
        for x, y, z, rx, c in ((13, 3, 27, 9.5, "leafdk"), (-13, 2, 30, 9.5, "leaf"), (1, -11, 32, 9, "leafdk"),
                               (2, 11, 34, 8.5, "lime"), (0, 0, 40, 14, "leaf"), (1, 0, 44, 8.5, "lime")):
            b.tube([(0, 0, 20), (x * 0.5, y * 0.5, z - 5), (x, y, z)], [1.7, 1.4, 1.0], 5, "wood")
            b.ico((rx, rx, rx * 0.42), (x, y, z), c, 2, 0.07)
        for k in range(8):
            a = TAU * k / 8 + 0.2
            x, y, _ = polar(13.5, a)
            z = b.u(14, 20)
            b.tube([(x, y, 30), (x, y, z)], [0.4, 0.35], 4, "lime")
            b.ico((1.1, 1.1, 1.6), (x, y, z - 1), "pink", 1)
        for k, z in enumerate((9, 14, 19)):  # shelf mushrooms
            b.lathe([(0.2, 0), (3.4 - k * 0.5, 0.3), (2.6 - k * 0.4, 1.4), (0, 1.8)], 9, "cap", (3.4 * (-1) ** k, 3.2, z))
    with b.at((-161, 40, 0), 2.1, 20):
        pp.Prop_GiantFern(b)
    b = L[1]
    with b.at((172, 12, 0), 1, FACE[1]):  # overgrown fossil temple
        b.lathe([(27, 0), (25, 1.2), (0, 1.6)], 16, "leafdk", jit=0.06)
        for i, (w, z) in enumerate(((36, 1), (28, 7), (20, 13), (13, 19))):
            temple_step(b, w, z, 6, "stone" if i % 2 == 0 else "stonedk")
            b.box((w + 0.6, w + 0.6, 0.9), (0, 0, z + 5.8), "leaf", bevel=0.3)
        for k in range(12):  # stair up the front
            top = 3 + 2 * k
            b.box((8, 3.2, top), (0, 23.6 - 0.66 * top, top / 2), "cream" if k % 2 else "bonedk")
        for sx in (-1, 1):  # torches
            b.lathe([(1.3, 0), (1.1, 5.5), (1.9, 7), (0, 7.2)], 6, "stonedk", (sx * 7.5, 21, 1))
            b.crystal((sx * 7.5, 21, 7.6), (0, 0, 1), 1.4, 5, "glow", "white", 5)
            b.blob(3.6, (sx * 13, 13, 8.5), "leaf", 1)
            b.blob(3.0, (sx * 9.5, 8.6, 20.5), "lime", 1)
            b.tube([(sx * 12, 14.4, 13), (sx * 12, 14.8, 8), (sx * 12.3, 15, 4)], [0.5, 0.5, 0.3], 4, "lime")
        with b.at((0, 0.5, 25), 2.0, 0):
            pp.Prop_DinoSkull(b)
        for sx in (-1, 1):
            b.ico((0.8, 0.9, 1.0), (sx * 3.9, -0.3, 32.9), "glow", 1)
    with b.at((158, -33, 0), 2.3, 40):
        pp.Prop_GiantFern(b)
    sp = base_ground(g, 3, "g1", 2, "leafdk", 1)
    sp.used += [(s * x, y * s * -1, 9) for s in (-1, 1) for x in (84, 100, 118, 135) for y in (45, 50)]
    lane_stones(g, "stone", 3)
    for x, y, r in sp.get(12, 5, 8, 138):  # giant leaf prints
        a = g.u(0, TAU)
        d = V((math.cos(a), math.sin(a)))
        p = V((x, y)) - d * r
        ribbon(g, [p + d * r * 2 * k / 6 for k in range(7)], r * 1.0, "lime", L_DOT, 2, 0.02)
        ribbon(g, [p + d * r * 2 * k / 3 for k in range(4)], 0.6, "leafdk", L_CRACK, 2, 0.3)
    dots(g, sp.get(14, 3, 5, 200), 5, (0.7, 1.3), ["stone", "lime", "pink"], n=6)


def volcano(b, r, h, streams, n=18):
    def col(i, j):
        if i >= 7:
            return "lavahot"
        if i == 6:
            return "lava"
        return "lava" if i >= streams.get(j, 9) else ("ash" if i % 2 else "basalt")
    b.lathe([(r, 0), (r * 0.86, h * 0.1), (r * 0.66, h * 0.32), (r * 0.51, h * 0.54), (r * 0.40, h * 0.76), (r * 0.34, h * 0.95),
             (r * 0.32, h), (r * 0.22, h * 0.91), (0, h * 0.91)], n, col, jit=0.05)


def hexes(b, x, y, rad, count, hmax, color, top, r=2.6):
    """Cluster of basalt columns, tallest in the middle."""
    for i in range(count):
        p = polar(rad * math.sqrt((i + 0.3) / count), i * 2.39996)
        h = hmax * (1 - 0.75 * p.length / (rad + 1)) * b.u(0.82, 1.1)
        b.lathe([(r, 0), (r, h - 0.5), (r * 0.84, h), (0, h)], 6, lambda k, j: top if k == 2 else color, (x + p.x, y + p.y, 0),
                phase=b.u(0, 0.3))


def zone4(C, L, g):
    for s in (-1, 1):
        b = C[s]
        hs = [20, 34, 24, 38, 27, 40, 22] if s < 0 else [22, 39, 26, 33, 23, 37, 24]
        h = wall(b, s, hs, ["ash", "basalt", "g4", "basalt"], "ash", steps=3, depth=6, jag=1.8)
        for y in (-42, 2, 40):
            fall(b, s, y, b.u(6, 9), h(y) * 0.97, "lava", "lavahot")
            pool(g, s * 199, y, 5.4, "ash", "lava", "lavahot")
        for i in range(13):  # jagged rim teeth
            y = -56 + 9.3 * i
            hh = b.u(8, 14)
            b.crystal((s * 214, y, h(y) - 3), (-s * 0.2, b.u(-0.3, 0.3), 1), b.u(2.2, 3.4), hh, "basalt", "ash", 5, 0.4, 1.1)
        boulders(b, s, 9, (1.8, 3.6), "basalt")
    b = L[-1]
    with b.at((-173, 2, 0), 1, 0):  # the great volcano
        volcano(b, 31, 35, {0: 1, 1: 3, 4: 4, 6: 2, 10: 3, 13: 1, 14: 2, 15: 4, 17: 2})
        for x, y, z, r, c in ((0, 0, 35, 6.4, "lava"), (1.4, 0.6, 39, 4.4, "lavahot"), (0, 0, 42.6, 2.8, "lavahot")):
            b.ico(r, (x, y, z), c, 2, 0.06)
        for k in range(7):  # eruption arcs with flying lava bombs
            a = TAU * k / 7
            b.tube([polar(3, a, 34), polar(8, a, 41), polar(13, a, 40.5), polar(15.5, a, 36)], [2.0, 1.5, 0.9, 0], 5, "lava")
            b.ico(1.5, polar(17, a, 34 - k % 2 * 4), "lavahot", 1, 0.1)
        for k in range(12):
            b.ico(b.u(1.8, 3.4), polar(29, TAU * k / 12, 0.8), "basalt", 1, 0.14)
    b = L[1]
    with b.at((172, 6, 0), 1, 0):  # basalt organ pipes round a second vent
        hexes(b, 6, 6, 17, 34, 40, "basalt", "ash", 3.0)
        hexes(b, -14, 20, 7, 9, 17, "ash", "basalt", 2.6)
        with b.at((-9, -14, 0), 1):
            volcano(b, 17, 17, {1: 2, 2: 4, 6: 1, 9: 3, 12: 1, 13: 3}, 14)
            b.ico(3.6, (0, 0, 17), "lava", 2, 0.06)
            b.ico(2.3, (0.4, 0, 20.5), "lavahot", 1, 0.06)
            for k in range(5):
                b.tube([polar(1.5, TAU * k / 5, 17), polar(4.5, TAU * k / 5, 22), polar(7.5, TAU * k / 5, 19)], [1.2, 0.8, 0], 5, "lavahot")
    sp = base_ground(g, 4, "ash", 2, "lava", 2)
    lane_stones(g, "basalt", 3)
    for x, y, r in sp.get(6, 7, 11, 138):
        pool(g, x, y, r / 1.2, "ash", "lava", "lavahot", (1, 2, 2))
    for x, y, r in sp.get(13, 7, 10, 200):
        crack(g, x - r * 0.9, y, g.u(-0.7, 0.7), r * 1.9, 2.0, "lava", "lavahot", 2, (1, 2))
    dots(g, sp.get(12, 3, 5, 200), 4, (0.9, 1.8), ["basalt", "ash"], n=6)


def zone5(C, L, g):
    for s in (-1, 1):
        b = C[s]
        hs = [24, 33, 28, 38, 30, 36, 26] if s < 0 else [27, 36, 30, 34, 40, 31, 25]
        h = wall(b, s, hs, ["icedk", "ice", "icedk", "ice"], "snow", steps=3, depth=5, jag=1.6)
        for i in range(15):  # packed ice columns
            y = -56 + 8 * i
            hh = h(y) * b.u(0.45, 1.12)
            b.crystal((s * 211.5, y + b.u(-1.5, 1.5), 0), (-s * 0.06, b.u(-0.08, 0.08), 1), b.u(2.4, 4.0), hh,
                      ("ice", "icedk")[i % 2], "snow", 6, 0.8, 0.95)
        for i in range(14):  # snow drifts on the rim with icicles under them
            y = -55 + 8.4 * i
            r = b.u(4.0, 5.6)
            b.ico((5.5, r, 2.2), (s * 212.5, y, h(y) + 0.8), "snow", 1, 0.08)
            z = h(y) - 0.3
            b.cone((s * 207.8, y, z), (s * 207.6, y, z - b.u(5, 11)), 1.0, 5, "ice")
        for i in range(8):
            b.ico((4, b.u(5, 8), 2.0), (s * 210, -52 + 15 * i, 0.2), "snow", 1, 0.08)
        for y in (-38, 12, 44):  # glowing pockets
            b.crystal((s * 210, y, 8), (-s, 0.2, 0.5), 1.4, 7, "glow", "white", 5)
            b.crystal((s * 210, y + 2.5, 6), (-s, 0.8, 0.3), 1.0, 5, "glow", "white", 5)
    b = L[-1]
    with b.at((-172, 4, 0), 1, FACE[-1]):  # frozen cavern mouth
        b.lathe([(28, 0), (25, 1.4), (14, 2.4), (0, 2.6)], 16, "snow", jit=0.06)
        for k, (rad, zz, yy, th, c) in enumerate(((19, 32, -7, 6.0, "icedk"), (16.5, 28, 0, 4.6, "ice"), (15, 24, 6, 3.4, "snow"))):
            pts = [(rad * math.cos(a), yy, zz * math.sin(a)) for a in [math.pi * i / 10 for i in range(11)]]
            b.tube(pts, [th * (1.25 - 0.4 * math.sin(math.pi * i / 10)) for i in range(11)], 6, c)
        b.ico((14, 2.5, 18), (0, -9.5, 9), "blue", 2, 0.04)   # deep blue back wall
        for i in range(9):  # icicle teeth
            a = math.pi * (i + 1) / 10
            x, z = 16 * math.cos(a), 27 * math.sin(a) - 3
            b.cone((x, 1, z), (x * 0.97, 1.4, z - 5 - 4 * (i % 3)), 1.5, 5, "ice" if i % 2 else "snow")
        for x, y, d, r, hh in ((0, -4, (0, 0.1, 1), 2.9, 17), (4.6, -3, (0.35, 0.2, 1), 2.0, 11.5), (-4.8, -3, (-0.35, 0.2, 1), 2.1, 12.5),
                               (1.5, 0, (0.1, 0.6, 1), 1.4, 7), (-2.6, 0, (-0.2, 0.6, 1), 1.3, 6.4)):
            b.crystal((x, y, 1.5), d, r, hh, "glow", "white", 6)
        for x, d, hh in ((-21, -0.25, 28), (21, 0.25, 30), (-25, -0.5, 16), (24.5, 0.5, 15)):
            b.crystal((x, -5, 0), (d, 0, 1), 3.6, hh, "icedk", "snow", 6, 0.6, 0.95)
    b = L[1]
    with b.at((172, 6, 0), 1, FACE[1]):  # ice mammoth
        b.lathe([(28, 0), (24, 2.4), (15, 4.4), (0, 5)], 16, "snow", jit=0.06)
        for x, y in ((-5, -8), (5, -8), (-5, 6), (5, 6)):
            b.lathe([(3.4, 0), (2.9, 4), (3.2, 12), (2.4, 14)], 8, lambda i, j: "icedk", (x, y, 3))
            for t in (-1.4, 0, 1.4):
                b.ico(0.9, (x + t, y + 3.0, 4.6), "snow", 1)
        b.ico((9.6, 14, 9.5), (0, -2, 21), "ice", 2, 0.06)
        b.ico((7.6, 8.5, 5.0), (0, -4, 27.5), "snow", 2, 0.07)
        b.ico((6.8, 6.6, 7.8), (0, 12, 27), "ice", 2, 0.05)
        b.ico((5.0, 4.8, 3.6), (0, 11.5, 33.5), "snow", 2, 0.07)
        b.tube([(0, 17, 26), (0, 20.5, 20), (0, 21, 13.5), (0, 23.5, 10), (0, 26, 11.5)], [3.0, 2.3, 1.8, 1.5, 1.2], 8, "icedk")
        for sx in (-1, 1):
            b.ico((1.4, 3.8, 5.4), (sx * 8.4, 10, 26.5), "icedk", 2, 0.04, rot=(0, sx * -18, sx * 25))
            b.ico((1.0, 0.8, 1.2), (sx * 3.8, 17.6, 29.5), "glow", 1)
            b.tube([(sx * 3.6, 16, 22.5), (sx * 6.8, 21, 17), (sx * 8.4, 25.5, 17), (sx * 7.0, 27.4, 22), (sx * 4.5, 26.8, 25.5)],
                   [1.7, 1.6, 1.3, 0.8, 0], 7, "bone")
        for x, y, d, r, hh in ((-17, -10, (-0.25, -0.1, 1), 4, 34), (16, -12, (0.2, -0.1, 1), 4.4, 38), (0, -21, (0, -0.1, 1), 4.6, 41),
                               (22, 0, (0.4, 0, 1), 2.6, 18), (-22, 2, (-0.4, 0, 1), 2.8, 17)):
            b.crystal((x, y, 1), d, r, hh, "icedk", "ice", 6, 0.62, 0.95)
    sp = base_ground(g, 5, "ice", 3, "icedk", 3)
    lane_stones(g, "snow", 2)
    for x, y, r in sp.get(9, 8, 13, 200):  # frozen ponds with white scratches
        pool(g, x, y, r / 1.2, "snow", "icedk", "ice", (2, 3, 3), 9)
        for k in range(3):
            a = 0.6 + g.u(-0.15, 0.15)
            q = V((x + (k - 1) * r * 0.42, y - r * 0.15))
            d = V((math.cos(a), math.sin(a))) * r * 0.28
            ribbon(g, [q - d, q, q + d], 0.7, "snow", L_DOT, 2, 0.2)
    for x, y, r in sp.get(10, 6, 9, 200):
        crack(g, x - r * 0.9, y, g.u(-0.7, 0.7), r * 1.8, 1.3, "blue", "glow", 2, (3, 2))
    for x, y, r in sp.get(9, 5, 8, 200):
        disc(g, x, y, r / 1.2, "snow", L_POOL, 2, 12, 0.16)


def zone6(C, L, g):
    for s in (-1, 1):
        b = C[s]
        hs = [24, 32, 27, 38, 28, 34, 25] if s < 0 else [26, 37, 29, 33, 38, 30, 24]
        h = wall(b, s, hs, ["meteor", "g6", "meteor", "g6"], "bonedk", steps=4, depth=6, jag=1.8)
        for i in range(12):  # blast-tilted slabs, all leaning outwards
            y = -55 + 10 * i
            b.crystal((s * 210.5, y, 0), (s * 0.1, 0.25 * (1 if y > 0 else -1), 1), b.u(3, 4.6), h(y) * b.u(0.55, 1.15),
                      ("meteor", "basalt")[i % 2], "g6", 5, 0.72, 1.05)
        for y in (-44, -12, 22, 50):  # embedded meteorites
            r = b.u(3.4, 4.8)
            b.plated((r, r, r), (s * 208.5, y, h(y) * b.u(0.35, 0.6)), "ash", "hot", 2, 11, 0.07, 0.3, 0.14)
        for y in (-29, 6, 36):
            for k in range(4):
                b.crystal((s * 211, y + k * 2 - 3, h(y) - 1), (-s * 0.3, (k - 1.5) * 0.35, 1), 1.4, 7 + 3 * (k % 2), "hot", "pink", 5)
        boulders(b, s, 8, (1.8, 3.4), "meteor")
    b = L[-1]
    with b.at((-172, 2, 0), 1, FACE[-1]):  # impact crater with the mother meteor
        b.lathe([(31, 0), (27.5, 5), (24, 7.2), (21.5, 6.6), (17, 2.2), (0, 1.4)], 20,
                lambda i, j: ("g6", "meteor", "bonedk", "lavahot" if j % 3 == 0 else "ash", "hot")[i], jit=0.05)
        b.plated((14, 13, 16.5), (0, -1, 18), "ash", "hot", 3, 20, 0.05, 0.8, 0.13, rot=(14, 22, 0))
        for k in range(9):
            a = TAU * k / 9 + 0.2
            b.crystal(polar(20, a, 2), (math.cos(a) * 0.55, math.sin(a) * 0.55, 1), 1.9, 10 + 4 * (k % 3), "hot", "pink", 6)
        for k in range(10):
            a = TAU * k / 10
            b.ico(b.u(1.2, 2.3), polar(b.u(17, 23), a, b.u(24, 36)), "meteor", 1, 0.15)  # hanging debris
    b = L[1]
    with b.at((170, 4, 0), 1, FACE[1]):  # a comet frozen just above the ground
        b.lathe([(23, 0), (20, 3.4), (17, 4.6), (12.5, 1.6), (0, 1.0)], 17,
                lambda i, j: ("g6", "meteor", "bonedk", "hot")[min(i, 3)], jit=0.06)
        c, back = V((0, 5, 17)), V((0.1, -0.75, 0.8)).normalized()
        b.plated((8.4, 8.4, 8.4), c, "ash", "lavahot", 3, 16, 0.05, 0.5, 0.13)
        q = back.to_track_quat("Z", "Y")
        for k in range(8):
            a = TAU * k / 8
            o = q @ polar(6.2, a)
            ln = 25 + 6 * (k % 2)
            b.tube([c + o * 1.12 - back * 3, c + o * 1.1 + back * 9, c + o * 0.5 + back * ln], [2.6, 2.3, 0], 5,
                   "hot" if k % 2 else "lavahot")
        b.tube([c + back * 3, c + back * 16, c + back * 34], [6.2, 4.4, 0], 8, "pink")
        for k in range(8):
            a = TAU * k / 8 + 0.3
            b.crystal(polar(15, a, 1.5), (math.cos(a) * 0.6, math.sin(a) * 0.6, 1), 1.4, 7 + 2 * (k % 2), "hot", "pink", 5)
    sp = base_ground(g, 6, "g6", 0, "hot", 2)
    lane_stones(g, "meteor", 3)
    for x, y, r in sp.get(6, 8, 13, 138):  # small craters painted as target rings
        disc(g, x, y, r / 1.08, "g6", L_POOL, 3, 16, 0.07)
        disc(g, x, y, r * 0.72, "ash", L_CORE, 1, 14, 0.07)
        disc(g, x, y, r * 0.4, "hot", L_SHINE, 2, 12, 0.1)
        disc(g, x, y, r * 0.2, "lavahot", L_DOT, 2, 9, 0.1)
        for k in range(7):
            a = TAU * k / 7 + g.u(-0.2, 0.2)
            p, d = V((x, y)), V((math.cos(a), math.sin(a)))
            ribbon(g, [p + d * r * 0.8, p + d * r * 0.95, p + d * r * 1.2], 1.4, "bonedk", L_CRACK, 2, 0.15)
    for x, y, r in sp.get(12, 6, 10, 200):
        crack(g, x - r * 0.9, y, g.u(-0.7, 0.7), r * 1.9, 1.7, "ash", "hot", 2, (0, 2))
    dots(g, sp.get(10, 3, 5, 200), 5, (0.7, 1.5), ["meteor", "bonedk"], n=6)


def shroom(b, x, y, h, r, cap, spot, z=0.0):
    b.tube([(x, y, z), (x + 0.4, y, z + h * 0.5), (x, y, z + h + 0.2 * r)], [r * 0.36, r * 0.25, r * 0.22], 7, "cream")
    b.lathe([(r * 0.2, 0), (r * 0.92, -r * 0.12), (r, r * 0.08), (r * 0.8, r * 0.48), (r * 0.42, r * 0.72), (0, r * 0.8)], 11,
            lambda i, j: "cream" if i == 0 else spot if (i == 3 and j % 3 == 0) or i == 1 else cap, (x, y, z + h))


def zone7(C, L, g):
    cols = [("crystal", "pink"), ("glow", "white"), ("purple", "crystal"), ("pink", "white")]
    for s in (-1, 1):
        b = C[s]
        hs = [27, 36, 30, 41, 32, 38, 28] if s < 0 else [29, 38, 42, 33, 40, 34, 27]
        h = wall(b, s, hs, ["g7", "hollow", "g7", "hollow"], "purple", steps=4, depth=6, jag=2.0)
        for i in range(9):  # crystal bursts growing out of the face and the rim
            y = -52 + 13 * i + b.u(-2, 2)
            c, t = cols[(i + (s > 0)) % 4]
            z = h(y) * (0.25 if i % 2 else 0.55)
            for k in range(4):
                b.crystal((s * 211.5, y + (k - 1.5) * 1.8, z), (-s, (k - 1.5) * 0.45, 0.35 + 0.5 * (k % 2)), b.u(1.3, 2.2),
                          b.u(7, 11.5), c, t, 6)
            c, t = cols[(i + 2) % 4]
            for k in range(3):
                b.crystal((s * 214, y + 5 + (k - 1) * 2.4, h(y + 5) - 2), (-s * 0.15, (k - 1) * 0.4, 1), b.u(1.6, 2.6),
                          b.u(8, 13), c, t, 6)
        for i in range(7):
            shroom(b, s * 208.5, -50 + 16.5 * i, b.u(3.5, 6.5), b.u(2.2, 3.4), "teal" if i % 2 else "purple", "glow")
        for y, r in ((-20, 3.4), (30, 3.0)):  # glowing water
            fall(b, s, y, r * 2, h(y), "teal", "glow")
            pool(g, s * 198, y, r * 1.9, "g7", "glow", "white", (0, 2, 2))
    b = L[-1]
    with b.at((-172, 4, 0), 1, FACE[-1]):  # crystal crown
        b.lathe([(27, 0), (23, 3), (14, 5), (0, 5.6)], 14, "hollow", jit=0.09)
        b.crystal((0, 0, 3), (0.03, 0.03, 1), 6.6, 42, "crystal", "pink", 7, 0.74, 0.8)
        for k in range(6):
            a = TAU * k / 6 + 0.2
            c, t = cols[k % 4]
            b.crystal(polar(8.5, a, 3), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1), 3.8, 27 - 4 * (k % 3), c, t, 6)
        for k in range(9):
            a = TAU * k / 9
            c, t = cols[(k + 1) % 4]
            b.crystal(polar(16.5, a, 1.6), (math.cos(a) * 0.75, math.sin(a) * 0.75, 1), 2.2, 11 + 3 * (k % 2), c, t, 6)
        for k in range(8):  # orbiting shards
            a = TAU * k / 8 + 0.1
            b.lathe([(0, -2), (1.1, 0), (0, 2.6)], 5, "glow" if k % 2 else "pink", polar(17, a, 28 + 5 * math.sin(a * 2)), (0, 14, 0))
    b = L[1]
    with b.at((172, 8, 0), 1, FACE[1]):  # split geode and glow mushrooms
        b.lathe([(27, 0), (24, 1.8), (0, 2.6)], 14, "hollow", jit=0.08)
        c, m = V((0, -3, 19)), rotm((-72, 0, 0))
        R = 19
        prof = [(0, -R), (R * 0.5, -R * 0.87), (R * 0.87, -R * 0.5), (R, 0), (R * 0.97, R * 0.22), (R * 0.84, R * 0.2), (R * 0.78, -R * 0.05),
                (R * 0.6, -R * 0.42), (R * 0.32, -R * 0.62), (0, -R * 0.66)]
        b.lathe(prof, 16, lambda i, j: ("stonedk", "stone", "stonedk", "stone", "gold", "white", "purple", "crystal", "pink")[i], c, (-72, 0, 0), 0.03)
        for k in range(16):
            rr, a = (4.5, TAU * k / 5) if k < 5 else (11, TAU * k / 11)
            base = c + m @ polar(rr, a, -R * (0.62 if k < 5 else 0.42))
            aim = (m @ polar(-0.35 if k >= 5 else 0.25, a, 1)).normalized()
            cc, t = cols[k % 4]
            b.crystal(base, aim, 2.3 if k < 5 else 1.9, 17 - 3 * (k % 3) if k < 5 else 9 + 2 * (k % 2), cc, t, 6)
        for x, y, hh, r, cap in ((-17, 9, 11, 6.2, "purple"), (17, 10, 8, 5.2, "teal"), (-9, 17, 4.5, 3.4, "teal"), (11, 18, 4, 3, "purple"),
                                 (22, 2, 14, 6.0, "purple")):
            shroom(b, x, y, hh, r, cap, "glow", 1)
    sp = base_ground(g, 7, "hollow", 3, "glow", 2)
    lane_stones(g, "crystal", 3)
    for x, y, r in sp.get(6, 7, 11, 138):
        pool(g, x, y, r / 1.2, "g7", "teal", "glow", (0, 2, 2))
    for i, (x, y, r) in enumerate(sp.get(14, 4, 7, 200)):  # inlaid crystal stars
        for k in range(6):
            a = TAU * k / 6 + i
            d = V((math.cos(a), math.sin(a)))
            p = V((x, y))
            q = V((-d.y, d.x)) * r * 0.16
            flat(g, [p, p + d * r * 0.45 + q, p + d * r * (1 if k % 2 else 0.7), p + d * r * 0.45 - q],
                 ("crystal", "pink", "glow")[i % 3], L_DOT, 1 + k % 3)
    for x, y, r in sp.get(9, 6, 9, 200):
        crack(g, x - r * 0.9, y, g.u(-0.7, 0.7), r * 1.8, 1.3, "g7", "glow", 2, (0, 2))


def shard(b, base, lean, r, h, n=5, dark="obsidian", seam="void", seams=(1, 3)):
    rings, p = [], V(base)
    for i, (t, k) in enumerate(((0, 1.0), (0.24, 0.95), (0.28, 0.9), (0.52, 0.78), (0.56, 0.72), (0.8, 0.42), (1, 0))):
        c = p + V(lean) * t + V((0, 0, h * t))
        rings.append([c] if k == 0 else [c + polar(r * k * (1 + 0.14 * math.sin(j * 2.1 + i // 2)), 0.5 * t + TAU * j / n,
                                                   0.25 * r * math.sin(j * 1.9)) for j in range(n)])
    b.loft(rings, lambda i, j: seam if i in seams else dark)


def zone8(C, L, g):
    for s in (-1, 1):
        b = C[s]
        hs = [24, 32, 26, 34, 28, 33, 24]
        h = wall(b, s, hs if s < 0 else hs[::-1], ["obsidian", "g8", "obsidian"], "g8", steps=3, depth=5, jag=1.6)
        for i in range(17):  # wall of spires with burning seams
            y = -57 + 7.1 * i
            shard(b, (s * b.u(211, 214.5), y, 0), (-s * b.u(0, 3), b.u(-3, 3), 0), b.u(3.2, 4.8), h(y) * b.u(0.8, 1.36), seam="void" if i % 3 else "hot")
        for i in range(10):
            y = -52 + 11.5 * i
            shard(b, (s * 208.5, y, 0), (-s * b.u(2, 5), b.u(-2, 2), 0), b.u(1.6, 2.4), b.u(8, 15), 5, "tarhi", "void")
        for y in (-34, 28):
            fall(b, s, y, 7, h(y), "void", "pink")
            pool(g, s * 198, y, 6, "obsidian", "void", "pink", (0, 2, 2))
    b = L[-1]
    with b.at((-172, 4, 0), 1, FACE[-1]):  # abyss portal
        for i, (r, z) in enumerate(((27, 0), (23, 1.8), (19, 3.6))):
            b.lathe([(r, z), (r, z + 1.4), (r - 0.8, z + 1.9), (0, z + 1.9)], 8, lambda k, j, i=i: "void" if k == 1 and i < 2 else "obsidian", phase=TAU / 16)
        c = V((0, 0, 24))
        n = 18
        ring = [c + V((15.5 * math.cos(TAU * j / n), 0, 17.5 * math.sin(TAU * j / n))) for j in range(n)]
        b.tube(ring, [(3.1, 3.6) if j % 3 else (3.9, 4.4) for j in range(n)], 6, lambda i, j: "tarhi" if i % 3 == 0 else "obsidian", closed=True)
        for r, d, col in ((1.0, 0.5, "purple"), (0.82, 0.75, "void"), (0.6, 1.0, "hot"), (0.38, 1.25, "pink"), (0.17, 1.5, "white")):
            b.lathe([(14.2 * r, -d), (14.2 * r, d), (0, d + 0.1)], 14, col, c, (-90, 0, 0), 0.05, squash=(1, 1.13))
        for k in range(5):  # swirl arms
            pts = [c + V(((3 + 10 * t) * math.cos(TAU * k / 5 + 2.2 * t), 1.5 - 0.6 * t, 1.13 * (3 + 10 * t) * math.sin(TAU * k / 5 + 2.2 * t)))
                   for t in (0, 0.25, 0.5, 0.75, 1)]
            b.tube(pts, [0.2, 0.9, 0.9, 0.7, 0], 4, "pink")
        for k in range(9):  # crown of shards
            a = math.pi * (0.02 + 0.96 * k / 8)
            d = V((math.cos(a), 0, math.sin(a)))
            p = c + V((17.5 * d.x, 0, 19.5 * d.z))
            b.crystal(p, d, 1.9, 3.5 + 2.2 * (k % 2) if 2 < k < 6 else 7 + 2 * (k % 2), "obsidian", "void", 5, 0.4, 1.0)
        for sx in (-1, 1):
            shard(b, (sx * 21, 3, 1), (sx * 3, 0, 0), 3.2, 27)
            shard(b, (sx * 18, 11, 1), (sx * 3, 3, 0), 2.0, 13)
    b = L[1]
    with b.at((172, 6, 0), 1, FACE[1]):  # talons caging a void star
        b.lathe([(26, 0), (23, 2.4), (15, 3.4), (12, 2.4), (0, 2.0)], 14, lambda i, j: "void" if i > 2 else ("obsidian", "g8", "tarhi")[i], jit=0.06)
        for k in range(7):
            a = TAU * k / 7 + 0.25
            b.tube([polar(20, a, 0), polar(24, a, 10), polar(23, a, 22), polar(17, a, 33), polar(8.5, a, 41)], [4.4, 3.9, 3.1, 2.1, 0], 6,
                   lambda i, j: "void" if (i, j) in ((1, 1), (1, 4), (2, 1), (2, 4)) else "obsidian")
            b.crystal(polar(24.5, a, 14), (math.cos(a), math.sin(a), 0.8), 1.7, 7, "obsidian", "void", 5, 0.4)
        c = V((0, 0, 21))
        b.plated((9, 9, 9), c, "purple", "hot", 3, 14, 0.03, 0.9, 0.13)
        for tilt, r in (((24, 12, 0), 12.0), ((-32, 28, 0), 14.0)):
            b.tube([c + rotm(tilt) @ polar(r, TAU * j / 24) for j in range(24)], [0.55] * 24, 4, "pink", closed=True)
        for k in range(6):
            b.lathe([(0, -2.2), (1.1, 0), (0, 2.6)], 5, "void", polar(9, TAU * k / 6, 8 + 2 * (k % 2)))
    sp = base_ground(g, 8, "g8hi", 2, "void", 2)
    lane_stones(g, "tarhi", 2)
    for x, y, r in sp.get(5, 8, 12, 138):
        pool(g, x, y, r / 1.2, "obsidian", "void", "pink", (0, 1, 2))
    for x, y, r in sp.get(15, 8, 12, 200):
        crack(g, x - r * 0.9, y, g.u(-0.8, 0.8), r * 1.9, 2.0, "purple", "hot", 2, (1, 3))
    for i, (x, y, r) in enumerate(sp.get(12, 4, 7, 200)):
        disc(g, x, y, r / 1.2, "g8hi", L_POOL, 3, 6, 0.2)
        disc(g, x + 0.5, y + 0.5, r * 0.5, "tarhi", L_CORE, 1, 5, 0.2)


def mesa(b, x, y, r, h, n=10):
    b.lathe([(r * 1.2, 0), (r * 1.02, h * 0.16), (r * 0.98, h * 0.36), (r * 1.03, h * 0.4), (r * 0.95, h * 0.62), (r * 1.0, h * 0.66),
             (r * 0.92, h * 0.94), (r * 0.82, h), (0, h)], n,
            lambda i, j: ("mesadk", "mesa", "bone", "mesadk", "bone", "mesa", "sand", "sand")[i], (x, y, 0), jit=0.06)


def zone9(C, L, g):
    for s in (-1, 1):
        b = C[s]
        hs = [18, 26, 20, 30, 22, 28, 19]
        h = wall(b, s, hs if s < 0 else hs[::-1], ["mesadk", "mesa", "bone", "mesadk"], "sand", steps=4, depth=6, jag=1.2)
        for y, r, hh in ((-50, 7, 36), (-24, 8, 44), (4, 6.5, 33), (27, 8, 45), (51, 7, 38)):  # banded mesas
            mesa(b, s * 214, y * -s, r, hh)
        for y in (-37, -9, 16, 40):  # titan claws bursting from the sand
            yy = y * -s
            b.tube([(s * 211, yy, 0), (s * 206, yy, 11), (s * 203.5, yy + 1, 20), (s * 197, yy + 2, 27)], [2.8, 2.4, 1.6, 0], 7,
                   lambda i, j: "bone" if i else "bonedk")
        for i in range(8):
            b.ico((5, b.u(6, 9), b.u(2, 3)), (s * 210.5, -53 + 15 * i, 0), "sand", 1, 0.06)
        for y in (-44, -2, 34):
            for k in range(3):
                b.crystal((s * 208.5, y + k * 2 - 2, 1), (-s * 0.6, (k - 1) * 0.5, 1), 1.3, 6 + 2 * (k == 1), "amber", "gold", 5)
    b = L[-1]
    with b.at((-172, 4, 0), 1, FACE[-1]):  # colossal skull with burning eyes
        b.lathe([(30, 0), (26, 2.2), (15, 3.8), (0, 4)], 18, "sand", jit=0.06)
        with b.at((0, -1, 2), 5.7):
            pp.Prop_DinoSkull(b)
        for sx in (-1, 1):
            b.ico((1.6, 3.0, 2.8), (sx * 11.6, -2.4, 24.2), "amber", 2, rot=(0, 0, sx * 24))
            b.ico((1.0, 1.4, 1.5), (sx * 13.0, -1.6, 24.4), "gold", 1, rot=(0, 0, sx * 24))
            b.tube([(sx * 9, -13, 30), (sx * 17, -15, 36), (sx * 21, -10, 42), (sx * 20, -3, 44.5)], [3.2, 2.7, 1.8, 0], 7, "bonedk")
        for k in range(5):  # crest
            b.cone((0, -14 + 4.4 * k, 32.5 - 1.0 * k), (0, -18 + 4.4 * k, 41 - 1.8 * k), 1.9, 5, "bone")
        for x, y, r in ((-15, 17, 1.5), (15, 18, 1.7), (-20, 8, 1.4)):
            for k in range(3):
                b.crystal((x + k * 2 - 2, y, 1.5), ((k - 1) * 0.5, 0.2, 1), r, 6 + 3 * (k == 1), "amber", "gold", 5)
    b = L[1]
    with b.at((173, 2, 0), 1, 0):  # titan ribcage guarding an amber heart
        b.lathe([(26, 0), (22, 1.8), (10, 2.8), (0, 3)], 18, "sand", jit=0.05, squash=(1, 1.45))
        with b.at((0, 0, 1), (5.6, 6.4, 5.7)):
            pp.Prop_BoneRibs(b)
        b.crystal((0, 0, 2), (0, 0, 1), 4.6, 25, "amber", "gold", 7, 0.68, 0.7)
        for k in range(6):
            a = TAU * k / 6 + 0.3
            b.crystal(polar(5.5, a, 2), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), 2.2, 13 - 3 * (k % 2), "glow" if k % 2 else "amber",
                      "white" if k % 2 else "gold", 6)
        tail = [V((0, 28, 30)), V((0, 36, 25)), V((-2, 43, 15)), V((-7, 49, 5)), V((-15, 53, 1.6)), V((-25, 53, 1))]
        for i in range(20):  # tail curling down to the sand
            t = i / 19 * (len(tail) - 1)
            k = min(int(t), len(tail) - 2)
            b.ico(2.7 - 0.09 * i, tail[k].lerp(tail[k + 1], t - k), "bone" if i % 2 else "bonedk", 1, 0.06)
    sp = base_ground(g, 9, "bone", 2, "mesa", 3)
    lane_stones(g, "bonedk", 3)
    for x, y, r in sp.get(2, 11, 13, 130):  # oases
        pool(g, x, y, r / 1.2, "leaf", "water", "foam", (2, 2, 2))
    for x, y, r in sp.get(16, 8, 13, 200):  # wind ripples
        for k in range(3):
            w = r * (0.9 - 0.2 * abs(k - 1))
            pts = [(x - w + 2 * w * t / 8, y + (k - 1) * 3.4 + 1.5 * math.sin(t * 0.9)) for t in range(9)]
            ribbon(g, pts, 1.7, "mesa", L_DOT, 3, 0.05)
    for x, y, r in sp.get(9, 5, 7, 138):  # flat fossil prints: spine and ribs
        a = g.u(-0.5, 0.5)
        d, q = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        p = V((x, y))
        ribbon(g, [p - d * r, p, p + d * r], 1.0, "bone", L_CRACK, 3, 0.4)
        for k in range(-2, 3):
            m = p + d * k * r * 0.34
            l = r * (0.62 - 0.1 * abs(k))
            for sd in (-1, 1):
                ribbon(g, [m, m + q * sd * l * 0.6 + d * 0.4, m + q * sd * l - d * 0.9], 0.9, "bone", L_HOT, 3, 0.5)
    dots(g, sp.get(8, 3, 5, 200), 3, (0.7, 1.4), ["mesadk", "amber"], n=6)


ZONES = [zone1, zone2, zone3, zone4, zone5, zone6, zone7, zone8, zone9]


# ------------------------------------------------------------------ checks, preview
def check(root):
    lo, hi, total, notes = V((1e9,) * 3), V((-1e9,) * 3), 0, []
    for o in root.children:
        n = len(o.data.polygons)
        total += n
        notes.append("%s=%d" % (o.name, n))
        assert n <= MAX_MESH, (root.name, o.name, n)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        lo = V(np.minimum(lo, co.min(0)))
        hi = V(np.maximum(hi, co.max(0)))
        flat_z = co[:, 2] <= 0.2001
        inner = np.abs(co[:, 0]) < STRIP
        assert not (inner & ~flat_z).any(), (root.name, o.name, "tall geometry in the dig area", co[inner & ~flat_z][:3])
        assert not (inner & (co[:, 2] < 0.0599)).any(), (root.name, o.name, "ground below 0.06")
        if o.name == "Ground":
            assert flat_z.all()
        if o.name.startswith("Cliffs"):
            notes[-1] += "(x>=%.0f)" % np.abs(co[:, 0]).min()
    assert total <= MAX_ZONE, (root.name, total)
    assert max(abs(lo.x + HX), abs(hi.x - HX), abs(lo.y + HY), abs(hi.y - HY), abs(lo.z)) < 1e-3, (root.name, lo, hi)
    print("STAT %s total=%d top=%.1f meshes=%d %s" % (root.name, total, hi.z, len(root.children), " ".join(notes)), flush=True)


def emit_mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    lin = [((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in rgb]
    n.inputs["Base Color"].default_value = (*lin, 1)
    n.inputs["Roughness"].default_value = 0.9
    return m


PX, PY = 1200, 330


def scene_setup():
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    sun.rotation_euler = V((-0.5, -0.75, 1.0)).to_track_quat("Z", "Y").to_euler()
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera = cam
    cam.data.clip_start, cam.data.clip_end = 5, 2000
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.55, 0.74, 0.95, 1), 0.8
    sc.world = world
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    return cam


def render_zone(num, root, cam):
    """Preview-only floor, arch stand-in and label, then one overview and two close views."""
    sc, extra = bpy.context.scene, []
    hexcol = pp.COLORS["g%d" % num]
    rgb = [int(hexcol[i:i + 2], 16) for i in (0, 2, 4)]
    floor, dark = emit_mat("floor", rgb), emit_mat("arch", [c * 0.65 for c in rgb])

    def box(size, pos, mat):
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        o = bpy.context.object
        o.scale = size
        o.data.materials.append(mat)
        extra.append(o)

    box((440, 120, 4), (0, 0, -2), floor)
    for x in (-23, 23):
        box((5, 4, 18), (x, -57, 9), dark)
    box((54, 5, 4), (0, -57, 20), dark)
    cu = bpy.data.curves.new("label", "FONT")
    cu.body, cu.size, cu.align_x = "%d  %s" % (num, NAMES[num - 1]), 17, "CENTER"
    cu.materials.append(emit_mat("ink", (20, 20, 30)))
    t = bpy.data.objects.new("label", cu)
    sc.collection.objects.link(t)
    extra.append(t)

    def shot(name, eye, look, lens, w, h):
        cam.location = eye
        cam.rotation_euler = (V(eye) - V(look)).to_track_quat("Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.filepath = os.path.join(WORK, "z%d_%s.png" % (num, name))
        bpy.ops.render.render(write_still=True)

    t.location, t.rotation_euler = (0, -84, 0), (math.radians(40), 0, 0)
    shot("wide", (0, -440, 260), (0, 3, 4), 39, PX, PY)
    t.hide_render = True
    shot("left", (-95, -75, 40), (-180, 5, 14), 24, 600, 390)
    shot("right", (95, -75, 40), (180, 5, 14), 24, 600, 390)
    for o in extra:
        bpy.data.objects.remove(o)


def pixels(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def sheet():
    """Per zone: the overview above its left and right side; three zones per row."""
    tile = lambda i, n: pixels(os.path.join(WORK, "z%d_%s.png" % (i, n)))
    cell = lambda i: np.concatenate([np.concatenate([tile(i, "left"), tile(i, "right")], 1), tile(i, "wide")], 0)
    a = np.concatenate([np.concatenate([cell(r + c) for c in range(3)], 1) for r in (7, 4, 1)], 0)
    img = bpy.data.images.new("sheet", a.shape[1], a.shape[0])
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw, img.file_format = os.path.join(pp.OUT, "preview_map_a.png"), "PNG"
    img.save()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "sheet" in args:
        return sheet()
    only = [int(a) for a in args if a.isdigit()]
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    mat = pp.make_material()
    mat.name = "MapPalette"
    cam = scene_setup()
    for num in only or range(1, 10):
        parts = {}
        for key in ("CliffsL", "CliffsR", "LandmarkL", "LandmarkR", "Ground"):
            b = parts[key] = Map(key)
            b.rnd.seed(num * 101 + len(parts))
        ZONES[num - 1]({-1: parts["CliffsL"], 1: parts["CliffsR"]}, {-1: parts["LandmarkL"], 1: parts["LandmarkR"]}, parts["Ground"])
        root = finish_zone(num, parts, mat)
        bpy.context.view_layer.update()
        check(root)
        if "noexport" not in args:
            pp.export(root)
        render_zone(num, root, cam)
        for o in list(root.children) + [root]:
            bpy.data.objects.remove(o)
        for me in list(bpy.data.meshes):  # frees the names, so the next zone is not called Ground.001
            if not me.users:
                bpy.data.meshes.remove(me)
    if not only:
        sheet()


if __name__ == "__main__":
    main()
