"""Joins every group's models into one file, so a whole group is one upload.
Run: python tools/blender/style/pack.py [Group ...]   Writes assets/rebuild/packs/<Group>.glb and <Group>.luau.
Each mesh is named <Model>--<Part>. The .luau file holds the size, position and look of every part;
tools/assemble_packs.luau uses it in Studio to put the models back together."""
import glob
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
REBUILD = os.path.join(ROOT, "assets", "rebuild")
OUT = os.path.join(REBUILD, "packs")
MAX_BYTES = 19.5e6


def read_glb(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:28 + n + struct.unpack("<I", b[20 + n:24 + n])[0]]


def pack(group):
    folder = os.path.join(REBUILD, group)
    info = json.load(open(os.path.join(folder, group + ".json")))
    out = {"asset": {"version": "2.0", "generator": "pack.py"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "accessors": [], "bufferViews": [],
           "materials": [{"name": group, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 1}}]}
    data, rows = bytearray(), []
    for name, a in sorted(info["assets"].items()):
        j, binary = read_glb(os.path.join(folder, name + ".glb"))
        views, accs = len(out["bufferViews"]), len(out["accessors"])
        for v in j["bufferViews"]:
            start = v.get("byteOffset", 0)
            data += b"\0" * (-len(data) % 4)
            out["bufferViews"].append({**v, "buffer": 0, "byteOffset": len(data)})
            data += binary[start:start + v["byteLength"]]
        out["accessors"] += [{**x, "bufferView": x["bufferView"] + views} for x in j["accessors"]]
        parts = []
        for node in j["nodes"]:
            if "mesh" not in node:
                continue
            assert not any(k in node for k in ("translation", "rotation", "scale", "matrix")), f"{name}/{node['name']} has a transform"
            prims = j["meshes"][node["mesh"]]["primitives"]
            assert len(prims) == 1, name
            full = f"{name}--{node['name']}"
            p = prims[0]
            out["meshes"].append({"name": full, "primitives": [{"attributes": {k: i + accs for k, i in p["attributes"].items()}, "indices": p["indices"] + accs, "material": 0}]})
            out["scenes"][0]["nodes"].append(len(out["nodes"]))
            out["nodes"].append({"name": full, "mesh": len(out["meshes"]) - 1})
            box = j["accessors"][p["attributes"]["POSITION"]]  # glTF space: x right, y up, front (+Y in Blender) is -z, the same as the game
            size = [h - l for l, h in zip(box["min"], box["max"])]
            mid = [(h + l) / 2 for l, h in zip(box["min"], box["max"])]
            glow = node["name"].split("_Glow_")[1] if "_Glow_" in node["name"] else None
            parts.append((node["name"], size, mid, a["glow"][glow] if glow else None))
        rows.append((name, parts))
    data += b"\0" * (-len(data) % 4)
    out["buffers"] = [{"byteLength": len(data)}]
    head = json.dumps(out, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, group + ".glb")
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(data)) + struct.pack("<I4s", len(head), b"JSON") + head + struct.pack("<I4s", len(data), b"BIN\0") + data)
    assert os.path.getsize(path) < MAX_BYTES, f"{group} is too big for one upload"
    v = lambda p: "{" + ",".join(f"{c:.4f}".rstrip("0").rstrip(".") for c in p) + "}"
    with open(os.path.join(OUT, group + ".luau"), "w", newline="\n") as f:
        f.write("-- Written by tools/blender/style/pack.py. { model = { { part, size, centre, glow colour or false } } }\nreturn {\n")
        for name, parts in rows:
            f.write(f"\t{name} = {{ " + ", ".join(f'{{ "{n}", {v(s)}, {v(m)}, {chr(34) + g + chr(34) if g else "false"} }}' for n, s, m, g in parts) + " },\n")
        f.write("}\n")
    print(f"{group}: {len(rows)} models, {len(out['meshes'])} meshes, {os.path.getsize(path) / 1e6:.1f} MB")


names = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(REBUILD, "*", "*.json")))
for n in names:
    pack(n)
