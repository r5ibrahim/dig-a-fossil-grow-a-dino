"""Shared style kit for the map rebuild. Every model uses it, so everything matches.

1 unit = 1 stud, X right, Y forward (game -Z), Z up. See docs/map-rebuild/SPEC.md.

How it works: every pattern is painted into one texture sheet. A material has three close shades. Each block face
shows one tile of the sheet, so nothing depends on tiling textures. Faces pick their shade from how enclosed they
are, which gives soft corner shading without baking.

  kit = Kit("Stage01", {"honey": ("grass", "F2C230")})   # common materials plus your own
  m = Mesh(kit, "Rock"); v = Vox(); v.ellipsoid((0, 0, 4), (5, 5, 4), "rock"); v.emit(m, 1.5)
  ob = m.build()                                          # parent object with a body mesh and glow meshes
"""
import math
import os
import random
import tempfile
import zlib

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

V = Vector
TAU = math.tau
SHEET, TILE = 2048, 128
COLS = SHEET // TILE
MAX_MATS = COLS * COLS // 3
PAD = 3.0 / TILE  # keeps neighbouring tiles from bleeding in

# name: (pattern, colour) or (pattern, colour, "glow")
COMMON = {
    "grassA": ("grass", "84E23C"), "grassB": ("grass", "62CE2E"), "drip": ("leaf", "6FD833"),
    "pathA": ("path", "F7B062"), "pathB": ("path", "E99A4B"), "edge": ("stud", "9A562B"),
    "dirtA": ("rock", "A9653A"), "dirtB": ("rock", "8E502C"), "stoneA": ("tile", "D5DAE6"), "stoneB": ("tile", "BAC1D3"),
    "stone": ("rock", "AEB6CB"), "moss": ("leaf", "58B83A"), "wood": ("wood", "B8702F"), "woodD": ("wood", "8A4E22"),
    "woodL": ("wood", "DB9A50"), "bark": ("wood", "7E4A2A"), "leafA": ("leaf", "4FCB3A"), "leafB": ("leaf", "3BB338"),
    "leafC": ("leaf", "7BDD43"), "white": ("cloth", "FFFFFF"), "cream": ("cloth", "FFF0D0"), "red": ("cloth", "F2453F"),
    "blue": ("cloth", "3E9BFF"), "yellow": ("cloth", "FFD02E"), "purple": ("cloth", "9A5BF5"), "teal": ("cloth", "20CDB8"),
    "orange": ("cloth", "FF9430"), "pink": ("cloth", "FF7FBF"), "dark": ("stud", "3A2E45"), "bone": ("bone", "FFF0CF"),
    "boneD": ("bone", "E2C694"), "rope": ("wood", "E8C076"), "metal": ("metal", "8F9BB3"), "gold": ("metal", "FFC733"),
    "met": ("rock", "77687F"), "metD": ("rock", "594D66"),
    "rockA": ("rock", "6F6280"), "rockB": ("rock", "5E5270"), "rockRim": ("rock", "9D8DB0"), "rockPit": ("rock", "42375A"),
    "padGlow": ("glow", "5CFF7A", "glow"), "bulb": ("glow", "FFE27A", "glow"), "amber": ("glow", "FF9A1F", "glow"),
    "skin": ("plain", "FFD23E"), "shirt": ("plain", "2F7DE0"), "pants": ("plain", "3FA64B"), "cloud": ("plain", "FFFFFF"),
}


# ------------------------------------------------------------------ painting
def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


GY, GX = np.mgrid[0:TILE, 0:TILE] / TILE + 0.5 / TILE  # row 0 is the bottom of the tile


def bumps(n, radius=0.33, soft=0.10):
    """Raised round-cornered studs, n by n."""
    fx, fy = np.abs((GX * n) % 1 - 0.5), np.abs((GY * n) % 1 - 0.5)
    d = (fx ** 3.2 + fy ** 3.2) ** (1 / 3.2)
    return 1 - smooth(d, radius - soft / 2, radius + soft / 2)


def frame(width):
    d = np.minimum(np.minimum(GX, 1 - GX), np.minimum(GY, 1 - GY))
    return smooth(d, 0, width)


def blotch(rng, n):
    """Soft square patches, n by n, values about -1 to 1."""
    return np.kron(rng.uniform(-1, 1, (n, n)), np.ones((TILE // n, TILE // n)))


def pattern(kind, rng):
    """Returns (height, paint): height is lit from the top left, paint multiplies the colour."""
    if kind == "grass":  # one tile covers 4 studs
        return bumps(4) * 0.9, 1 + 0.025 * blotch(rng, 8)
    if kind == "path":
        h = np.zeros((TILE, TILE))
        for _ in range(7):  # small embossed dashes and corners
            x, y = rng.integers(6, TILE - 26, 2)
            w, t = int(rng.integers(12, 20)), 6
            if rng.random() < 0.5:
                h[y:y + t, x:x + w] = 1
            else:
                h[y:y + w, x:x + t] = 1
            if rng.random() < 0.4:
                h[y:y + t, x:x + t * 2] = 1
        return h * 0.8, (0.97 + 0.03 * frame(0.04)) * (1 + 0.02 * blotch(rng, 4))
    if kind == "stud":
        return bumps(2) * 0.8 + frame(0.05) * 0.5, 1 + 0.02 * blotch(rng, 4)
    if kind == "leaf":
        return bumps(2, 0.36) * 0.9 + frame(0.04) * 0.6, 1 + 0.045 * blotch(rng, 4)
    if kind == "rock":  # chiselled squares of different heights inside a soft frame
        coarse = np.kron(rng.integers(0, 3, (4, 4)), np.ones((TILE // 4, TILE // 4))) / 2.0
        return coarse * 0.75 + frame(0.07) * 0.9, (0.93 + 0.07 * frame(0.06)) * (1 + 0.05 * coarse)
    if kind == "tile":  # carved stone slab
        inner = smooth(np.minimum(np.minimum(GX, 1 - GX), np.minimum(GY, 1 - GY)), 0.12, 0.15)
        return frame(0.05) + inner * 0.55, (0.86 + 0.14 * frame(0.05)) * (1 + 0.02 * blotch(rng, 8))
    if kind == "wood":
        plank = np.floor(GX * 2)
        seam = smooth(np.abs((GX * 2) % 1 - 0.5), 0.44, 0.49)
        grain = 0.5 + 0.5 * np.sin((GX * 9 + 0.35 * np.sin(GY * 5 + plank * 2.1) + plank) * TAU)
        return (1 - seam) * 0.9 + grain * 0.22, (1 - 0.18 * seam) * (0.95 + 0.05 * grain)
    if kind == "bone":
        return frame(0.08) * 0.8, 1 + 0.025 * blotch(rng, 8)
    if kind == "metal":
        rivet = np.zeros((TILE, TILE))
        for cx in (0.16, 0.84):
            for cy in (0.16, 0.84):
                rivet = np.maximum(rivet, 1 - smooth(np.hypot(GX - cx, GY - cy), 0.05, 0.08))
        return frame(0.07) + rivet, 1 + 0.04 * np.sin(GY * TAU)
    if kind == "crystal":  # bright facets
        d = GX + GY * 0.6
        return frame(0.06) * 0.8, 0.92 + 0.2 * (np.floor(d * 2.5) % 2) + 0.03 * blotch(rng, 4)
    if kind == "cloth":
        return bumps(8, 0.42) * 0.10, 0.985 + 0.015 * np.sin(GY * 8 * TAU)
    if kind == "glow":
        return bumps(2, 0.40) * 0.25, 0.94 + 0.10 * frame(0.3)
    return np.zeros((TILE, TILE)), np.ones((TILE, TILE))


def paint_tile(kind, colour, shade, rng):
    h, p = pattern(kind, rng)
    dx, dy = np.zeros_like(h), np.zeros_like(h)
    dx[:, 1:-1] = h[:, 2:] - h[:, :-2]
    dy[1:-1] = h[2:] - h[:-2]
    light = np.clip((dx - dy) * 0.62, -0.20, 0.17)  # lit from the top left
    base = hexrgb(colour)
    if shade == 0:  # shadows lean cool and stay saturated, never grey
        base = base * np.array([0.76, 0.77, 0.85])
    elif shade == 2:
        base = base + (np.array([1, 1, 0.84]) - base) * 0.17
    return np.clip(base[None, None] * (p * (1 + light))[..., None], 0, 1)


class Kit:
    def __init__(self, name, extra=None, use=None):
        """use: names of the common materials to keep, to make room for more of your own (85 in all)."""
        self.name = name
        self.mats = {**{k: v for k, v in COMMON.items() if use is None or k in use}, **(extra or {})}
        assert len(self.mats) <= MAX_MATS, f"{name}: at most {MAX_MATS} materials"
        self.index = {n: i for i, n in enumerate(self.mats)}
        self.image = self._paint()
        self.body = self._material(name + "_Body", 0.0)
        self.glow = self._material(name + "_Glow", 1.15)

    def _paint(self):
        sheet = np.ones((SHEET, SHEET, 4), dtype=np.float32)
        for name, i in self.index.items():
            kind, colour = self.mats[name][:2]
            for shade in range(3):
                rng = np.random.default_rng(zlib.crc32(name.encode()))
                r, c = divmod(i * 3 + shade, COLS)
                sheet[r * TILE:(r + 1) * TILE, c * TILE:(c + 1) * TILE, :3] = paint_tile(kind, colour, shade, rng)
        img = bpy.data.images.new(self.name + "_Sheet", SHEET, SHEET)
        img.pixels.foreach_set(sheet.ravel())
        path = os.path.join(tempfile.gettempdir(), f"{self.name}_Sheet_{os.getpid()}.png")
        img.filepath_raw, img.file_format = path, "PNG"
        img.save()
        img.pack()
        return img

    def _material(self, name, emit):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.9
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = self.image
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if emit:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit
        return mat

    def is_glow(self, mat):
        return len(self.mats[mat]) > 2


# ------------------------------------------------------------------ meshes
class Mesh:
    """Collects textured quads. Glowing materials end up in their own meshes."""

    def __init__(self, kit, name):
        self.kit, self.name, self.parts = kit, name, {}
        self.rnd = random.Random(zlib.crc32(name.encode()))
        self.at = Matrix.Identity(4)  # applied to everything added while it is set

    def quad(self, pts, mat, shade=1, rect=(0, 0, 1, 1)):
        key = mat if self.kit.is_glow(mat) else ""
        verts, uvs = self.parts.setdefault(key, ([], []))
        r, c = divmod(self.kit.index[mat] * 3 + shade, COLS)
        u0, v0, u1, v1 = (PAD + t * (1 - 2 * PAD) for t in rect)
        verts.extend(tuple(self.at @ V(p)) for p in pts)
        for u, w in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
            uvs.append(((c + u) / COLS, (r + w) / COLS))

    def box(self, size, pos, mat, tile=4.0, rot=None, shade=None, skip=""):
        """Box centred on pos. Faces are cut into tiles, so patterns are never stretched. skip: e.g. "b" for no bottom."""
        mats = mat if isinstance(mat, (tuple, list)) else (mat,)
        m = Matrix.Translation(V(pos)) @ (rot.to_4x4() if rot else Matrix.Identity(4))
        h = V(size) / 2
        X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
        for key, n, a, b in (("t", Z, X, Y), ("b", -Z, X, -Y), ("f", Y, -X, Z), ("k", -Y, X, Z), ("r", X, Y, Z), ("l", -X, -Y, Z)):
            if key in skip:
                continue
            la, lb = abs(a.dot(V(size))), abs(b.dot(V(size)))
            na, nb = max(1, round(la / tile)), max(1, round(lb / tile))
            o = n * abs(n.dot(h)) - a * la / 2 - b * lb / 2
            for i in range(na):
                for j in range(nb):
                    p = o + a * la * i / na + b * lb * j / nb
                    da, db = a * la / na, b * lb / nb
                    s = shade if shade is not None else 2 if key == "t" else 0 if key == "b" else 1
                    rect = (0, 0, min(1, la / na / tile), min(1, lb / nb / tile))
                    self.quad([m @ p, m @ (p + da), m @ (p + da + db), m @ (p + db)], mats[(i + j) % len(mats)], s, rect)

    def beam(self, a, b, thick, mat, tile=4.0):
        """Square bar between two points."""
        a, b = V(a), V(b)
        d = b - a
        self.box((thick, thick, d.length), (a + b) / 2, mat, tile, d.to_track_quat("Z", "Y").to_matrix())

    def tris(self):
        return {k or "body": len(v) // 2 for k, (v, _) in self.parts.items()}

    def build(self, link=True):
        root = bpy.data.objects.new(self.name, None)
        for key, (verts, uvs) in self.parts.items():
            name = f"{self.name}_Glow_{key}" if key else self.name + "_Mesh"
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], [(i, i + 1, i + 2, i + 3) for i in range(0, len(verts), 4)])
            layer = me.uv_layers.new(name="UVMap")
            layer.data.foreach_set("uv", np.array(uvs, dtype=np.float32).ravel())
            me.materials.append(self.kit.glow if key else self.kit.body)
            ob = bpy.data.objects.new(name, me)
            ob.parent = root
            if link:
                bpy.context.scene.collection.objects.link(ob)
            if len(verts) // 2 > 20000:
                print(f"TOO MANY TRIANGLES {name}: {len(verts) // 2}")
        if link:
            bpy.context.scene.collection.objects.link(root)
        return root


def copy(root, pos, rot=0.0, scale=1.0, mirror=False):
    """Another copy that shares the same meshes."""
    new = bpy.data.objects.new(root.name + "_copy", None)
    new.location, new.rotation_euler = pos, (0, 0, rot)
    new.scale = (-scale if mirror else scale, scale, scale)
    bpy.context.scene.collection.objects.link(new)
    for child in root.children:
        ob = bpy.data.objects.new(child.name, child.data)
        ob.parent = new
        bpy.context.scene.collection.objects.link(ob)
    return new


# ------------------------------------------------------------------ voxels
SIDES = (  # normal, then the face's two axes
    ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (1, 0, 0), (0, -1, 0)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
)


def wobble(p, scale, seed=0.0):
    return noise.noise(V((p[0] * scale + seed, p[1] * scale - seed, p[2] * scale + seed * 0.7)))


class Vox:
    """A grid of blocks. Coordinates are in cells; emit() turns it into textured faces."""

    def __init__(self, seed=0):
        self.cells = {}
        self.seed = seed * 13.7

    def fill(self, lo, hi, test, mat):
        for i in range(math.floor(lo[0]), math.ceil(hi[0]) + 1):
            for j in range(math.floor(lo[1]), math.ceil(hi[1]) + 1):
                for k in range(math.floor(lo[2]), math.ceil(hi[2]) + 1):
                    if test(i, j, k):
                        self.cells[i, j, k] = mat(i, j, k) if callable(mat) else mat

    def box(self, lo, hi, mat):
        self.fill(lo, hi, lambda i, j, k: True, mat)

    def _inside(self, c, r, rough):
        def test(i, j, k):
            d = math.sqrt(((i - c[0]) / r[0]) ** 2 + ((j - c[1]) / r[1]) ** 2 + ((k - c[2]) / r[2]) ** 2)
            return d <= 1 + (rough * wobble((i, j, k), 0.28, self.seed) if rough else 0)
        return test

    def ellipsoid(self, c, r, mat, rough=0.0):
        pad = 1 + rough
        self.fill([a - b * pad for a, b in zip(c, r)], [a + b * pad for a, b in zip(c, r)], self._inside(c, r, rough), mat)

    def carve(self, c, r, lining=None, rough=0.0):
        """Removes an ellipsoid. lining repaints the cells left around the hole."""
        test = self._inside(c, r, rough)
        gone = [p for p in self.cells if test(*p)]
        for p in gone:
            del self.cells[p]
        if lining:
            for i, j, k in gone:
                for (a, b, d), _, _ in SIDES:
                    q = (i + a, j + b, k + d)
                    if q in self.cells:
                        self.cells[q] = lining

    def cut(self, test):
        self.cells = {p: m for p, m in self.cells.items() if not test(*p)}

    def paint(self, test, mat):
        for p in self.cells:
            if test(*p):
                self.cells[p] = mat

    def emit(self, m, cell, pos=(0, 0, 0), tile=None, floor=None, vary=0.35, rot=None):
        """tile: studs one pattern tile covers (default: one cell). floor: hide bottom faces at this layer."""
        o, has = V(pos), self.cells
        per = max(1, round((tile or cell) / cell))
        rm = rot or Matrix.Identity(3)
        for (i, j, k), mat in has.items():
            for n, a, b in SIDES:
                if (i + n[0], j + n[1], k + n[2]) in has or (floor is not None and n[2] < 0 and k <= floor):
                    continue
                front = (i + n[0], j + n[1], k + n[2])
                near = sum((front[0] + a[0] * s + b[0] * t, front[1] + a[1] * s + b[1] * t, front[2] + a[2] * s + b[2] * t) in has
                           for s, t in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                tone = 1 + (0.45 if n[2] > 0 else -0.8 if n[2] < 0 else 0) - near * 0.55
                tone += wobble((i, j, k), 0.31, self.seed + 40) * vary * 3
                c = V((i, j, k)) + V(n) * 0.5
                p = [o + rm @ ((c + V(a) * s + V(b) * t) * cell) for s, t in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
                u = (i * abs(a[0]) + j * abs(a[1]) + k * abs(a[2])) % per
                w = (i * abs(b[0]) + j * abs(b[1]) + k * abs(b[2])) % per
                rect = (u / per, w / per, (u + 1) / per, (w + 1) / per)
                m.quad(p, mat, max(0, min(2, round(tone))), rect)


# ------------------------------------------------------------------ building blocks
def path_field(lines):
    """lines: [(points, width)]. Returns fn(x, y) -> distance outside the nearest path (negative inside)."""
    def field(x, y):
        best = 1e9
        for pts, width in lines:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                dx, dy = bx - ax, by - ay
                t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-6)))
                best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t) - width / 2)
        return best
    return field


def curve(points, steps=6, closed=False):
    """Smooth line through the points."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        p = [points[(i + d) % n] if closed else points[max(0, min(n - 1, i + d))] for d in (-1, 0, 1, 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * t + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                                    + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * t ** 3) for a in (0, 1)))
    out.append(tuple(points[0] if closed else points[-1]))
    return out


def ground(m, x0, x1, y0, y1, field, grass=("grassA", "grassB"), path=("pathA", "pathB"), edge="edge", lift=0.4, z=0.0, keep=None):
    """Checkerboard floor in 4-stud squares, cut into 2-stud pieces along the jagged path border."""
    def kind(x, y):
        d = field(x, y)
        jag = 1.1 * wobble((x, y, 0), 0.37, 5.0)
        return "path" if d < jag - 0.4 else "edge" if d < jag + 2.0 else "grass"

    def piece(x, y, s, what, rect):
        c = (math.floor(x / 4) + math.floor(y / 4)) % 2
        h = z + (lift if what == "edge" else 0)
        mat = edge if what == "edge" else (path if what == "path" else grass)[c]
        shade = 1 if what != "edge" else (0 if wobble((x, y, 0), 0.8) < 0 else 1)
        m.quad([(x, y, h), (x + s, y, h), (x + s, y + s, h), (x, y + s, h)], mat, shade, rect)
        return what

    for i in range(math.floor(x0 / 4), math.ceil(x1 / 4)):
        for j in range(math.floor(y0 / 4), math.ceil(y1 / 4)):
            x, y = i * 4, j * 4
            if keep and not keep(x + 2, y + 2):
                continue
            kinds = {(a, b): kind(x + a * 2 + 1, y + b * 2 + 1) for a in (0, 1) for b in (0, 1)}
            if len(set(kinds.values())) == 1 and kinds[0, 0] != "edge":
                piece(x, y, 4, kinds[0, 0], (0, 0, 1, 1))
                continue
            for (a, b), what in kinds.items():
                px, py = x + a * 2, y + b * 2
                piece(px, py, 2, what, (a / 2, b / 2, a / 2 + 0.5, b / 2 + 0.5))
                if what == "edge":  # sides of the raised border
                    for dx, dy, q in ((2, 0, [(2, 0), (2, 2)]), (-2, 0, [(0, 2), (0, 0)]), (0, 2, [(2, 2), (0, 2)]), (0, -2, [(0, 0), (2, 0)])):
                        nx, ny = px + 1 + dx, py + 1 + dy
                        cut = not (x0 < nx < x1 and y0 < ny < y1) or (keep and not keep(math.floor(nx / 4) * 4 + 2, math.floor(ny / 4) * 4 + 2))
                        if cut or kind(nx, ny) != "edge":  # also closed where this floor ends
                            (ax, ay), (bx, by) = q
                            m.quad([(px + ax, py + ay, z), (px + bx, py + by, z), (px + bx, py + by, z + lift), (px + ax, py + ay, z + lift)],
                                   edge, 0, (0, 0, 0.5, 0.15))


def cliff(m, nx, ny, height, sides=("dirtA", "dirtB"), top="grassA", drip="drip", cell=4.0, pos=(0, 0, 0), open_sides=True):
    """Stepped checker cliff on an nx by ny grid. height(i, j) is in blocks. Grass hangs over every exposed edge."""
    hs = {(i, j): max(0, int(height(i, j))) for i in range(nx) for j in range(ny)}
    v = Vox(3)
    for (i, j), h in hs.items():
        for k in range(h):
            v.cells[i, j, k] = top if k == h - 1 else sides[(i // 1 + j + k) % 2]
    # only the shell matters
    v.emit(m, cell, V(pos) + V((cell / 2, cell / 2, cell / 2)), floor=0, vary=0.2)
    for (i, j), h in hs.items():
        if not h:
            continue
        for n, a in (((0, 1), (-1, 0)), ((0, -1), (1, 0)), ((1, 0), (0, 1)), ((-1, 0), (0, -1))):
            nb = hs.get((i + n[0], j + n[1]))
            if (nb is None and not open_sides) or (nb is not None and nb >= h):
                continue
            c = V(pos) + V(((i + 0.5) * cell, (j + 0.5) * cell, h * cell))
            nn, aa = V((*n, 0)), V((*a, 0))
            for s in (-0.25, 0.25):
                drop = m.rnd.choice((0.35, 0.5, 0.5, 0.75, 1.1)) * cell * 0.75
                size = V((abs(a[0]) * cell / 2 + abs(n[0]) * 0.7, abs(a[1]) * cell / 2 + abs(n[1]) * 0.7, drop))
                m.box(size, c + aa * s * cell + nn * (cell / 2 + 0.3) + V((0, 0, 0.12 - drop / 2)), drip, cell / 2, shade=m.rnd.choice((1, 1, 2)), skip="")


def tree(m, height=30, crown=13, leaves=("leafA", "leafB", "leafC"), bark="bark", cell=2.0, seed=0, pos=(0, 0, 0), layers=3):
    """Chunky block tree: flared stepped trunk and a crown of stacked block clumps."""
    rnd = random.Random(seed)
    v = Vox(seed)
    r, top = crown / cell, height / cell
    trunk = max(1, round(r * 0.24))
    v.box((-trunk, -trunk, 0), (trunk - 1, trunk - 1, int(top * 0.62)), bark)
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # roots
        for step in range(3):
            x, y = a * (trunk + step), b * (trunk + step)
            v.box((x - (b != 0) * 1 - (a < 0), y - (a != 0) * 1 - (b < 0), 0), (x - (a < 0), y - (b < 0), 2 - step), bark)
    pick = lambda i, j, k: leaves[0 if (w := wobble((i, j, k), 0.33, seed + 9.0)) > 0.10 else 1 if w > -0.16 else 2]
    v.ellipsoid((-0.5, -0.5, top * 0.66), (r, r, r * 0.52), pick, 0.35)
    for layer in range(1, layers):
        t = layer / layers
        v.ellipsoid((rnd.uniform(-1, 1), rnd.uniform(-1, 1), top * 0.66 + r * 0.62 * layer), (r * (1 - t * 0.62), r * (1 - t * 0.62), r * 0.46), pick, 0.35)
    for n in range(5):
        a = TAU * n / 5 + rnd.uniform(-0.3, 0.3)
        v.ellipsoid((math.cos(a) * r * 0.72, math.sin(a) * r * 0.72, top * 0.60 + rnd.uniform(-1, 1)), (r * 0.42, r * 0.42, r * 0.34), pick, 0.25)
    v.emit(m, cell, V(pos) + V((cell / 2, cell / 2, cell / 2)), floor=0, vary=0.3)


def rope(m, a, b, sag, mat="dark", thick=0.25, segs=8):
    a, b = V(a), V(b)
    pts = [a.lerp(b, t / segs) - V((0, 0, sag * 4 * (t / segs) * (1 - t / segs))) for t in range(segs + 1)]
    for p, q in zip(pts, pts[1:]):
        m.beam(p, q, thick, mat)
    return pts


def bunting(m, a, b, sag, colours, size=1.8, segs=8):
    """Wire with hanging flags."""
    pts = rope(m, a, b, sag, segs=segs)
    along = (V(b) - V(a)).normalized()
    for n, (p, q) in enumerate(zip(pts, pts[1:])):
        c = (p + q) / 2
        w = along * size / 2
        tip = c - V((0, 0, size * 1.35))
        for s in (1, -1):  # both faces
            m.quad([c - w * s, tip - w * s * 0.08, tip + w * s * 0.08, c + w * s], colours[n % len(colours)], 1)


def lights(m, a, b, sag, segs=10, mat="bulb"):
    for p in rope(m, a, b, sag, segs=segs)[1:-1]:
        m.box((0.4, 0.4, 0.4), p - V((0, 0, 0.3)), "dark")
        m.box((0.9, 0.9, 0.9), p - V((0, 0, 0.9)), mat)


def cloth(m, width, height, pos, mat, trim, wave=0.7, cols=16, rows=4, both=True):
    """Banner hanging in the XZ plane, centred on pos at its top edge, with a zigzag trim."""
    o = V(pos)
    y = lambda t: math.sin(t * TAU * 1.5) * wave
    for i in range(cols):
        a, b = i / cols, (i + 1) / cols
        xa, xb = (a - 0.5) * width, (b - 0.5) * width
        for j in range(rows + 1):
            za, zb = -height * (j + 1) / rows, -height * j / rows
            colour = trim if j in (0, rows) else mat
            if j == rows:  # hanging teeth
                za = zb - height / rows * 0.8
                p = [V(((xa + xb) / 2 - 0.1, y(a), za)), V(((xa + xb) / 2 + 0.1, y(b), za)), V((xb, y(b), zb)), V((xa, y(a), zb))]
            else:
                p = [V((xa, y(a), za)), V((xb, y(b), za)), V((xb, y(b), zb)), V((xa, y(a), zb))]
            p = [o + q for q in p]
            m.quad(p, colour, 1)
            if both:
                m.quad([p[1], p[0], p[3], p[2]], colour, 1)


FONT = "C:/Windows/Fonts/seguibl.ttf"


def text(body, size, pos, colour, outline="241A33", back=False, thick=0.12, width=None, rot=0.0):
    """Preview lettering. In the game this is a SurfaceGui, so it stays sharp and can be translated."""
    made = []
    for hexcol, grow, depth, lift in ((outline, size * 0.055, thick * 0.6, 0.0), (colour, 0.0, thick, thick * 0.9)):
        cu = bpy.data.curves.new("text", "FONT")
        if os.path.exists(FONT):
            cu.font = bpy.data.fonts.load(FONT, check_existing=True)
        cu.body, cu.size, cu.align_x, cu.align_y = body, size, "CENTER", "CENTER"
        cu.extrude, cu.offset = depth, grow
        mat = bpy.data.materials.new("text")
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        rgb = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in hexrgb(hexcol)]
        for key in ("Base Color", "Emission Color"):
            bsdf.inputs[key].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = 0.35
        cu.materials.append(mat)
        ob = bpy.data.objects.new("text", cu)
        turn = rot + (math.pi if back else 0)
        face = Matrix.Rotation(turn, 3, "Z") @ V((0, -1, 0))
        ob.location = V(pos) + face * lift
        ob.rotation_euler = (math.pi / 2, 0, turn)
        bpy.context.scene.collection.objects.link(ob)
        made.append(ob)
    bpy.context.view_layer.update()
    if width and made[1].dimensions.x > width:
        for ob in made:
            ob.scale = (width / made[1].dimensions.x,) * 3
    return made


def dummy(kit, pos, rot=0.0):
    """A 5-stud character, for scale in previews only."""
    m = Mesh(kit, "Dummy")
    m.box((2, 1, 2), (0, 0, 3), "shirt")
    m.box((1.2, 1.2, 1.2), (0, 0, 4.6), "skin")
    for s in (-1, 1):
        m.box((1, 1, 2), (s * 1.5, 0, 3), "skin")
        m.box((1, 1, 2), (s * 0.5, 0, 1), "pants")
    ob = m.build()
    ob.location, ob.rotation_euler = pos, (0, 0, rot)
    return ob


# ------------------------------------------------------------------ scene and render
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def light_scene():
    sc = bpy.context.scene
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.1, math.radians(4), (1, 0.955, 0.86)
    sun.rotation_euler = (math.radians(40), math.radians(16), math.radians(28))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nt = world.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    fill = next(n for n in nt.nodes if n.type == "BACKGROUND")
    fill.inputs[0].default_value, fill.inputs[1].default_value = (0.62, 0.76, 1.0, 1), 0.95  # soft light in the shadows
    seen = nt.nodes.new("ShaderNodeBackground")
    mix, ray = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath")
    coord, split, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[0].position = (0.30, 0.68, 1.0, 1), 0.0
    ramp.color_ramp.elements[1].color, ramp.color_ramp.elements[1].position = (0.02, 0.22, 0.86, 1), 0.55
    for a, b in ((coord.outputs["Generated"], split.inputs[0]), (split.outputs["Z"], ramp.inputs[0]), (ramp.outputs[0], seen.inputs[0]),
                 (ray.outputs["Is Camera Ray"], mix.inputs[0]), (fill.outputs[0], mix.inputs[1]), (seen.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        nt.links.new(a, b)
    sc.world = world
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"


def clouds(kit, spots, seed=1):
    for n, (x, y, z, s) in enumerate(spots):
        v = Vox(seed + n)
        for d in range(3):
            v.ellipsoid(((d - 1) * 3.2, 0, (d == 1) * 0.8), (3.4, 2.4, 1.6 + (d == 1)), "cloud", 0.3)
        m = Mesh(kit, f"Cloud{n}")
        v.emit(m, 4 * s, (x, y, z), vary=0.1)
        m.build()


def shot(path, pos, target, fov=70, w=1280, h=720):
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.angle, cam.data.clip_end = math.radians(fov), 3000
    cam.location = pos
    cam.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = w, h, path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
