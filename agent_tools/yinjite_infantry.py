"""Prototype of the Yinjite soldier: a sculpted head and fitted helmet on the shared infantry body.

    python agent_tools/yinjite_infantry.py          sculpt, reduce, paint, export, pose and render
    python agent_tools/yinjite_infantry.py again    the same without sculpting, for changes of height, weights or paint
    python agent_tools/yinjite_infantry.py study    render the last dense sculpt, without and with the helmet
    python agent_tools/yinjite_infantry.py review   render the built soldier: climates, exoskeleton, crouch, death, truck
    python agent_tools/yinjite_infantry.py install  put the built meshes into the game folders

Output goes to agent_tools/output/yinjite. After install run install_camo.unit_entities() and
install_power_armor.py entities, which give YIN, DAW and BAZ their soldiers.
The head and helmet are made here from the portraits in gfx/leaders/large_portraits/generic/species_24.
The uniform is the headless body of the Procione soldier, so the soldier uses the human skeleton and clips.
Sculpting space: chin at z 0, crown at z 1, front is +y, the shape is symmetric in x.
"""
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "agent_tools/output/yinjite"
UNITS = ROOT / "gfx/models/units"
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
BLENDER = os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
SIZE = 1024
BACK = 6  # Bone index of back_mid in the human skeleton
SCALE, CHIN = 1.06, (0, -.02, 6.34)  # Size of the head and place of the chin on the body.
STEP = .0075
MUZZLE = .10  # How far the face is drawn forward, as a share of its depth. 0 is a flat face.
TRIANGLES = {"skin": 4000, "helmet": 1860, "strap": 520}
PIECES = ("skin", "barbels", "rings", "helmet", "strap")


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# The sculpt is made tall, then lowered on its way to the body: most above the brow, a little in the face, not at the eyes.
CROWN, FACE = .72, .93
CALM = .25  # Share of every turn of the head left to the chest. The human clips tip it too far for so wide a skull.
TALL = np.linspace(-1, 1.5, 2501)
SQUASH = 1 - (1 - FACE) * smooth(-.10, .05, TALL) * smooth(.42, .36, TALL) - (1 - CROWN) * smooth(.52, .64, TALL)
LOW = np.cumsum(SQUASH) * .001
LOW -= np.interp(0, TALL, LOW)


DEPTH, NECK, MIDDLE = .82, .88, -.06  # Head from front to back, width of the neck, and the y that stays in place.


def slim(z):
    """Width and depth at a height of the sculpt. The foot of the neck keeps its size, to fill the collar."""
    above = smooth(-.36, -.14, z)
    return 1 - (1 - NECK) * above * smooth(.36, .12, z), 1 - (1 - DEPTH) * above


def to_body(p):
    p = np.array(p, float)
    wide, deep = slim(p[..., 2])
    p[..., 0], p[..., 1] = p[..., 0] * wide, MIDDLE + (p[..., 1] - MIDDLE) * deep
    p[..., 2] = np.interp(p[..., 2], TALL, LOW)
    return p * (SCALE, -SCALE, SCALE) + CHIN


def from_body(p):
    p = (np.array(p, float) - CHIN) / (SCALE, -SCALE, SCALE)
    p[..., 2] = np.interp(p[..., 2], LOW, TALL)
    wide, deep = slim(p[..., 2])
    p[..., 0], p[..., 1] = p[..., 0] / wide, MIDDLE + (p[..., 1] - MIDDLE) / deep
    return p


# --- Distance fields --------------------------------------------------------------------

def ellipsoid(p, c, r, yaw=0., roll=0.):
    """yaw turns it about z, roll about y, both in degrees."""
    q = p - np.array(c)
    for angle, (i, j) in ((yaw, (0, 1)), (roll, (0, 2))):
        if angle:
            a = np.radians(angle)
            u, v = q[..., i] * np.cos(a) + q[..., j] * np.sin(a), q[..., j] * np.cos(a) - q[..., i] * np.sin(a)
            q = q.copy()
            q[..., i], q[..., j] = u, v
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / r ** 2, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def along(p, points):
    """Distance to a line of points, and the place on it from 0 to 1."""
    points = np.array(points, float)
    best, place = np.full(p.shape[:-1], 9.), np.zeros(p.shape[:-1])
    for i, (a, b) in enumerate(zip(points[:-1], points[1:])):
        t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        d = np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1)
        near = d < best
        best, place = np.where(near, d, best), np.where(near, (i + t) / (len(points) - 1), place)
    return best, place


def tube(p, points, radii):
    d, t = along(p, points)
    return d - np.interp(t, np.linspace(0, 1, len(radii)), radii)


def join(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cut(a, b, k):
    return -join(-a, b, k)


EYE, EYE_R = np.array((.128, .288, .468)), .062
LOBE = [(.10, -.09, .67), (.38, -.13, .655), (.64, -.19, .60)], (.26, .185, .075)
SWEEP = [(.05, -.13, -.02), (.25, -.15, .24), (.47, -.18, .46), (.635, -.19, .585)], (.20, .165, .12, .07)
BOWL = (.445, .035, .668), (.245, .165, .125), -20, -7
BARBELS = [[(.118, .235, .150), (.150, .290, .105), (.182, .335, .02), (.192, .352, -.10), (.172, .362, -.20)],
           [(.070, .270, .105), (.086, .335, .065), (.090, .372, -.04), (.080, .390, -.17), (.070, .402, -.31)]]
for b in BARBELS:  # They hang from the drawn-out jaw.
    step = (b[0][1] - .08) * (1 + MUZZLE * .97) + .08 - b[0][1]
    b[:] = [(x, y + step * (1 - .06 * i), z) for i, (x, y, z) in enumerate(b)]
RINGS = [((.700, -.185, .655), .040), ((.722, -.200, .580), .040)]


def sym(p):
    return np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)


# The lobes are written straight out to the sides, then rolled backwards about an upright axis behind the temple.
ROOT_X, ROOT_Y, ROLL = .20, -.13, .30  # Where the roll begins, and its radius. A smaller radius curls them tighter.


def bend(p):
    """From the straight lobes to the rolled ones, for points with x above 0."""
    x, y, z = np.moveaxis(np.array(p, float), -1, 0)
    a, r = np.maximum(x - ROOT_X, 0) / ROLL, ROLL + y - ROOT_Y
    out = x > ROOT_X
    return np.stack([np.where(out, ROOT_X + r * np.sin(a), x), np.where(out, ROOT_Y - ROLL + r * np.cos(a), y), z], -1)


def unbend(p):
    x, y, z = np.moveaxis(np.array(p, float), -1, 0)
    u, v = x - ROOT_X, y - ROOT_Y + ROLL
    out = u > 0
    return np.stack([np.where(out, ROOT_X + ROLL * np.arctan2(u, v), x), np.where(out, ROOT_Y - ROLL + np.hypot(u, v), y), z], -1)


def reach(z):
    return 1 + MUZZLE * smooth(.475, .30, z) * smooth(-.10, .07, z)


def pull(p):
    """Undo the drawing forward: the shapes below are written for a flat face."""
    p = np.array(p, float)
    k = 1 + (reach(p[..., 2]) - 1) * smooth(.36, .22, np.abs(p[..., 0]))
    p[..., 1] = np.where(p[..., 1] > .08, .08 + (p[..., 1] - .08) / k, p[..., 1])
    return p


def face(q):
    d = ellipsoid(q, (0, -.05, .69), (.305, .39, .315))
    d = join(d, ellipsoid(q, (0, .13, .58), (.235, .235, .19)), .10)
    d = join(d, tube(q, [(0, .10, .44), (0, .235, .25)], (.20, .135)), .09)
    d = join(d, tube(q, [(0, .0, .28), (0, .20, .12), (0, .262, .075)], (.20, .135, .088)), .07)
    d = join(d, tube(q, [(0, .268, .062), (.05, .255, .066)], (.066, .058)), .05)  # Broad chin
    d = join(d, tube(q, [(.215, .13, .43), (.165, .19, .33), (.085, .235, .20)], (.045, .060, .055)), .11)  # Cheek and jaw line
    d = join(d, tube(q, [(0, .305, .50), (0, .338, .40), (0, .330, .335)], (.052, .062, .068)), .06)  # Broad flat snout
    d = join(d, tube(q, [(0, .375, .520), (.10, .358, .532), (.20, .285, .580), (.265, .19, .62)], (.030, .046, .044, .022)), .035)
    return d


def skin(p):
    return flat_skin(pull(p))


def flat_skin(p):
    q = sym(p)
    d = face(q)
    d = cut(d, ellipsoid(q, (.142, .350, .470), (.092, .075, .040), 32, 8), .030)
    d = join(d, tube(q, [(0, .332, .215), (.06, .318, .210), (.115, .270, .190)], (.062, .052, .022)), .045)  # Lips
    for c, r in (((.026, .416, .345), .0165), ((.020, .402, .428), .0125), ((.062, .383, .385), .010)):
        d = cut(d, ellipsoid(q, c, (r, r * 1.5, r * 1.45)), .012)
    d = cut(d, tube(q, [(0, .385, .206), (.06, .368, .209), (.118, .300, .188)], (.0085, .0080, .006)), .014)
    neck = tube(q, [(0, -.12, .36), (0, -.11, .05), (0, -.080, -.24), (0, -.11, -.52)], (.21, .212, .226, .200))
    e = unbend(q)
    ear = join(tube(e, *LOBE), tube(e, *SWEEP), .09)
    d = join(d, join(neck, ear, .10), .085)
    c, r, yaw, roll = BOWL
    d = cut(d, ellipsoid(e, c, r, yaw, roll), .075)
    # Tendons of the neck and folds on the jaw
    d = join(d, tube(q, [(.24, .01, .30), (.17, .05, .0), (.07, .09, -.34)], (.018, .024, .012)), .06)
    d = d + .0035 * np.sin(48 * (q[..., 2] - .55 * q[..., 0])) * smooth(.02, -.10, q[..., 2]) * smooth(-.05, .1, q[..., 1])
    lid = np.linalg.norm(q - EYE, axis=-1) - EYE_R - .011
    slit = ellipsoid(q, EYE + (.006, .052, -.002), (.066, .06, .0235), 30, 17)
    d = join(d, cut(lid, slit, .006), .012)
    return np.minimum(d, np.linalg.norm(q - EYE, axis=-1) - EYE_R)


SHELL = (0, -.045, .685), (.352, .452, .375)


def helmet_cut(q):
    """Negative inside the helmet's outline: above the brow and the nape, clear of the two lobes."""
    x, y, z = np.moveaxis(q, -1, 0)
    trim = .655 - .075 * smooth(.1, -.3, y) - .02 * smooth(.0, .3, x) * smooth(0, .2, y)
    below = trim - z
    e = unbend(q)
    lobe = join(tube(e, LOBE[0], (.20, .185, .09)), tube(e, *SWEEP), .09)
    return -join(-below, lobe - .030, .05)


def helmet(p):
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    dome = ellipsoid(q, *SHELL)
    brim = smooth(.20, .0, z - .62) * smooth(.15, .42, y)
    dome = dome - .030 * brim
    edge = helmet_cut(q)
    shell = np.maximum(np.maximum(dome, -dome - .030), edge)
    roll = np.sqrt((dome + .012) ** 2 + edge ** 2) - .0155
    d = join(shell, roll, .008)
    band = np.abs(edge + .062) - .016  # Elastic band of the cloth cover, follows the outline.
    d = np.minimum(d, np.maximum(np.maximum(band, dome - .009), -dome - .02))
    mount = np.maximum(np.maximum(np.abs(x) - .046, np.abs(z - .775) - .042), np.maximum(dome - .020, -dome - .01))
    mount = np.maximum(mount, -y)
    return np.minimum(d, mount)


def strap(p):
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    d = np.abs(face(pull(q)) - .012) - .0115
    middle = .205 - .055 * smooth(.12, .62, z)
    d = np.maximum(d, np.abs(y - middle) - .021)
    return np.maximum(d, z - .68)


def surface(field, low, high):
    from skimage.measure import marching_cubes
    axes = [np.arange(a, b, STEP) for a, b in zip(low, high)]
    values = np.stack([field(np.stack(np.meshgrid([x], *axes[1:], indexing="ij"), -1))[0] for x in axes[0]])
    v, f, _, _ = marching_cubes(values, 0, spacing=(STEP,) * 3)
    e = v[f]
    outward = (np.cross(e[:, 0], e[:, 1]) * e[:, 2]).sum() > 0
    return v + low, f if outward else f[:, ::-1]


def on_skin(points, steps=9, field=None):
    """A line of points brought onto the skin, so that markings keep their width."""
    from scipy.interpolate import CubicSpline
    field = field or flat_skin
    points = np.array(points, float)
    t = np.linspace(0, len(points) - 1, (len(points) - 1) * steps + 1)
    q = bend(CubicSpline(np.arange(len(points)), points)(t))
    for _ in range(12):
        slope = np.stack([(field(q + e) - field(q - e)) / .004 for e in np.eye(3) * .002], 1)
        q = q - .8 * (field(q)[:, None] * slope / np.maximum((slope ** 2).sum(1, keepdims=True), .25))
    return q


def sweep(points, radii, sides, closed=False, steps=None):
    """A round tube along a smooth curve through the points."""
    from scipy.interpolate import CubicSpline
    points = np.array(points, float)
    t = np.linspace(0, 1, len(points))
    if steps:
        s = np.linspace(0, 1, steps)
        points, radii = CubicSpline(t, points)(s), np.interp(s, np.linspace(0, 1, len(radii)), radii)
    n = len(points)
    way = np.roll(points, -1, 0) - np.roll(points, 1, 0) if closed else np.gradient(points, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.cross(way, (.2, 1., .1))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(way, side)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = (points[:, None] + np.asarray(radii)[:, None, None] * (side[:, None] * np.cos(a)[None, :, None] + up[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3)
    f = []
    for i in range(n if closed else n - 1):
        for j in range(sides):
            a0, b0, a1, b1 = i * sides + j, i * sides + (j + 1) % sides, (i + 1) % n * sides + j, (i + 1) % n * sides + (j + 1) % sides
            f += [(a0, b0, b1), (a0, b1, a1)]
    if not closed:
        v = np.vstack([v, points[0], points[-1] + way[-1] * radii[-1] * .4])
        for j in range(sides):
            f += [(len(v) - 2, (j + 1) % sides, j), (len(v) - 1, (n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides)]
    f = np.array(f)
    e = v[f]
    middle = e.mean(1)
    near = points[np.linalg.norm(middle[:, None] - points[None], axis=-1).argmin(1)]
    if (np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]) * (middle - near)).sum() < 0:
        f = f[:, ::-1]
    return v, f


def both_sides(pieces):
    v, f, at = [], [], 0
    for p, t in pieces:
        for s in (1, -1):
            v.append(p * (s, 1, 1))
            f.append((t if s > 0 else t[:, ::-1]) + at)
            at += len(p)
    return np.vstack(v), np.vstack(f)


def small(dense):
    thin = [.023, .020, .0175, .0165, .0165, .0155, .012]
    barbels = both_sides([sweep(b, thin, 20 if dense else 6, steps=60 if dense else 11) for b in BARBELS])
    a = np.linspace(0, 2 * np.pi, 40 if dense else 10, endpoint=False)
    rings = []
    for c, r in RINGS:
        ring = np.array(c) + r * (np.cos(a)[:, None] * np.array((.85, -.1, .5)) + np.sin(a)[:, None] * np.array((.1, 1., 0)))
        rings.append(sweep(bend(ring), [.011] * len(a), 12 if dense else 5, closed=True))
    return barbels, both_sides(rings)


# --- Paint ------------------------------------------------------------------------------

def noise(p, size, seed):
    from scipy.ndimage import map_coordinates
    grid = np.random.default_rng(seed).random((32, 32, 32))
    return map_coordinates(grid, (p / size).reshape(-1, 3).T, order=1, mode="grid-wrap").reshape(p.shape[:-1])


def cloud(p, size, seed):
    return sum(noise(p + 7.3, size / 2 ** i, seed + i) * w for i, w in enumerate((.55, .3, .15)))


rgb = lambda text: np.array([int(text[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
GREEN, DARK, PALE = rgb("9ad01e"), rgb("41454b"), rgb("c3bab8")
# Ground and patches of the helmet cover, then its webbing. Woodland is measured on lok_generic_infantry_diffuse.dds, the others follow infantry_camo.py.
CAMO = {"": ("505a38", "414c2e", "59432f", "2b3024", "39412a"), "_desert": ("bba881", "a6916a", "7c5f41", "897d56", "806f4f"),
        "_snow": ("c9ccc7", "a0a59e", "716350", "767e6b", "797d77"), "_grey": ("5c5f60", "505354", "686b6d", "46494a", "4a4d4e")}
CAMO = {look: [rgb(c) for c in colours] for look, colours in CAMO.items()}
# Dark markings of the portrait as lines on the skin: points, half width from start to end.
MARKS = [([(.165, .32, .42), (.150, .30, .33), (.130, .28, .25)], (.030, .020, .008)),
         ([(.245, .22, .48), (.245, .18, .36), (.190, .20, .24), (.150, .22, .15)], (.036, .027, .022, .008)),
         ([(.70, -.13, .55), (.52, -.02, .42), (.34, .03, .30), (.25, .08, .12), (.20, .12, -.08)], (.030, .034, .030, .022, .007)),
         ([(.66, -.20, .47), (.47, -.10, .28), (.31, -.05, .10), (.25, .02, -.10), (.23, .08, -.3)], (.036, .038, .030, .020, .006)),
         ([(.20, .25, .66), (.27, .12, .80), (.28, -.10, .92), (.20, -.35, .93)], (.02, .055, .065, .05)),
         ([(.07, .33, .67), (.10, .20, .87), (.10, -.05, 1.0), (.08, -.35, .95)], (.018, .05, .055, .04))]


def paint(p, piece, look=""):
    """Colour and gloss at points of the sculpting space. look: suffix of the climate, which only changes the helmet."""
    if piece == "skin":
        p = pull(p)
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    mix = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
    grain = cloud(p, .05, 1) - .5
    if piece in ("helmet", "strap"):
        warp = p + .05 * np.stack([cloud(p, .16, s) - .5 for s in (21, 22, 23)], -1)
        c = np.broadcast_to(CAMO[look][0], p.shape).copy()
        for k, (size, level) in enumerate(((.24, .54), (.22, .60), (.17, .655)), 1):
            n = cloud(warp * (1, 1, 1.35), size, 40 + 5 * k)
            c = mix(c, CAMO[look][k], smooth(level - .008, level + .008, n))
        weave = .5 + .5 * np.sin(p[..., 0] * 420) * np.sin((p[..., 2] + p[..., 1]) * 420)
        c = c * (1 + .5 * grain + .10 * (weave - .5))[..., None]
        if piece == "strap":
            return CAMO[look][4] * (1 + .5 * grain)[..., None], np.full(x.shape, .1)
        edge = helmet_cut(q)
        webbing = CAMO[look][4] * (1 + .4 * grain)[..., None]
        c = mix(c, webbing, smooth(.018, .015, np.abs(edge + .062)))
        c = mix(c, webbing * 1.12, smooth(-.017, -.013, edge))
        dome = ellipsoid(q, *SHELL)
        c = mix(c, rgb("23261f"), smooth(-.024, -.028, dome + .030 * smooth(.20, 0, z - .62) * smooth(.15, .42, y)))  # Lining
        mount = (x < .047) & (np.abs(z - .775) < .044) & (y > 0) & (dome > .006)
        c = np.where(mount[..., None], rgb("2a2d29") * (1 + .3 * grain)[..., None], c)
        return c, np.where(mount, .45, .12)
    if piece == "rings":
        return GREEN * (1 + .3 * grain)[..., None], np.full(x.shape, .7)
    if piece == "barbels":
        d = [along(q, b) for b in BARBELS]
        t = np.where(d[0][0] < d[1][0], d[0][1], d[1][1])
        c = mix(rgb("a39b99") * np.ones(p.shape), rgb("ada5a2"), t)
        return mix(c, GREEN * 1.05, smooth(.60, .80, t)) * (1 + .3 * grain)[..., None], np.full(x.shape, .4)

    base = mix(rgb("837b7c") * np.ones(p.shape), rgb("a79e9d"), cloud(p, .30, 3))
    fibre = cloud(p * (3, 3, .7), .07, 9) - .5
    c = base * (1 + .55 * fibre + .25 * grain)[..., None]
    c = mix(c, PALE, .75 * smooth(.20, .36, y) * smooth(.60, .42, z))  # Bright muzzle
    c = mix(c, rgb("6a6365"), .75 * smooth(.05, -.25, z))  # Neck
    wobble = .02 * (cloud(p, .09, 13) - .5)
    for points, widths in MARKS:
        d, t = along(q, on_skin(points))
        w = np.interp(t, np.linspace(0, 1, len(widths)), widths)
        c = mix(c, DARK * (1 + .5 * fibre)[..., None], .88 * smooth(.006, -.006, d + wobble - w))
        c = mix(c, PALE, .40 * smooth(.010, .0, np.abs(d + wobble - w - .014)) * smooth(0, .2, w / max(widths) - .3))
    # The bowl of the ear: dark, with spots at its inner end, green veins and a pale ribbed rim.
    b = ellipsoid(unbend(q), *BOWL)
    x = unbend(q)[..., 0]
    inside = smooth(.050, .004, b) * smooth(.74, .58, x)
    c = mix(c, rgb("2e2b2e"), .90 * inside)
    vein = smooth(.055, .0, np.abs(cloud(p * (1, 1, 2.2), .11, 31) - .5)) * smooth(.40, .52, cloud(p, .05, 35))
    c = mix(c, GREEN * .95, vein * smooth(.060, .01, b) * smooth(.36, .54, x))
    c = mix(c, GREEN * .6, .55 * smooth(.52, .70, x) * smooth(.06, .0, b))
    for s in on_skin([(.300, .125, .55), (.345, .10, .535), (.285, .125, .595), (.39, .08, .525), (.33, .10, .575)], 1):
        c = mix(c, rgb("1c1a1d"), .9 * smooth(.019, .012, np.linalg.norm(q - s, axis=-1)))
    rib = smooth(-.2, .5, np.sin(np.arctan2(z - .675, x - .405) * 34))
    c = mix(c, PALE * 1.05, .7 * rib * smooth(.018, .004, np.abs(b - .066)) * smooth(.66, .74, z) * smooth(.62, .5, x))
    # Face
    x = q[..., 0]
    socket = ellipsoid(q, (.148, .305, .470), (.120, .13, .056), 32, 8)
    c = mix(c, rgb("2a2c2e"), .93 * smooth(.016, -.012, socket))
    c = mix(c, rgb("53761f"), .55 * smooth(.030, .0, np.abs(z - .432)) * smooth(.06, .0, np.abs(x - .135)) * smooth(.25, .30, y))
    c = mix(c, rgb("2a2c2e"), .8 * smooth(.022, .010, along(q, [(.05, .37, .552), (.20, .285, .60), (.275, .18, .63)])[0]))
    for s, r in (((.026, .40, .345), .020), ((.020, .395, .428), .015), ((.062, .375, .385), .012)):
        c = mix(c, rgb("1b191b"), smooth(r + .005, r - .003, np.linalg.norm((q - s) * (1, .5, .8), axis=-1)))
    c = mix(c, rgb("6f6567"), .55 * smooth(.035, .015, along(q, [(0, .37, .200), (.06, .355, .200), (.118, .29, .186)])[0]))
    c = mix(c, rgb("2b2527"), .95 * smooth(.012, .006, along(q, [(0, .375, .206), (.06, .360, .209), (.118, .295, .188)])[0]))
    c = mix(c, rgb("5d5658"), .5 * smooth(.16, .05, z) * smooth(.15, .25, y))  # Chin
    mark = along(q, [(0, .36, .535), (0, .36, .62), (0, .33, .74)])
    c = mix(c, GREEN, smooth(.040, .008, mark[0] + .035 * mark[1] + .05 * (cloud(p, .05, 17) - .5)))
    gloss = np.full(x.shape, .33)
    ball = np.linalg.norm(q - EYE, axis=-1) < EYE_R + .0025
    look = np.array((-.06, .985, -.03))  # Straight ahead, slightly crossed
    look = look / np.linalg.norm(look)
    off = np.linalg.norm(np.cross(q - EYE, look), axis=-1)
    iris = mix(rgb("3e4a1a") * np.ones(p.shape), GREEN * 1.1, smooth(.030, .024, off))
    iris = mix(iris, rgb("0b0c08"), smooth(.0125, .0095, off))
    iris = mix(iris, rgb("15170f"), smooth(.030, .034, off))
    glint = np.linalg.norm(p - (EYE * np.where(p[..., :1] < 0, -1, 1) * (1, 0, 0) + EYE * (0, 1, 1) + (-.012, .060, .013)), axis=-1)
    iris = mix(iris, np.ones(3), smooth(.008, .005, glint))
    return np.where(ball[..., None], iris, c), np.where(ball, .9, gloss)


# --- Blender ----------------------------------------------------------------------------

def blender_side():
    import bpy
    from mathutils import Matrix, Vector
    job = sys.argv[sys.argv.index("--") + 1]
    if job == "review":  # The same pictures as the other fitted soldiers
        sys.path.insert(0, str(ROOT / "agent_tools"))
        import arivoejo_infantry as A
        A.OUT, A.NAMES = OUT.parent, {OUT.name: "yinjite"}
        sys.argv = ["--", "render", OUT.name]
        return A.blender_side()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    view = bpy.context.view_layer

    def build(name, v, f, flip=True):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(to_body(v).tolist(), [], f[:, ::-1].tolist())  # Mirrored by to_body
        mesh.polygons.foreach_set("use_smooth", [True] * len(f))
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        return obj

    def only(obj, *others):
        for o in view.objects:
            o.select_set(False)
        for o in (obj, *others):
            o.select_set(True)
        view.objects.active = obj

    def material(name, image=None, rough=.6, colors=False):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tree = mat.node_tree
        shader = tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = rough
        if image or colors:
            node = tree.nodes.new("ShaderNodeTexImage" if image else "ShaderNodeVertexColor")
            if image:
                node.image = image
            else:
                node.layer_name = "paint"
            tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        return mat

    def colored(obj, values):
        layer = obj.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", np.c_[values, np.ones(len(values))].ravel().astype("f4"))

    def studio(target, samples=32):
        scene.world = bpy.data.worlds.new("World")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.60, .66, .74, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = .55
        for at, power, size, color in (((-5, -7, 5), 620, 3, (1, .95, .88)), ((6, -4, 2), 220, 4, (.8, .9, 1)), ((3, 7, 5), 520, 3, (.85, .93, 1))):
            light = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA"))
            light.data.energy, light.data.size, light.data.color = power, size, color
            light.location = Vector(target) + Vector(at)
            light.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(light)
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(camera)
        scene.camera = camera
        scene.render.engine = "CYCLES" if job == "study" else "BLENDER_EEVEE_NEXT"
        scene.cycles.samples = scene.eevee.taa_render_samples = samples
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = "Standard"

        def shot(name, turn, rise, look, width, size):
            """turn: 0 from the front, positive shows his left."""
            a, e = np.radians(turn), np.radians(rise)
            way = Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)))
            camera.data.lens = 85
            far = width / (36 / 85) * max(1, size[0] / size[1]) if size[0] >= size[1] else width / (36 / 85)
            camera.location = Vector(look) + way * far
            camera.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
            scene.render.resolution_x, scene.render.resolution_y = size
            scene.render.filepath = str(OUT / name)
            bpy.ops.render.render(write_still=True)
        return shot

    if job == "reduce":
        d = np.load(OUT / "cut.npz")
        parts = []
        for k in PIECES:
            obj = build(k, d[k + "_v"], d[k + "_f"])
            only(obj)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.remove_doubles(threshold=1e-5)
            bpy.ops.object.mode_set(mode="OBJECT")
            if k in TRIANGLES:
                less = obj.modifiers.new("less", "DECIMATE")
                less.ratio = TRIANGLES[k] / len(obj.data.polygons)
                less.use_symmetry = False  # Mirrored reduction folds triangles on the neck.
                less.use_collapse_triangulate = True
                bpy.ops.object.modifier_apply(modifier="less")
            obj.data.materials.append(material(k))
            parts.append(obj)
        only(*parts)
        bpy.ops.object.join()
        obj = view.objects.active
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.uv.smart_project(angle_limit=np.radians(72), island_margin=.006, area_weight=.3)
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh = obj.data
        for poly in mesh.polygons:  # Plain tubes and webbing need few texels.
            size = {"barbels": .35, "rings": .35, "strap": .5}.get(PIECES[poly.material_index], 1)
            for i in poly.loop_indices:
                mesh.uv_layers.active.data[i].uv *= size
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.003)
        bpy.ops.object.mode_set(mode="OBJECT")
        n = len(mesh.polygons)
        get = lambda items, key, width, kind: np.array([0] * (len(items) * width), kind)
        v, f, uv, piece = get(mesh.vertices, "co", 3, "f4"), get(mesh.polygons, "v", 3, "i4"), get(mesh.loops, "uv", 2, "f4"), get(mesh.polygons, "m", 1, "i4")
        mesh.vertices.foreach_get("co", v)
        mesh.polygons.foreach_get("vertices", f)
        mesh.uv_layers.active.data.foreach_get("uv", uv)
        mesh.polygons.foreach_get("material_index", piece)
        np.savez(OUT / "low.npz", v=from_body(v.reshape(-1, 3)), f=f.reshape(-1, 3)[:, ::-1], uv=uv.reshape(n, 3, 2)[:, ::-1], piece=piece)
        return

    if job.startswith("pose"):
        from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
        pdx.import_meshfile(str(OUT / "lok_infantry_yinjite.mesh"), join_materials=False)
        rig = scene.objects["io_pdx_rig"]
        looks = {"yinjite_0": OUT / "lok_yinjite_head_diffuse.png", "yinjite_2": UNITS / "infantry_human/lok_generic_infantry_diffuse.dds"}
        for o in list(scene.objects):
            if o.type != "MESH":
                continue
            name = next(k for k in looks if o.name.startswith(k))
            o.data.materials.clear()
            mat = material(name, bpy.data.images.load(str(looks[name])), .62)
            mat.use_backface_culling = False
            o.data.materials.append(mat)
        pdx.import_meshfile(str(UNITS / "weapons/lok_m16.mesh"), join_materials=False)
        rifle = next(o for o in scene.objects if o.type == "MESH" and not o.name.startswith("yinjite"))
        rifle.data.materials.clear()
        rifle.data.materials.append(material("m16", bpy.data.images.load(str(UNITS / "weapons/lok_m16_diff.dds")), .5))
        floor = bpy.data.meshes.new("floor")
        floor.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
        ground = bpy.data.objects.new("floor", floor)
        scene.collection.objects.link(ground)
        floor.materials.append(material("floor", None, 1))
        floor.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.20, .22, .17, 1)
        shot = studio((0, 0, 4), 20)

        def play(clip, frame):
            pdx.import_animfile(str(GAME / f"gfx/models/units/GER_infantry_{clip}.anim"))
            scene.frame_set(frame)
            view.update()
            rifle.parent = None
            rifle.matrix_world = rig.matrix_world @ rig.pose.bones["Right_Hand_node"].matrix
            bone = rig.pose.bones["head"]
            return rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ Vector(to_body((0, .05, .42)))
        tall = (520, 700)
        if job == "pose_idle":
            head = play("idle_mg", 1)
            for i, turn in enumerate((0, -38, -90, 180)):
                shot(f"idle_{i}.png", turn, 8, (0, 0, 3.75), 8.6, tall)
            bpy.ops.file.pack_all()
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Yinjite.blend"), compress=True)
        elif job == "pose_face":
            head = play("idle_mg", 1)
            way = rig.matrix_world @ rig.pose.bones["head"].matrix @ rig.pose.bones["head"].bone.matrix_local.inverted()
            front = way.to_3x3() @ Vector((0, -1, 0))
            turn = np.degrees(np.arctan2(front.x, -front.y))
            for i, side in enumerate((0, -38, -90)):
                shot(f"face_{i}.png", turn + side, 4, head, 2.3, (700, 700))
            for i, (clip, frame, side) in enumerate((("attack_stand_mg", 5, -42), ("attack_stand_mg", 5, 150), ("moving_mg", 8, -75), ("death_mg", 12, -60))):
                head = play(clip, frame)
                shot(f"neck_{i}.png", side, 8, head - Vector((0, 0, .35)), 3.4, (520, 520))
        else:
            play("attack_stand_mg", 5)
            shot("act_0.png", -42, 10, (0, -.5, 3.6), 9.2, tall)
            shot("act_1.png", -25, 48, (0, -.3, 3.3), 8.8, tall)  # About as steep as the game's camera
            play("moving_mg", 8)
            shot("act_2.png", -55, 10, (0, 0, 3.7), 8.8, tall)
            play("death_mg", 12)
            shot("act_3.png", -50, 14, (0, 0, 3.4), 9.4, tall)
        return

    if job == "study":
        d, paints = np.load(OUT / "sculpt.npz"), np.load(OUT / "paint.npz")
        obj = {}
        for k in PIECES:
            obj[k] = build(k, d[k + "_v"], d[k + "_f"])
            colored(obj[k], paints[k] ** 2.2)
            obj[k].data.materials.append(material(k, None, .55, True))
        middle = to_body((0, 0, .42))
        shot = studio(middle, 24)
        for k in ("helmet", "strap"):
            obj[k].hide_render = True
        shot("study_0.png", -38, 4, middle, 2.0, (560, 620))
        shot("study_1.png", 0, 0, middle, 2.0, (560, 620))
        shot("study_2.png", -90, 0, middle, 2.0, (560, 620))
        for k in ("helmet", "strap"):
            obj[k].hide_render = False
        shot("study_3.png", -38, 4, middle, 2.0, (560, 620))
        shot("study_4.png", 0, 0, middle, 2.0, (560, 620))
        shot("study_5.png", -90, 0, middle, 2.0, (560, 620))
        return


def blender(job):
    log = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", job], capture_output=True, text=True, errors="replace")
    (OUT / f"{job}.log").write_text(log.stdout + log.stderr, encoding="utf8")
    if log.returncode:
        sys.exit(log.stdout[-2500:] + log.stderr[-2500:])


def sheet(names, file, columns):
    from PIL import Image
    images = [Image.open(OUT / n).convert("RGB") for n in names]
    w, h = images[0].size
    page = Image.new("RGB", (w * columns, h * -(-len(images) // columns)))
    for i, image in enumerate(images):
        page.paste(image, (i % columns * w, i // columns * h))
    page.save(OUT / file)
    for n in names:
        (OUT / n).unlink()


def sculpt():
    low, high = np.array((-.80, -.74, -.50)), np.array((.80, .68, 1.12))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        parts = dict(zip(FIELDS, pool.map(lambda f: surface(f, low, high), FIELDS.values())))
    parts["barbels"], parts["rings"] = small(True)
    data = {}
    for k, (v, f) in parts.items():
        data[k + "_v"], data[k + "_f"] = v, f
        print(k, len(f))
    low_barbels, low_rings = small(False)
    data.update(lowbarbels_v=low_barbels[0], lowbarbels_f=low_barbels[1], lowrings_v=low_rings[0], lowrings_f=low_rings[1])
    np.savez(OUT / "sculpt.npz", **data)


def cull():
    """Leave out what the helmet and the collar hide."""
    d = dict(np.load(OUT / "sculpt.npz"))
    out = {"barbels_v": d["lowbarbels_v"], "barbels_f": d["lowbarbels_f"], "rings_v": d["lowrings_v"], "rings_f": d["lowrings_f"]}
    for k in TRIANGLES:
        v, f = d[k + "_v"], d[k + "_f"]
        q = sym(v)
        dome, edge = ellipsoid(q, *SHELL), helmet_cut(q)
        if k == "skin":
            hidden = (dome < -.040) & (edge < -.065) | (v[:, 2] < -.41)
        elif k == "helmet":
            hidden = (dome < -.022) & (edge < -.05)
        else:
            hidden = v[:, 2] > .672
        f = f[~hidden[f].all(1)]
        used, f = np.unique(f, return_inverse=True)
        out[k + "_v"], out[k + "_f"] = v[used], f.reshape(-1, 3)
    np.savez(OUT / "cut.npz", **out)


FIELDS = {"skin": skin, "helmet": helmet, "strap": strap}


def slope(field, p, e):
    g = np.stack([field(p + k) - field(p - k) for k in np.eye(3) * e], -1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)


def texels(p, flat, name):
    """Colour and gloss of points on the reduced model. flat: normals of their triangles."""
    n = flat
    if name in FIELDS:
        start = p
        for _ in range(3):
            p = p - .8 * FIELDS[name](p)[:, None] * slope(FIELDS[name], p, .003)
        far = np.linalg.norm(p - start, axis=1) > .03  # Thin edges can throw a point across.
        p = np.where(far[:, None], start, p)
        n = slope(FIELDS[name], p, .004)
        n = np.where(((n * flat).sum(1) < .2)[:, None], flat, n)
    shade = np.ones(len(p))
    for h, strength in ((.012, .30), (.035, .30), (.09, .32), (.18, .25)):
        q = p + n * h
        near = np.minimum(np.minimum(skin(q), helmet(q)), strap(q))
        shade *= 1 - strength * np.clip((.72 * h - near) / (.72 * h), 0, 1)
    looks = [paint(p, name, look) for look in (CAMO if name in ("helmet", "strap") else [""])]
    light = (.38 + .62 * shade)[:, None] * (.90 if name == "skin" else 1)
    return np.stack([looks[i % len(looks)][0] * light for i in range(len(CAMO))], 1), looks[0][1]


def texture():
    """Paint the reduced model: every texel is moved onto the sculpt, then coloured and shaded there."""
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    from scipy.ndimage import distance_transform_edt
    d = np.load(OUT / "low.npz")
    v, f, uv, piece = d["v"], d["f"], d["uv"], d["piece"]
    where, share = np.full((SIZE, SIZE), -1), np.zeros((SIZE, SIZE, 3))
    for i, t in enumerate(uv * (SIZE, -SIZE) + (0, SIZE)):
        (x0, y0), (x1, y1) = np.floor(t.min(0)).astype(int).clip(0), np.ceil(t.max(0)).astype(int).clip(0, SIZE)
        xx, yy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        a, b, c = t
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9 or not xx.size:
            continue
        w1 = ((xx - a[0]) * (c[1] - a[1]) - (yy - a[1]) * (c[0] - a[0])) / area
        w2 = ((b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])) / area
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        ok = (w > -1e-6).all(-1)
        where[y0:y1, x0:x1][ok], share[y0:y1, x0:x1][ok] = i, w[ok]
    full = where >= 0
    color, gloss = np.zeros((SIZE, SIZE, len(CAMO), 3)), np.zeros((SIZE, SIZE))
    for k, name in enumerate(PIECES):
        mask = full.copy()
        mask[full] = piece[where[full]] == k
        p = (v[f[where[mask]]] * share[mask][..., None]).sum(1)
        corners = v[f[where[mask]]]
        flat = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-12)
        chunks = np.array_split(np.arange(len(p)), max(1, len(p) // 20000))
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(lambda c: texels(p[c], flat[c], name), chunks))
        color[mask], gloss[mask] = (np.concatenate(part) for part in zip(*done))
    near = distance_transform_edt(~full, return_distances=False, return_indices=True)
    color, gloss = color[tuple(near)], gloss[tuple(near)]
    byte = lambda a: np.rint(a.clip(0, 1) * 255).astype(np.uint8)
    for i, look in enumerate(CAMO):
        Image.fromarray(byte(color[:, :, i])).save(OUT / f"lok_yinjite_head_diffuse{look}.png")
    Image.fromarray(byte(gloss)).save(OUT / "lok_yinjite_head_gloss.png")


def export():
    """The Procione soldier's file with its head and helmet replaced."""
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import copy
    import soldier_parts as P
    import species_infantry as M
    d = np.load(OUT / "low.npz")
    v, f, uv, piece = d["v"], d["f"], d["uv"], d["piece"]
    normal = np.zeros_like(v)
    face_normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(normal, f[:, k], face_normal)
    normal = P.unit(normal)
    for k, name in enumerate(PIECES):
        if name in FIELDS:
            own = piece == k
            folded = (P.unit(face_normal[own]) * slope(FIELDS[name], v[f[own]].mean(1), .01)).sum(1) < -.3
            print(name, "folded triangles:", folded.sum(), "of", own.sum())
    for k, name in enumerate(PIECES):
        if name in FIELDS:
            own = np.unique(f[piece == k])
            exact = slope(FIELDS[name], v[own], .012)
            none = np.linalg.norm(normal[own], axis=1) < .5  # In a pinched crease opposite faces cancel out.
            normal[own] = np.where((((exact * normal[own]).sum(1) > .5) | none)[:, None], exact, normal[own])
    corner = np.hstack([f.reshape(-1, 1), np.round(uv.reshape(-1, 2), 5)])
    _, first, tri = np.unique(corner, axis=0, return_index=True, return_inverse=True)
    at = f.reshape(-1)[first]
    # File space: y up, front -z. Blender (x, y, z) is the file's (x, z, y), and the sculpt's front is +y.
    p = to_body(v[at])[:, [0, 2, 1]]
    lean = normal[at] * (1, -1, 1)
    lean /= np.stack([*slim(v[at][:, 2]), np.interp(v[at][:, 2], TALL, SQUASH)], 1)
    n = P.unit(lean)[:, [0, 2, 1]]
    part = dict(p=p, n=n, u0=uv.reshape(-1, 2)[first] * (1, -1) + (0, 1), tri=tri.reshape(-1, 3))
    # The head turns about a joint at the height of the jaw. Spread the bend evenly above and below it.
    # The face, lobes, helmet, strap and barbels stay with the head.
    is_skin = np.zeros(len(v), bool)
    is_skin[f[piece == PIECES.index("skin")]] = True
    y, z = v[at][:, 1], v[at][:, 2]
    chest = smooth(.46, -.26, z) * np.maximum(smooth(.12, -.02, y), smooth(-.02, -.16, z)) * is_skin[at]
    chest = CALM + (1 - CALM) * chest
    import vehicle_camo as V
    from install_power_armor import dds
    for role in ("", "_exoskeleton"):
        root = M.read((UNITS / f"infantry_procione/lok_infantry_procione{role}.mesh").read_bytes())
        shapes = {}
        for shape, mesh in M.surfaces(root):
            shapes.setdefault(shape[0], (shape, mesh))  # The first mesh of the head, not the nape
        old, mesh = shapes["procione_0"]
        sample = {k: mesh[1][k].reshape(-1, w) for k, w in (("p", 3), ("n", 3), ("ta", 4), ("u0", 2), ("tri", 3))}
        new = P.finish(dict(part), P.winding(sample) * P.winding(part), np.sign((P.mirrored(sample) * sample["ta"][sample["tri"][:, 0], 3]).sum()))
        bad = np.linalg.norm(np.cross(new["n"], new["ta"][:, :3]), axis=1) < .2  # Squeezed texture corners: any direction in the surface will do.
        axis = np.eye(3)[np.abs(new["n"][bad]).argmin(1)]
        new["ta"][bad, :3] = P.unit(axis - new["n"][bad] * (axis * new["n"][bad]).sum(1, keepdims=True))
        new["ix"][:, 1], new["w"][:, 0], new["w"][:, 1] = BACK, 1 - chest, chest
        for k in ("p", "n", "ta", "u0"):
            mesh[1][k] = new[k].astype("f4").ravel()
        mesh[1]["tri"] = new["tri"].astype("i4").ravel()
        mesh[1].pop("u1", None)
        middle = (p.min(0) + p.max(0)) / 2
        mesh[1]["boundingsphere"] = np.array((*middle, np.linalg.norm(p - middle, axis=1).max()), "f4")
        skinning = M.sub(mesh, "skin")[0][1]
        skinning["ix"], skinning["w"] = new["ix"].astype("i4").ravel(), new["w"].astype("f4").ravel()
        box = M.sub(mesh, "aabb")[0][1]
        box["min"], box["max"] = p.min(0).astype("f4"), p.max(0).astype("f4")
        M.sub(mesh, "material")[0][1]["diff"] = ["lok_yinjite_head_diffuse.dds"]
        old[2] = [c for c in old[2] if c[0] != "mesh" or c is mesh]
        cloth = shapes["procione_2"][1]
        points, faces = cloth[1]["p"].reshape(-1, 3), cloth[1]["tri"].reshape(-1, 3)
        loose = V.parts(points, faces)
        for k in np.unique(loose):  # The human's own throat, which this neck replaces.
            if points[faces[loose == k]][..., 1].min() > 5.8:
                faces, loose = faces[loose != k], loose[loose != k]
        cloth[1]["tri"] = faces.astype("i4").ravel()
        whole = M.sub(root, "object")[0]
        whole[2] = [s for s in whole[2] if s[0] != "procione_1"]  # Their helmet
        for shape in whole[2]:
            shape[0] = shape[0].replace("procione", "yinjite")
        path = OUT / f"lok_infantry_yinjite{role}.mesh"
        path.write_bytes(M.write(root))
        print(path.stem, [(s[0], len(m[1]["tri"]) // 3) for s, m in M.surfaces(M.read(path.read_bytes()))])
    for look in CAMO:
        dds(OUT / f"lok_yinjite_head_diffuse{look}.png", OUT / f"lok_yinjite_head_diffuse{look}.dds", "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=10")


def install():
    """Copy the models into the game folders and write their entity files from the Procione soldier's."""
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import re
    import shutil
    import unit_layout as L
    folder = UNITS / "infantry_yinjite"
    folder.mkdir(exist_ok=True)
    for file in ("lok_infantry_yinjite.mesh", "lok_infantry_yinjite_exoskeleton.mesh", *(f"lok_yinjite_head_diffuse{look}.dds" for look in CAMO)):
        shutil.copyfile(OUT / file, folder / file)
    for look in ("_desert", "_snow"):  # The game adds the climate to the grey name too.
        shutil.copyfile(OUT / f"lok_yinjite_head_diffuse{look}.dds", folder / f"lok_yinjite_head_diffuse_grey{look}.dds")
    text = ("Yinjite infantry", "Head, helmet and chin strap made for Legacy of Kattail by agent_tools/yinjite_infantry.py, after the species_24 portraits.",
            "Uses the existing human uniform and exoskeleton. See the project credits for the original unit meshes and shared equipment.",
            "Hearts of Iron IV by Paradox Development Studio. For local testing with the installed game and Legacy of Kattail.", "")
    (folder / "credits.txt").write_bytes("\r\n".join(text).encode())
    for end in (".gfx", ".asset"):
        text = (L.ENTITIES / f"z_lok_infantry_procione{end}").read_bytes().decode().replace("\r\n", "\n")
        text = text.split("\n# Generated by")[0].rstrip("\n") + "\n"  # install_camo.py and install_power_armor.py add their own lines.
        text = text.replace("procione", "yinjite")
        if end == ".gfx":  # The grey helmet is part of the head here.
            text, count = re.subn(r'name = "yinjite_1"(\s+)index = 1(\s+)texture_diffuse = "[^"]+"', r'name = "yinjite_0"\1index = 0\2texture_diffuse = "lok_yinjite_head_diffuse_grey.dds"', text)
            assert count == 2, count
        (L.ENTITIES / f"z_lok_infantry_yinjite{end}").write_bytes(text.replace("\n", "\r\n").encode())
    path = L.ENTITIES / "zz_lok_species_attachments.asset"
    lines = [line for line in path.read_bytes().decode().splitlines() if 'name = "lok_infantry_yinjite_' not in line]
    lines += [line.replace("procione", "yinjite") for line in lines if 'name = "lok_infantry_procione_' in line]
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode())
    print("installed")


if "bpy" in sys.modules:
    blender_side()
elif __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)

    def study():
        d = np.load(OUT / "sculpt.npz")
        np.savez(OUT / "paint.npz", **{k: np.clip(paint(d[k + "_v"], k)[0], 0, 1) for k in PIECES})
        blender("study")
        sheet([f"study_{i}.png" for i in range(6)], "study.png", 3)

    def game():
        from time import time
        start = time()
        cull()
        print('cull', round(time() - start), 's')
        blender("reduce")
        print('reduce', round(time() - start), 's')
        texture()
        print('texture', round(time() - start), 's')
        export()
        print('export', round(time() - start), 's')
        for job in ("pose_idle", "pose_face", "pose_act"):  # One at a time: io_pdx_mesh races on its settings file.
            blender(job)
        for name, count, file in (("idle", 4, "soldier"), ("face", 3, "face"), ("act", 4, "action"), ("neck", 4, "neck")):
            sheet([f"{name}_{i}.png" for i in range(count)], f"{file}.png", count)

    def review():
        blender("review")
        shots = ("woodland", "desert", "snow", "grey", "back", "exo_front", "exo_back", "run", "death")
        sheet([f"{n}.png" for n in shots], "review.png", len(shots))
        shots = ("face", "profile", "truck", "crouch", "crouch_back", "crouch_top")
        sheet([f"{n}.png" for n in shots], "review_close.png", 3)

    if "study" in sys.argv:
        study()
    elif "review" in sys.argv:
        review()
    elif "install" in sys.argv:
        install()
    else:
        if "again" not in sys.argv:
            sculpt()
        game()
    for name in ("cut.npz", "low.npz", "paint.npz"):
        (OUT / name).unlink(missing_ok=True)
