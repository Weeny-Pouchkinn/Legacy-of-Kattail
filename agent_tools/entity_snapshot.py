"""Record what every map entity shows, by file content rather than file name, and compare two records.

    python agent_tools/entity_snapshot.py save FILE.json
    python agent_tools/entity_snapshot.py diff OLD.json NEW.json

Use it around any change that moves or renames models, textures, animations or entity files. Each entity
is followed to its geometry, textures with their _desert and _snow versions, clips, scale, states and
attachments, over the mod and the base game together. A pure reorganisation gives an empty diff.
"""
import functools
import hashlib
import json
import re
import sys
from pathlib import Path

import unit_layout as L


def md5(data):
    return hashlib.md5(data).hexdigest()[:12]


@functools.lru_cache(None)
def content(path):
    """Game files never change, so their place is enough and saves a minute."""
    return md5(path.read_bytes()) if path.is_relative_to(L.ROOT) else path.relative_to(L.GAME).as_posix()


def file_index():
    """File name to path under gfx/models. The mod wins over the game, as in the game."""
    index = {}
    for base in (*L.packs(), L.ROOT):
        for path in (base / "gfx/models").rglob("*"):
            if path.suffix in (".dds", ".tga"):
                index[path.name.lower()] = path
    return index


def find(relative):
    for base in (L.ROOT, *L.packs()):
        if (base / relative).exists():
            return base / relative
    return None


@functools.lru_cache(None)
def geometry(path):
    """Hash of everything in a mesh except its texture names, and its material slots."""
    if not path.is_relative_to(L.ROOT):
        return content(path), []
    data, digest, last = path.read_bytes(), hashlib.md5(), 0
    for start, end, name, *_ in L.textures_at(data):
        digest.update(data[last:start])
        last = end
    digest.update(data[last:])
    return digest.hexdigest()[:12], L.materials(data)


def snapshot():
    textures, own = file_index(), {p.name for p in L.ENTITIES.iterdir()}
    files = [p for base in L.packs() for p in (base / "gfx/entities").glob("*") if p.name not in own] + list(L.ENTITIES.iterdir())
    files += [p for base in L.packs() for p in (base / "gfx/models").rglob("*") if not (L.ROOT / p.relative_to(base)).exists()] + list((L.ROOT / "gfx/models").rglob("*"))
    texts = {p: L.uncomment(L.read(p)) for p in files if p.suffix in (".gfx", ".asset")}

    clips = {}
    for path, text in texts.items():
        for name, file in re.findall(r'(?<!\w)animation\s*=\s*\{\s*name\s*=\s*"?(\w+)"?\s*file\s*=\s*"([^"]+)"', text):
            near = next((path.parents[len(path.parts) - len(b.parts) - 1] for b in (L.ROOT, *L.packs()) if path.is_relative_to(b)), None)
            found = find((path.parent / file).relative_to(near).as_posix()) if near else None
            clips[name] = content(found) if found else f"missing {file}"

    def look(name):
        """Content of a texture and of its climate versions."""
        out = []
        for suffix in ("", "_desert", "_snow"):
            path = textures.get(re.sub(r"\.dds$", f"{suffix}.dds", name.lower()))
            out.append(content(path) if path else (f"missing {name}" if not suffix else None))
        return out

    meshes, doubles = {}, []
    for path, text in sorted(texts.items(), key=lambda kv: kv[0].name.lower()):
        for block in L.blocks(text, "pdxmesh"):
            name, file = L.value(block, "name"), L.value(block, "file")
            if not name or not file:
                continue
            place = find(file.replace("//", "/"))
            slots = []
            if place and place.suffix == ".mesh":
                shape, slots = geometry(place)
            else:
                shape = f"missing {file}"
            slots = {(s, i): dict(t) for s, i, t in slots}
            for setting in L.blocks(block, "meshsettings"):
                key = (L.value(setting, "name"), int(L.value(setting, "index") or 0))
                target = slots.setdefault(key, {})
                for field, slot in (("texture_diffuse", "diff"), ("texture_normal", "n"), ("texture_specular", "spec"), ("shader", "shader")):
                    if L.value(setting, field):
                        target[slot] = L.value(setting, field)
            looks = [[k[1]] + [(look(v) if slot == "diff" else look(v)[0]) if slot != "shader" else v for slot, v in sorted(t.items()) if v] for k, t in slots.items()]
            moves = {i: clips.get(t, f"no clip {t}") for i, t in re.findall(r'id\s*=\s*"?(\w+)"?\s*type\s*=\s*"?(\w+)"?', block)}
            if name in meshes and path.is_relative_to(L.ROOT):
                doubles.append(f"mesh {name}")
            meshes[name] = dict(shape=shape, looks=looks, moves=moves, scale=L.value(re.sub(r"meshsettings\s*=\s*\{[^}]*\}", "", block), "scale"))

    entities = {}
    for path, text in sorted(texts.items(), key=lambda kv: kv[0].name.lower()):
        for block in L.blocks(text, "entity"):
            head = L.head(block)
            name, mesh, source = L.value(head, "name"), L.value(head, "pdxmesh"), L.value(head, "clone")
            rest = re.sub(r'(?<!\w)(clone|name|pdxmesh)\s*=\s*"?[\w]+"?', "", block, count=0) if not name else \
                re.sub(rf'(?<!\w)(clone\s*=\s*"?{source}"?|name\s*=\s*"?{name}"?|pdxmesh\s*=\s*"?{mesh}"?)(?!\w)', "", block)
            if name in entities and path.is_relative_to(L.ROOT):
                doubles.append(f"entity {name}")
            entities[name] = dict(clone=source, mesh=meshes.get(mesh, f"missing mesh {mesh}") if mesh else None, rest=md5(re.sub(r"[\s\"]+", " ", rest).encode()))
    return dict(entities=entities, meshes=meshes, doubles=doubles)


def diff(old, new):
    count = 0
    for kind in ("entities", "meshes"):
        a, b = old[kind], new[kind]
        for name in sorted(set(a) | set(b), key=str):
            if a.get(name) == b.get(name):
                continue
            count += 1
            if name not in a or name not in b:
                print(kind, name, "is new" if name not in a else "is gone")
                continue
            for field in a[name]:
                if a[name][field] != b[name][field]:
                    print(kind, name, field, a[name][field], "->", b[name][field])
    print(count, "differences.", len(new["doubles"]), "names defined twice", new["doubles"][:10])
    return count


if __name__ == "__main__":
    if sys.argv[1] == "save":
        made = snapshot()
        Path(sys.argv[2]).write_text(json.dumps(made))
        print(len(made["entities"]), "entities and", len(made["meshes"]), "meshes")
    else:
        sys.exit(1 if diff(*(json.loads(Path(p).read_text()) for p in sys.argv[2:4])) else 0)
