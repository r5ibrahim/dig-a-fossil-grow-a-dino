"""The approved meteor look: a clean ball, raised pale crater rims, dark or glowing pits. Used by every meteor."""
from kit import TAU, Matrix, math, random, wobble, zlib


def rock_ball(v, c, r, pits, pit_floor, seed, body=("rockA", "rockB"), rim="rockRim", veins=None, rough=0.07):
    """v: a Vox. pits: [((x, y, z), size)]. Cells below 0 are cut off, so the meteor sits in the ground."""
    v.ellipsoid(c, r, lambda i, j, k: body[0] if wobble((i, j, k), 0.2, seed) > -0.05 else body[1], rough)
    if veins:
        v.paint(lambda i, j, k: abs(wobble((i, j, k), 0.13, seed + 3)) < 0.03, veins)
    for p, size in pits:
        near = lambda q, n, p=p: math.dist(q, p) <= n
        v.paint(lambda i, j, k: near((i, j, k), size + 1.25), rim)
        for i, j, k in [q for q in v.cells if size < math.dist(q, p) <= size + 1.25]:  # lift the rim by one block
            out = max(range(3), key=lambda a: abs((i, j, k)[a] - c[a]) / r[a])
            q = [i, j, k]
            q[out] += 1 if q[out] >= c[out] else -1
            if tuple(q) not in v.cells and near(q, size + 1.5) and not near(q, size):
                v.cells[tuple(q)] = rim
        v.carve(p, (size, size, size), pit_floor)
    v.cut(lambda i, j, k: k < 0)


def thrown_earth(m, radius, mats, name, count=16):
    """Ring of tilted blocks around the foot. mats: (earth, rock)."""
    r = random.Random(zlib.crc32(name.encode()))
    for n in range(count):
        a = TAU * n / count + r.uniform(-0.1, 0.1)
        s = r.uniform(1.4, 3)
        turn = Matrix.Rotation(r.uniform(0, 1.5), 3, "Z") @ Matrix.Rotation(r.uniform(-0.4, 0.4), 3, "X")
        m.box((s, s, s), (math.cos(a) * radius, math.sin(a) * radius, s * 0.28), mats[0] if n % 3 else mats[1], 2, turn)
