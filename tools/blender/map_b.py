"""Builds the map scenery for zones 10-17, the hub and the base plot of "Dig a Fossil and Grow a Dino".

Run headless from the project root:
  blender --background --factory-startup --python tools/blender/map_b.py
Optional args after `--`: piece names to rebuild only those; `nopreview` skips the contact sheet.

1 unit = 1 stud, Z up. Blender +X = game +X, Blender +Y = game -Z, Blender Z = game Y (same as the other exports).
A zone's entrance arch is therefore at Blender y = -57 and its far side at y = +60.
The game pivots every import at the centre of its bounds, on the lowest point, so each piece is built to exact bounds.
ZoneBuilder puts an invisible 26 x 26 block at game x = +-172, z = -4: the two main landmarks stand there.
"""
import math
import os
import random
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Matrix, Vector

import plot_props as P

V, TAU, polar = Vector, math.tau, P.polar
TMP = "C:/Users/Ibrah/AppData/Local/Temp/claude/s/592978864723/scratchpad/map_b"
if not os.path.isdir(TMP):
    TMP = tempfile.mkdtemp(prefix="map_b_")
tempfile.tempdir = TMP  # keeps the palette file apart from the other generators

P.COLORS.update({
    "mud": "55694A", "moss": "7CC25A", "swamp": "3E8A6C", "marsh": "2C5F5A", "water": "3FD0EE", "deep": "1F86CC",
    "reefrock": "E39A6C", "reefdk": "B65F80", "slate": "7F8CB2", "slatedk": "4B5480", "bolt": "FFF04A",
    "cloud": "E4EBFC", "storm": "6A7499", "ash": "6E2B26", "magma": "FFA41E", "marble": "FBF3E2", "marbledk": "CDC4DC",
    "voidk": "1C1036", "voidmid": "4C2A8C", "magenta": "F03CFF", "night": "2C3E9A", "nightdk": "1D2766",
    "astral": "8CDCFF", "grass": "6ECD55",
})
P.CNAMES[:] = list(P.COLORS)
assert len(P.CNAMES) <= 64

HX, HY = 220, 60
LX, LY = 172, 4  # landmark centre
L0, R0 = V((-LX, LY, 0)), V((LX, LY, 0))


# ------------------------------------------------------------------ builder
class B(P.Build):
    def __init__(self, name):
        super().__init__(name)
        self.sh = self.bm.faces.layers.int.new("sh")
        self.c = self.bm.faces.layers.int["c"]

    def flat(self, pts, z, color, shade=2):
        """Upward-facing ground paint: one face, no sides."""
        pts = [V((p[0], p[1], z)) for p in pts]
        if sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
            pts.reverse()
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        f[self.c] = P.CNAMES.index(color)
        f[self.sh] = shade + 1

    def flatring(self, x, y, r0, r1, z, n, color, a0=0.0, shade=2):
        """Ring of wedge tiles; color may be fn(j)."""
        for j in range(n):
            a, b = a0 + TAU * j / n, a0 + TAU * (j + 1) / n
            self.flat([(x + r * math.cos(t), y + r * math.sin(t)) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))], z,
                      color(j) if callable(color) else color, shade)

    def prism(self, pts, c, normal, thick, color):
        """Extrudes a 2D outline (right, up) standing at c, facing `normal`."""
        n = V(normal).normalized()
        r = V((0, 0, 1)).cross(n).normalized()
        u = n.cross(r)
        return self.loft([[V(c) + r * p[0] + u * p[1] + n * k for p in pts] for k in (-thick / 2, thick / 2)], color)

    def ring(self, c, r0, r1, h, color, rot=None, n=28):
        m, rings = P.rotm(rot), []
        for j in range(n):
            a = TAU * j / n
            rings.append([V(c) + m @ polar(r, a, z) for r, z in ((r0, -h), (r1, -h), (r1, h), (r0, h))])
        return self.loft(rings, color, closed=True)

    def ball(self, c, r, bands, rot=None, n=14):
        k = len(bands)
        prof = [(r * math.sin(math.pi * i / k), -r * math.cos(math.pi * i / k)) for i in range(k + 1)]
        prof[0], prof[-1] = (0, -r), (0, r)
        return self.lathe(prof, n, lambda i, j: bands[i], c, rot=rot)

    def bolt(self, p0, p1, w, color, kinks=5, side=(1, 0, 0), amp=2.2):
        p0, p1, s = V(p0), V(p1), V(side).normalized()
        pts, rad = [], []
        for i in range(kinks + 1):
            t = i / kinks
            off = 0 if i in (0, kinks) else (1 if i % 2 else -1) * w * amp
            pts.append(p0.lerp(p1, t) + s * off)
            rad.append((w * (1.15 - 0.75 * t), w * (0.6 - 0.35 * t)) if i < kinks else (0, 0))
        return self.tube(pts, rad, 4, color, side=side)

    def island(self, c, r, top, rock, under=None, n=9, deep=1.5):
        d = r * deep
        self.lathe([(0, -d), (r * 0.28, -d * 0.7), (r * 0.6, -d * 0.36), (r * 0.94, -r * 0.16), (r, 0), (r * 0.88, r * 0.12), (0, r * 0.16)],
                   n, lambda i, j: top if i >= 4 else (under or rock) if i == 3 else rock, c, jit=0.09)

    def puff(self, c, r, color, k=4, sub=2, squash=0.72):
        self.ico((r, r, r * squash), c, color, sub, 0.05)
        for i in range(k):
            a, q = TAU * i / k + self.u(-0.4, 0.4), r * self.u(0.5, 0.72)
            self.ico((q, q, q * 0.8), V(c) + polar(r * 0.86, a, self.u(-0.25, 0.12) * r), color, sub, 0.05)

    def tree(self, x, y, z, s, color, sub=2):
        self.tube([(x, y, z - 1), (x + 0.3 * s, y, z + 3 * s), (x, y, z + 5.5 * s)], [0.8 * s, 0.55 * s, 0.4 * s], 5, "wooddk")
        self.ico((3 * s, 3 * s, 2.5 * s), (x, y, z + 7 * s), color, sub, 0.08)
        self.ico((1.9 * s, 1.9 * s, 1.6 * s), (x + 1.3 * s, y + 0.5 * s, z + 9 * s), color, 1, 0.08)

    def shroom(self, x, y, h, r, color, z=0.0, lean=0.0, n=12, spot="white", spots=9, gill="cream"):
        top = V((x + lean, y, z + h))
        self.tube([(x, y, z - 0.3), (x + lean * 0.15, y, z + h * 0.35), top + V((0, 0, r * 0.2))], [r * 0.36, r * 0.2, r * 0.2], 8, "cream")
        prof = [(0.2, 0.06), (0.88, -0.12), (1.0, 0.04), (0.9, 0.4), (0.6, 0.66), (0.25, 0.79), (0, 0.82)]
        self.lathe([(a * r, b * r) for a, b in prof], n, lambda i, j: gill if i == 0 else color, top)
        for i in range(spots):  # discs lying on cap facets
            row = i % 3
            rr, zz, tilt = ((0.75, 0.53, 41), (0.95, 0.22, 74), (0.42, 0.725, 20))[row]
            a = (math.floor(((i * 0.382) % 1) * n) + 0.5) * TAU / n
            p = top + polar(rr * r * math.cos(math.pi / n), a, zz * r)
            s = r * (0.2, 0.13, 0.14)[row]
            deg = math.degrees(a)
            self.cyl(s, s * 0.8, r * 0.1, 7, spot, p - P.rotm((0, tilt, deg)) @ V((0, 0, r * 0.04)), rot=(0, tilt, deg))

    def done(self, mat, root, bounds):
        bm = self.bm
        if not bm.faces:
            bm.free()
            return None
        lo, hi = bounds
        for v in bm.verts:
            v.co = V([min(max(v.co[i], lo[i]), hi[i]) for i in range(3)])
        bmesh.ops.dissolve_degenerate(bm, dist=1e-3, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-5], context="FACES")
        c, sh = bm.faces.layers.int["c"], bm.faces.layers.int["sh"]
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = False
            nz = f.normal.z
            s = 1.75 + (0.75 if nz > 0.55 else 0) - (1.0 if nz < -0.35 else 0) + self.u(-0.7, 0.7)
            s = f[sh] - 1 if f[sh] else max(0, min(3, round(s)))
            k = f[c] * P.SHADES + s
            cx, cy = (k % P.GRID + 0.5) / P.GRID, 1 - (k // P.GRID + 0.5) / P.GRID
            for j, l in enumerate(f.loops):
                a = TAU * j / 3
                l[uv].uv = (cx + 0.2 / P.GRID * math.cos(a), cy + 0.2 / P.GRID * math.sin(a))
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for a in ("c", "sh"):
            me.attributes.remove(me.attributes[a])
        me.materials.append(mat)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = root
        return ob


def stamp(dst, fn, pos=(0, 0, 0), scale=1.0, rotz=0.0, tilt=(0, 0, 0)):
    """Builds fn at the origin and copies the result into dst."""
    t = B(getattr(fn, "__name__", "stamp") + str(tuple(round(p, 1) for p in pos)))
    fn(t)
    m = Matrix.Translation(pos) @ Matrix.Rotation(math.radians(rotz), 4, "Z") @ P.rotm(tilt).to_4x4() @ Matrix.Scale(scale, 4)
    vs = {v: dst.bm.verts.new(m @ v.co) for v in t.bm.verts}
    for f in t.bm.faces:
        n = dst.bm.faces.new([vs[v] for v in f.verts])
        n[dst.c], n[dst.sh] = f[t.c], f[t.sh]
    t.bm.free()


def face(side):  # turns a +Y front towards the lane and the entrance
    return 180 - side * 45


# ------------------------------------------------------------------ zone helpers
def cliff(b, side, heights, rock, top, d0=206.0, ledge=None):
    """Stepped terrace wall along one X edge; one block per height."""
    n, y0, rings, tops = len(heights), -HY, [], []
    for k, h in enumerate(heights):
        y1 = HY if k == n - 1 else -HY + 2 * HY * (k + 1) / n + b.u(-2.5, 2.5)
        d, lh = d0 + b.u(0, 3), h * b.u(0.38, 0.55)
        for y in (y0, y1):
            e = [b.u(-0.5, 0.5) for _ in range(5)]
            sec = [(d + e[0], 0), (d + 0.9 + e[1], lh), (d + 3.4 + e[2], lh + 0.7), (d + 4 + e[3], h * 0.93), (d + 5.8, h + e[4]), (HX, h), (HX, 0)]
            rings.append([V((side * x, y, z)) for x, z in sec])
        tops.append((side * (d + 9), (y0 + y1) / 2, h, side * (d + 2.2), lh))
        y0 = y1
    b.loft(rings, lambda i, j: rock if i % 2 or j in (0, 2, 5, 6) else (ledge or top) if j == 1 else top)
    return tops


def blob(b, x, y, r, n=11, jit=0.14, sq=1.0):
    a0 = b.u(0, TAU)
    return [(x + r * (1 + b.u(-jit, jit)) * math.cos(a0 + TAU * j / n), y + sq * r * (1 + b.u(-jit, jit)) * math.sin(a0 + TAU * j / n))
            for j in range(n)]


def scatter(b, count, rmin, rmax, lane=17, xmax=204, avoid=()):
    out = []
    for _ in range(count):
        for _ in range(40):
            r = b.u(rmin, rmax)
            x, y = b.rnd.choice((-1, 1)) * b.u(lane + r, xmax - r), b.u(-HY + r + 1, HY - r - 1)
            if all((x - p) ** 2 + (y - q) ** 2 > (r + s + 1) ** 2 for p, q, s in list(avoid) + out):
                out.append((x, y, r))
                break
    return out


def patches(b, cols, count=12, rmin=9, rmax=20):
    for k, (x, y, r) in enumerate(scatter(b, count, rmin, rmax)):
        b.flat(blob(b, x, y, r, 12), 0.06, cols[k % len(cols)], 1 + k % 2)


def pool(b, x, y, r, rim, fill, shine):
    pts = blob(b, x, y, r / 1.13, 12, 0.12, b.u(0.75, 1))
    sc = lambda k, d=0.0: [(x + (p - x) * k + d, y + (q - y) * k + d) for p, q in pts]
    b.flat(sc(1.0), 0.10, rim, 1)
    b.flat(sc(0.86), 0.14, fill, 2)
    b.flat(sc(0.42, r * 0.17), 0.18, shine, 3)


def crack(b, x, y, ang, length, w, color, z=0.2, seg=7, under=None):
    """Zigzag ground crack, widest in the middle."""
    d, s = V((math.cos(ang), math.sin(ang))), V((-math.sin(ang), math.cos(ang)))
    c = [V((x, y)) + d * length * (i / seg - 0.5) + s * ((-1) ** i * b.u(0.4, 1.0) * length * 0.05 if 0 < i < seg else 0) for i in range(seg + 1)]
    for col, k, h in ((under, 2.2, z - 0.04), (color, 1.0, z)):
        if not col:
            continue
        hw = [w * k * math.sin(math.pi * i / seg) for i in range(seg + 1)]
        for i in range(seg):
            q = [c[i] + s * hw[i], c[i + 1] + s * hw[i + 1], c[i + 1] - s * hw[i + 1], c[i] - s * hw[i]]
            b.flat([c[0], q[1], q[2]] if i == 0 else [q[0], c[seg], q[3]] if i == seg - 1 else q, h, col)


def lane(b, base, stones, edge, half=14, rows=15, shade=2):
    ys = [-HY + 2 * HY * i / 14 for i in range(15)]
    b.flat([(-half + b.u(-1.2, 1.2), y) for y in ys] + [(half + b.u(-1.2, 1.2), y) for y in ys[::-1]], 0.08, base, shade)
    step = 2 * HY / rows
    for r in range(rows):  # flagstones, brick-offset
        y = -HY + step * (r + 0.5)
        for x in ((-7.2, 0, 7.2) if r % 2 else (-3.6, 3.6)):
            w, h = 3.2, step / 2 - 0.45
            b.flat([(x + sx * w * b.u(0.85, 1), y + sy * h * b.u(0.85, 1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.12, stones,
                   b.rnd.choice((1, 2, 2, 3)))
        for s in (-1, 1):
            b.flat(blob(b, s * 12.4, y, 1.3, 6, 0.15, 1.7), 0.16, edge)


def cloudwall(b, side, cols, rows, x0=217):
    for z, r0, r1, n in rows:
        for k in range(n):
            y, r = -HY + 2 * HY * (k + 0.5 + b.u(-0.2, 0.2)) / n, b.u(r0, r1)
            b.ico((min(r, x0 - 206), r, r * 0.8), (side * x0, y, z + b.u(-2, 2)), b.rnd.choice(cols), 2, 0.05)


def flatstar(b, x, y, r, col, z=0.14, spin=0.0, n=5, inner=0.42, shade=2):
    b.flat([(x + r * (1 if k % 2 == 0 else inner) * math.cos(spin + math.pi * k / n),
             y + r * (1 if k % 2 == 0 else inner) * math.sin(spin + math.pi * k / n)) for k in range(2 * n)], z, col, shade)


def rune(b, x, y, r, col, col2, z=0.12, n=24):
    b.flatring(x, y, r * 0.92, r, z, n, col)
    b.flatring(x, y, r * 0.62, r * 0.68, z, n, col)
    for k in range(8):
        a = TAU * k / 8
        b.flat([(x + r * q * math.cos(a + t), y + r * q * math.sin(a + t)) for q, t in ((0.7, 0), (0.8, 0.13), (0.9, 0), (0.8, -0.13))], z, col2)
    flatstar(b, x, y, r * 0.56, col2, z)


def lens(h, w, n=9, jag=0.28, spin=0):
    right, left = [], []
    for k in range(1, n):
        t = 2 * k / n - 1
        q = w * (1 - t * t) ** 0.75
        right.append((q * (1 + jag * (-1) ** (k + spin)), t * h))
        left.append((-q * (1 - jag * (-1) ** (k + spin)), t * h))
    return [(0, -h)] + right + [(0, h)] + left[::-1]


def orbs(b, count, cols, zlo, zhi, r0, r1):
    for k in range(count):
        b.ico(b.u(r0, r1), (b.u(-200, 200), b.u(-54, 38), b.u(zlo, zhi)), cols[k % len(cols)], 1, 0.05)


def skystars(b, count, cols, r0, r1):
    for k in range(count):
        r = b.u(r0, r1)
        b.star((b.u(-195, 195), b.u(-48, 40), b.u(30, 58)), r, r * 0.42, r * 0.35, cols[k % len(cols)], b.u(0, 1))


def column(b, x, y, z, h, r, broken=False):
    b.box((r * 2.7, r * 2.7, r * 0.6), (x, y, z + r * 0.3), "marbledk")
    if broken:
        b.lathe([(r, r * 0.5), (r * 0.86, h), (r * 0.6, h + r * 0.5), (0, h - r * 0.3)], 8, "marble", (x, y, z), jit=0.04)
    else:
        b.lathe([(r, r * 0.5), (r * 0.86, h - r * 0.7)], 8, "marble", (x, y, z))
        b.box((r * 2.6, r * 2.6, r * 0.8), (x, y, z + h - r * 0.35), "gold", taper=1.12)


# ------------------------------------------------------------------ zone 10: Mushroom Marsh
def shroom_house(b):
    b.lathe([(13, 0), (11, 1.2), (0, 2)], 12, "leafdk", jit=0.08)
    b.lathe([(8.6, 0.5), (7.4, 7), (6.4, 15), (6.0, 21)], 10, "cream")
    b.lathe([(5, 21), (16, 17.5), (18, 20), (15.6, 27), (9.5, 32.5), (4, 35), (0, 35.4)], 14, lambda i, j: "pink" if i == 0 else "purple")
    for a, r, z, t, s in [(0.2 + 1.257 * k, 12.6, 29.0, 41, 2.7) for k in range(5)] + [(0.8 + 1.257 * k, 16.4, 23, 70, 1.9) for k in range(5)]:
        a = (math.floor(a / TAU * 14) + 0.5) * TAU / 14
        b.cyl(s, s * 0.8, 1.4, 8, "bolt", polar(r * 0.975, a, z - 0.3), rot=(0, t, math.degrees(a)))
    door = [(-2.6, 0), (2.6, 0)] + [(2.6 * math.cos(a), 5.4 + 2.6 * math.sin(a)) for a in (0, 0.8, 1.57, 2.35, math.pi)]
    b.prism([(x * 1.3, y * 1.12) for x, y in door], (0, 7.2, 1.2), (0, 1, 0.06), 3.0, "stone")
    b.prism(door, (0, 7.6, 1.2), (0, 1, 0.06), 3.0, "wood")
    b.ico(0.45, (1.5, 9.3, 4.6), "gold", 1)
    for a, z, r in ((0.35, 11, 6.6), (math.pi - 0.35, 11, 6.6), (1.57, 14.8, 6.0)):
        for w, h, col in ((2.2, 1.0, "wooddk"), (1.6, 1.4, "bolt")):
            b.cyl(w, w, h, 8, col, polar(r, a, z), rot=(0, 90, math.degrees(a)))
    b.box((3, 3, 9), (7.5, -5, 30), "stone")
    b.box((3.8, 3.8, 1), (7.5, -5, 34.8), "stonedk")
    for k, r in enumerate((1.6, 2.2, 2.9)):
        b.ico(r, (7.6 + k * 1.6, -5 - k, 38 + k * 4), "cloud", 1)


def zone10(m):
    for side, b, hs in ((-1, m["Cliffs_L"], [14, 22, 17, 27, 19, 12, 23, 16]), (1, m["Cliffs_R"], [12, 18, 26, 15, 21, 28, 17, 20])):
        for k, (x, y, h, lx, lh) in enumerate(cliff(b, side, hs, "mud", "moss", ledge="leafdk")):
            if k % 2 == 0:
                b.shroom(x, y, b.u(9, 17), b.u(5, 6.5), ("cap", "purple", "pink", "teal")[k // 2 % 4], z=h - 1, n=10, lean=-side * 2, spots=6)
            else:
                b.tree(x + side, y, h, b.u(0.9, 1.3), "leafdk")
            for j in range(2):  # shelf fungus
                b.lathe([(0.6, -0.9), (3.4, 0), (3.0, 0.7), (0, 1.0)], 9, lambda i, j: "cream" if i == 0 else "coral",
                        (lx - side * 1.6, y + b.u(-5, 5), lh * (0.45 + 0.7 * j)))
            b.ico((3.2, 3.6, 2.4), (side * 206, y + b.u(-5, 5), 0.8), "leafdk" if k % 2 else "moss", 1, 0.1)
    b = m["Landmark_L"]  # the colossal toadstool
    b.lathe([(17, 0), (13, 1.8), (7, 3.4), (0, 4)], 12, "leafdk", L0, jit=0.08)
    b.shroom(-LX, LY, 34, 22, "cap", z=2, lean=3, n=16, gill="pink", spots=15)
    b.ring(L0 + V((1, 0, 26)), 3.6, 8.2, 0.7, "cream", (5, 4, 0), 14)
    for k in range(6):  # roots
        a = TAU * k / 6 + 0.3
        b.tube([L0 + polar(5, a, 8), L0 + polar(10, a, 3.4), L0 + polar(17, a, 0)], [2.2, 1.7, 0.6], 5, "cream")
    b.shroom(-196, -30, 21, 9.5, "teal", lean=2, n=11, spot="bolt", spots=8)
    b.shroom(-187, -44, 12, 6.5, "purple", lean=-1, n=10, gill="glow", spots=6)
    b.shroom(-197, 38, 18, 8.5, "amber", lean=1, n=10, spots=6)
    b.shroom(-186, 47, 10, 5.5, "pink", lean=1, n=10, spots=6)
    b = m["Landmark_R"]
    stamp(b, shroom_house, R0, 1.15, face(1))
    b.shroom(196, 40, 24, 10, "teal", lean=-2, n=11, spot="bolt", spots=8)
    b.shroom(185, 48, 12, 6.5, "cap", lean=-1, n=10, spots=6)
    b.shroom(196, -34, 19, 9, "pink", lean=-1, n=11, spots=8)
    b.shroom(186, -46, 10, 5.5, "amber", lean=1, n=10, spots=6)
    b = m["Ground"]
    patches(b, ["swamp", "marsh", "moss"], 16)
    for k in range(20):  # boardwalk
        y, w, e = -57 + 6 * k, b.u(12.2, 13.6), b.u(-0.3, 0.3)
        b.flat([(-w, y - 2.6 + e), (w, y - 2.6 - e), (w, y + 2.5), (-w, y + 2.5)], 0.12, "wood", b.rnd.choice((1, 2, 3)))
    for s in (-1, 1):
        b.flat([(s * 9.6, -60), (s * 10.6, -60), (s * 10.6, 60), (s * 9.6, 60)], 0.15, "wooddk", 1)
    for x, y, r in scatter(b, 13, 7, 13, 18):
        pool(b, x, y, r, "marsh", "swamp" if r < 10 else "teal", "lime")
        for j in range(3):  # lily pads
            a, q = TAU * (j + b.u(0, 0.5)) / 3, b.u(1.3, 2.1)
            px, py = x + r * 0.5 * math.cos(a), y + r * 0.42 * math.sin(a)
            b.flat([(px, py)] + [(px + q * math.cos(a + 0.4 + 5.5 * i / 8), py + q * math.sin(a + 0.4 + 5.5 * i / 8)) for i in range(9)], 0.2, "leaf")
    b = m["Sky"]
    orbs(b, 46, ["lime", "glow", "bolt", "pink"], 27, 58, 0.5, 1.2)
    for k in range(9):  # drifting parachute caps
        x, y, z, r = -135 + 33 * k + b.u(-9, 9), b.u(-40, 36), b.u(35, 56), b.u(3, 5)
        b.lathe([(r * 0.3, -r * 0.1), (r, 0), (r * 0.8, r * 0.5), (0, r * 0.8)], 9, lambda i, j: "cream" if i == 0 else ("pink", "purple", "cap")[k % 3], (x, y, z))
        for a in (0, 2.1, 4.2):
            b.tube([(x, y, z), V((x, y, z)) + polar(r * 0.6, a, -r * 1.4)], [0.22, 0.1], 3, "cream")


# ------------------------------------------------------------------ zone 11: Sunken Reef
def coral(b, x, y, z, s, col, n=5):
    for k in range(n):
        a, d, h = TAU * k / n + b.u(-0.3, 0.3), b.u(0.25, 0.8), b.u(5, 9) * s
        p = V((x, y, z - 0.5))
        q, t = p + polar(d * h * 0.4, a, h * 0.5), p + polar(d * h * 0.7, a, h)
        b.tube([p, q, t], [0.95 * s, 0.75 * s, 0.65 * s], 5, col)
        b.ico(0.95 * s, t, col, 1)
        b.tube([q, q + polar(h * 0.32, a + 1.6, h * 0.28)], [0.6 * s, 0.4 * s], 4, col)


def table_coral(b, x, y, z, s, col):
    b.lathe([(1.5 * s, 0), (0.8 * s, 3 * s), (5 * s, 5 * s), (5.6 * s, 5.8 * s), (0, 5.3 * s)], 10, col, (x, y, z - 0.5), jit=0.08)


def kelp(b, x, y, z, h, col):
    b.tube([(x + math.sin(i * 1.3) * 1.3, y + math.cos(i * 0.9), z + h * i / 6) for i in range(7)],
           [(1.5, 0.3), (2.0, 0.3), (1.6, 0.3), (1.9, 0.3), (1.4, 0.3), (1.2, 0.25), (0, 0)], 4, col, side=(0, 1, 0))


def fish(b, p, s, col, col2, yaw):
    def body(b):
        b.lathe([(0, -2.6), (1.0, -1.4), (1.25, 0), (0.9, 1.5), (0, 2.4)], 6, lambda i, j: col2 if i == 1 else col, rot=(-90, 0, 0), squash=(0.55, 1))
        b.prism([(-0.4, 0), (1.4, 1.7), (0.8, 0), (1.4, -1.7)], (0, -2.4, 0), (-1, 0, 0), 0.3, col2)
        b.prism([(-0.9, 1), (0.8, 1), (0.5, 2.1)], (0, 0, 0), (-1, 0, 0), 0.25, col2)
    stamp(b, body, p, s, yaw)


def jelly(b, p, r, col, col2):
    b.lathe([(r * 0.7, 0.1 * r), (r, 0), (r * 0.94, r * 0.45), (r * 0.55, r * 0.85), (0, r)], 9, lambda i, j: col2 if i == 0 else col, p)
    for k in range(5):
        q = V(p) + polar(r * 0.55, TAU * k / 5)
        b.tube([q, q + V((r * 0.25, 0, -r * 0.9)), q + V((-r * 0.15, 0, -r * 1.7)), q + V((r * 0.1, 0, -r * 2.4))], [r * 0.11, r * 0.09, r * 0.07, 0], 4, col2)


def ship(b):
    def sec(y, w, keel, deck):
        return [V((x, y, z)) for x, z in ((0, keel), (w * 0.7, keel + 2.5), (w, deck - 3), (w * 1.02, deck), (-w * 1.02, deck), (-w, deck - 3), (-w * 0.7, keel + 2.5))]
    b.loft([sec(-22, 5.5, 3, 18), sec(-17, 7, 1, 16), sec(-6, 8.3, 0, 13), sec(6, 8, 0, 13), sec(16, 5.6, 1.5, 15), sec(24, 0.7, 6, 19)],
           lambda i, j: "sand" if j == 3 else "wooddk" if j in (0, 6) or (i % 2 and j in (1, 5)) else "wood")
    for s in (-1, 1):  # gold gunwale and portholes
        b.tube([(s * 5.7, -22, 18.3), (s * 7.2, -17, 16.3), (s * 8.5, -6, 13.3), (s * 8.2, 6, 13.3), (s * 5.8, 16, 15.3), (0, 24.5, 19.5)], [0.6] * 6, 4, "gold")
        for y in (-12, -5, 2, 9):
            for r, h, col in ((1.4, 1.0, "gold"), (0.95, 1.3, "dark")):
                b.cyl(r, r, h, 8, col, (s * (7.4 if y < 6 else 6.7), y, 8.4), rot=(0, 90 * s, 0))
    b.box((10.5, 7, 7), (0, -18, 20), "wood", bevel=0.3)
    for x in (-3, 0, 3):
        b.box((1.8, 0.5, 2.6), (x, -14.4, 20.5), "bolt")
    for y, h in ((-6, 40), (8, 32)):
        b.tube([(0, y, 10), (0.4, y, h * 0.6), (0, y, h)], [1.0, 0.8, 0.5], 6, "wooddk")
        b.tube([(-9, y, h * 0.8), (9, y, h * 0.82)], [0.55, 0.45], 5, "wooddk")
        b.prism([(-8, 0), (-7.4, -9), (-4, -6.5), (-1, -11), (2, -7), (5, -12), (8.2, -8), (8, 0)], (0, y + 0.8, h * 0.8), (0, 1, 0), 0.4, "cream")
    b.box((5.6, 0.4, 3.4), (3, 8, 31), "red")
    b.tube([(0, 23, 18), (0, 33, 23)], [0.8, 0.3], 5, "gold")


def clam(b):  # open giant clam with a pearl, mouth towards +Y
    n, hub = 15, V((0, -11, 6))
    for rx, out in ((0, -1), (62, 1)):  # lower and upper shell; `out` is the bulging side
        mt = P.rotm((rx, 0, 0))
        edge, bulge = [], []
        for i in range(n):
            a, w, up = math.pi * (0.04 + 0.92 * i / (n - 1)), 1 if i % 2 else 0.86, 1.2 if i % 2 else -0.6
            p = V((17 * math.cos(a) * w, 21 * math.sin(a) * w, up))
            edge.append(hub + mt @ p)
            bulge.append(hub + mt @ V((p.x * 0.6, p.y * 0.55, 5 * out)))
        inner, back = hub + mt @ V((0, 6, 1.6 * out)), hub + mt @ V((0, -1.5, 2 * out))
        vs, fs, cs = edge + bulge + [inner, back], [], []
        for i in range(n - 1):
            fs += [[i, i + 1, 2 * n], [i + 1, i, n + i, n + i + 1], [n + i + 1, n + i, 2 * n + 1]]
            cs += ["pink" if i % 2 else "coral", "purple" if i % 2 else "reefdk", "purple"]
        fs += [[0, 2 * n, 2 * n + 1, n], [n - 1, 2 * n - 1, 2 * n + 1, 2 * n]]
        cs += ["purple", "purple"]
        b.add(vs, fs, cs)
        b.tube(edge, [1.0] * n, 5, "cream")
    b.ico(6, (0, -1, 10.5), "white", 3)


def zone11(m):
    cols = ["coral", "pink", "purple", "teal", "amber"]
    for side, b, hs in ((-1, m["Cliffs_L"], [16, 25, 20, 13, 24, 30, 18, 22]), (1, m["Cliffs_R"], [20, 14, 23, 29, 18, 25, 15, 24])):
        for k, (x, y, h, lx, lh) in enumerate(cliff(b, side, hs, "reefrock", "sand", ledge="reefdk")):
            if k % 3 == 0:
                table_coral(b, x, y, h, 1.25, cols[k % 5])
            elif k % 3 == 1:
                coral(b, x, y, h, 1.35, cols[(k + 1) % 5], 6)
            else:
                for j in range(3):
                    kelp(b, x + side * b.u(-2, 1), y + (j - 1) * 4, h - 0.5, b.u(16, 26), ("leafdk", "teal", "leaf")[j])
            table_coral(b, lx - side * 1.5, y + 3, lh * 0.8, 0.6, cols[(k + 2) % 5])
            coral(b, side * 206, y - 4, 0, 0.7, cols[(k + 3) % 5], 4)
            b.ico((3, 3.4, 2.6), (side * 205.8, y + 4, 0.6), "reefdk", 1, 0.12)
    b = m["Landmark_L"]
    stamp(b, ship, L0 + V((0, 0, 0.5)), 1.15, 200, tilt=(8, 14, 0))
    b.lathe([(22, 0), (16, 2), (9, 3), (0, 3.4)], 14, "sand", L0, jit=0.08, squash=(0.9, 1.3))
    coral(b, -197, -34, 0, 2.0, "pink", 6)
    table_coral(b, -194, 46, 0, 1.9, "purple")
    kelp(b, -202, -46, 0, 26, "leafdk"), kelp(b, -201, 34, 0, 32, "teal"), kelp(b, -203, 29, 0, 20, "leaf")
    b = m["Landmark_R"]
    b.lathe([(21, 0), (16, 1.6), (0, 3)], 14, "sand", R0, jit=0.08)
    stamp(b, clam, R0 + V((0, 0, 0.6)), 1.15, face(1))
    coral(b, 196, 40, 0, 2.2, "coral", 7)
    coral(b, 194, -40, 0, 1.8, "amber", 6)
    table_coral(b, 184, 49, 0, 1.6, "teal")
    kelp(b, 202, -28, 0, 30, "leafdk"), kelp(b, 203, -33, 0, 20, "leaf"), kelp(b, 203, 24, 0, 34, "teal")
    b = m["Ground"]
    patches(b, ["sand", "water", "deep"], 15)
    lane(b, "sand", "cream", "coral")
    pools = scatter(b, 10, 6, 11, 18)
    for x, y, r in pools:
        pool(b, x, y, r, "sand", "deep", "water")
    for x, y, r in scatter(b, 22, 1.6, 2.8, 17, avoid=pools):
        flatstar(b, x, y, r, ("coral", "amber", "pink")[int(r * 10) % 3], 0.2, b.u(0, 1))
    b = m["Sky"]
    for k, (cx, cy, cz, yaw) in enumerate(((-90, -10, 38, 70), (60, 15, 42, 250), (20, -30, 50, 95), (110, 20, 36, 280))):
        for j in range(6):
            fish(b, (cx + b.u(-11, 11), cy + b.u(-7, 7), cz + b.u(-5, 5)), b.u(0.9, 1.5), ("amber", "blue", "bolt", "coral")[k], "white", yaw)
    fish(b, (-42, 22, 50), 3.8, "deep", "astral", 75)
    for k, (x, y, z, r) in enumerate(((-120, 20, 48, 5.5), (-60, -28, 45, 4), (95, -25, 47, 5), (140, 30, 50, 6), (15, 30, 52, 4.5), (-150, -40, 46, 5))):
        jelly(b, (x, y, z), r, ("pink", "purple", "astral")[k % 3], ("white", "pink", "white")[k % 3])
    orbs(b, 24, ["astral", "white"], 26, 58, 0.5, 1.3)


# ------------------------------------------------------------------ zone 12: Thunder Plateau
def stormcloud(b, x, y, z, r, bolt_to=None):
    b.puff((x, y, z), r, "storm", 5)
    b.puff((x + r * 0.2, y, z + r * 0.45), r * 0.7, "slate", 3)
    if bolt_to is not None:
        b.bolt((x, y, z - r * 0.4), (x + b.u(-3, 3), y, bolt_to), 1.6, "bolt", 5)


def zone12(m):
    for side, b in ((-1, m["Cliffs_L"]), (1, m["Cliffs_R"])):
        ph, dy = 0.7 if side < 0 else 2.4, 6.2
        r = dy / 1.72
        for row, x in enumerate((209.6, 215, 220)):  # basalt columns
            for k in range(int(2 * HY / dy) + 1):
                y = -HY + dy * (k + (0.5 if row % 2 else 0))
                h = 12 + row * 7 + 11 * math.sin(y / 13 + ph) ** 2 + 9 * math.sin(y / 31 + ph) + b.u(-3, 4)
                b.lathe([(r * 1.02, 0), (r, h - 0.6), (r * 0.82, h)], 6, lambda i, j: "slatedk" if i == 0 and (k + row) % 3 == 0 else "slate" if i == 0 else "cloud",
                        (side * x, y, 0), phase=TAU / 12)
        b.box((3, 2 * HY, 10), (side * 218.5, 0, 5), "slatedk")
        for y in (-40, -4, 36):
            b.crystal((side * 213, y, 18), (-side * 0.25, 0, 1), 2.4, 24, "bolt", "white")
            b.crystal((side * 211, y + 5, 15), (-side * 0.5, 0.3, 1), 1.5, 15, "amber", "bolt")
        stormcloud(b, side * 207, -20, 56, 11, 28)
        stormcloud(b, side * 208, 26, 53, 10, 26)
    b, c = m["Landmark_L"], L0  # storm coil tower
    b.lathe([(19, 0), (18, 3), (14, 3.6), (13, 7), (9, 7.6), (0, 8)], 6, lambda i, j: "slate" if i % 2 else "slatedk", c)
    b.lathe([(7.5, 7), (5, 22), (3.4, 36), (2.2, 46)], 6, lambda i, j: ("slatedk", "slate", "slatedk")[i], c)
    for z, r in ((14, 10), (22, 8.4), (30, 6.8), (37, 5.4)):
        b.ring(c + V((0, 0, z)), r * 0.62, r, 0.9, "gold", (6, 5, 0), 12)
        b.ring(c + V((0, 0, z)), r * 0.9, r * 1.15, 0.4, "bolt", (6, 5, 0), 12)
    o = c + V((0, 0, 50))
    b.ico(6, o, "bolt", 2)
    b.ring(o, 7.6, 8.8, 0.5, "white", (24, 30, 0), 18)
    b.ring(o, 9.4, 10.4, 0.4, "astral", (-30, 12, 0), 18)
    for k in range(6):
        a = TAU * k / 6 + 0.52
        p = c + polar(17, a)
        b.lathe([(2.6, 0), (2.0, 13), (0, 17)], 4, lambda i, j: "slate" if i == 0 else "bolt", p)
        if k % 2 == 0:
            b.bolt(c + polar(4, a, 49), p + V((0, 0, 17)), 0.8, "bolt", 6, side=polar(1, a + 1.57))
    b, c = m["Landmark_R"], R0  # split peak struck by a giant bolt; the gap faces the lane and the entrance
    e, f = V((0.707, -0.707, 0)), V((0.707, 0.707, 0))
    for s in (-1, 1):
        rings = []
        for z, r, off in ((0, 12, 9), (9, 10.5, 10), (19, 8.8, 11.5), (30, 6.5, 13.5), (40, 3.8, 16)):
            rings.append([c + e * (s * off + r * (0.6 if s * math.cos(t) < 0 else 1) * math.cos(t)) + f * (r * 1.2 * math.sin(t)) + V((0, 0, z + (b.u(-1, 1) if z else 0)))
                          for t in [TAU * j / 9 for j in range(9)]])
        b.loft(rings, lambda i, j: "slatedk" if (i + j) % 3 == 0 else "slate")
        b.ico((4.6, 4.6, 2.0), c + e * (s * 16) + V((0, 0, 40)), "cloud", 1, 0.1)
    b.bolt(c + V((0, 0, 60)), c + V((0, 0, 2)), 4.0, "bolt", 7, side=e, amp=0.9)
    b.bolt(c - f * 2 + V((0, 0, 58)), c - f * 2 + V((0, 0, 4)), 2.0, "white", 7, side=e, amp=1.8)
    b.lathe([(19, 0), (15, 1.2), (6, 1.2), (0, 0.6)], 12, lambda i, j: "slatedk" if i == 0 else "bolt" if i == 2 else "amber", c, jit=0.1)
    stormcloud(b, LX, LY, 57, 13)
    for s, t in ((-1, m["Landmark_L"]), (1, b)):
        for x, y, h in ((198, -40, 22), (193, -47, 12), (199, 43, 24), (193, 50, 13)):
            t.crystal((s * x, y, 0), (s * 0.15, 0, 1), h * 0.16, h, "bolt" if h > 14 else "amber", "white")
    b = m["Ground"]
    patches(b, ["slate", "slatedk", "storm"], 13)
    lane(b, "slatedk", "slate", "bolt")
    plates = scatter(b, 9, 8, 13, 18)
    for x, y, r in plates:  # hex plates with a charge glyph
        for k, z, col, sh in ((1, 0.1, "slatedk", 1), (0.88, 0.13, "astral", 0), (0.8, 0.16, "slate", 2)):
            b.flat([(x + r * k * math.cos(TAU * j / 6), y + r * k * math.sin(TAU * j / 6)) for j in range(6)], z, col, sh)
        b.flat([(x + r * 0.5 * u, y + r * 0.5 * v) for u, v in ((0.2, 1), (-0.6, -0.1), (-0.05, -0.1), (-0.25, -1), (0.6, 0.2), (0.05, 0.2), (0.5, 1))], 0.2, "bolt")
    for x, y, r in scatter(b, 14, 8, 11, 18, avoid=plates):
        crack(b, x, y, b.u(0, 3), r * 2, 0.5, "bolt", 0.18)
    b = m["Sky"]
    for x, y, z, r, t in ((-120, 24, 54, 10, 30), (-70, -22, 52, 8, 28), (62, 26, 55, 11, 29), (118, -20, 53, 9, 28), (8, 34, 55, 9, 31)):
        stormcloud(b, x, y, z, r, t)
    for x, y, z, r in ((-98, 6, 36, 7), (92, 4, 38, 7.5), (-35, 34, 38, 6), (38, -10, 42, 5.5), (136, 38, 37, 7)):
        b.island((x, y, z), r, "slate", "slatedk", "storm", 7, 1.35)
        b.crystal((x + 1, y, z + 0.8), (0.1, 0, 1), 1.1, r * 1.1, "bolt", "white")
        b.crystal((x - 2, y + 1, z + 0.6), (-0.4, 0, 1), 0.7, r * 0.7, "amber", "bolt")


# ------------------------------------------------------------------ zone 13: Molten Core
def lavafall(b, side, y, h, w, x):
    rings = []
    for z, d, k in ((h + 0.6, 7, 0.75), (h + 0.8, 3.4, 0.8), (h * 0.55, 0.4, 1.0), (h * 0.2, -0.4, 1.1), (0.2, -2.2, 1.6)):
        rings.append([V((side * (x + d + t), y + s * w * k, z)) for s, t in ((-1, 0.8), (-0.4, -0.6), (0.4, -0.6), (1, 0.8), (0.5, 2), (-0.5, 2))])
    b.loft(rings, lambda i, j: "lavahot" if j == 1 else "magma" if j in (0, 2) else "lava")
    b.lathe([(w * 2.3, 0.0), (w * 2.0, 0.7), (0, 0.8)], 9, lambda i, j: "ash" if i == 0 else "magma", (side * (x - 2), y, 0), jit=0.1)


def zone13(m):
    for side, b, hs in ((-1, m["Cliffs_L"], [18, 30, 22, 38, 28, 17, 34, 24]), (1, m["Cliffs_R"], [22, 16, 33, 24, 40, 30, 20, 32])):
        for k, (x, y, h, lx, lh) in enumerate(cliff(b, side, hs, "basalt", "ash", ledge="lava")):
            if k % 3 == 1:
                lavafall(b, side, y, h, 3.4, abs(lx) - 2.4)
            else:
                for j in range(3):
                    b.cone((x + b.u(-2, 2), y + (j - 1) * 4.4, h - 2), (x - side * b.u(0, 5), y + (j - 1) * 6, h + b.u(9, 19)), b.u(2, 3.2), 5, "basalt" if j != 1 else "ash")
                b.plated((3.6, 3.8, 3.2), (side * 206, y, 1.6), "basalt", "lavahot", 1, 7, 0.12, 0.3, 0.16)
    b = m["Landmark_L"]  # the volcano
    streams = {0: 1, 3: 3, 4: 1, 7: 0, 8: 2, 11: 1, 14: 3, 15: 2}
    b.lathe([(26, 0), (21, 6), (16, 15), (11.6, 25), (8.8, 34), (8.2, 37), (6, 33), (0, 33)], 18,
            lambda i, j: "lavahot" if i >= 6 else "lava" if i == 5 or i >= streams.get(j, 9) else "ash" if (i + j) % 4 == 0 else "basalt", L0, jit=0.05)
    for k, (dx, dz, r) in enumerate(((0, 36, 5.6), (1.5, 43, 4.4), (0, 49, 3.4), (2, 54, 2.4))):
        b.ico(r, L0 + V((dx, 0, dz)), "lavahot" if k % 2 == 0 else "lava", 2, 0.06)
    for k in range(7):
        a = TAU * k / 7
        b.tube([L0 + polar(3, a, 35), L0 + polar(8, a, 47), L0 + polar(14, a, 44), L0 + polar(16.5, a, 37)], [2.0, 1.5, 1.0, 0], 5, "lava" if k % 2 else "magma")
    for k in range(9):
        b.ico((3, 3, 2.4), L0 + polar(25, TAU * k / 9 + 0.2, 1), "basalt", 1, 0.14)
    b, c = m["Landmark_R"], R0  # the caged planet core
    o = c + V((0, 0, 27))
    b.lathe([(22, 0), (20, 3), (16, 3.6), (14, 1.6), (0, 1.6)], 16, lambda i, j: ("basalt", "ash", "basalt", "magma")[i], c, jit=0.04)
    b.plated((13.5, 13.5, 13.5), o, "basalt", "lavahot", 3, 16, 0.03, 0.9, 0.12)
    b.lathe([(4, 1.5), (2.2, 6), (3, 14), (0, 15)], 9, "magma", c)
    b.ring(o, 17.5, 19.5, 1.0, "gold", (24, 14, 0), 30)
    b.ring(o, 20.4, 21.4, 0.7, "lava", (24, 14, 0), 30)
    for k in range(6):
        a = TAU * k / 6 + 0.25
        b.tube([c + polar(17, a, 1), c + polar(21.5, a, 13), c + polar(21, a, 28), c + polar(14.5, a, 42), c + polar(8, a, 47)],
               [3.0, 2.4, 2.0, 1.5, 0], 6, lambda i, j: "ash" if i == 1 else "basalt")
        b.ico(1.5, c + polar(22.6, a, 20), "lavahot", 1)
    for x, y, s in ((-197, -42, 2.8), (-196, 46, 2.4), (197, -42, 2.6), (196, 46, 2.3)):
        (m["Landmark_L"] if x < 0 else b).plated((s * 2.2, s * 2.2, s * 2), (x, y, s * 1.1), "basalt", "lavahot", 1, 7, 0.12, 0.3, 0.16)
    b = m["Ground"]
    patches(b, ["ash", "basalt"], 14)
    lane(b, "basalt", "ash", "lava", shade=1)
    pools = scatter(b, 11, 6, 12, 19)
    for x, y, r in pools:
        pool(b, x, y, r, "basalt", "lava", "lavahot")
    for x, y, r in scatter(b, 20, 8, 13, 18, avoid=pools):
        crack(b, x, y, b.u(0, 3.1), r * 2, 0.8, "magma", under="basalt")
    b = m["Sky"]
    for x, y, z, r in ((-110, 18, 42, 6.5), (-62, -24, 50, 4.5), (70, 22, 46, 7), (118, -18, 40, 5), (18, 32, 48, 5), (-20, 0, 56, 3.6), (136, 40, 50, 5)):
        b.plated((r, r, r * 0.9), (x, y, z), "basalt", "lavahot", 2, 10, 0.08, 0.4, 0.14)
        b.tube([(x, y, z - r * 0.8), (x + 0.6, y, z - r * 1.35), (x, y, z - r * 1.7)], [r * 0.24, r * 0.14, 0], 5, "magma")
    orbs(b, 44, ["lavahot", "lava", "magma"], 26, 58, 0.4, 1.1)


# ------------------------------------------------------------------ zone 14: Sky Ruins
def skyisle(b, x, y, z, r, fall, extra):
    b.island((x, y, z), r, "leaf", "stone", "dirt", 10, 1.4)
    if extra == "tree":
        b.tree(x - r * 0.3, y, z + r * 0.12, r * 0.16, "lime")
    else:
        column(b, x - r * 0.4, y, z + r * 0.1, r * 1.0, r * 0.12)
        column(b, x + r * 0.1, y + 1, z + r * 0.1, r * 0.6, r * 0.12, broken=True)
        b.star((x + r * 0.45, y, z + r * 0.75), r * 0.32, r * 0.14, r * 0.1, "gold")
    if fall:
        s, fx, fy = r * 0.17, x + r * 0.5, y - r
        b.tube([(fx, fy + r * 0.5, z + r * 0.13), (fx, fy + r * 0.08, z + r * 0.08), (fx, fy - r * 0.05, z - r * 0.7), (fx, fy - r * 0.05, z - r * 1.35)],
               [(s, 0.4), (s, 0.4), (s * 0.9, 0.35), (0, 0)], 4, "water", side=(1, 0, 0))


def temple(b):
    for k in range(3):
        b.box((40 - k * 3.4, 30 - k * 3.4, 1.6), (0, 0, 0.8 + 1.6 * k), "marble" if k % 2 == 0 else "marbledk")
    for x in (-13, -4.4, 4.4, 13):
        for y in (-9, 9):
            gone = (x, y) in ((13, 9), (4.4, -9))
            column(b, x, y, 4.8, 9 if gone else 21, 1.7, broken=gone)
    b.box((33, 24, 2.6), (-0.5, 0, 27), "marbledk", bevel=0.3)
    b.box((34.6, 25.4, 1.0), (-0.5, 0, 28.7), "gold")
    b.prism([(-17.5, 0), (17.5, 0), (0, 10)], (-0.5, 0, 29.2), (0, 1, 0), 22, "gold")
    b.prism([(-15, 0), (15, 0), (0, 8.6)], (-0.5, 0, 29.5), (0, 1, 0), 24, "marble")
    b.star((-0.5, 12.2, 33), 2.8, 1.2, 0.9, "star")
    b.lathe([(3.4, 4.8), (2.6, 6), (1.8, 9), (3, 10), (0, 10)], 8, "marbledk")
    b.crystal((0, 0, 11), (0, 0, 1), 2.4, 9, "astral", "white")


def halo_gate(b):
    o = V((0, 0, 28))
    b.lathe([(17, 0), (16, 2), (12, 2.4), (11, 4.6), (0, 5)], 12, lambda i, j: "marbledk" if i % 2 == 0 else "marble")
    b.ring(o, 15, 19, 1.7, lambda i, j: "gold" if i % 4 else "white", (90, 0, 0), 32)
    b.ring(o, 12.6, 13.8, 0.8, "star", (90, 0, 0), 32)
    b.cyl(12.6, 12.6, 0.6, 24, "astral", o + V((0, 0.3, 0)), rot=(90, 0, 0))
    b.star(o, 9.5, 4.2, 1.8, "white")
    for k in range(12):
        d = V((math.cos(TAU * k / 12), 0, math.sin(TAU * k / 12)))
        if d.z > -0.6:
            b.cone(o + d * 18.6, o + d * (27 if k % 2 == 0 else 23.5), 1.6, 4, "gold")
    for s in (-1, 1):  # wings
        for k in range(6):
            a, p = 0.15 + k * 0.2, V((s * 15, -1, 14 + k * 2.2))
            b.tube([p, p + V((s * (8 + k) * math.cos(a), -1, (8 + k) * math.sin(a))), p + V((s * (13 + 2 * k) * math.cos(a + 0.3), -1, (13 + 2.2 * k) * math.sin(a + 0.3)))],
                   [(1.6, 0.5), (1.9, 0.5), (0, 0)], 4, "white" if k % 2 else "cloud", side=(0, 0, 1))
        column(b, s * 14, 5, 2, 10, 1.6)
        b.ico(2, (s * 14, 5, 14), "star", 1)


def zone14(m):
    for side, b in ((-1, m["Cliffs_L"]), (1, m["Cliffs_R"])):
        cloudwall(b, side, ["cloud", "white"], [(3, 9, 12, 9), (12, 8, 11, 7), (21, 6, 9, 5)])
        b.box((3, 2 * HY, 12), (side * 218.5, 0, 6), "cloud")
        for k in range(5):  # aqueduct standing in the cloud bank
            column(b, side * 214, -48 + 24 * k, 6, 33 if k in (1, 2, 3) else 27, 2.5, broken=k in (0, 4))
        b.box((6.4, 56, 3.4), (side * 214, 0, 40.5), "marble", bevel=0.4)
        b.box((7.2, 57, 1.2), (side * 214, 0, 42.6), "gold")
        curve = [(9.4 * math.cos(math.pi * j / 8), 9.4 * math.sin(math.pi * j / 8)) for j in range(9)]
        for y in (-12, 12):
            b.prism([(-9.4, 0), (-11.9, 0), (-11.9, 11), (11.9, 11), (11.9, 0)] + curve[:-1], (side * 214, y, 28.5), (1, 0, 0), 3.4, "marbledk")
        b.puff((side * 211, -30, 48), 6, "white", 3)
        b.puff((side * 211, 34, 30), 7, "white", 3)
    stamp(m["Landmark_L"], temple, L0, 1.0, 235)
    stamp(m["Landmark_R"], halo_gate, R0, 0.92, face(1))
    for x, y, r in ((-196, -38, 7), (-186, -48, 5), (-197, 45, 7), (-186, 50, 5), (196, -38, 7), (186, -48, 5), (197, 46, 7), (186, 51, 5)):
        (m["Landmark_L"] if x < 0 else m["Landmark_R"]).puff((x, y, 1.6), r, "cloud", 4, squash=0.5)
    b = m["Ground"]
    patches(b, ["cloud", "marbledk", "astral"], 13)
    lane(b, "marbledk", "marble", "gold")
    rings = [(-85, 0, 26), (85, 0, 26)]
    for x, y, r in rings:
        rune(b, x, y, r, "gold", "star", 0.12, 28)
    for x, y, r in scatter(b, 16, 5, 9, 19, avoid=rings):  # cracked marble slabs
        q = b.u(0, 1.5)
        for k, z, col, sh in ((1, 0.1, "marbledk", 1), (0.86, 0.14, "marble", 2), (0.4, 0.18, "gold", 2)):
            b.flat([(x + r * k * math.cos(q + j * math.pi / 2), y + r * k * math.sin(q + j * math.pi / 2)) for j in range(4)], z, col, sh)
    b = m["Sky"]
    for k, (x, y, z, r) in enumerate(((-112, 22, 45, 10), (-58, -18, 50, 7), (56, 24, 47, 9.5), (112, -14, 43, 9), (4, 34, 52, 8), (138, 40, 50, 7), (-140, -38, 47, 7))):
        skyisle(b, x, y, z, r, k % 3 != 1, "ruin" if k % 2 else "tree")
    for k in range(9):
        b.puff((b.u(-190, 190), b.u(-45, 40), b.u(38, 58)), b.u(3, 5), "white", 3, 1, 0.55)


# ------------------------------------------------------------------ zone 15: Void Rift
def shard(b, base, tip, r, seam="magenta", n=5):
    p, q = V(base), V(tip)
    d = q - p
    quat, rings = d.to_track_quat("Z", "Y"), []
    for t, k in ((0, 1.0), (0.24, 0.94), (0.29, 0.88), (0.55, 0.7), (0.6, 0.64)):
        rings.append([p + d * t + quat @ polar(r * k * (1 + 0.15 * math.sin(j * 2.1)), 0.5 * t + TAU * j / n, r * 0.25 * math.sin(j * 1.9)) for j in range(n)])
    b.loft(rings + [[q]], lambda i, j: seam if i in (1, 3) else "obsidian")


def tear(b, c, normal, h, w):
    c, n = V(c), V(normal).normalized()
    for kh, kw, jag, spin, thick, col in ((1.12, 1.5, 0.5, 0, 1, "voidmid"), (1, 1.15, 0.34, 1, 2, "crystal"), (0.92, 0.9, 0.26, 1, 3, "magenta"), (0.82, 0.62, 0.24, 1, 4, "voidk")):
        b.prism(lens(h * kh, w * kw, 11, jag, spin), c, n, thick, col)
    r = V((0, 0, 1)).cross(n)
    for k in range(14):  # stars inside the tear
        t = -0.6 + 1.2 * ((k * 0.618) % 1)
        for s in (-1, 1):
            b.ico(0.35 + 0.3 * (k % 3), c + r * w * 0.42 * (1 - t * t) * math.sin(k * 2.4) + V((0, 0, t * h * 0.82)) + n * 2.1 * s, "white" if k % 2 else "astral", 1)


def zone15(m):
    for side, b, hs in ((-1, m["Cliffs_L"], [16, 24, 14, 28, 20, 30, 17, 23]), (1, m["Cliffs_R"], [22, 15, 27, 18, 31, 16, 25, 19])):
        for k, (x, y, h, lx, lh) in enumerate(cliff(b, side, hs, "voidk", "obsidian", ledge="crystal")):
            for j in range(3):
                yy = y + (j - 1) * 5
                shard(b, (x + b.u(-1, 1), yy, h - 5), (x - side * b.u(2, 9), yy + b.u(-4, 4), h + b.u(10, 28)), b.u(2.2, 3.6), "magenta" if (k + j) % 2 else "crystal")
            b.crystal((lx, y + 3, lh), (-side * 0.6, 0.2, 1), 1.2, 7, "magenta", "white")
            shard(b, (side * 208, y - 2, -1), (side * 203, y - 4, b.u(6, 12)), 2.2, "crystal")
    b = m["Landmark_L"]  # the great rift
    c, n = L0 + V((0, 0, 32)), V((0.72, -0.7, 0))
    r = V((0, 0, 1)).cross(n)
    tear(b, c, n, 26, 8.5)
    for k in range(18):  # shattered ring around it
        a, s = TAU * k / 18, b.u(1.8, 3.6)
        p = c + r * 19 * math.cos(a) + V((0, 0, 27 * math.sin(a))) + n * b.u(-3, 3)
        b.ico((s, s * 0.8, s * 1.3), p, "obsidian" if k % 3 else "tarhi", 1, 0.2, rot=(k * 40, k * 25, 0))
    b.lathe([(22, 0), (18, 2.4), (10, 3), (8, 1), (0, 1)], 14, lambda i, j: ("voidk", "obsidian", "crystal", "magenta")[i], L0, jit=0.1)
    for k in range(7):
        q = L0 + polar(17, TAU * k / 7 + 0.4)
        shard(b, q, q + polar(6, TAU * k / 7 + 0.4, b.u(9, 17)), 2.4)
    b, c, tl = m["Landmark_R"], R0 + V((0, 0, 34)), (24, -18, 0)  # black hole
    b.ico(10, c, "voidk", 3)
    for r0, r1, h, col, k in ((11.2, 13.2, 0.7, "white", 40), (13.4, 16.4, 0.6, "bolt", 40), (16.7, 20, 0.5, "pink", 36), (20.4, 23.6, 0.4, "magenta", 36), (24.2, 26.4, 0.3, "purple", 32)):
        b.ring(c, r0, r1, h, col, tl, k)
    ax = P.rotm(tl) @ V((0, 0, 1))
    for s in (-1, 1):
        b.tube([c + ax * s * 9, c + ax * s * 15, c + ax * s * 26], [2.6, 1.5, 0], 6, lambda i, j: "white" if i == 0 else "astral")
        b.tube([c + ax * s * 9.4, c + ax * s * 13], [4.0, 2.2], 8, "crystal")
    b.lathe([(18, 0), (14, 3), (6, 4), (0, 2)], 11, lambda i, j: "magenta" if i == 2 else "obsidian", R0, jit=0.12)
    for k in range(5):
        q = R0 + polar(13, TAU * k / 5)
        shard(b, q, q + polar(7, TAU * k / 5, 13), 2.4)
    for s, t in ((-1, m["Landmark_L"]), (1, b)):
        for x, y in ((198, -42), (197, 46)):
            shard(t, (s * x, y, 0), (s * (x - 3), y + b.u(-3, 3), b.u(19, 28)), 3.4)
            shard(t, (s * (x - 6), y + 4, 0), (s * (x - 10), y + 6, b.u(8, 13)), 2.0, "crystal")
    b = m["Ground"]
    patches(b, ["voidk", "voidmid", "obsidian"], 15)
    lane(b, "voidk", "voidmid", "magenta", shade=1)
    rings = [(-80, -4, 24), (80, -4, 24)]
    for x, y, r in rings:
        rune(b, x, y, r, "crystal", "magenta", 0.12, 26)
    for k, (x, y, r) in enumerate(scatter(b, 24, 8, 14, 18, avoid=rings)):
        crack(b, x, y, b.u(0, 3.1), r * 2, 0.9, "magenta" if k % 3 else "astral", 0.2, 8, under="voidk")
    b = m["Sky"]
    for x, y, z, r in ((-118, 20, 44, 9), (-70, -20, 52, 6), (64, 22, 48, 8), (116, -16, 43, 8), (-16, 34, 50, 7), (30, -4, 56, 5), (138, 42, 52, 6), (-138, -40, 49, 6)):
        b.island((x, y, z), r, "voidmid", "obsidian", "crystal", 7, 1.8)
        shard(b, (x, y, z), (x + r * 0.5, y, min(61, z + r * 1.4)), r * 0.3)
        b.crystal((x - r * 0.4, y, z), (-0.4, 0.1, 1), r * 0.13, r * 0.8, "magenta", "white")
    tear(b, (0, 47, 45), (0, -1, 0), 14, 3.6)  # small tear above the far end of the lane
    for k in range(60):  # debris spiral
        a, rad, s = k * 0.42, 24 + k * 1.9, b.u(0.6, 1.8)
        b.ico((s, s, s * 1.4), (rad * math.cos(a), max(-52, min(44, rad * 0.36 * math.sin(a))), 40 + 9 * math.sin(k * 1.7)), ("obsidian", "tarhi", "magenta")[k % 3], 1, 0.2)


# ------------------------------------------------------------------ zone 16: Starfall Expanse
def comet(b, p, d, r, L):
    p, d = V(p), V(d).normalized()
    b.plated((r, r, r), p, "meteor", "glow", 2, 9, 0.08, r * 0.08, 0.14)
    s = d.cross(V((0, 0, 1))).normalized()
    u = s.cross(d)
    for k in range(5):
        o = (s * math.cos(TAU * k / 5) + u * math.sin(TAU * k / 5)) * r * 0.7
        q = L * (1 if k % 2 == 0 else 0.7)
        b.tube([p + o - d * r * 0.1, p + o * 1.15 - d * q * 0.4, p + o * 0.7 - d * q], [r * 0.42, r * 0.32, 0], 5, ("astral", "white", "blue")[k % 3])
    b.tube([p - d * r * 0.5, p - d * L * 0.5, p - d * L * 1.2], [r * 0.7, r * 0.45, 0], 6, "white")


def zone16(m):
    for side, b, hs in ((-1, m["Cliffs_L"], [20, 30, 17, 26, 36, 22, 29, 18]), (1, m["Cliffs_R"], [18, 27, 35, 20, 30, 23, 33, 21])):
        for k, (x, y, h, lx, lh) in enumerate(cliff(b, side, hs, "nightdk", "night", ledge="nebula")):
            big = b.u(15, 24)
            b.crystal((x, y, h - 2), (-side * 0.12, b.u(-0.1, 0.1), 1), big * 0.15, big, "blue" if k % 2 else "astral", "white")
            b.crystal((x - side, y + 4, h - 2), (-side * 0.4, 0.4, 1), 1.9, big * 0.6, "nebula", "astral")
            b.crystal((x - side, y - 4, h - 2), (-side * 0.3, -0.5, 1), 1.7, big * 0.5, "astral", "white")
            b.crystal((lx, y + 2, lh), (-side * 0.7, 0.2, 1), 1.1, 6, "glow", "white")
            if k % 2:
                b.star((x - side * 8, y, h * 0.75), 2.4, 1.0, 0.8, "star")
            b.ico((3, 3.4, 2.6), (side * 206, y, 0.8), "nightdk", 1, 0.14)
    b, c = m["Landmark_L"], L0  # fallen star with its trail still burning
    b.lathe([(27, 0), (23, 5), (19, 5.4), (14, 1), (0, 0.8)], 18, lambda i, j: ("nightdk", "night", "nebula", "glow")[i], c, jit=0.06)
    comet(b, c + V((0, 0, 13)), (0.42, -0.42, -0.8), 12, 48)
    for k in range(10):
        a = TAU * k / 10
        b.crystal(c + polar(20, a, 2), polar(0.8, a, 1), 1.5, 6 + 5 * (k % 3), "astral" if k % 2 else "glow", "white")
    b, c = m["Landmark_R"], R0  # armillary star tower
    b.box((26, 26, 2.4), c + V((0, 0, 1.2)), "nightdk", bevel=0.5)
    b.box((20, 20, 2.4), c + V((0, 0, 3.6)), "night", bevel=0.5)
    b.lathe([(8, 4.5), (6.6, 8), (6.4, 9), (4.2, 20), (4.6, 21), (6, 23), (0, 23.4)], 8, lambda i, j: ("night", "gold", "nebula", "gold", "night", "gold")[i], c)
    o = c + V((0, 0, 40))
    b.star(o, 9.5, 4.3, 3.2, "star")
    for R, rot, col in ((14, (90, 0, 20), "gold"), (16.5, (70, 35, 0), "astral"), (19, (18, -24, 0), "gold")):
        b.ring(o, R, R + 1.5, 0.8, col, rot, 34)
        b.ico(2.3, o + P.rotm(rot) @ polar(R + 0.7, 0.8), "glow" if col == "gold" else "pink", 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.crystal(c + V((sx * 11, sy * 11, 2)), (sx * 0.15, sy * 0.15, 1), 1.8, 12, "astral", "white")
    for x, y, r in ((197, -42, 4.2), (196, 46, 4.4), (-197, -44, 4), (-197, 47, 4)):
        t = m["Landmark_L"] if x < 0 else b
        t.plated((r, r, r), (x, y, r * 0.6), "meteor", "glow", 1, 7, 0.12, 0.3, 0.14)
        t.crystal((x + 3, y + 3, 0), (0.2, 0.2, 1), 1.4, 12, "glow", "white")
    b = m["Ground"]
    patches(b, ["nightdk", "nebula", "night"], 14)
    lane(b, "nightdk", "night", "star", shade=1)
    bursts = [(-86, -2, 20), (90, 2, 20)]
    for x, y, r in bursts:  # impact rays
        b.flat(blob(b, x, y, 13, 14, 0.1), 0.09, "nightdk", 0)
        flatstar(b, x, y, r, "blue", 0.12, 0.2, 9, 0.35)
        flatstar(b, x, y, r / 2, "glow", 0.18, 0.4, 9, 0.5)
    spots = scatter(b, 28, 2, 3.6, 20, avoid=bursts)
    for x, y, r in spots:
        flatstar(b, x, y, r, "star" if r > 2.8 else "astral", 0.2, b.u(0, 1))
    for s in (-1, 1):  # constellation lines
        chain = sorted([p for p in spots if p[0] * s > 0], key=lambda p: p[0])
        for p, q in zip(chain, chain[1:]):
            a, e = V(p[:2]), V(q[:2])
            if (e - a).length < 60:
                w = (e - a).normalized()
                w = V((-w.y, w.x)) * 0.35
                b.flat([a + w, e + w, e - w, a - w], 0.15, "astral")
    b = m["Sky"]
    for p, r, L in (((-104, 14, 40), 4, 26), ((-46, -20, 48), 2.6, 18), ((52, 24, 44), 4.4, 28), ((110, -14, 41), 3.2, 24), ((12, 34, 50), 3, 18), ((132, 38, 46), 3, 20)):
        comet(b, p, (0.75, -0.3, -0.42), r, L)
    arc = [(9 * math.cos(a), 9 * math.sin(a)) for a in [0.9 + 4.5 * j / 14 for j in range(15)]]  # crescent moon
    p, q = V(arc[-1]), V(arc[0])
    bow = [(p.lerp(q, t) + V((-6.0, 0)) * math.sin(math.pi * t)) for t in [j / 12 for j in range(1, 12)]]
    b.prism(arc + bow, (-20, 40, 48), (0, -1, 0), 3, "star")
    skystars(b, 34, ("star", "white", "astral"), 0.9, 2.1)


# ------------------------------------------------------------------ zone 17: Cosmic Nebula
def galaxy(b, c, R, rot, arms=3, cols=("white", "pink", "magenta", "purple", "nebula"), t=0.6, w=2.6):
    m, c, seg = P.rotm(rot), V(c), 13
    for k in range(arms):
        pts, rad = [], []
        for i in range(seg + 1):
            q = i / seg
            pts.append(c + m @ polar(R * (0.12 + 0.88 * q), TAU * k / arms + 4.4 * q ** 0.85))
            rad.append((t * (1.4 - q), w * (0.75 + math.sin(math.pi * q)) * R / 20) if i < seg else (0, 0))
        b.tube(pts, rad, 6, lambda i, j: cols[min(len(cols) - 1, i * len(cols) // seg)], side=m @ V((0, 0, 1)))
    b.ico((R * 0.17, R * 0.17, R * 0.11), c, "white", 2, rot=rot)


def ringed(b, c, R, bands, rings, rot, n=16):
    b.ball(c, R, bands, rot, n)
    for r0, r1, h, col in rings:
        b.ring(c, R * r0, R * r1, R * h, col, rot, 36 if R > 8 else 20)


def zone17(m):
    neb = ["nebula", "purple", "crystal", "pink"]
    for side, b in ((-1, m["Cliffs_L"]), (1, m["Cliffs_R"])):
        b.box((3, 2 * HY, 16), (side * 218.5, 0, 8), "purple")
        cloudwall(b, side, neb, [(3, 10, 13, 8), (14, 9, 12, 6), (25, 8, 10, 5), (36, 6, 8, 4)])
        for k in range(6):
            y = -50 + 20 * k
            b.crystal((side * 213, y, 14), (-side * 0.25, b.u(-0.2, 0.2), 1), 2.4, b.u(22, 34), ("magenta", "astral", "glow")[k % 3], "white")
            b.star((side * 205, y + 9, 14 + 9 * (k % 3)), 2.6, 1.1, 0.8, "star", 0.3 * k)
    b = m["Back"]  # far wall of the last zone: nebula bank and the galaxy gate
    b.box((440, 3, 16), (0, 58.5, 8), "voidmid")
    for z, r0, r1, n in ((3, 11, 14, 14), (14, 9, 12, 11), (26, 7, 10, 9)):
        for k in range(n):
            x, r = -HX + 2 * HX * (k + 0.5 + b.u(-0.2, 0.2)) / n, b.u(r0, r1)
            if z < 20 or abs(x) > 34:
                b.ico((r * 1.15, 6.5, r * 0.8), (x, 57, z + b.u(-2, 2)), b.rnd.choice(neb), 2, 0.05)
    for k in range(12):
        x = -198 + 36 * k
        if abs(x) > 32:
            b.crystal((x, 56, 14), (b.u(-0.25, 0.25), -0.1, 1), 2.6, b.u(20, 32), ("magenta", "astral", "glow", "pink")[k % 4], "white")
    g = V((0, 54, 31))
    b.cyl(24, 24, 1.0, 32, "voidk", g + V((0, 1.5, 0)), rot=(90, 0, 0))
    b.ring(g, 23.5, 27.5, 2.2, lambda i, j: "star" if i % 5 == 0 else "gold", (90, 0, 0), 40)
    b.ring(g, 21.6, 22.8, 1.2, "glow", (90, 0, 0), 40)
    galaxy(b, g + V((0, -0.6, 0)), 20.5, (90, 0, 0), 3, t=0.9, w=2.0)
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        d = V((math.cos(a), 0, math.sin(a)))
        b.crystal(g + d * 27, d, 2.0, 5 if d.z > -0.5 else 3, "magenta", "white")
    for s in (-1, 1):
        b.box((9, 7, 8), (s * 27, 55, 4), "nebula", bevel=0.6, taper=0.85)
        b.box((7, 6, 8), (s * 27, 55, 11), "purple", bevel=0.6, taper=0.85)
    b, c = m["Landmark_L"], L0 + V((0, 0, 32))  # ringed giant
    ringed(b, c, 14.5, ["nebula", "purple", "crystal", "pink", "amber", "pink", "crystal", "purple", "nebula", "nebula"],
           ((1.28, 1.52, 0.03, "gold"), (1.56, 1.76, 0.022, "star"), (1.82, 1.94, 0.018, "pink")), (20, 24, 0), 20)
    b.ico(3.4, (-146, -26, 46), "astral", 2, 0.04)
    b.ico(2.2, (-196, 32, 52), "coral", 2, 0.04)
    for k in range(9):
        b.ico(b.u(5, 7.5), L0 + polar(12, TAU * k / 9, 2), neb[k % 4], 2, 0.05)
    b.lathe([(6, 4), (3, 10), (1.6, 16), (0, 19)], 8, lambda i, j: ("glow", "astral", "white")[i], L0)
    b, c = m["Landmark_R"], R0 + V((0, 0, 36))  # spiral galaxy over a crystal crown
    galaxy(b, c, 27, (28, -20, 0), 3, t=1.2, w=2.1)
    b.ring(c, 28.4, 29.4, 0.5, "glow", (28, -20, 0), 40)
    for k in range(9):
        a = TAU * k / 9
        b.ico(b.u(4.5, 7), R0 + polar(12, a, 2), neb[(k + 1) % 4], 2, 0.05)
        b.crystal(R0 + polar(8, a, 3), polar(0.45, a, 1), 1.8, 11 + 5 * (k % 3), ("magenta", "glow", "astral")[k % 3], "white")
    b.crystal(R0 + V((0, 0, 3)), (0, 0, 1), 3.4, 25, "pink", "white")
    b = m["Ground"]
    patches(b, ["purple", "nebula", "voidmid"], 14)
    lane(b, "voidmid", "nebula", "star", shade=1)
    discs = [(-84, -2, 26), (84, -2, 26)]
    for x, y, r in discs:  # painted galaxies
        s = 1 if x < 0 else -1
        b.flat(blob(b, x, y, 25, 16, 0.05), 0.09, "voidk", 1)
        for k in range(3):
            p = lambda q, o: (x + (3 + 19 * q + o) * math.cos(s * (TAU * k / 3 + 4 * q)), y + (3 + 19 * q + o) * math.sin(s * (TAU * k / 3 + 4 * q)))
            wd = lambda q: 2.4 * math.sin(math.pi * (0.1 + 0.86 * q))
            for i in range(9):
                q0, q1 = i / 9, (i + 1) / 9
                b.flat([p(q0, wd(q0)), p(q1, wd(q1)), p(q1, -wd(q1)), p(q0, -wd(q0))], 0.13, ("pink", "magenta", "crystal")[i // 3])
        b.flat(blob(b, x, y, 4.4, 10, 0.02), 0.18, "white", 3)
    for x, y, r in scatter(b, 34, 1.2, 2.8, 18, avoid=discs):
        flatstar(b, x, y, r, ("star", "astral", "pink")[int(r * 10) % 3], 0.2, b.u(0, 1), 4 if r < 2 else 5, 0.36)
    b = m["Sky"]
    ringed(b, (-104, 18, 45), 7, ["teal", "glow", "teal", "astral", "glow", "teal"], ((1.35, 1.7, 0.03, "white"),), (24, 16, 0), 12)
    ringed(b, (62, 26, 47), 8.5, ["amberdk", "amber", "coral", "amber", "gold", "amber"], ((1.3, 1.6, 0.03, "coral"), (1.68, 1.85, 0.02, "star")), (-20, 22, 0), 14)
    ringed(b, (112, -16, 42), 5, ["blue", "astral", "blue", "white", "blue"], ((1.4, 1.65, 0.04, "pink"),), (30, -10, 0), 10)
    ringed(b, (-52, -20, 52), 4.4, ["cap", "coral", "cap", "pink", "cap"], ((1.4, 1.7, 0.04, "gold"),), (16, -26, 0), 10)
    ringed(b, (136, 38, 51), 5, ["lime", "leaf", "lime", "leafdk", "leaf"], (), None, 10)
    ringed(b, (24, -34, 54), 3.2, ["purple", "crystal", "purple", "pink"], ((1.5, 1.8, 0.05, "glow"),), (20, 10, 0), 8)
    for x, y, z, r in ((-24, 20, 46, 6), (-134, -38, 42, 6), (92, 36, 36, 5.5)):
        b.island((x, y, z), r, "crystal", "voidmid", "nebula", 8, 1.6)
        b.crystal((x, y, z + 0.5), (0.1, 0, 1), r * 0.2, r * 1.4, "glow", "white")
        b.crystal((x - r * 0.4, y, z + 0.4), (-0.4, 0, 1), r * 0.14, r * 0.8, "pink", "white")
    skystars(b, 18, ("star", "white", "pink"), 0.9, 1.9)


# ------------------------------------------------------------------ hub
HUB_X, HUB_HIGH = 276, 336  # covers game x -276..276 and z 0..336, so its centre is at game z = 168
HUB_MID = HUB_HIGH / 2


def g(x, z, y=0.0):  # game (x, z, height) to Blender
    return V((x, HUB_MID - z, y))


def footprint(b, x, z, s, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    t = lambda u, v: (x + s * (u * ca - v * sa), HUB_MID - z + s * (u * sa + v * ca))
    b.flat([t(*p) for p in ((-0.9, -1.2), (0.9, -1.2), (1.2, 0.2), (0, 0.8), (-1.2, 0.2))], 0.15, "wood", 3)
    for a in (-0.6, 0, 0.6):
        p = lambda r, w: t(math.sin(a) * r + math.cos(a) * w, math.cos(a) * r - math.sin(a) * w)
        b.flat([p(1.15, -0.4), p(1.15, 0.4), p(2.0, 0.42), p(3.0, 0), p(2.0, -0.42)], 0.15, "wood", 3)


def lamp(b, x, z):  # the game keeps its 2.6 stud neon cube at y = 10
    b.lathe([(1.6, 0), (1.5, 0.8), (0.9, 1.2)], 8, "stone", g(x, z))
    b.lathe([(0.7, 1), (0.55, 7.6), (1.5, 8.4), (1.5, 8.65), (0, 8.65)], 8, lambda i, j: "wooddk" if i == 0 else "gold", g(x, z))
    for k in range(4):
        a = TAU * k / 4 + TAU / 8
        b.tube([g(x, z, 8.5) + polar(1.5, a), g(x, z, 10) + polar(2.3, a), g(x, z, 11.6) + polar(1.6, a)], [0.3, 0.26, 0.2], 4, "bone")
    b.lathe([(2.4, 11.5), (2.2, 12), (0, 13.8)], 8, "wooddk", g(x, z))


def banner(b, x, z, col):
    p = g(x, z)
    b.lathe([(1.1, 0), (0.9, 0.8), (0.4, 1), (0.36, 14)], 6, lambda i, j: "stone" if i < 2 else "wooddk", p)
    b.ico(0.8, p + V((0, 0, 14.4)), "gold", 1)
    b.box((5.4, 1.1, 0.45), p + V((0, 0, 12.8)), "wooddk")
    b.prism([(-2.2, 0), (2.2, 0), (2.2, -7), (0, -8.8), (-2.2, -7)], p + V((0, 0, 12.6)), (0, 1, 0), 0.9, col)
    for s in (-1, 1):  # bone emblem on both faces
        q = p + V((0, s * 0.5, 9.2))
        b.box((2.4, 0.3, 0.5), q, "white")
        for i in (-1, 1):
            b.box((0.8, 0.4, 1.2), q + V((i * 1.2, 0, 0)), "white")


def hedge(b, x0, x1, z, h=2.4):
    b.box((x1 - x0, 2.6, h), g((x0 + x1) / 2, z, h / 2), "leafdk", taper=0.98)
    n = max(2, int((x1 - x0) / 5.4))
    for k in range(n):
        b.ico((2.0, 1.7, 1.5), g(x0 + (x1 - x0) * (k + 0.5) / n, z, h - 0.1), "leaf" if k % 2 else "lime", 1, 0.08)


def flowerbed(b, x, z, w, cols):
    b.lathe([(w, 0), (w * 0.92, 0.5), (0, 0.6)], 7, "leafdk", g(x, z), jit=0.08, squash=(1.5, 0.75))
    for k in range(4):
        a = TAU * k / 4 + 0.4
        p = g(x, z) + V((w * 0.9 * math.cos(a), w * 0.42 * math.sin(a), 0.5))
        b.lathe([(0, 0), (1.1, 1.0), (0, 1.3)], 5, lambda i, j: "leaf" if i == 0 else cols[k % len(cols)], p)


def hub(m):
    b = m["Hills"]
    def hills(n, place, hs1, hs2):
        rings = []
        for k in range(n):
            h1, h2 = hs1[k % len(hs1)], hs2[k % len(hs2)]
            for q in (0, 1):
                sec = [(0.6, 0), (1.6, h1 * 0.55), (6, h1 * 0.6), (8.5, h1), (20, h1 + 1.5), (31, h2 * 0.86), (40, h2), (56, h2 * 0.7), (56, 0)]
                rings.append([place((k + q) / n, d + (b.u(-0.7, 0.7) if 1 < d < 56 else 0), z) for d, z in sec])
        cols = ("dirt", "grass", "dirt", "grass", "leafdk", "leafdk", "leafdk", "leafdk", "dirt")
        b.loft(rings, lambda i, j: ("leafdk" if j > 3 else "dirt") if i % 2 else cols[j])
    for s in (-1, 1):
        hills(9, lambda t, d, z, s=s: g(s * (220 + d), 280 * t, z), [12, 17, 14, 20, 15], [27, 34, 24, 38, 30, 26])
    hills(12, lambda t, d, z: g(-HUB_X + 2 * HUB_X * t, 280 + d, z), [15, 19, 14, 22, 17], [32, 38, 28, 30, 42, 35])
    trees = [(s * 236, z, 12, 1.8) for s in (-1, 1) for z in (30, 95, 160, 225)] + [(x, 295, 14, 1.9) for x in (-190, -128, -72, 72, 128, 190)]
    trees += [(s * 256, z, 27, 2.1) for s in (-1, 1) for z in (62, 205)] + [(x, 318, 30, 2.1) for x in (-140, -88, 90, 146)]
    for k, (x, z, y, s) in enumerate(trees):
        q = g(x, z)
        b.tree(q.x, q.y, y, s, ("leaf", "amber", "lime", "leafdk", "gold")[k % 5], sub=1)
    stamp(b, P.Prop_DinoSkull, g(0, 300, 15), 6.2)  # guardian skull above the monument
    for s in (-1, 1):  # tusks framing it
        b.tube([g(s * 30, 292, 10), g(s * 40, 290, 26), g(s * 38, 288, 44), g(s * 28, 287, 56)], [4, 3.6, 2.6, 0], 7, lambda i, j: "bone" if i else "bonedk")
    b.lathe([(24, 0), (17, 16), (10, 32), (7, 40), (5, 37), (0, 37)], 12, lambda i, j: "lavahot" if i == 4 else "lava" if i == 3 or (i == 2 and j % 4 == 0) else "basalt",
            g(-205, 311, 14), jit=0.05)
    for k, r in enumerate((5, 6.5, 8)):
        b.ico((r, r, r * 0.8), g(-203 + 5 * k, 314 + k, 58 + 8 * k), "cloud", 1, 0.06)

    b = m["Walls"]
    def run(p, q, inward):  # plinth and pickets between two points
        L, along_x = (q - p).length, abs(q.x - p.x) > abs(q.y - p.y)
        size = lambda t, h: (L, t, h) if along_x else (t, L, h)
        b.box(size(2.2, 3.0), (p + q) / 2 + V((0, 0, 1.5)), "stone", bevel=0.2)
        b.box(size(0.8, 0.7), (p + q) / 2 + V((0, 0, 4.4)) + V(inward) * 0.9, "wooddk")
        n = int(L / 6.4)
        for k in range(n):
            b.lathe([(3.1, 2.8), (3.1, b.u(5.6, 6.8)), (0, 8.8)], 4, "wood" if k % 3 else "palm", p.lerp(q, (k + 0.5) / n), phase=TAU / 8,
                    squash=(1.2, 0.42) if along_x else (0.42, 1.2))
    def post(x, z):
        b.lathe([(2.6, 0), (2.4, 2.4), (1.6, 2.8), (1.4, 8.6), (2.0, 9.2), (0, 9.6)], 5, lambda i, j: "stone" if i < 2 else "bone" if i == 2 else "bonedk", g(x, z))
        b.crystal(g(x, z, 9.2), (0, 0, 1), 1.1, 3.6, "amber", "gold", 5)
    for s in (-1, 1):
        run(g(s * 218.5, 2), g(s * 218.5, 278), (-s, 0, 0))
        for k in range(7):
            post(s * 218.5, 2.8 + 45.8 * k)
    run(g(-217, 278.5), g(217, 278.5), (0, 1, 0))
    for c in range(-4, 5):
        post(c * 46, 278)

    b = m["Plaza"]
    c = g(0, 145)
    b.flatring(c.x, c.y, 29.4, 32, 0.16, 40, lambda j: "stonedk" if j % 2 else "stone")
    b.flatring(c.x, c.y, 23.2, 29.4, 0.2, 32, lambda j: "cream" if j % 2 else "bone")
    b.flatring(c.x, c.y, 17, 23.2, 0.2, 24, lambda j: "bonedk" if j % 2 else "cream", a0=0.13)
    b.flatring(c.x, c.y, 14.4, 17, 0.26, 32, lambda j: "gold" if j % 2 else "amber")
    b.flat([(c.x + 14.4 * math.cos(TAU * k / 32), c.y + 14.4 * math.sin(TAU * k / 32)) for k in range(32)], 0.32, "cream", 3)
    for k in range(8):
        a = TAU * k / 8 + TAU / 16
        flatstar(b, c.x + 26.3 * math.cos(a), c.y + 26.3 * math.sin(a), 2.0, "amber", 0.26, a)
    for x, z in ((-21, 126), (21, 126), (-21, 164), (21, 164)):
        lamp(b, x, z)
    for k in range(6):  # dino tracks down the lane and along the street
        footprint(b, -4 if k % 2 else 4, 104 - 17 * k, 1.5, 0.12 if k % 2 else -0.12)
    for s in (-1, 1):
        for k in range(9):
            footprint(b, s * (44 + 18 * k), 141 if k % 2 else 149, 1.3, -s * math.pi / 2)
        kerb = [(13.4, z, 1.9) for z in range(10, 112, 6)] + [(10.6, z, 1.6) for z in range(180, 196, 5)]
        kerb += [(x, z, 1.0) for x in range(38, 212, 6) for z in (131.6, 158.4) if min(abs(x - 70), abs(x - 165)) > 8]
        for k, (x, z, sq) in enumerate(kerb):
            b.flat(blob(b, s * x, g(0, z).y, 1.3, 5, 0.12, sq), 0.17, "cream" if k % 3 == 0 else "stone")

    b = m["Monument"]  # wraps the game's hidden step, base and pillars
    c = g(0, 218)
    b.box((38.6, 46.6, 1.1), c + V((0, 0, 0.55)), "stonedk", bevel=0.2)
    b.box((37.4, 45.4, 1.0), c + V((0, 0, 1.52)), "stone", bevel=0.2)
    b.box((32.05, 40.0, 3.9), c + V((0, 0, 3.8)), "cream")
    b.box((33.4, 41.4, 0.3), c + V((0, 0, 5.85)), "gold", bevel=0.08)
    for s in (-1, 1):
        for y in (-12, 0, 12):
            b.ico((0.5, 2.0, 1.3), c + V((s * 16.1, y, 4)), "amber", 1)
        for z in (-21, 21):
            q = c + V((s * 17, z, 0))
            b.lathe([(2.4, 0), (2.3, 1.4), (1.5, 2.0), (1.4, 8.8), (2.2, 9.6), (2.2, 10.2), (0, 10.2)], 8, lambda i, j: "stone" if i < 2 else "bone" if i == 2 else "gold", q)
            for k in range(4):
                a = TAU * k / 4
                b.tube([q + polar(1.9, a, 9.8), q + polar(2.9, a, 11.6), q + polar(1.9, a, 14.2)], [0.42, 0.36, 0], 4, "bone")
    f = g(0, 257)  # fountain behind the monument
    b.lathe([(9.5, 0), (9.5, 1.8), (8.4, 1.8), (8.2, 1.2), (0, 1.2)], 16, lambda i, j: ("stone", "cream", "stone", "water")[i], f)
    b.lathe([(1.6, 1), (1.0, 4.4), (4.4, 5.4), (4.6, 5.9), (0, 5.6)], 12, lambda i, j: ("stone", "stone", "cream", "water")[i], f)
    b.lathe([(0.8, 5.4), (0.6, 8), (2.2, 8.8), (0, 8.8)], 10, lambda i, j: "stone" if i < 2 else "water", f)
    b.crystal(f + V((0, 0, 8.6)), (0, 0, 1), 1.0, 4, "amber", "gold")
    for k in range(6):
        a = TAU * k / 6
        b.tube([f + polar(4.4, a, 5.8), f + polar(5.6, a, 5.2), f + polar(6.2, a, 1.2)], [(0.8, 0.25), (0.9, 0.25), (1.0, 0.25)], 4, "water", side=polar(1, a + math.pi / 2))

    b = m["Decor"]
    cols = ["pink", "star", "purple", "white", "coral"]
    for s in (-1, 1):
        for row, z in ((-1, 128.6), (1, 161.4)):
            for x0, x1 in ((80, 107), (128, 155), (175, 197)):
                hedge(b, min(s * x0, s * x1), max(s * x0, s * x1), z)
            for x, col in ((44, "red"), (117, "purple"), (186, "teal")):
                banner(b, s * x, z + 4 * row, col)
            for x, w in ((54, 4), (97, 3.4), (138, 3.4)):
                flowerbed(b, s * x, z + 7 * row, w, cols[int(w * 5) % 3:])
            q = g(s * 191, z + 9 * row)
            b.tree(q.x, q.y, 0, 0.9, "gold" if row < 0 else "amber")
        for k, x in enumerate((44, 64, 124, 146, 180, 202)):
            flowerbed(b, s * x, 12.5 + (k % 2) * 1.5, 3.0, cols[k % 3:])


# ------------------------------------------------------------------ plot (front = +Y = game -Z)
def plot(m):
    b = m["Border"]
    def clasp(x, y, along_x, k):  # stone clasp over the plot-coloured game rim (1.5 wide, 1.4 high, centred at 44.25)
        b.box((4.0, 1.66, 1.75) if along_x else (1.66, 4.0, 1.75), (x, y, 0.875), "stone" if k % 2 else "cream", taper=0.95)
        b.lathe([(0.62, 1.7), (0.5, 2.05), (0, 2.35)], 6, "amber" if k % 2 else "bone", (x, y, 0))
    for k in range(9):
        clasp(44.17, -36 + 9 * k, False, k)
        clasp(-44.17, -36 + 9 * k, False, k)
        clasp(-36 + 9 * k, -44.17, True, k)
    b = m["Posts"]
    for sx in (-1, 1):
        for sy in (-1, 1):  # the plot-coloured neon cap (2 wide, y 5 to 6.2) stays on top
            c = V((sx * 44.25, sy * 44.25, 0))
            b.box((3.4, 3.4, 1.8), c + V((0, 0, 0.9)), "stonedk", bevel=0.2)
            b.lathe([(1.7, 1.6), (1.45, 4.3), (2.0, 4.7), (2.0, 5.0), (0, 5.0)], 8, lambda i, j: "bone" if i == 0 else "gold", c)
            for k in range(4):
                a = TAU * k / 4 + TAU / 8
                b.tube([c + polar(1.8, a, 4.8), c + polar(1.95, a, 6.0), c + polar(1.1, a, 7.3)], [0.34, 0.28, 0], 4, "bone")
    b = m["Tiles"]
    def tile(s, x, y, w, h, col):
        b.box((w - 0.5, h - 0.5, 0.22), (s * (x + w / 2), y + h / 2, 0.11), col, taper=0.96)
    for s in (-1, 1):
        for k in range(9):  # side checker beside the stations
            for j in range(2):
                tile(s, 33.8 + 4.5 * j, 38 - 5 * k, 4.5, 5, ("cream", "bonedk")[(k + j) % 2])
        for k in range(6):  # front doorstep and gate step, each side of the path
            tile(s, 6.8 + 4.5 * k, 38.4, 4.5, 4.8, ("bonedk", "cream")[k % 2])
            tile(s, 6.8 + 4.5 * k, 0.4, 4.5, 4, ("cream", "bonedk")[k % 2])
        for y in (34.5, 27.5, 13, 7):  # stones along the path
            b.flat(blob(b, s * 7.6, y, 1.0, 6, 0.1), 0.21, "stone")
        flatstar(b, s * 13, 33.5, 2.6, "amber", 0.21, 0.3)


# ------------------------------------------------------------------ pieces, export, preview
ZONE_MESHES = ["Cliffs_L", "Cliffs_R", "Landmark_L", "Landmark_R", "Ground", "Sky"]
ZB = (V((-HX, -HY, 0)), V((HX, HY, 62)))
PIECES = {f"Map_Zone_{10 + i}": (fn, ZONE_MESHES + (["Back"] if fn is zone17 else []), ZB, 16000)
          for i, fn in enumerate((zone10, zone11, zone12, zone13, zone14, zone15, zone16, zone17))}
PIECES["Map_Hub"] = (hub, ["Hills", "Walls", "Plaza", "Monument", "Decor"], (V((-HUB_X, -HUB_MID, 0)), V((HUB_X, HUB_MID, 90))), 16000)
PIECES["Map_Plot"] = (plot, ["Border", "Posts", "Tiles"], (V((-46, -46, 0)), V((46, 46, 10))), 3000)
FLOOR = {10: (80, 130, 110), 11: (70, 180, 200), 12: (110, 120, 150), 13: (130, 35, 25), 14: (215, 235, 255), 15: (35, 20, 60), 16: (40, 50, 120), 17: (75, 30, 120)}
# camera position, target, field of view in degrees
VIEWS = {"zone_wide": ((0, -300, 150), (0, -6, 4), 84), "zone_left": ((-88, -70, 26), (-186, 8, 27), 78), "zone_right": ((88, -70, 26), (186, 8, 27), 78),
         "hub_wide": ((0, 330, 235), (0, -20, 0), 62), "hub_eye": ((30, 90, 20), (0, -80, 14), 80), "hub_street": ((-20, 34, 12), (170, 4, 6), 80),
         "plot_wide": ((0, 84, 66), (0, -4, 0), 55), "plot_eye": ((30, 70, 16), (0, 0, 2), 60), "plot_corner": ((22, 62, 9), (44, 40, 3), 60)}


def stand_in(size, pos, rgb):  # preview only: the parts the game itself draws
    lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = V([v.co[i] * size[i] + pos[i] for i in range(3)])
    me = bpy.data.meshes.new("standin")
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.new("standin")
    mat.use_nodes = True
    n = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value = tuple(lin(c / 255) for c in rgb) + (1,)
    n.inputs["Roughness"].default_value = 0.9
    me.materials.append(mat)
    ob = bpy.data.objects.new("standin", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def stand_ins(name):
    path = (245, 215, 150)
    if name.startswith("Map_Zone_"):
        c = FLOOR[int(name[9:])]
        d = tuple(int(v * 0.7) for v in c)
        return [stand_in((440, 120, 4), (0, 0, -2), c), stand_in((5, 4, 18), (-23, -57, 9), d), stand_in((5, 4, 18), (23, -57, 9), d),
                stand_in((54, 5, 4), (0, -57, 20), d), stand_in((40, 1.5, 9), (0, -59.4, 22), (45, 35, 60)), stand_in((2, 1, 5), (6, -20, 2.5), (255, 220, 60))]
    if name == "Map_Hub":
        at = lambda size, x, z, y, c: stand_in(size, g(x, z, y), c)
        out = [at((440, 280, 4), 0, 140, -2, (110, 205, 85)), at((424, 26, 0.6), 0, 145, -0.2, path), at((26, 132, 0.6), 0, 66, -0.21, path), at((20, 60, 0.6), 0, 188, -0.21, path),
               at((440, 5, 0.6), 0, 0, -0.1, (255, 255, 255)), at((14, 26, 24), 0, 218, 18, (255, 246, 220)), at((26, 0.6, 3.4), 0, 197.8, 4, (120, 70, 40))]
        out += [at((2.6, 2.6, 2.6), x, z, 10, (255, 170, 40)) for x in (-21, 21) for z in (126, 164)]
        for i, x in enumerate((-70, 70, -165, 165)):
            for z, pen, walk in ((65, 45, 121), (225, 245, 169)):
                out += [at((90, 90, 0.6), x, z, -0.2, ((255, 150, 150), (255, 200, 140), (170, 200, 255), (210, 180, 255))[i]), at((82, 40, 0.6), x, pen, -0.14, (125, 205, 90)),
                        at((12, 24, 0.6), x, walk, -0.21, path)]
        return out
    red, wood = (255, 90, 90), (150, 95, 55)
    out = [stand_in((90, 90, 0.6), (0, 0, -0.2), (255, 148, 148)), stand_in((12, 47, 0.6), (0, 21.5, -0.14), (255, 236, 196)), stand_in((82, 39.5, 0.6), (0, -21.75, -0.14), (125, 205, 90)),
           stand_in((87, 1.5, 1.4), (0, -44.25, 0.7), red), stand_in((18, 1, 8), (-32, 43, 9.5), (190, 60, 60)), stand_in((82, 0.5, 4), (0, -2, 2), wood), stand_in((82, 0.5, 4), (0, -41.5, 2), wood)]
    for s in (-1, 1):
        out += [stand_in((1.5, 90, 1.4), (s * 44.25, 0, 0.7), red), stand_in((16, 16, 0.5), (s * 23, 17, 0), (255, 195, 70)), stand_in((5, 5, 5), (s * 23, 17, 2.5), (150, 160, 190)),
                stand_in((0.5, 39, 4), (s * 41, -21.7, 2), wood)] + [stand_in((2, 2, 1.2), (s * 44.25, t * 44.25, 5.6), (255, 170, 170)) for t in (-1, 1)]
    return out


def render(path, view, w=960, h=480):
    sc = bpy.context.scene
    pos, target, fov = VIEWS[view]
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.angle, cam.data.clip_end = math.radians(fov), 2000
    cam.location = pos
    cam.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def setup_scene():
    sc = bpy.context.scene
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(38), math.radians(18), math.radians(20))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.42, 0.66, 0.95, 1), 0.8
    sc.world = world
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"


def sheet(paths, out, cols=3, w=960, h=480):
    import numpy as np
    rows = math.ceil(len(paths) / cols)
    canvas = np.ones((rows * h, cols * w, 4), dtype=np.float32)
    for i, p in enumerate(paths):
        im = bpy.data.images.load(p)
        px = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        r, c = rows - 1 - i // cols, i % cols
        canvas[r * h:(r + 1) * h, c * w:(c + 1) * w] = px.reshape(h, w, 4)
        bpy.data.images.remove(im)
    im = bpy.data.images.new("sheet", cols * w, rows * h)
    im.pixels.foreach_set(canvas.ravel())
    im.scale(cols * w * 2 // 3, rows * h * 2 // 3)
    im.filepath_raw, im.file_format = out, "PNG"
    im.save()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a for a in args if a.startswith("Map_")]
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    os.makedirs(P.OUT, exist_ok=True)
    mat = P.make_material()
    mat.name = "MapPalette"
    setup_scene()
    bad, shots = [], []
    for name, (fn, meshes, bounds, cap) in PIECES.items():
        kind = "zone" if "Zone" in name else "hub" if "Hub" in name else "plot"
        views = [v for v in VIEWS if v.startswith(kind)]
        files = [os.path.join(TMP, f"{name}_{v}.png") for v in views]
        if not only or name in only:
            root = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(root)
            m = {k: B(k) for k in meshes}
            for k, b in m.items():
                b.rnd = random.Random(zlib.crc32((name + k).encode()))
            fn(m)
            obs = [o for o in (b.done(mat, root, bounds) for b in m.values()) if o]
            bpy.context.view_layer.update()
            tris = {o.name: len(o.data.polygons) for o in obs}
            lo, hi = P.world_bounds(root)
            print("STAT %-12s total=%5d %s x=[%.2f,%.2f] y=[%.2f,%.2f] z=[%.2f,%.2f]" % (name, sum(tris.values()), tris, lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
            if sum(tris.values()) > cap or max(tris.values()) > 9000 or abs(lo.x + hi.x) > 0.02 or abs(lo.y + hi.y) > 0.02 or abs(lo.z) > 0.001:
                bad.append(name)
            P.export(root)
            if "nopreview" not in args:
                extra = stand_ins(name)
                for v, f in zip(views, files):
                    render(f, v)
                for o in extra:
                    bpy.data.objects.remove(o)
            for o in obs + [root]:
                bpy.data.objects.remove(o)
        shots += files
    if "nopreview" not in args and all(os.path.exists(f) for f in shots):
        sheet(shots, os.path.join(P.OUT, "preview_map_b.png"))
    print("BAD", bad)


if __name__ == "__main__":
    main()
