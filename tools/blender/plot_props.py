"""Builds the base-plot and zone props for "Dig a Fossil and Grow a Dino".

Run headless from the project root:
  blender --background --factory-startup --python tools/blender/plot_props.py
Optional args after `--`: asset names to rebuild only those (skips the contact sheet).

1 unit = 1 stud, Z up, front = +Y, origin at ground centre, flat shaded.
Colour comes from one small palette texture; every face samples a single swatch.
"""
import math
import os
import random
import struct
import sys
import tempfile
import zlib

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "models")
MAX_TRIS = 900
V = Vector
TAU = math.tau

# ------------------------------------------------------------------ palette
COLORS = {
    "bone": "F6E6BE", "bonedk": "D9B987", "wood": "B8723C", "wooddk": "7A4826",
    "rope": "F0C868", "red": "EE3E3A", "white": "FFFFFA", "stone": "98A1B8",
    "stonedk": "646C88", "sand": "F2CF7E", "glow": "3DF5E6", "gold": "FFCB2E",
    "amber": "FF9D1C", "amberdk": "E86A12", "leaf": "55CC48", "leafdk": "2B9E4E",
    "lime": "B2E83E", "pink": "FF78B8", "purple": "8F52F0", "tar": "2E2540",
    "tarhi": "6B5796", "lava": "FF5218", "lavahot": "FFC428", "basalt": "54414E",
    "ice": "A4EAFF", "icedk": "46B2F5", "snow": "F2FBFF", "meteor": "6A5480",
    "crystal": "CC58FF", "obsidian": "33254F", "coral": "FF6A5C", "nebula": "5A48EA",
    "star": "FFEC62", "cap": "EE364C", "palm": "C98F4C", "teal": "17BFAA",
    "dark": "2A1E2C", "dirt": "95603C", "cream": "FFEBC8", "blue": "2F8BFF",
}
CNAMES = list(COLORS)
GRID, CELL, SHADES = 16, 8, 4


def ramp(hexcol):
    c = [int(hexcol[i:i + 2], 16) for i in (0, 2, 4)]
    mix = lambda t, k: tuple(round(a + (b - a) * k) for a, b in zip(c, t))
    return [mix((52, 20, 84), 0.26), mix((52, 20, 84), 0.10), tuple(c), mix((255, 252, 225), 0.24)]


def write_palette(path):
    size = GRID * CELL
    rows = [[(255, 0, 255)] * GRID for _ in range(GRID)]
    for i, name in enumerate(CNAMES):
        for s, rgb in enumerate(ramp(COLORS[name])):
            k = i * SHADES + s
            rows[k // GRID][k % GRID] = rgb
    raw = b""
    for y in range(size):
        raw += b"\0" + b"".join(bytes(rows[y // CELL][x // CELL]) for x in range(size))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def make_material():
    path = os.path.join(tempfile.gettempdir(), "plot_props_palette.png")
    write_palette(path)
    img = bpy.data.images.load(path)
    img.name = "plot_props_palette"
    img.pack()
    mat = bpy.data.materials.new("PlotPropsPalette")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ------------------------------------------------------------------ builder
def rotm(deg):
    return Euler([math.radians(a) for a in deg]).to_matrix() if deg else Matrix.Identity(3)


def polar(r, a, z=0.0):
    return V((r * math.cos(a), r * math.sin(a), z))


class Build:
    """Accumulates coloured closed parts into one mesh."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.c = self.bm.faces.layers.int.new("c")
        self.rnd = random.Random(zlib.crc32(name.encode()))

    def u(self, a, b):
        return self.rnd.uniform(a, b)

    def add(self, verts, faces, color, recalc=True):
        vs = [self.bm.verts.new(v) for v in verts]
        new = []
        for k, f in enumerate(faces):
            face = self.bm.faces.new([vs[i] for i in f])
            face[self.c] = CNAMES.index(color if isinstance(color, str) else color[k])
            new.append(face)
        if recalc:
            bmesh.ops.recalc_face_normals(self.bm, faces=new)
        return vs

    # rings: list of point lists; a one-point ring is an apex. color: str or fn(segment, side)
    def loft(self, rings, color, closed=False):
        fn = color if callable(color) else (lambda i, j: color)
        verts, start = [], []
        for r in rings:
            start.append(len(verts))
            verts += r
        faces, cols = [], []
        n = max(len(r) for r in rings)
        m = len(rings)
        for i in range(m if closed else m - 1):
            a, b = i, (i + 1) % m
            for j in range(n):
                k = (j + 1) % n
                ra = [start[a]] if len(rings[a]) == 1 else [start[a] + j, start[a] + k]
                rb = [start[b]] if len(rings[b]) == 1 else [start[b] + k, start[b] + j]
                if len(ra) + len(rb) > 2:
                    faces.append(ra + rb)
                    cols.append(fn(i, j))
        if not closed:
            for i, seg in ((0, 0), (m - 1, m - 2)):
                if len(rings[i]) > 1:
                    faces.append([start[i] + j for j in range(n)])
                    cols.append(fn(seg, 0))
        return self.add(verts, faces, cols)

    def lathe(self, profile, n, color, pos=(0, 0, 0), rot=None, jit=0.0, phase=0.0, squash=(1, 1)):
        m, p, rings = rotm(rot), V(pos), []
        for r, z in profile:
            if r <= 1e-4:
                rings.append([p + m @ V((0, 0, z))])
            else:
                ring = []
                for j in range(n):
                    q = polar(r * (1 + self.u(-jit, jit)), phase + TAU * j / n, z)
                    ring.append(p + m @ V((q.x * squash[0], q.y * squash[1], q.z)))
                rings.append(ring)
        return self.loft(rings, color)

    def cyl(self, r1, r2, h, n, color, pos=(0, 0, 0), rot=None, jit=0.0, phase=0.0):
        return self.lathe([(r1, 0), (r2, h)], n, color, pos, rot, jit, phase)

    def cone(self, base, tip, r, n, color):
        return self.tube([base, tip], [r, 0], n, color)

    def tube(self, pts, radii, n, color, closed=False, side=None, phase=0.0):
        """Sweep. radii items are floats or (width, thickness); `side` pins the width axis."""
        pts = [V(p) for p in pts]
        m, rings, prev = len(pts), [], None
        for i, p in enumerate(pts):
            if closed:
                t = pts[(i + 1) % m] - pts[i - 1]
            else:
                t = pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]
            t.normalize()
            ref = V(side) if side is not None else prev
            if ref is None:
                ref = V((1, 0, 0)) if abs(t.x) < 0.8 else V((0, 1, 0))
            s = (ref - t * ref.dot(t)).normalized()
            prev, nrm = s, t.cross(s)
            w, h = radii[i] if isinstance(radii[i], tuple) else (radii[i], radii[i])
            if w <= 1e-4:
                rings.append([p])
            else:
                rings.append([p + s * w * math.cos(phase + TAU * j / n) + nrm * h * math.sin(phase + TAU * j / n)
                              for j in range(n)])
        return self.loft(rings, color, closed)

    def ico(self, r, pos, color, sub=2, jit=0.0, rot=None):
        r = r if isinstance(r, tuple) else (r, r, r)
        t = bmesh.new()
        bmesh.ops.create_icosphere(t, subdivisions=sub, radius=1)
        m = rotm(rot)
        vs = [V(pos) + m @ V([a * b for a, b in zip(v.co * (1 + self.u(-jit, jit)), r)]) for v in t.verts]
        fs = [[v.index for v in f.verts] for f in t.faces]
        t.free()
        return self.add(vs, fs, color)

    def box(self, size, pos, color, rot=None, taper=1.0, bevel=0.0):
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1)
        for v in t.verts:
            k = taper if v.co.z > 0 else 1
            v.co = V((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2]))
        if bevel:
            bmesh.ops.bevel(t, geom=t.edges[:], offset=bevel, segments=1, affect="EDGES", profile=0.5)
        t.verts.index_update()
        m = rotm(rot)
        vs = [V(pos) + m @ v.co for v in t.verts]
        fs = [[v.index for v in f.verts] for f in t.faces]
        t.free()
        return self.add(vs, fs, color)

    def crystal(self, base, direction, r, h, color, tip=None, n=6, shoulder=0.68, foot=0.72):
        d = V(direction).normalized()
        q = d.to_track_quat("Z", "Y")
        a0 = self.u(0, TAU)
        ring = lambda rr, z: [V(base) + q @ polar(rr * (1 + 0.1 * math.sin(j * 2.4)), a0 + TAU * j / n, z)
                              for j in range(n)]
        apex = V(base) + q @ V((r * 0.18, r * 0.1, h))
        tip = tip or color
        return self.loft([ring(r * foot, 0), ring(r, h * shoulder), [apex]], lambda i, j: (color, tip)[i])

    def star(self, pos, big, small, thick, color, spin=0.0):
        p = V(pos)
        vs = [p + V((0, thick, 0)), p - V((0, thick, 0))]
        for j in range(10):
            a = math.pi / 2 + spin + j * math.pi / 5
            r = small if j % 2 else big
            vs.append(p + V((r * math.cos(a), 0, r * math.sin(a))))
        fs = [[c, 2 + j, 2 + (j + 1) % 10] for c in (0, 1) for j in range(10)]
        return self.add(vs, fs, color)

    def frond(self, base, ang, length, up, droop, width, segs, color, thick=0.16, notch=0.5):
        """Serrated arching leaf: z = up*t - droop*t^2 along `ang`."""
        d, pts, rad = polar(1, ang), [], []
        for i in range(segs + 1):
            t = i / segs
            pts.append(V(base) + d * length * t + V((0, 0, up * t - droop * t * t)))
            w = width * math.sin(math.pi * min(1, 0.16 + 0.84 * t)) ** 0.8 * (1 if i % 2 else notch)
            rad.append((0, 0) if i == segs else (max(w, 0.12), thick * (1 - 0.6 * t)))
        return self.tube(pts, rad, 4, color, side=polar(1, ang + math.pi / 2))

    def plated(self, r, pos, rock, core, sub=1, plates=9, jit=0.12, gap=0.12, depth=0.14, rot=None):
        """Irregular rock plates just over a glowing core, so the gaps read as hot cracks."""
        t = bmesh.new()
        bmesh.ops.create_icosphere(t, subdivisions=sub, radius=1)
        t.faces.ensure_lookup_table()
        seeds = []  # evenly spread cell centres (golden spiral, nudged)
        for k in range(plates):
            z = 1 - 2 * (k + 0.5) / plates
            seeds.append((polar(math.sqrt(1 - z * z), k * 2.39996, z) + V([self.u(-0.22, 0.22) for _ in range(3)])).normalized())
        cell = [max(range(plates), key=lambda k: f.calc_center_median().normalized().dot(seeds[k])) for f in t.faces]
        m, p = rotm(rot), V(pos)
        for v in t.verts:
            v.co = m @ V([a * b for a, b in zip(v.co * (1 + self.u(-jit, jit)), r)])
        self.add([p + v.co * (1 - depth * 0.66) for v in t.verts], [[v.index for v in f.verts] for f in t.faces], core)
        for k in range(plates):
            fs = [f for f in t.faces if cell[f.index] == k]
            if not fs:
                continue
            verts = sorted({v for f in fs for v in f.verts}, key=lambda v: v.index)
            c = sum((v.co for v in verts), V()) / len(verts)
            lift = 1 + self.u(0.02, 0.06)
            idx, top, low = {}, [], []
            for v in verts:
                idx[v] = len(top)
                rim = any(cell[f.index] != k for f in v.link_faces)
                q = v.co + (c - v.co).normalized() * gap if rim else v.co
                top.append(p + q * lift)
                low.append(p + q * (1 - depth * 1.5))
            faces, n = [], len(top)
            for f in fs:
                faces.append([idx[v] for v in f.verts])
                for l in f.loops:
                    if cell[l.link_loop_radial_next.face.index] != k:
                        a, b = idx[l.vert], idx[l.link_loop_next.vert]
                        faces.append([b, a, a + n, b + n])
            self.add(top + low, faces, rock, recalc=False)
        t.free()

    def finish(self, mat, origin=(0, 0, 0), name=None, clamp=True):
        bm = self.bm
        if clamp:
            for v in bm.verts:
                v.co.z = max(v.co.z, 0.0)
        for v in bm.verts:
            v.co -= V(origin)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        dead = [f for f in bm.faces if f.calc_area() < 1e-6]
        bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY")
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            f.smooth = False
            nz = f.normal.z
            s = 1.75 + (0.75 if nz > 0.55 else 0) - (1.0 if nz < -0.35 else 0) + self.u(-0.7, 0.7)
            k = f[self.c] * SHADES + max(0, min(SHADES - 1, round(s)))
            cx, cy = (k % GRID + 0.5) / GRID, 1 - (k // GRID + 0.5) / GRID
            for j, l in enumerate(f.loops):  # tiny non-degenerate triangle inside the swatch
                a = TAU * j / 3
                l[uv].uv = (cx + 0.2 / GRID * math.cos(a), cy + 0.2 / GRID * math.sin(a))
        name = name or self.name
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.attributes.remove(me.attributes["c"])
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        bpy.context.scene.collection.objects.link(ob)
        return ob


# ------------------------------------------------------------------ shared bits
def bone_post(b, x, y, h, r, n=6):
    """Femur-like upright with knuckles on top."""
    b.lathe([(r * 1.35, 0), (r, h * 0.18), (r * 0.85, h * 0.6), (r * 1.15, h * 0.88), (r * 0.7, h)], n, "bone", (x, y, 0))
    for s in (-1, 1):
        b.ico(r * 0.95, (x + s * r * 0.75, y, h), "bone", 1)


def lashing(b, x, y, z, r, h=0.5):
    b.lathe([(r * 0.8, 0), (r, h * 0.25), (r, h * 0.75), (r * 0.8, h)], 6, "rope", (x, y, z - h / 2))


def flower(b, pos, r, petal, rot=None, n=5):
    m, p = rotm(rot), V(pos)
    pts = []
    for j in range(n * 2):
        pts.append(polar(r if j % 2 else r * 0.5, TAU * j / (n * 2), r * 0.1 if j % 2 else 0))
    b.loft([[p + m @ (q - V((0, 0, r * 0.25))) for q in pts], [p + m @ (q + V((0, 0, r * 0.1))) for q in pts]], petal)
    b.ico(r * 0.34, p + m @ V((0, 0, r * 0.14)), "gold", 1)


def pebbles(b, count, rmin, rmax, size, color):
    for i in range(count):
        a = TAU * (i + b.u(-0.25, 0.25)) / count
        s = b.u(*size)
        b.ico((s, s * b.u(0.8, 1.1), s * 0.8), polar(b.u(rmin, rmax), a, s * 0.35), color, 1, 0.12)


# ------------------------------------------------------------------ base plot
def IncubatorPedestal(b):
    prof = [(0, 0), (4, 0), (4, 0.55), (3.45, 0.85), (2.75, 0.95), (2.6, 1.3), (2.6, 1.65), (2.75, 1.95),
            (3.5, 2.25), (3.5, 2.6), (3.2, 2.86), (2.6, 2.86), (2.45, 3.0), (0, 3.0)]
    cols = ["stonedk", "stonedk", "stone", "stone", "stonedk", "glow", "stonedk", "stone", "stone", "gold",
            "glow", "gold", "cream"]
    b.lathe(prof, 16, lambda i, j: cols[i], phase=TAU / 32)
    for k in range(4):  # bone claws bracing the bowl
        a = TAU * k / 4 + TAU / 8
        b.tube([polar(3.5, a, 0.6), polar(3.72, a, 1.25), polar(3.72, a, 2.0), polar(3.45, a, 2.72)],
               [0.42, 0.34, 0.3, 0], 5, "bone")
    for k in range(4):  # amber studs on the foot, one facing front
        a = TAU * k / 4 + TAU / 4
        b.ico((0.42, 0.42, 0.42), polar(3.62, a, 0.68), "amber", 1)


def PenFence(b):
    for z, y in ((1.35, 0.0), (2.85, 0.0)):  # rails end exactly at x = +-4 so segments tile
        b.box((8, 0.34, 0.62), (0, y, z), "wood")
    bone_post(b, -2, 0, 4.1, 0.46)
    b.lathe([(0.56, 0), (0.5, 3.7), (0, 4.35)], 6, lambda i, j: "wooddk" if i == 0 else "wood", (2, 0, 0))
    for x in (-2, 2):
        for z in (1.35, 2.85):
            lashing(b, x, 0, z, 0.68, 0.55)
    for x in (-3, -1, 1, 3):
        b.lathe([(0.2, 0.55), (0.27, 1.4), (0.22, 2.8), (0, 3.7)], 5, "bone", (x, 0.3, 0))


def PenGate(b, mat):
    f = Build("Frame")
    f.rnd = b.rnd
    for s in (-1, 1):
        f.lathe([(0.52, 0), (0.52, 0.5), (0.45, 0.7), (0.42, 6.6), (0, 7.1)], 6,
                lambda i, j: "stone" if i < 2 else "wooddk", (s * 3.38, 0, 0), phase=TAU / 12)
        lashing(f, s * 3.38, 0, 5.9, 0.62, 0.9)
        f.tube([(s * 3.4, 0.35, 5.6), (s * 3.56, 0.4, 7.2), (s * 2.9, 0.4, 8.6), (s * 1.5, 0.4, 9.3)],
               [0.36, 0.42, 0.32, 0], 6, "bone")
    f.box((6.9, 0.6, 0.75), (0, 0, 5.95), "wood", bevel=0.1)
    # small skull badge on the beam
    f.ico((0.95, 0.6, 0.8), (0, 0.42, 6.35), "bone", 2)
    f.box((1.0, 0.55, 0.6), (0, 0.62, 5.65), "bone", bevel=0.1)
    for s in (-1, 1):
        f.ico((0.26, 0.2, 0.28), (s * 0.4, 0.92, 6.35), "dark", 1)
        f.cone((s * 0.7, 0.4, 6.8), (s * 1.35, 0.5, 7.55), 0.26, 5, "bonedk")
        f.cone((s * 0.28, 0.72, 5.4), (s * 0.28, 0.78, 5.0), 0.14, 4, "white")
    frame = f.finish(mat, name="Frame")
    parts = [frame]
    for s, nm in ((-1, "DoorL"), (1, "DoorR")):
        d = Build(nm)
        d.rnd = b.rnd
        hx = s * 2.85  # hinge line, clear of the post
        cx = hx - s * 1.4
        for z in (1.1, 3.5):
            d.box((2.8, 0.32, 0.5), (cx, 0, z), "wood")
        d.box((3.2, 0.26, 0.42), (cx, -0.02, 2.3), "wooddk", rot=(0, s * 43, 0))
        for k in range(4):
            x = hx - s * (0.32 + k * 0.71)
            d.lathe([(0.27, 0.3), (0.3, 1.2), (0.24, 3.6), (0, 4.6 + 0.2 * k)], 5, "bone", (x, 0.2, 0))
        for z in (1.1, 3.5):
            d.cyl(0.2, 0.2, 0.6, 6, "gold", (hx, 0, z - 0.3))
        parts.append(d.finish(mat, origin=(hx, 0, 0), name=nm))
    root = bpy.data.objects.new("PenGate", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    b.bm.free()
    return root


def TrainingBoulder(b):
    c = V((0, 0, 2.85))
    vs = b.ico((3.1, 2.8, 3.0), c, "stone", 2, 0.07)
    faces = {f for v in vs for f in v.link_faces}
    idx = {v: i for i, v in enumerate(vs)}
    tree = BVHTree.FromPolygons([v.co.copy() for v in vs], [[idx[v] for v in f.verts] for f in faces])

    def surf(d, off=0.0):
        d = V(d).normalized()
        return tree.ray_cast(c + d * 9, -d)[0] + d * off

    def loop(ax, ay, n=18):
        ax, ay = V(ax).normalized(), V(ay).normalized()
        b.tube([surf(ax * math.cos(TAU * j / n) + ay * math.sin(TAU * j / n), 0.16) for j in range(n)],
               [0.25] * n, 5, "rope", closed=True)

    loop((1, 0, 0.12), (0, 1, 0))
    loop((0.25, 0, 1), (0, 1, 0))
    y = surf((0, 1, 0)).y
    face = [(1.55, 0.34, "wood"), (1.3, 0.46, "red"), (0.9, 0.55, "white"), (0.48, 0.64, "red")]
    for r, d, col in face:
        b.cyl(r, r * 0.97, d + 0.3, 12, col, (0, y - 0.3, c.z), rot=(-90, 0, 0))
    pebbles(b, 5, 2.5, 3.0, (0.35, 0.6), "stonedk")


# ------------------------------------------------------------------ zone props
def Prop_AmberTree(b):
    b.tube([(0, 0, -0.2), (0.2, 0, 1.2), (-0.3, 0.1, 4), (0.4, 0, 7), (0.1, 0, 9.5)], [1.5, 0.95, 0.75, 0.65, 0.4], 7, "wooddk")
    for a in (0.4, 2.3, 4.4):
        b.tube([polar(0.4, a, 1.0), polar(1.7, a, 0.35), polar(2.5, a, -0.1)], [0.6, 0.4, 0.1], 5, "wooddk")
    tips = [(3.0, 0.3, 8.3, 2.0), (-2.9, 0.7, 7.6, 1.9), (0.3, -2.4, 8.7, 1.9), (0.2, 0.3, 11.2, 2.7)]
    for x, y, z, r in tips[:3]:
        b.tube([(0, 0, 5.2), (x * 0.55, y * 0.55, 6.2), (x, y, z)], [0.5, 0.38, 0.25], 5, "wooddk")
    for k, (x, y, z, r) in enumerate(tips):
        b.ico((r, r, r * 0.78), (x, y, z), ("amber", "amber", "gold", "amber")[k], 2, 0.07)
    for x, y, z, s in ((0.55, 0.62, 3.2, 0.5), (-0.7, 0.6, 5.0, 0.42), (0.85, 0.2, 5.6, 0.36)):  # sap drops on bark
        b.lathe([(0, -s * 0.9), (s * 0.8, -s * 0.35), (s * 0.7, s * 0.3), (0, s * 1.5)], 6, "gold", (x, y, z))
    for x, y, z in ((2.9, 0.6, 5.9), (-2.8, 1.0, 5.3)):  # hanging amber beads
        b.tube([(x, y, z), (x, y, z + 1.4)], [0.07, 0.07], 3, "wooddk")
        b.lathe([(0, -0.7), (0.5, -0.2), (0.4, 0.3), (0, 0.8)], 6, "gold", (x, y, z))


def Prop_MeadowBush(b):
    blobs = [(0, 0, 1.6, 1.8, "leaf"), (1.7, 0.3, 1.1, 1.3, "leafdk"), (-1.7, 0.2, 1.15, 1.35, "leaf"),
             (0.4, 1.3, 0.95, 1.15, "lime"), (-0.3, -1.3, 1.1, 1.3, "leafdk")]
    for x, y, z, r, c in blobs:
        b.ico((r, r, r * 0.92), (x, y, z), c, 2, 0.06)
    for (x, y, z), rot, c in (((0.1, 0.6, 3.15), (-20, 5, 0), "pink"), ((1.9, 1.1, 2.1), (-45, 25, 0), "white"),
                              ((-1.7, 1.15, 2.1), (-45, -15, 0), "pink"), ((0.55, 2.3, 1.45), (-65, 10, 0), "white"),
                              ((-0.7, -1.4, 2.4), (15, -10, 0), "white")):
        flower(b, (x, y, z), 0.62, c, rot)


def Prop_TarBubble(b):
    b.lathe([(4.0, 0), (3.7, 0.32), (3.0, 0.42), (0, 0.42)], 14, "tar", jit=0.09)
    b.lathe([(2.35, 0.38), (2.25, 1.3), (1.75, 2.3), (0.95, 2.95), (0, 3.15)], 12, lambda i, j: "tarhi" if i > 1 else "tar",
            (-0.4, -0.2, 0))
    b.ico((0.5, 0.18, 0.62), (0.25, 1.48, 2.1), "white", 1, rot=(38, 0, -20))  # cartoon glint
    b.ico((0.2, 0.1, 0.22), (0.75, 1.62, 1.45), "white", 1, rot=(20, 0, -25))
    for x, y, r in ((2.5, 0.9, 0.95), (1.7, 2.4, 0.6), (-2.6, 1.7, 0.7)):
        b.lathe([(r, 0.35), (r * 0.9, r * 0.6 + 0.35), (r * 0.5, r * 0.95 + 0.35), (0, r * 1.05 + 0.35)], 8, "tarhi", (x, y, 0))
    b.tube([(-2.2, -2.0, 0.2), (-2.7, -2.2, 1.6), (-3.0, -2.35, 2.9)], [0.3, 0.24, 0.28], 5, "bone")
    for s in (-1, 1):
        b.ico(0.4, (-3.05 + s * 0.3, -2.35, 3.05), "bone", 1)


def Prop_BoneRibs(b):
    b.lathe([(3.9, 0), (3.2, 0.3), (0, 0.5)], 12, "sand", jit=0.07, squash=(0.95, 1.25))
    ys = [-3.4, -1.7, 0, 1.7, 3.4]
    size = [0.78, 0.95, 1.0, 0.92, 0.72]
    b.tube([(0, y, 6.0 * (0.82 + 0.18 * math.cos(y / 3.2))) for y in (-4.6, -2.4, 0, 2.4, 4.6)],
           [0.18, 0.36, 0.4, 0.36, 0.18], 6, "bonedk")
    for y, k in zip(ys, size):
        top = 6.0 * (0.82 + 0.18 * math.cos(y / 3.2))
        b.box((0.95 * k, 0.85, 1.0 * k), (0, y, top + 0.1), "bone", bevel=0.16)
        b.cone((0, y, top + 0.4), (0, y - 0.35, top + 1.45 * k), 0.32, 4, "bone")
        for s in (-1, 1):
            b.tube([(s * 0.2, y, top), (s * 2.2 * k, y, top - 0.35), (s * 3.3 * k, y + 0.1, top * 0.58),
                    (s * 3.1 * k, y + 0.2, 1.4), (s * 2.2 * k, y + 0.25, 0.1)],
                   [0.34, 0.38, 0.38, 0.32, 0.2], 5, "bone")


def Prop_GiantFern(b):
    b.lathe([(1.2, 0), (0.95, 0.7), (0.4, 1.2), (0, 1.3)], 7, "dirt", jit=0.08)
    for k in range(6):
        b.frond((0, 0, 0.8), TAU * k / 6 + 0.2, 5.4 + b.u(-0.3, 0.3), 7.6, 7.4, 1.25, 10, "leaf", 0.2)
    for k in range(4):
        b.frond((0, 0, 0.9), TAU * k / 4 + 0.75, 3.2, 8.6, 4.4, 1.0, 8, "lime", 0.2)
    pts, rad = [(0, 0, 0.9), (0.1, 0.1, 3.6)], [0.26, 0.2]  # curled fiddlehead
    for j in range(8):
        a, r = math.pi - j * 0.85, 0.8 - j * 0.085
        pts.append((0.9 + r * math.cos(a), 0.15, 5.0 + r * math.sin(a)))
        rad.append(0.2 - j * 0.008)
    b.tube(pts, rad, 5, "leafdk")


def Prop_JungleTree(b):
    b.tube([(0, 0, -0.1), (0.1, 0, 2), (-0.2, 0.1, 7), (0.2, 0, 12.5)], [1.7, 1.1, 0.95, 0.75], 8, "wood")
    for k in range(5):  # buttress roots
        a = TAU * k / 5 + 0.3
        b.tube([polar(0.5, a, 3.0), polar(1.6, a, 1.2), polar(3.0, a, 0)], [(0.3, 0.8), (0.34, 0.8), (0.22, 0.2)], 4, "wood",
               side=polar(1, a + math.pi / 2))
    for x, y, z in ((3.6, 0.4, 10.4), (-3.5, -0.4, 11.3)):
        b.tube([(0, 0, 8.2), (x * 0.55, y, 9.2), (x, y, z)], [0.5, 0.42, 0.3], 5, "wood")
    for r, p, c in (((3.6, 3.3, 1.6), (0.2, 0, 14.0), "leaf"), ((2.4, 2.3, 1.2), (3.6, 0.4, 11.3), "leafdk"),
                    ((2.3, 2.3, 1.2), (-3.6, -0.4, 12.2), "leafdk"), ((2.2, 2.0, 1.3), (0.4, 0.2, 15.7), "lime")):
        b.ico(r, p, c, 2, 0.06)
    for x, y, z0, z1 in ((4.6, 1.2, 6.4, 11), (2.6, 1.6, 7.8, 11), (-4.4, 0.7, 7.2, 12), (-2.4, 1.0, 8.6, 12)):  # vines
        b.tube([(x, y, z1), (x + 0.15, y + 0.1, (z0 + z1) / 2), (x, y, z0)], [0.13] * 3, 4, "lime")
        b.ico((0.32, 0.32, 0.5), (x, y, z0 - 0.2), "pink", 1)


def Prop_MiniVolcano(b):
    n = 14
    reach = {0: 1, 3: 3, 4: 1, 6: 2, 7: 1, 10: 2, 11: 1}  # lowest lava row per column (streams)

    def col(i, j):
        if i >= 6:
            return "lavahot"
        if i == 5:
            return "lava"
        return "lava" if i >= reach.get(j, 9) or j == 3 and i > 0 else "basalt"

    b.lathe([(4.6, 0), (3.9, 1.1), (2.9, 2.7), (2.15, 4.3), (1.75, 5.5), (1.7, 5.9), (1.15, 5.3), (0, 5.3)], n, col, jit=0.05)
    for x, y, z, r in ((0.1, 0, 5.6, 1.0), (0.35, 0.2, 6.55, 0.72), (0.1, 0.1, 7.3, 0.5)):  # stacked eruption blobs
        b.ico(r, (x, y, z), "lavahot" if r < 0.9 else "lava", 1, 0.05)
    for k in range(3):
        a = 0.7 + k * 2.1
        b.cone(polar(0.4, a, 5.6), polar(1.7, a, 7.3), 0.32, 5, "lava")
    pebbles(b, 8, 3.9, 4.6, (0.5, 0.85), "basalt")


def Prop_LavaRock(b):
    b.plated((2.4, 2.2, 2.2), (0, 0, 1.75), "basalt", "lavahot", 2, 13, 0.07, 0.17, 0.14)
    b.plated((1.15, 1.1, 1.0), (2.4, 1.2, 0.75), "basalt", "lavahot", 1, 6, 0.1, 0.09, 0.14, rot=(40, 0, 25))
    b.plated((0.9, 0.9, 0.85), (-2.1, 1.5, 0.6), "basalt", "lavahot", 1, 6, 0.1, 0.08, 0.14, rot=(0, 30, 60))
    b.lathe([(3.4, 0), (3.0, 0.16), (0, 0.16)], 11, "lava", jit=0.12)


def Prop_IceSpike(b):
    b.lathe([(3.4, 0), (3.0, 0.5), (1.9, 0.9), (0, 1.1)], 11, "snow", jit=0.08)
    b.crystal((0, 0, 0.3), (0.04, 0.02, 1), 1.35, 10, "ice", "snow", 6, 0.55, 0.95)
    for x, y, d, r, h in ((1.5, 0.4, (0.35, 0.1, 1), 0.85, 6.2), (-1.4, 0.5, (-0.4, 0.15, 1), 0.8, 5.4),
                          (0.3, 1.5, (0.1, 0.5, 1), 0.7, 4.0), (-0.4, -1.4, (-0.1, -0.4, 1), 0.8, 5.6),
                          (2.2, -0.8, (0.75, -0.3, 1), 0.55, 3.2), (-2.2, -0.6, (-0.8, -0.2, 1), 0.5, 3.0)):
        b.crystal((x, y, 0.2), d, r, h, "icedk" if h < 5.5 else "ice", "ice", 5, 0.55, 0.95)
    pebbles(b, 6, 2.7, 3.1, (0.4, 0.65), "snow")


def Prop_FrozenMammothTusk(b):
    b.lathe([(4.0, 0), (3.6, 0.45), (0, 0.7)], 12, "snow", jit=0.08)
    b.lathe([(2.5, 0.2), (2.75, 1.4), (2.3, 2.9), (1.3, 3.7), (0, 3.8)], 7, lambda i, j: ("icedk", "ice", "ice", "snow")[i],
            (0, -0.9, 0), jit=0.09)
    for s in (-1, 1):
        b.tube([(s * 0.9, -0.6, 1.9), (s * 2.0, 1.0, 1.55), (s * 2.9, 2.6, 2.4), (s * 2.9, 3.6, 4.2), (s * 2.0, 3.7, 6.0),
                (s * 1.0, 3.1, 7.2)], [0.72, 0.7, 0.62, 0.5, 0.33, 0], 7, lambda i, j: "bonedk" if i == 0 else "bone")
        b.lathe([(0.8, -0.3), (0.92, 0), (0.8, 0.3)], 7, "ice", (s * 1.72, 0.55, 1.62), rot=(-90, 0, -34 * s))
    for x, y, d, h in ((-2.2, -1.6, (-0.5, -0.2, 1), 3.4), (2.2, -1.5, (0.5, -0.2, 1), 3.9), (0.4, -2.4, (0.1, -0.5, 1), 4.2)):
        b.crystal((x, y, 0.2), d, 0.7, h, "icedk", "ice", 5, 0.55, 0.95)
    b.ico((1.3, 1.1, 0.5), (0, -0.9, 3.7), "snow", 1)


def Prop_MeteorShard(b):
    b.lathe([(4.3, 0), (3.7, 0.95), (3.1, 1.0), (2.2, 0.35), (0, 0.3)], 13,
            lambda i, j: ("dirt", "dirt", "basalt", "lava")[i], jit=0.07)
    b.plated((1.9, 1.75, 3.3), (0.3, 0, 3.4), "meteor", "glow", 2, 13, 0.09, 0.16, 0.13, rot=(12, 24, 0))
    for x, y, d, h in ((-1.7, 0.9, (-0.6, 0.4, 1), 2.6), (1.4, 1.6, (0.4, 0.7, 1), 2.2), (-0.9, -1.7, (-0.3, -0.7, 1), 2.4)):
        b.crystal((x, y, 0.2), d, 0.5, h, "glow", "white", 5, 0.6)
    pebbles(b, 7, 3.4, 3.9, (0.45, 0.8), "meteor")


def Prop_CrystalCluster(b):
    b.lathe([(3.1, 0), (2.9, 0.6), (2.0, 1.15), (0, 1.3)], 9, "stonedk", jit=0.1)
    b.crystal((0, 0, 0.6), (0.05, 0.05, 1), 1.15, 7.2, "crystal", "pink")
    spec = [(1.3, 0.3, (0.5, 0.1, 1), 0.8, 5.0, "purple"), (-1.2, 0.5, (-0.5, 0.2, 1), 0.85, 4.6, "pink"),
            (0.3, 1.4, (0.1, 0.65, 1), 0.7, 3.6, "crystal"), (-0.3, -1.3, (-0.1, -0.5, 1), 0.8, 5.0, "purple"),
            (2.0, -0.7, (1, -0.3, 1), 0.5, 2.9, "pink"), (-2.0, -0.6, (-1, -0.3, 1), 0.55, 3.0, "crystal"),
            (-1.2, 1.9, (-0.6, 0.9, 1), 0.42, 2.2, "purple"), (1.5, 1.7, (0.7, 0.8, 1), 0.45, 2.3, "pink")]
    for x, y, d, r, h, c in spec:
        b.crystal((x, y, 0.5), d, r, h, c, "white" if c == "pink" else "pink")
    pebbles(b, 5, 2.6, 3.0, (0.4, 0.65), "stone")


def Prop_ObsidianSpire(b):
    b.lathe([(3.2, 0), (2.7, 0.7), (0, 1.0)], 8, "obsidian", jit=0.12)

    def shard(base, lean, r, h, n=5):
        rings, p = [], V(base)
        for i, (t, k) in enumerate(((0, 1.0), (0.22, 0.95), (0.27, 0.9), (0.5, 0.78), (0.55, 0.72), (0.8, 0.42), (1, 0))):
            c = p + V(lean) * t + V((0, 0, h * t))
            tw = 0.5 * t
            rings.append([c] if k == 0 else [c + polar(r * k * (1 + 0.14 * math.sin(j * 2.1 + i // 2)), tw + TAU * j / n,
                                                       0.25 * r * math.sin(j * 1.9)) for j in range(n)])
        b.loft(rings, lambda i, j: "crystal" if i in (1, 3) else "obsidian")  # glowing seams

    shard((0, 0, 0.2), (0.7, 0.2, 0), 1.55, 12.5)
    shard((1.7, 0.5, 0.1), (1.0, 0.4, 0), 0.95, 7.2)
    shard((-1.6, 0.6, 0.1), (-0.9, 0.5, 0), 0.9, 6.0)
    shard((-0.3, -1.6, 0.1), (-0.4, -0.9, 0), 0.85, 5.0)
    shard((0.4, 1.9, 0.1), (0.2, 0.9, 0), 0.65, 3.6)
    pebbles(b, 6, 2.6, 3.1, (0.35, 0.65), "tarhi")


def Prop_Mushroom(b):
    def shroom(x, y, h, r, lean, col, n, spots):
        top = V((x + lean, y, h))
        b.tube([(x, y, -0.05), (x + lean * 0.2, y, h * 0.35), top + V((0, 0, 0.25 * r))], [r * 0.42, r * 0.27, r * 0.24], 7, "cream")
        prof = [(0.22, 0.02), (0.9, -0.1), (1.0, 0.08), (0.88, 0.42), (0.55, 0.7), (0, 0.82)]
        b.lathe([(a * r, z * r) for a, z in prof], n, lambda i, j: "cream" if i == 0 else col, top)
        for a, t in spots:  # discs lying on the cap
            q, z, tilt = ((0.715, 0.56, 40), (0.94, 0.25, 70), (0.0, 0.77, 0))[t]
            a = (math.floor(a / TAU * n) + 0.5) * TAU / n  # centre on a cap facet
            c = top + polar(q * r * math.cos(math.pi / n), a, z * r)
            b.cyl(r * 0.17, r * 0.14, r * 0.09, 7, "white", c - rotm((0, tilt, math.degrees(a))) @ V((0, 0, r * 0.045)),
                  rot=(0, tilt, math.degrees(a)))

    shroom(0, 0, 5.6, 3.6, 0.25, "cap", 12, [(0, 2), (1.0, 0), (2.4, 0), (4.0, 0), (5.3, 0), (1.75, 1), (3.2, 1), (0.2, 1), (4.7, 1)])
    shroom(2.7, 1.5, 2.3, 1.45, 0.3, "purple", 9, [(1.2, 0), (2.9, 0), (5.0, 0)])
    shroom(-2.3, 1.4, 1.5, 1.05, -0.2, "teal", 9, [(1.6, 0), (3.6, 0)])
    b.lathe([(2.9, 0), (2.3, 0.35), (0, 0.5)], 10, "leafdk", (0.1, 0.4, 0), jit=0.1, squash=(1.25, 1))


def Prop_CoralFossil(b):
    b.lathe([(3.7, 0), (3.5, 0.6), (2.6, 1.1), (0, 1.25)], 10, "sand", jit=0.08, squash=(1.05, 0.85))
    # ammonite: tapering spiral standing on edge, facing front
    turns, steps, pts, rad, c = 2.1, 26, [], [], V((-0.9, 0.7, 3.2))
    for i in range(steps + 1):
        t = i / steps
        a = -0.6 - TAU * turns * t
        r = 1.75 * (0.13 ** t)
        w = 0.80 * (0.15 ** t) * (1.0 if i % 2 else 0.86)
        pts.append(c + V((r * math.cos(a), 0, r * math.sin(a))))
        rad.append((w, w * 1.15))
    b.tube(pts, rad, 6, lambda i, j: "bonedk" if i % 2 else "bone", side=None)
    b.cyl(0.5, 0.42, 0.75, 7, "amber", c + V((0, -0.15, 0)), rot=(-90, 0, 0))

    def branch(base, pts, r, col):
        p = [V(base) + V(q) for q in pts]
        b.tube(p, [r * (1 - 0.35 * i / (len(p) - 1)) for i in range(len(p))], 5, col)
        b.ico(r * 0.95, p[-1], col, 1)

    k = (2.0, -0.4, 0.8)
    branch(k, [(0, 0, 0), (0.1, 0, 2.2), (-0.2, 0, 4.6)], 0.5, "coral")
    branch(k, [(0.05, 0, 1.2), (1.1, 0.2, 2.1), (1.3, 0.2, 3.6)], 0.4, "coral")
    branch(k, [(0, 0, 2.2), (-1.0, -0.2, 3.0), (-1.2, -0.2, 4.1)], 0.36, "coral")
    branch(k, [(1.0, 0.2, 2.0), (2.0, 0.1, 2.5), (2.1, 0.1, 3.2)], 0.3, "coral")
    q = (-2.3, -1.0, 0.7)
    branch(q, [(0, 0, 0), (-0.3, 0, 1.8), (-0.2, -0.1, 3.0)], 0.4, "pink")
    branch(q, [(-0.2, 0, 1.1), (-1.0, 0, 1.7), (-1.1, 0, 2.5)], 0.3, "pink")
    b.lathe([(0.3, 0), (0.55, 0.8), (0.3, 0.8), (0.2, 0.4), (0, 0.4)], 7, "teal", (1.5, 1.6, 0.8))
    b.lathe([(0.25, 0), (0.42, 0.55), (0.22, 0.55), (0.15, 0.3), (0, 0.3)], 7, "teal", (2.4, 1.1, 0.7))


def Prop_FloatingRock(b):
    # hovers by design: a tiny ground shard marks the origin plane
    b.lathe([(0, 2.4), (0.7, 3.2), (1.7, 4.5), (2.8, 5.9), (3.3, 6.7), (3.35, 7.2), (2.9, 7.5), (0, 7.75)], 10,
            lambda i, j: "leaf" if i >= 5 else ("dirt" if i == 4 else "stone"), jit=0.09)
    for a in (0.5, 1.6, 2.7, 4.1, 5.4):  # turf tongues over the edge
        b.cone(polar(3.05, a, 7.15), polar(3.05, a, 5.7), 0.62, 5, "leaf")
    b.tube([(-0.9, -0.4, 7.4), (-0.8, -0.4, 8.6), (-1.0, -0.3, 9.6)], [0.4, 0.28, 0.25], 6, "wood")
    b.ico((1.45, 1.4, 1.25), (-1.0, -0.3, 10.4), "lime", 2, 0.07)
    for x, y, d, h in ((1.3, 0.8, (0.3, 0.2, 1), 2.0), (1.9, 0.2, (0.7, 0, 1), 1.5), (0.8, 1.4, (0, 0.6, 1), 1.3)):
        b.crystal((x, y, 7.3), d, 0.42, h, "glow", "white", 5)
    for x, y, z, s in ((2.2, 1.0, 3.3, 0.6), (-2.0, 0.6, 3.7, 0.7), (1.0, -1.6, 2.4, 0.45), (-0.8, 0.9, 1.4, 0.45)):
        b.ico((s, s, s * 1.3), (x, y, z), "stone", 1, 0.12)
    b.ico((1.0, 0.9, 0.55), (0, 0, 0.3), "stonedk", 1, 0.1)
    b.crystal((0.1, 0.1, 0.3), (0, 0, 1), 0.36, 1.3, "glow", "white", 5)


def Prop_NebulaPlanet(b):
    c, R = V((0, 0, 5.2)), 2.7
    bands = ["nebula", "purple", "nebula", "crystal", "pink", "crystal", "purple", "nebula"]
    prof = [(R * math.sin(math.pi * i / 8), -R * math.cos(math.pi * i / 8)) for i in range(9)]
    prof[0], prof[-1] = (0, -R), (0, R)
    tilt = (14, 20, 0)
    b.lathe(prof, 14, lambda i, j: bands[i], c, rot=tilt)
    m, n = rotm(tilt), 22
    for r0, r1, h, col in ((3.35, 4.1, 0.13, "gold"), (4.2, 4.75, 0.1, "star")):
        rings = []
        for j in range(n):
            a = TAU * j / n
            rings.append([c + m @ polar(r, a, z) for r, z in ((r0, -h), (r1, -h), (r1, h), (r0, h))])
        b.loft(rings, col, closed=True)
    for x, y, z, r, k in ((0, 0, 1.2, 1.65, "purple"), (1.6, 0.5, 0.75, 1.1, "pink"), (-1.6, 0.4, 0.8, 1.15, "nebula"),
                          (0.2, 1.4, 0.65, 0.95, "crystal"), (-0.2, -1.4, 0.7, 1.0, "pink")):  # nebula cloud cradle
        b.ico((r, r, r * 0.95), (x, y, z), k, 1, 0.05)
    b.star((2.0, 1.4, 1.6), 0.7, 0.32, 0.22, "star", 0.2)
    b.star((-1.9, 1.5, 1.5), 0.55, 0.25, 0.2, "star", -0.3)


def Prop_StarObelisk(b):
    b.box((5.4, 5.4, 0.7), (0, 0, 0.35), "stonedk", bevel=0.14)
    b.box((4.0, 4.0, 0.7), (0, 0, 1.0), "stone", bevel=0.14)
    q = TAU / 8
    b.lathe([(1.95, 1.3), (1.88, 2.0), (1.86, 2.3), (1.42, 7.6), (1.4, 7.9), (1.3, 9.0), (0, 10.4)], 4,
            lambda i, j: ("nebula", "star", "nebula", "star", "nebula", "gold")[i], phase=q)
    for k in range(4):  # constellation runes on every face
        m = Matrix.Rotation(k * math.pi / 2, 3, "Z")
        fy = lambda z: (1.86 - (z - 2.3) * 0.083) * math.cos(q)
        dots = [(-0.5, 3.1), (0.35, 3.9), (-0.3, 4.9), (0.35, 5.8), (0.0, 6.8)]
        pts = [m @ V((x, fy(z) + 0.02, z)) for x, z in dots]
        for p in pts:
            b.box((0.36, 0.36, 0.36), p, "glow", rot=(0, 45, k * 90))
        for p0, p1 in zip(pts, pts[1:]):
            b.tube([p0, p1], [0.07, 0.07], 3, "glow")
    b.star((0, 0, 11.4), 1.7, 0.78, 0.55, "star")
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.crystal((sx * 2.25, sy * 2.25, 0.6), (sx * 0.12, sy * 0.12, 1), 0.36, 1.7, "crystal", "pink", 5)


def Prop_DinoSkull(b):
    def sec(y, hw, zb, zt, top=0.62):
        h = zt - zb
        half = [(hw * 0.78, zb), (hw, zb + h * 0.25), (hw, zb + h * 0.66), (hw * top, zt)]
        return [V((x, y, z)) for x, z in half] + [V((-x, y, z)) for x, z in reversed(half)]

    b.loft([sec(-3.3, 1.3, 2.6, 4.3), sec(-2.5, 2.1, 1.9, 5.2), sec(-1.0, 2.15, 2.0, 5.5), sec(0.2, 1.55, 2.2, 4.8),
            sec(1.9, 1.35, 2.3, 4.3), sec(3.2, 1.2, 2.4, 3.95), sec(3.9, 0.75, 2.6, 3.4)], "bone")
    b.loft([sec(-2.9, 1.5, 1.0, 2.9), sec(-1.8, 1.65, 0.3, 2.1), sec(0.3, 1.35, 0, 1.0), sec(2.4, 1.15, 0, 0.95),
            sec(3.3, 0.7, 0.15, 0.85)], "bonedk")
    for s in (-1, 1):
        b.ico((0.3, 0.7, 0.66), (s * 1.78, -0.35, 3.9), "dark", 2, rot=(0, 0, s * 24))   # eye
        b.box((0.55, 2.0, 0.42), (s * 1.62, -0.4, 4.9), "bonedk", rot=(-10, s * 20, s * 20), bevel=0.12)  # brow
        b.ico((0.25, 0.5, 0.36), (s * 1.38, 1.15, 3.45), "dark", 1)  # cheek opening
        b.ico((0.22, 0.32, 0.24), (s * 0.95, 3.3, 3.5), "dark", 1)  # nostril
        b.cone((s * 1.3, -1.8, 4.9), (s * 1.9, -2.7, 6.5), 0.5, 5, "bonedk")
        for y, x, l in ((0.5, 1.2, 0.85), (1.2, 1.12, 1.0), (1.9, 1.06, 0.8), (2.6, 1.0, 1.0), (3.2, 0.85, 0.75)):
            b.cone((s * x, y, 2.55), (s * x * 1.02, y + 0.08, 2.4 - l), 0.27, 4, "white")
        for y, x, l in ((0.9, 1.0, 0.65), (1.6, 0.95, 0.8), (2.3, 0.9, 0.7), (3.0, 0.62, 0.75)):
            b.cone((s * x, y, 0.75), (s * x, y + 0.08, 0.95 + l), 0.24, 4, "white")
    b.cone((0, 2.4, 4.0), (0, 2.1, 5.3), 0.42, 5, "bonedk")


def Prop_PalmTree(b):
    pts, rad, n = [], [], 9
    for i in range(n):
        t = i / (n - 1)
        x, z = 2.4 * t * t - 0.8 * t, 11.0 * t
        r = 0.95 - 0.45 * t
        pts += [(x, 0, z), (x + 0.02, 0, z + 0.95 if i < n - 1 else z + 0.5)]
        rad += [r * 0.8, r * 1.12]
    b.tube(pts, rad, 7, lambda i, j: "palm" if i % 2 == 0 else "wood")
    top = V((1.6, 0, 11.5))
    for k in range(8):
        b.frond(top, TAU * k / 8 + 0.2, 5.6 + (k % 2) * 0.5, 2.6 + (k % 2) * 1.2, 5.6 + (k % 2) * 0.6, 1.15, 8,
                "leaf" if k % 2 else "leafdk", 0.2)
    b.ico(0.8, top, "leafdk", 1)
    for a in (0.6, 2.0, 3.6, 5.0):
        b.ico(0.52, top + polar(0.72, a, -0.75), "wooddk", 1)
    b.lathe([(2.4, 0), (1.8, 0.4), (0, 0.6)], 9, "sand", jit=0.08)


ASSETS = [IncubatorPedestal, PenFence, PenGate, TrainingBoulder, Prop_AmberTree, Prop_MeadowBush, Prop_TarBubble,
          Prop_BoneRibs, Prop_GiantFern, Prop_JungleTree, Prop_MiniVolcano, Prop_LavaRock, Prop_IceSpike,
          Prop_FrozenMammothTusk, Prop_MeteorShard, Prop_CrystalCluster, Prop_ObsidianSpire, Prop_Mushroom,
          Prop_CoralFossil, Prop_FloatingRock, Prop_NebulaPlanet, Prop_StarObelisk, Prop_DinoSkull, Prop_PalmTree]


# ------------------------------------------------------------------ export / preview
def tree_of(ob):
    return [ob] + list(ob.children)


def export(ob):
    bpy.ops.object.select_all(action="DESELECT")
    for o in tree_of(ob):
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    base = os.path.join(OUT, ob.name)
    bpy.ops.export_scene.gltf(filepath=base + ".glb", export_format="GLB", use_selection=True, export_yup=True,
                              export_animations=False, export_apply=True)
    bpy.ops.export_scene.fbx(filepath=base + ".fbx", use_selection=True, object_types={"MESH", "EMPTY"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, mesh_smooth_type="FACE", path_mode="COPY",
                             embed_textures=True, bake_anim=False, add_leaf_bones=False)


def world_bounds(ob):
    pts = [o.matrix_world @ v.co for o in tree_of(ob) if o.type == "MESH" for v in o.data.vertices]
    return V([min(p[i] for p in pts) for i in range(3)]), V([max(p[i] for p in pts) for i in range(3)])


def contact_sheet(obs, path, cols=6, cell=10.0, px=330, azim=28, elev=20):
    sc = bpy.context.scene
    a, e = math.radians(azim), math.radians(elev)
    view = V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))  # towards the camera, from +Y
    right = V((0, 0, 1)).cross(view).normalized()
    up = view.cross(right)
    rot = Matrix((right, up, view)).transposed()
    rows = math.ceil(len(obs) / cols)
    ink = bpy.data.materials.new("ink")
    ink.use_nodes = True
    next(n for n in ink.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.02, 0.02, 0.03, 1)
    for i, ob in enumerate(obs):
        centre = right * ((i % cols - (cols - 1) / 2) * cell) - up * ((i // cols - (rows - 1) / 2) * cell)
        pts = [o.matrix_world @ v.co for o in tree_of(ob) if o.type == "MESH" for v in o.data.vertices]
        xs, ys = [p.dot(right) for p in pts], [p.dot(up) for p in pts]
        k = min(cell * 0.92 / (max(xs) - min(xs)), cell * 0.80 / (max(ys) - min(ys)))
        mid = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2
        ob.scale = (k, k, k)
        ob.location = centre + up * 0.5 - mid * k
        cu = bpy.data.curves.new("label", "FONT")
        cu.body = ob.name.replace("Prop_", "")
        cu.size, cu.align_x = 0.75, "CENTER"
        cu.materials.append(ink)
        t = bpy.data.objects.new("label", cu)
        t.matrix_world = Matrix.Translation(centre - up * (cell * 0.47) + view * 8) @ rot.to_4x4()
        t.visible_shadow = False
        sc.collection.objects.link(t)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(cols, rows) * cell, 500
    cam.matrix_world = Matrix.Translation(view * 100) @ rot.to_4x4()
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = (view * 0.7 + up * 0.9 - right * 0.7).to_track_quat("Z", "Y").to_euler()
    for o in (cam, sun):
        sc.collection.objects.link(o)
    sc.camera = cam
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.72, 0.85, 1), 0.75
    sc.world = world
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = cols * px, rows * px
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    os.makedirs(OUT, exist_ok=True)
    mat = make_material()
    obs, bad = [], []
    for fn in ASSETS:
        name = fn.__name__
        if only and name not in only:
            continue
        b = Build(name)
        ob = fn(b, mat) if fn is PenGate else (fn(b), b.finish(mat))[1]
        bpy.context.view_layer.update()
        tris = sum(len(o.data.polygons) for o in tree_of(ob) if o.type == "MESH")
        lo, hi = world_bounds(ob)
        print("STAT %-24s tris=%4d size=(%.2f, %.2f, %.2f) minz=%.3f x=[%.2f,%.2f] y=[%.2f,%.2f]" % (
            name, tris, *(hi - lo), lo.z, lo.x, hi.x, lo.y, hi.y))
        if tris >= MAX_TRIS or abs(lo.z) > 0.01:
            bad.append(name)
        export(ob)
        obs.append(ob)
    if not only:
        contact_sheet(obs, os.path.join(OUT, "preview_plot_props.png"))
    print("BAD", bad)


if __name__ == "__main__":
    main()
