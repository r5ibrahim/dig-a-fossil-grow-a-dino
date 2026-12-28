"""Shared stage frame, in the stage's own space: X -60..60 is the lane, Y -60 the entrance (hub side), Y 60 the far end.
The gap towards the previous stage (Y -68..-60) belongs to this stage. Every piece can be replaced by your own version,
as long as the positions in docs/map-rebuild/CONTRACT.md stay the same."""
from kit import TAU, Matrix, Mesh, V, Vox, bunting, cliff, cloth, ground, math, path_field, random, rope, wobble

BANNER_Y = -48
POLES_Y = (-38, -10, 18, 46)


def floor(g, a, tag, trail, grass, path, edge, width=12, lift=0.4):
    """Checker floor with the winding trail. Returns the trail's distance field."""
    field = path_field([(trail, width)])
    m = Mesh(g.kit, tag + "_Floor")
    ground(m, -60, 60, -68, 60, field, grass, path, edge, lift)
    g.export(tag + "_Floor", m)
    a.place(tag + "_Floor")
    a.extra["trail"] = [[round(x, 1), round(y, 1)] for x, y in trail]
    return field


def walls(g, a, tag, sides, top, drip, seed, low=4, rough=3.2, height=None, decorate=None):
    """Two stepped cliffs, 24 deep. height(side, out, j): blocks (4 studs) at `out` columns from the lane (0..5), row j (0..31).
    decorate(mesh, side): add things set into the wall; side is -1 or 1 and the wall face is at x = side * 60."""
    for s, letter in ((-1, "L"), (1, "R")):
        m = Mesh(g.kit, f"{tag}_Wall{letter}")
        def hs(i, j, s=s):
            out = i if s > 0 else 5 - i
            return height(s, out, j) if height else low + out // 2 * 2 + (out > 0) + round(wobble((out // 2, j // 3, seed + s), 0.9) * rough)
        cliff(m, 6, 32, hs, sides, top, drip, pos=(60 if s > 0 else -84, -68, 0))
        if decorate:
            decorate(m, s)
        g.export(f"{tag}_Wall{letter}", m)
        a.place(f"{tag}_Wall{letter}")
        a.solid((s * 72, -4, 20), (24, 128, 40))


def lumps(m, side, mat, seed, count=9):
    """Clusters of glowing blocks set into a wall."""
    r = random.Random(seed + side)
    for _ in range(count):
        y, z = r.uniform(-56, 54), r.uniform(4, 15)
        for _ in range(3):
            size = (r.uniform(1.4, 2.6), r.uniform(1.4, 2.6), r.uniform(2, 4.5))
            turn = Matrix.Rotation(r.uniform(-0.5, 0.5), 3, "X") @ Matrix.Rotation(-side * r.uniform(0.2, 0.7), 3, "Y")
            m.box(size, (side * (60.2 + r.uniform(-0.6, 0.8)), y + r.uniform(-2.4, 2.4), z + r.uniform(-1.6, 1.6)), mat, 2, turn)


def banner(g, a, tag, colour, trim, emblem, pole="wood", cap="woodD", foot="stoneB", bar="woodL"):
    """Cloth banner across the lane. emblem(v): fills a Vox, seen from -Y, within 11 x 11 cells around (0, 0, 0).
    The game writes the zone name to the right of the emblem, so keep that part of the cloth clear."""
    m = Mesh(g.kit, tag + "_Banner")
    y = BANNER_Y
    for s in (-1, 1):
        m.box((2, 2, 33), (s * 34, y, 16.5), pole, 4)
        m.box((3.4, 3.4, 1.2), (s * 34, y, 33.4), cap, 3.4)
        m.box((4.4, 4.4, 2), (s * 34, y, 1), foot, 2.2)
        m.box((1.6, 1.6, 1.6), (s * 34, y, 34.8), colour, 1.6)
        bunting(m, (s * 34, y, 31), (s * 60, y, 27), 3, [colour, trim], segs=8)
        a.solid((s * 34, y, 16), (3, 3, 32))
    m.box((70, 1.4, 1.4), (0, y, 31), bar, 4)
    cloth(m, 60, 13, (0, y - 0.9, 30.6), colour, trim, wave=0.35)
    v = Vox(1)
    emblem(v)
    v.emit(m, 0.95, (-22, y - 1.8, 24.4), vary=0)
    g.export(tag + "_Banner", m)
    a.place(tag + "_Banner")


def poles(g, a, tag, flags, lamp="bulb", post="wood", arm="woodD", tall=20):
    """Wire poles with bunting down both walls."""
    m = Mesh(g.kit, tag + "_Poles")
    for s in (-1, 1):
        for n, y in enumerate(POLES_Y):
            m.box((1.4, 1.4, tall), (s * 57, y, tall / 2), post, 4)
            m.box((5, 1, 1), (s * 56, y, tall - 1.4), arm, 4)
            m.box((1.8, 1.8, 2.2), (s * 54, y, tall - 3.2), lamp, 2)
            a.solid((s * 57, y, tall / 2), (1.6, 1.6, tall))
            if n < 3:
                rope(m, (s * 57, y, tall - 0.4), (s * 57, y + 28, tall - 0.4), 2.2)
                bunting(m, (s * 56, y, tall - 1.6), (s * 56, y + 28, tall - 1.6), 3, flags, segs=10)
    g.export(tag + "_Poles", m)
    a.place(tag + "_Poles")
