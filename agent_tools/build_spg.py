"""The heavy and atomic self-propelled guns, assembled from hulls and guns the mod already has.

    python agent_tools/build_spg.py [NAME ...]     source meshes, atlases and clips in the vehicle_camo cache
    python agent_tools/vehicle_camo.py prepare paint render sheet --only heavy_spg atomic_spg
    python agent_tools/build_spg.py --install      copy the clips into the mod, then run install_camo.py

Every donor is a CC BY model already credited in CREDITS.txt. Never use the base game's DLC guns here, so that
the units show for players without any DLC (user decision). Needs the prepared cache of the donor vehicles.
Coordinates are those of the PDX mesh: x sideways, y up, z towards the rear. The muzzle points to -z.
"""
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "agent_tools/cache/vehicle_camo"
NAVAL = ROOT / "agent_tools/model_sources/riesigerkatzenpanzer/glb/150_mm55_sk_c28__dop._l._c34.glb"
CLIPS = {"idle": 161, "move": 25, "attack": 61}  # Frames at 20 per second.
SPG = {
    # ring is the place of the turret bone, trunnion that of the gun, raise the elevation in degrees for each clip.
    # muzzles are the places of several barrels, each with its own locator barrel_1, barrel_2 and so on.
    # barrel gives the barrel a bone of its own, so that the cradle around it does not recoil.
    "heavy_spg": dict(ring=(0, 1.5, 1.7), trunnion=(0, 2.75, 1.55), up=dict(idle=10, move=4, attack=22), kick=.55, barrel=True),
    "atomic_spg": dict(ring=(0, 2.1, .93), trunnion=(0, 2.95, .1), up=dict(idle=14, move=4, attack=20), kick=.7, muzzles=(-.722, .722)),
}


class Model:
    """Triangles gathered from donors, with a bone for each vertex and a tile of the atlas for each donor."""

    def __init__(self):
        import numpy as np
        self.np, self.p, self.n, self.uv, self.tri, self.bone, self.tiles, self.count = np, [], [], [], [], [], [], 0

    def add(self, donor, keep, bone, move=None):
        """Copy the triangles of a donor for which keep(part, low, high, bone) holds. move changes the points."""
        import vehicle_camo as V
        np = self.np
        _, a = V.read_mesh(CACHE / f"{donor}.mesh")
        part, tri = V.parts(a["p"], a["tri"]), a["tri"]
        own = a["ix"][np.arange(len(a["ix"])), a["w"].argmax(1)]
        chosen = np.zeros(part.max() + 1, bool)
        for k in range(len(chosen)):
            q = a["p"][tri[part == k]].reshape(-1, 3)
            chosen[k] = keep(k, q.min(0), q.max(0), np.bincount(own[tri[part == k]].ravel()).argmax())
        used, faces = np.unique(tri[chosen[part]], return_inverse=True)
        p, n = a["p"][used].astype(float), a["n"][used].astype(float)
        if move:
            p = move(p)
        if donor not in self.tiles:
            self.tiles.append(donor)
        self.put(p, n, a["u0"][used] + [self.tiles.index(donor), 0], faces.reshape(-1, 3), bone)
        print(f"  {donor}: {chosen.sum()} parts, {len(faces) // 3} triangles, from {p.min(0).round(2)} to {p.max(0).round(2)}")

    def put(self, p, n, uv, faces, bone):
        np = self.np
        e = p[faces]
        # Blender needs the opposite order from the PDX file, so turn each face towards its normals.
        flat = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        turn = (flat * n[faces].mean(1)).sum(1) < 0
        faces = np.where(turn[:, None], faces, faces[:, ::-1])
        self.p.append(p), self.n.append(n), self.uv.append(uv), self.tri.append(faces + self.count)
        self.bone += [bone] * len(p)
        self.count += len(p)

    def solid(self, outline, bone, painted=True):
        """A closed lathe-like solid from rings of points, each ring listed once around."""
        np = self.np
        rings, m = np.array(outline, float), len(outline[0])
        points, normals = [], []
        for a, b in zip(rings, rings[1:]):
            for k in range(m):
                self.quad(points, normals, a[k], a[(k + 1) % m], b[(k + 1) % m], b[k], (a.mean(0) + b.mean(0)) / 2)
        for ring, other in ((rings[0], rings[1]), (rings[-1], rings[-2])):
            for k in range(1, m - 1):
                self.quad(points, normals, ring[0], ring[k], ring[k + 1], None, other.mean(0))
        self.flat(np.array(points), np.array(normals), bone, painted)

    def quad(self, points, normals, a, b, c, d, inside):
        np = self.np
        for t in ((a, b, c), (a, c, d)) if d is not None else ((a, b, c),):
            n = np.cross(t[1] - t[0], t[2] - t[0])
            if np.linalg.norm(n) < 1e-9:
                continue
            n = n / np.linalg.norm(n)
            points += t
            normals += [n if n @ (t[0] - inside) > 0 else -n] * 3

    def flat(self, p, n, bone, painted):
        """Triangles without a texture take a plain tile. painted is True, False for bare metal, "dark" or "polished"."""
        np = self.np
        if "plain" not in self.tiles:
            self.tiles.append("plain")
        column = {"dark": 1 / 6, "polished": 5 / 6}.get(painted, .5)
        uv = np.tile([self.tiles.index("plain") + column, .25 if painted is True else .75], (len(p), 1))
        self.put(p, n, uv, np.arange(len(p)).reshape(-1, 3), bone)

    def tube(self, stations, bone, x=0, y=0, sides=20, painted=False):
        """A round barrel along z from (z, radius) stations."""
        turn = [2 * math.pi * k / sides for k in range(sides)]
        self.solid([[(x + r * math.cos(t), y + r * math.sin(t), z) for t in turn] for z, r in stations], bone, painted)

    def rod(self, start, end, radius, bone, painted=True, sides=12):
        """A round bar between two points."""
        np = self.np
        a, b = np.array(start, float), np.array(end, float)
        along = (b - a) / np.linalg.norm(b - a)
        side = np.cross(along, np.eye(3)[np.abs(along).argmin()])
        side /= np.linalg.norm(side)
        up = np.cross(along, side)
        ring = lambda c, r: [c + r * (side * math.cos(t) + up * math.sin(t)) for t in (2 * math.pi * k / sides for k in range(sides))]
        self.solid([ring(a, radius), ring(b, radius)], bone, painted)

    def box(self, low, high, bone, painted=True, chamfer=.06):
        (x0, y0, z0), (x1, y1, z1), c = low, high, chamfer
        ring = lambda z, i: [(x0 + c + i, y0 + i, z), (x1 - c - i, y0 + i, z), (x1 - i, y0 + c + i, z), (x1 - i, y1 - c - i, z), (x1 - c - i, y1 - i, z),
                             (x0 + c + i, y1 - i, z), (x0 + i, y1 - c - i, z), (x0 + i, y0 + c + i, z)]
        self.solid([ring(z0, c), ring(z0 + c, 0), ring(z1 - c, 0), ring(z1, c)], bone, painted)

    def save(self, name):
        import vehicle_camo as V
        from PIL import Image
        np, size = self.np, V.SIZE
        atlas = Image.new("RGB", (size * len(self.tiles), size), (90, 90, 90))
        mask = Image.new("L", atlas.size, 0)
        for k, donor in enumerate(self.tiles):
            if donor == "plain":
                mask.paste(255, (k * size, 0, (k + 1) * size, size // 2))
                for column, tone in enumerate(((22, 22, 23), V.METAL, (150, 152, 152))):  # Dark, bare and polished.
                    atlas.paste(tone, (k * size + size * column // 3, size // 2, k * size + size * (column + 1) // 3, size))
                continue
            store = np.load(CACHE / f"{donor}_bake.npz")
            base, painted = store["base"].copy(), store["painted"].copy()
            if donor == "medium_spg":  # Only its turret is used, whose old paint left bare patches on the doors.
                painted[:] = True
            if donor == "atomic_tank":  # No specks of camouflage on the copper coils.
                from scipy.ndimage import binary_dilation
                painted &= ~binary_dilation(base[..., 0].astype(int) > base[..., 2].astype(int) + 35, iterations=5)
            if donor != "atomic_tank":  # Leftovers of an old camouflage would shine through the new one.
                base[painted] = 90
            atlas.paste(Image.fromarray(base), (k * size, 0))
            mask.paste(Image.fromarray((painted * 255).astype(np.uint8)), (k * size, 0))
        atlas.save(CACHE / f"{name}_atlas.dds")
        mask.save(CACHE / f"{name}_atlas.mask.png", compress_level=1)
        uv = np.vstack(self.uv)
        uv[:, 0] /= len(self.tiles)
        np.savez(CACHE / f"{name}_model.npz", p=np.vstack(self.p), uv=uv, tri=np.vstack(self.tri), bone=np.array(self.bone))


def fit(scale, start=(0, 0, 0), to=(0, 0, 0)):
    """Scale about start, then place that point at to."""
    return lambda p: (p - start) * scale + to


def howitzer(m, x, y, z, length, r):
    """A stepped barrel in camouflage. The recoil sleeve, a collar and the two-baffle muzzle brake are bare metal."""
    end, at = z - length, lambda share: z - length * share
    m.tube([(z + .3, r * 1.95), (at(.34), r * 1.95)], "Gun", x, y, painted=True)
    m.tube([(at(.33), r * 2.05), (at(.37), r * 2.05), (at(.385), r * 1.6), (at(.52), r * 1.5), (at(.535), r * 1.15)], "Gun", x, y)
    m.tube([(at(.52), r * 1.15), (end + r * 4.5, r)], "Gun", x, y, painted=True)
    for front in (end, end + r * 2.4):
        m.tube([(front + r * 1.7, r * 1.25), (front + r * 1.3, r * 1.7), (front, r * 1.7)], "Gun", x, y, 16)
    m.tube([(end + r * 4.6, r * .95), (end + r * .2, r * .95)], "Gun", x, y, 12)


def bolts(m, x, y, z, radius, count, bone, size=.03, depth=.05):
    """A circle of bolt heads around an axis along z, facing the muzzle."""
    for k in range(count):
        t = 2 * math.pi * (k + .5) / count
        bx, by = x + radius * math.cos(t), y + radius * math.sin(t)
        m.rod((bx, by, z), (bx, by, z - depth), size, bone, True, 6)


def heavy_spg(m):
    """An open mount on the rear deck after the 2S7 Pion, with a shorter and heavier barrel to suit the icon.

    The cradle, its cylinders and the mount stay in place when it fires. Only the Barrel bone recoils."""
    x, y, z = SPG["heavy_spg"]["trunnion"]
    m.add("heavy_tank", lambda k, lo, hi, b: b not in (2, 3), "Root")
    plate = lambda x0, x1, outline, bone, painted=True: m.solid([[(px, py, pz) for pz, py in outline] for px in (x0, x1)], bone, painted)

    # Barrel: a reinforced rear half, a long taper and a swollen muzzle with a polished crown around the bore.
    end = z - 6.2
    m.tube([(z + .75, .36), (z - 1.7, .36)], "Barrel", x, y, 28)
    m.tube([(z - 1.7, .36), (z - 2.75, .36), (z - 2.85, .31), (end + .75, .255), (end + .6, .3), (end + .14, .31)], "Barrel", x, y, 28, True)
    for at, r in ((z - 2.62, .4), (z - 2.35, .4), (end + .78, .3)):
        m.tube([(at + .07, r - .03), (at + .05, r), (at - .05, r), (at - .07, r - .03)], "Barrel", x, y, 28)
    m.tube([(end + .16, .315), (end + .03, .315), (end, .285)], "Barrel", x, y, 28, "polished")
    m.tube([(end + .01, .2), (end - .006, .2)], "Barrel", x, y, 24, "dark")
    # Breech: a ring, a block and a screw door with its hinge and lever.
    m.tube([(z + .72, .43), (z + .76, .46), (z + 1.0, .46), (z + 1.04, .43)], "Barrel", x, y, 16)
    m.tube([(z + 1.0, .36), (z + 1.2, .36), (z + 1.24, .33)], "Barrel", x, y, 12, True)
    m.tube([(z + 1.2, .22), (z + 1.32, .22), (z + 1.35, .18)], "Barrel", x, y, 12, "polished")
    m.box((.3, y - .16, z + 1.02), (.46, y + .16, z + 1.3), "Barrel", False, .03)
    m.rod((-.1, y, z + 1.36), (-.44, y - .22, z + 1.36), .035, "Barrel", False, 8)

    # Cradle: a sleeve with bolted flanges, a trough under it and rails along its sides.
    m.tube([(z + .5, .45), (z - 1.72, .45)], "Gun", x, y, 28, True)
    for at in (z + .5, z - .35, z - 1.05, z - 1.72):
        m.tube([(at + .07, .5), (at + .05, .52), (at - .05, .52), (at - .07, .5)], "Gun", x, y, 28)
    bolts(m, x, y, z - 1.78, .47, 14, "Gun")
    m.tube([(z - 1.7, .42), (z - 2.05, .39)], "Gun", x, y, 28)
    plate(-.24, .24, [(z + .55, y - .35), (z + .55, y - .66), (z - .9, y - .66), (z - 1.6, y - .45), (z - 1.6, y - .35)], "Gun")
    for side in (-1, 1):
        m.box((side * .47 - .05, y - .1, z - 1.68), (side * .47 + .05, y + .1, z - .4), "Gun", True, .025)
        # Twin recoil cylinders below. Their polished rods belong to the barrel and slide out at the back.
        m.tube([(z + .5, .1), (z + .47, .13), (z - 1.75, .13), (z - 1.85, .1)], "Gun", side * .36, y - .43, 14, True)
        m.tube([(z - 1.6, .145), (z - 1.72, .145)], "Gun", side * .36, y - .43, 14)
        m.tube([(z + .95, .055), (z - .4, .055)], "Barrel", side * .36, y - .43, 10, "polished")
        m.box((side * .36 - .1, y - .53, z + .84), (side * .36 + .1, y - .25, z + .98), "Barrel", False, .03)
    # The big recuperator on top, on its saddle.
    top = y + .7
    plate(-.13, .13, [(z + .42, y + .4), (z + .3, top), (z - 1.0, top), (z - 1.2, y + .4)], "Gun")
    m.tube([(z + .5, .22), (z - 1.12, .22)], "Gun", x, top, 20, True)
    for a, b in ((z + .5, z + .66), (z - 1.12, z - 1.28)):
        m.tube([(a, .24), ((a + b) / 2, .24), (b, .16)], "Gun", x, top, 20)
    for at in (z + .15, z - .75):
        m.tube([(at + .05, .245), (at - .05, .245)], "Gun", x, top, 20)
    m.tube([(z + .95, .07), (z - .4, .07)], "Barrel", x, top, 10, "polished")
    plate(-.11, .11, [(z + .84, y + .38), (z + .84, top + .12), (z + .98, top + .12), (z + 1.0, y + .38)], "Barrel", False)

    # Turntable with its ring of bolts.
    m.rod((0, 1.38, z + .1), (0, 1.52, z + .1), 1.24, "Turret", False, 28)
    m.rod((0, 1.5, z + .1), (0, 1.66, z + .1), 1.14, "Turret", True, 28)
    for k in range(20):
        t = 2 * math.pi * k / 20
        bx, bz = 1.19 * math.cos(t), z + .1 + 1.19 * math.sin(t)
        m.rod((bx, 1.5, bz), (bx, 1.56, bz), .03, "Turret", True, 6)
    for side in (-1, 1):
        # Cheeks with a second plate as a stiffener, bolted trunnion caps and the two-stage balancers.
        flank = lambda a, b: (min(side * a, side * b), max(side * a, side * b))
        plate(*flank(.57, .69), [(z + .85, 1.62), (z + .32, y + .1), (z + .18, y + .3), (z - .18, y + .3), (z - .32, y + .1), (z - .75, 1.62)], "Turret")
        plate(*flank(.68, .75), [(z + .55, 1.62), (z + .2, y - .3), (z - .2, y - .3), (z - .45, 1.62)], "Turret", False)
        m.rod((side * .28, y, z), (side * .78, y, z), .24, "Turret", True, 18)
        m.rod((side * .78, y, z), (side * .84, y, z), .16, "Turret", False, 18)
        for k in range(6):
            t = 2 * math.pi * k / 6
            m.rod((side * .77, y + .2 * math.sin(t), z + .2 * math.cos(t)), (side * .81, y + .2 * math.sin(t), z + .2 * math.cos(t)), .03, "Turret", True, 6)
        low, high = (side * .92, 1.55, z - 1.2), (side * .92, y + .36, z - .12)
        at = lambda share: tuple(a + (b - a) * share for a, b in zip(low, high))
        m.rod(low, at(.62), .14, "Turret", True, 16)
        m.rod(at(.58), at(.66), .165, "Turret", False, 16)
        m.rod(at(.02), at(.1), .165, "Turret", False, 16)
        m.rod(at(.6), high, .08, "Turret", "polished", 12)
        m.rod((side * .25, high[1], high[2]), (side * 1.02, high[1], high[2]), .075, "Turret", False, 12)
        m.box((side * .92 - .17, 1.42, z - 1.42), (side * .92 + .17, 1.62, z - 1.02), "Turret", False, .04)

    # Gunner's station: a seat, a handwheel and a sight behind a slanted shield.
    plate(-1.42, -.98, [(z - .12, 1.6), (z + .0, 2.5), (z + .07, 2.5), (z - .02, 1.6)], "Turret")
    m.box((-1.36, 2.3, z + .05), (-1.04, 2.68, z + .42), "Turret", True, .04)
    m.box((-1.3, 2.4, z + .02), (-1.1, 2.6, z + .07), "Turret", "dark", .01)
    m.rod((-1.2, 1.6, z + .22), (-1.2, 2.32, z + .22), .06, "Turret", False, 10)
    m.rod((-.98, 2.12, z + .3), (-.93, 2.12, z + .3), .17, "Turret", False, 16)
    m.box((-1.42, 1.86, z + .62), (-1.02, 1.96, z + 1.02), "Turret", "dark", .03)
    m.box((-1.42, 1.94, z + .96), (-1.02, 2.4, z + 1.06), "Turret", "dark", .03)
    m.rod((-1.22, 1.5, z + .82), (-1.22, 1.88, z + .82), .06, "Turret", False, 10)
    # Loader: a rammer tray with a shell, held by an arm.
    m.box((.86, 1.98, z + .3), (1.3, 2.06, z + 1.75), "Turret", False, .03)
    for side in (.86, 1.24):
        m.box((side, 2.02, z + .3), (side + .06, 2.18, z + 1.75), "Turret", True, .02)
    m.rod((1.08, 1.5, z + .75), (1.08, 2.0, z + .95), .1, "Turret", True, 12)
    m.tube([(z + 1.62, .13), (z + .85, .145), (z + .6, .11), (z + .4, .045)], "Turret", 1.08, 2.2, 16, "polished")
    m.tube([(z + 1.5, .155), (z + 1.4, .155)], "Turret", 1.08, 2.2, 16, "dark")

    # A round hatch over the ring of the tank's own turret.
    m.rod((0, 1.35, 0), (0, 1.58, 0), .64, "Root", True, 24)
    m.rod((0, 1.5, 0), (0, 1.63, 0), .3, "Root", True, 16)
    # Recoil spade behind the hull: a ribbed blade with teeth on two rams.
    m.box((-1.45, .5, 4.3), (1.45, 1.5, 4.42), "Root")
    m.box((-1.5, 1.42, 4.26), (1.5, 1.56, 4.5), "Root", True, .04)
    m.box((-1.5, .42, 4.26), (1.5, .56, 4.54), "Root", False, .04)
    for k in range(5):
        m.box((-1.24 + k * .58, .52, 4.4), (-1.16 + k * .58, 1.46, 4.52), "Root", True, .02)
    for k in range(7):
        m.box((-1.38 + k * .42, .26, 4.34), (-1.14 + k * .42, .46, 4.48), "Root", False, .03)
    for side in (-1, 1):
        m.rod((side * 1.0, 1.05, 3.6), (side * 1.0, 1.0, 4.05), .11, "Root", True, 14)
        m.rod((side * 1.0, 1.02, 3.9), (side * 1.0, .98, 4.34), .06, "Root", "polished", 10)


def atomic_spg(m):
    """A twin naval turret, the SK C/28 of the Riesigerkatzenpanzer, with two howitzers and the Atomic Tank's copper coils and vents."""
    import numpy as np
    x, y, z = SPG["atomic_spg"]["trunnion"]
    m.add("atomic_tank", lambda k, lo, hi, b: b == 0, "Root")
    s = np.load(CACHE / "naval_turret.npz")
    p = (s["p"] - [0, 1.0, .9]) * [1.72, 1.6, 1.62] + [0, 2.1, 1.3]
    n = np.cross(p[1::3] - p[::3], p[2::3] - p[::3])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    m.flat(p, np.repeat(n, 3, 0), "Turret", True)
    coil = lambda k, lo, hi, b: b == 1 and lo[1] > 2.48 and lo[2] > 1.85 and hi[2] < 2.83 and hi[2] - lo[2] > .7 and hi[0] - lo[0] < .45
    # The coils come out of a housing on the roof and dive into the turret right behind the guns, as on the tank.
    m.add("atomic_tank", coil, "Turret", fit((1.4, .92, 1.5), (0, 2.49, 1.86), (0, 3.22, .22)))
    m.box((-1.3, 3.45, 1.45), (1.3, 4.04, 2.3), "Turret")
    for side in (-1, 1):
        m.box((side * 1.22 - .09, 3.2, .2), (side * 1.22 + .09, 3.86, 1.6), "Turret")
    # Five vents on each side. They lean on the tank, so they are straightened for the upright wall of this turret.
    for side in (-1, 1):
        def vents(q):
            out = np.abs(q[:, 0]) + .325 * (q[:, 1] - 2.22)
            back = q[:, 2] + .32
            return np.column_stack([side * (out - out.min() + 1.5 + .073 * back), q[:, 1] - .02, back])
        m.add("atomic_tank", lambda k, lo, hi, b: b == 1 and abs(hi[1] - 3.02) < .02 and abs(lo[1] - 2.22) < .02 and side * (lo[0] + hi[0]) > 2.8 and hi[2] - lo[2] < .4, "Turret", vents)
    for side in (-.722, .722):
        howitzer(m, side, y, z, 6.4, .16)


def naval():
    """Inside Blender: the raised turret of the naval model as loose triangles in PDX axes, without barrels and sights."""
    import bpy
    import numpy as np
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(NAVAL))
    out = []
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and "ReBase" in o.name]:
        world = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world)
        o.matrix_world.identity()
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=1e-4)
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.mesh.separate(type="LOOSE")
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and "ReBase" in o.name]:
        q = np.array([v.co for v in o.data.vertices])
        lo, hi = q.min(0), q.max(0)
        if hi[0] < -.7 or max(hi - lo) < .5:
            continue
        for f in o.data.polygons:
            out += [(q[k][1], q[k][2], q[k][0]) for k in f.vertices]
    np.savez(CACHE / "naval_turret.npz", p=np.array(out))
    print("BUILT naval turret", len(out) // 3, "triangles", np.array(out).min(0).round(2), np.array(out).max(0).round(2))


def build(name):
    """Inside Blender: export the model with its skeleton, muzzle and clips."""
    import bpy
    import numpy as np
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
    from mathutils import Matrix, Vector

    spec, store = SPG[name], np.load(CACHE / f"{name}_model.npz")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # PDX (x, up, rear) is (x, rear, up) in Blender.
    swap = lambda v: Vector((v[0], v[2], v[1]))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(store["p"][:, [0, 2, 1]].tolist(), [], store["tri"].tolist())
    layer = mesh.uv_layers.new()
    corner = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", corner)
    uv = store["uv"][corner].copy()
    uv[:, 1] = 1 - uv[:, 1]
    layer.data.foreach_set("uv", uv.ravel())
    model = bpy.data.objects.new(name, mesh)
    scene = bpy.context.scene
    scene.collection.objects.link(model)
    bones = ["Root", "Turret", "Gun"] + ["Barrel"] * spec.get("barrel", False)
    for b in bones:
        model.vertex_groups.new(name=b).add(np.nonzero(store["bone"] == b)[0].tolist(), 1, "REPLACE")
    bpy.context.view_layer.objects.active = model
    model.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.dissolve_degenerate(threshold=1e-5)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=2e-4)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.mesh.delete_loose()
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(35))
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material[pdx.PDX_SHADER] = "PdxMeshAdvanced"
    image = bpy.data.images.new(f"{name}.dds", 4, 4)
    image.filepath_raw = str(CACHE / f"{name}_atlas.dds")
    image.source = "FILE"
    for slot in ("Base Color", "Normal", "Roughness"):
        node = material.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        material.node_tree.links.new(node.outputs[0], material.node_tree.nodes["Principled BSDF"].inputs[slot])
    mesh.materials.append(material)
    rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for k, b in enumerate(bones):
        made = rig.data.edit_bones.new(b)
        made.head, made.tail = (0, 0, 0), (0, 1, 0)
        if k:
            made.parent = rig.data.edit_bones[bones[k - 1]]
    bpy.ops.object.mode_set(mode="OBJECT")
    model.parent = rig
    model.modifiers.new("Skin", "ARMATURE").object = rig
    gun = [v.co for v in mesh.vertices if model.vertex_groups[v.groups[0].group].name == bones[-1]]
    front = min(c.y for c in gun)
    tip = [c for c in gun if c.y < front + .12]
    muzzles = spec.get("muzzles", [sum(c.x for c in tip) / len(tip)])
    for k, side in enumerate(muzzles, 1):
        empty = bpy.data.objects.new(f"barrel_{k}" if len(muzzles) > 1 else "barrel", None)
        scene.collection.objects.link(empty)
        empty.parent, empty.parent_type, empty.parent_bone = rig, "BONE", bones[-1]
        bpy.context.view_layer.update()
        empty.matrix_world = Matrix.Translation((side, front, sum(c.z for c in tip) / len(tip)))
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(CACHE / f"{name}_source.mesh"))
    scene.render.fps = 20

    def turn(pivot, degrees, axis):
        return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-pivot)

    ring, trunnion = swap(spec["ring"]), swap(spec["trunnion"])
    for clip, frames in CLIPS.items():
        rig.animation_data_clear()
        scene.frame_start, scene.frame_end = 1, frames
        for i in range(frames):
            t = 2 * math.pi * i / (frames - 1)
            root, swing, up, kick = Matrix(), 0, spec["up"][clip], 0
            if clip == "idle" and name != "heavy_spg":
                swing, up = 7 * math.sin(t), up + 2 * math.sin(2 * t)
            if clip == "move":
                root = Matrix.Translation((0, 0, .014 * math.sin(2 * t))) @ turn(Vector((0, 0, .5)), .35 * math.sin(t), "X")
            if clip == "attack":  # The barrel slides back at once and returns slowly. The hull rocks with it.
                kick = min(i / 2, 1) if i < 3 else max(0, 1 - (i - 3) / 34) ** 1.6
                root = turn(Vector((0, 0, .3)), -1.6 * kick, "X")
            # The muzzle points to -y, so a negative turn about x raises it.
            places = {"Root": root, "Turret": turn(ring, swing, "Z"),
                      "Gun": turn(trunnion, -up, "X")}
            places[bones[-1]] = places.get(bones[-1], Matrix()) @ Matrix.Translation((0, spec["kick"] * kick, 0))
            for b in bones:
                own = rig.pose.bones[b]
                own.matrix_basis = places[b]
                for prop in ("location", "rotation_quaternion", "scale"):
                    own.keyframe_insert(data_path=prop, frame=i + 1)
        scene.frame_set(1)
        pdx.export_animfile(str(CACHE / f"{name}_{clip}.anim"), frame_start=1, frame_end=frames)
    print("BUILT", name, len(mesh.polygons), "triangles, size", [round(d, 2) for d in model.dimensions])


def install(names):
    import shutil
    import unit_layout as L
    for name in names:
        for clip in CLIPS:
            shutil.copyfile(CACHE / f"{name}_{clip}.anim", L.model(name).with_name(f"lok_{name}_{clip}.anim"))


def blender(*names):
    import vehicle_camo as V
    run = subprocess.run([str(V.BLENDER), "-b", "--python-exit-code", "1", "-P", __file__, "--", *names], capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit((run.stdout + run.stderr)[-3500:])
    print("\n".join(l for l in run.stdout.splitlines() if l.startswith("BUILT")))


if "bpy" in sys.modules or "--" in sys.argv:
    for unit in sys.argv[sys.argv.index("--") + 1:]:
        naval() if unit == "naval" else build(unit)
elif __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "agent_tools"))
    names = [n for n in sys.argv[1:] if n != "--install"] or list(SPG)
    if "--install" in sys.argv:
        sys.exit(install(names))
    if not (CACHE / "naval_turret.npz").exists():
        blender("naval")
    for unit in names:
        print(unit)
        model = Model()
        globals()[unit](model)
        model.save(unit)
    blender(*names)
