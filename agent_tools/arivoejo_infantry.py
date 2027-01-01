"""Soldiers for three Arivoejo nations: Kapybara (KAP), Swamplands platypus (SMP) and Muldvarpe mole (MUL).

    python agent_tools/arivoejo_infantry.py              sculpt, reduce, paint, export and render all three
    python agent_tools/arivoejo_infantry.py KAP SMP      only these
    python agent_tools/arivoejo_infantry.py render       render the existing meshes again
    python agent_tools/arivoejo_infantry.py crouch       render only the face, back and crouching neck
    python agent_tools/arivoejo_infantry.py install      put the built meshes into the game folders

Output goes to agent_tools/output/arivoejo, one folder per tag, with Review.png on top. After install run
install_camo.unit_entities() and install_power_armor.py entities, which give the nations their soldiers.
Heads and tails are sculpted here as distance fields after the leader portraits of Chirstoforos Pardelis (KAP),
Edward Platmer (SMP) and Eadgar Molesen (MUL). The body, helmet, skeleton and clips are the Procione soldier's.
Sculpting space: the file's units with the origin at (0, 0, 6.46), front is +y, up is +z, symmetric in x.
The primitives come from yinjite_infantry.py. That module runs its own job when imported inside Blender, so only
the code outside Blender may import it.
"""
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "agent_tools/output/arivoejo"
UNITS = ROOT / "gfx/models/units"
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
BLENDER = os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")
SIZE = 1024
NAMES = {"KAP": "kapybara", "SMP": "platypus", "MUL": "mole"}
ORIGIN = np.array((0, 0, 6.46))
BASE = -.60  # Lower end of the neck, inside the collar
TRIANGLES = {"skin": 1530, "neck": 120, "tail": 210}  # With the body and helmet about 8,600, like the Procione soldier
HIP, HEAD = 1, 16  # Bone indices
PIVOT, BACK, TIP = (.075, .30), .13, np.radians(13)  # The helmet slides back and its brim tips up, to show the face.
IN_BLENDER = "bpy" in sys.modules
if not IN_BLENDER:
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import yinjite_infantry as Y
    from yinjite_infantry import along, cloud, cut, ellipsoid, join, rgb, smooth, sym, tube


# --- Shapes -----------------------------------------------------------------------------

def curve(x, xs, values):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(xs, values)(np.clip(x, xs[0], xs[-1]))


def loft(q, ys, width, top, bottom, edge=.05, power=2.):
    """A muzzle or bill along y from its half widths and the heights of its top and bottom."""
    x, y, z = np.moveaxis(q, -1, 0)
    w, t, b = (curve(y, ys, v) for v in (width, top, bottom))
    w, h, c = w - edge, np.maximum((t - b) / 2 - edge, .004), (t + b) / 2
    if power == 2:  # A bill: measured as a sheet, because the oval's estimate fails beside a thin section
        out = np.abs(x) - w
        off = np.abs(z - c) - h * np.sqrt(np.clip(1 - (x / w) ** 2, 0, 1))
        side = np.hypot(np.maximum(out, 0), np.maximum(off, 0)) + np.minimum(np.maximum(out, off), 0)
    else:
        a, b = np.abs(x) / w, np.abs(z - c) / h
        ring = np.maximum((a ** power + b ** power) ** (1 / power), 1e-4)
        side = (ring - 1) / np.maximum(np.hypot((a / ring) ** (power - 1) / w, (b / ring) ** (power - 1) / h), 1e-6)
    end = np.maximum(ys[0] + edge - y, y - ys[-1] + edge)
    return np.minimum(np.maximum(side, end), 0) + np.hypot(np.maximum(side, 0), np.maximum(end, 0)) - edge


def under(p):
    """Undo the helmet's move: where a point would be beside the Procione's helmet."""
    y, z = p[..., 1] - PIVOT[0] + BACK, p[..., 2] - PIVOT[1]
    return np.stack([p[..., 0], PIVOT[0] + y * np.cos(TIP) + z * np.sin(TIP), PIVOT[1] - y * np.sin(TIP) + z * np.cos(TIP)], -1)


def dome(q):
    """Room inside the helmet. Only the part above the rim counts."""
    q = under(q)
    return ellipsoid(q, (0, .075, .30), (.53, .535, .50)) - 2 * smooth(.42, .30, q[..., 2])


def rim(p):
    """Height of the helmet's lower edge around the head."""
    a = np.degrees(np.arctan2(p[..., 1], np.abs(p[..., 0])))
    return np.interp(a, (-50, -30, -10, 90), (.11, .21, .355, .38))


def eye(d, q, at, r, slit, lid=.012):
    """Press a socket in, then add the eyeball and its lids."""
    at = np.array(at)
    ball = np.linalg.norm(q - at, axis=-1) - r
    d = join(d, ball - lid, .03)
    d = cut(d, ellipsoid(q, at + np.array(slit[0]), slit[1], *slit[2]), .010)
    return np.minimum(d, ball)


# A part of its own, like a ball joint: the head turns rigidly around its top, so nothing folds in a crouch.
NECK = [(0, -.03, .06), (0, -.13, -.28), (0, -.19, -.70)]  # The collar opens behind the middle.
EYES = {"KAP": ((.300, .345, .210), .074), "SMP": ((.300, .315, .175), .056), "MUL": ((.262, .385, .150), .026)}


def kap_skin(p):
    q = sym(p)
    d = ellipsoid(q, (0, .03, .27), (.455, .43, .44))
    d = join(d, ellipsoid(q, (.16, .06, -.08), (.27, .36, .33)), .14)  # Heavy cheeks
    ys = (.05, .30, .55, .75, .90, .985)
    d = join(d, loft(q, ys, (.37, .325, .262, .235, .222, .185), (.45, .385, .300, .252, .224, .180), (-.34, -.325, -.300, -.280, -.258, -.220), .09, 2.7), .10)
    d = join(d, tube(q, [(.23, .40, .30), (.33, .28, .315), (.36, .14, .30)], (.055, .065, .05)), .07)  # Brow
    d = join(d, tube(q, [(.085, .885, .135), (.125, .90, .085)], (.062, .055)), .05)  # Nostril pads
    d = cut(d, ellipsoid(q, (.128, .975, .105), (.030, .065, .046), 25, 25), .018)
    d = cut(d, tube(q, [(0, 1.005, .07), (0, 1.01, -.095)], (.011, .013)), .028)  # Cleft of the lip
    d = cut(d, tube(q, [(0, 1.00, -.105), (.10, .965, -.125), (.195, .83, -.150), (.245, .66, -.135)], (.017, .016, .012, .005)), .022)
    d = eye(d, q, *EYES["KAP"], ((.040, .045, .002), (.066, .074, .042), (-40, 0)))
    ear = ellipsoid(q, (.515, -.085, .285), (.095, .060, .125), -25, -38)
    ear = cut(ear, ellipsoid(q, (.545, -.035, .290), (.060, .045, .090), -25, -38), .02)
    return np.maximum(join(d, ear, .035), dome(q))


BILL = (.18, .32, .48, .64, .80, .95, 1.06, 1.15)
BILL_LINE = (-.085, -.100, -.115, -.120, -.115, -.105, -.095, -.085)  # Where it opens


def smp_skin(p):
    q = sym(p)
    d = ellipsoid(q, (0, .03, .25), (.435, .43, .42))
    d = join(d, ellipsoid(q, (.13, .05, -.07), (.28, .34, .30)), .14)
    d = join(d, tube(q, [(0, .18, .12), (0, .40, .05)], (.29, .19)), .10)
    upper = loft(q, BILL, (.27, .285, .262, .262, .292, .305, .270, .150), (.23, .190, .115, .060, .028, .008, -.018, -.045), BILL_LINE, .026)
    lower = loft(q, BILL[:-1], (.24, .250, .228, .225, .245, .250, .165), np.array(BILL_LINE[:-1]) + (.03, .03, .016, -.004, -.006, -.006, -.006), (-.25, -.240, -.222, -.205, -.188, -.170, -.145), .022)
    shield = loft(q, (.20, .28, .36, .44, .50), (.20, .25, .27, .25, .20), (.27, .27, .225, .165, .11), (.0, .0, .0, .0, .0), .03)
    upper = join(upper, shield, .035)
    lip = np.abs(q[..., 2] - curve(q[..., 1], BILL, BILL_LINE) - .012) - .004
    upper = upper - .012 * smooth(.030, .0, lip) * smooth(.35, .55, q[..., 1])
    upper = cut(upper, ellipsoid(q, (.058, .965, .018), (.017, .030, .030), 20), .014)  # Nostrils
    d = join(join(d, upper, .030), lower, .018)
    d = eye(d, q, *EYES["SMP"], ((.036, .040, .002), (.050, .058, .030), (-42, 8)))
    d = cut(d, ellipsoid(q, (.452, -.02, .10), (.050, .060, .095), 0, 14), .035)  # Ear opening
    return np.maximum(d, dome(q))


def mul_skin(p):
    q = sym(p)
    d = ellipsoid(q, (0, .03, .22), (.44, .43, .44))
    d = join(d, tube(q, [(0, .10, .06), (0, .42, .035), (0, .68, .035), (0, .88, .075)], (.38, .275, .165, .105)), .13)
    d = join(d, tube(q, [(0, .30, -.08), (0, .56, -.085), (0, .70, -.070)], (.20, .115, .070)), .05)  # Lower jaw
    d = join(d, ellipsoid(q, (.14, .02, -.10), (.29, .34, .32)), .15)
    d = join(d, tube(q, [(.0, .72, -.005), (.060, .70, -.010), (.105, .60, -.030)], (.060, .055, .030)), .035)  # Upper lip
    d = join(d, ellipsoid(q, (0, .935, .095), (.118, .062, .092)), .030)  # Nose plate
    d = cut(d, ellipsoid(q, (.046, .998, .108), (.021, .040, .027), 0, 20), .012)
    d = cut(d, tube(q, [(0, 1.005, .065), (0, .94, .005), (0, .83, -.045)], (.007, .008, .006)), .016)
    d = cut(d, tube(q, [(0, .775, -.063), (.055, .735, -.068), (.115, .60, -.078), (.150, .48, -.060)], (.013, .012, .009, .004)), .018)
    for i in range(3):  # Folds behind the nose
        d = d + .006 * smooth(.012, .0, np.abs(q[..., 1] - .06 * q[..., 2] - .845 + .042 * i)) * smooth(-.01, .06, q[..., 2])
    d = eye(d, q, *EYES["MUL"], ((.016, .022, .0), (.024, .030, .017), (-35, 0)), .008)
    return np.maximum(d, dome(q))


def neck(p):
    return tube(sym(p), NECK, (.25, .28, .28))


def blade(p, points, width, height):
    """A tail with an oval section, and the place on it from 0 to 1."""
    from scipy.interpolate import CubicSpline
    t = np.linspace(0, 1, len(points))
    line = CubicSpline(t, [(0, *a) for a in points])(np.linspace(0, 1, 17))
    d, at = along(p * (0, 1, 1), line)
    w, h = curve(at, np.linspace(0, 1, len(width)), width), curve(at, np.linspace(0, 1, len(height)), height)
    return (np.hypot(p[..., 0] / w, d / h) - 1) * np.minimum(w, h), at


TAILS = {"SMP": ([(-.30, -2.95), (-.72, -3.08), (-1.15, -3.38), (-1.55, -3.72), (-1.92, -3.95)], (.18, .23, .32, .385, .395, .33, .13), (.15, .135, .115, .095, .080, .060, .035)),
         "MUL": ([(-.30, -3.05), (-.68, -3.02), (-.94, -2.80), (-1.06, -2.48)], (.085, .075, .070, .082, .080, .060, .016), (.085, .075, .070, .082, .080, .060, .016))}


def tail(tag):
    def field(p):
        d, at = blade(p, *TAILS[tag])
        if tag == "MUL":
            d = d + .004 * np.sin(at * 105) * smooth(.95, .7, at)  # Rings of the skin
        return d
    return field


SKINS = {} if IN_BLENDER else {"KAP": kap_skin, "SMP": smp_skin, "MUL": mul_skin}


def fields(tag):
    return {"skin": SKINS[tag], "neck": neck, **({"tail": tail(tag)} if tag in TAILS else {})}


# --- Paint ------------------------------------------------------------------------------

def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def strands(p, way, size, seed):
    """Noise drawn out along the lie of the fur."""
    way = np.array(way, float) / np.linalg.norm(way)
    flat = p - (p @ way)[..., None] * way * .80
    return cloud(flat, size, seed) - .5


def fur(p, dark, base, light, seed, depth=1.):
    face_way, neck_way = strands(p, (0, -1, -.35), .030, seed), strands(p, (0, -.25, -1), .030, seed + 4)
    low = smooth(.05, -.15, p[..., 2])
    n = (face_way * (1 - low) + neck_way * low) * depth
    fine = (strands(p, (0, -1, -.5), .018, seed + 9)) * depth
    patch = .6 * (cloud(p, .35, seed + 13) - .5)
    c = np.broadcast_to(rgb(base), p.shape)
    c = mix(c, rgb(light), .8 * smooth(.02, .30, n + .5 * patch))
    c = mix(c, rgb(dark), .8 * smooth(-.02, -.30, n + .5 * patch))
    return c * (1 + .9 * fine)[..., None]


def eyeball(c, p, tag, iris):
    at, r = EYES[tag]
    q = sym(p)
    at = np.array(at)
    ball = np.linalg.norm(q - at, axis=-1) < r + .0025
    look = np.array((.72, .69, .03)) / np.linalg.norm((.72, .69, .03))
    off = np.linalg.norm(np.cross(q - at, look), axis=-1) / r
    e = mix(rgb(iris) * np.ones(p.shape), rgb("080706"), smooth(.50, .40, off))
    e = mix(e, rgb("0d0a09"), smooth(.72, .84, off))
    glint = np.linalg.norm(q - at - r * np.array((.50, .66, .52)), axis=-1) / r
    e = mix(e, np.ones(3), smooth(.30, .20, glint))
    return np.where(ball[..., None], e, c)


def kap_paint(p, piece):
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    n = strands(p, (0, -1, -.3), .06, 71)
    c = fur(p, "5f4933", "917252", "bda07a", 1)
    c = mix(c, fur(p, "857257", "ad9672", "d3c09c", 2), .75 * smooth(-.10, -.30, z + .25 * n) * smooth(-.1, .25, y))  # Throat
    c = mix(c, fur(p, "503e2f", "775c44", "9a7d5f", 3), .55 * smooth(.26, .40, z) * smooth(.75, .3, y))  # Forehead
    bridge = smooth(.17, .08, x + .25 * n) * smooth(.40, .68, y) * smooth(.02, .14, z)
    front = smooth(.76, .90, y + .22 * n)
    c = mix(c, fur(p, "4f4846", "77706c", "9c958e", 4, .7), .92 * np.maximum(bridge, front))
    c = mix(c, rgb("a39a8f"), .5 * front * smooth(-.02, -.12, z))
    pad = smooth(.085, .045, np.linalg.norm((q - (.118, .94, .105)) * (1, .5, 1), axis=-1))
    c = mix(c, rgb("47403e"), .8 * pad)
    c = mix(c, rgb("171211"), smooth(.046, .030, np.linalg.norm((q - (.128, .985, .105)) * (1, .5, .75), axis=-1)))
    c = mix(c, rgb("6b4038"), .75 * smooth(.045, .010, x + .1 * n) * smooth(.92, .97, y) * smooth(-.12, -.06, z) * smooth(.10, .02, z))
    mouth = along(q, [(0, 1.00, -.105), (.10, .965, -.125), (.195, .83, -.150), (.245, .66, -.135)])
    c = mix(c, rgb("231713"), .95 * smooth(.020, .010, mouth[0] + .010 * mouth[1]))
    at = np.array(EYES["KAP"][0])
    around = np.linalg.norm((q - at) * (1, 1, 1.15), axis=-1)
    c = mix(c, rgb("dfc593"), .65 * smooth(.14, .09, around) * smooth(-.01, .05, z - at[2]))
    c = mix(c, rgb("2b1d15"), .92 * smooth(.092, .076, around))
    inside = ellipsoid(q, (.545, -.035, .290), (.060, .045, .090), -25, -38)
    ear = smooth(.43, .47, x) * smooth(.13, .17, z)
    c = mix(c, rgb("6b564a") * (1 + n)[..., None], .85 * ear)
    c = mix(c, rgb("2e2220"), .85 * smooth(.014, -.004, inside) * ear)
    return eyeball(c, p, "KAP", "3c2213")


def smp_paint(p, piece):
    if piece == "tail":
        at = along(p * (0, 1, 1), [(0, *a) for a in TAILS["SMP"][0]])[1]
        n, fine = strands(p, (0, -1, -.75), .07, 31), strands(p, (0, -1, -.75), .022, 35)
        c = mix(rgb("5d3f2a") * np.ones(p.shape), rgb("37251b"), smooth(.25, .85, at + .5 * n))
        c = mix(c, rgb("8b6746"), smooth(.05, .26, n) * .7)
        return c * (1 + 1.1 * fine)[..., None]
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    n = strands(p, (0, -1, -.3), .07, 71)
    c = fur(p, "3b2a20", "5f4534", "836550", 21)
    under = smooth(.06, -.12, z + .3 * n + .18 * smooth(.0, .4, x))
    c = mix(c, fur(p, "86664a", "ad8a63", "d6ba90", 22), .92 * under)
    c = mix(c, fur(p, "b49a78", "d8c3a0", "f0e2c6", 23), .7 * smooth(-.12, -.28, z + .2 * n) * smooth(.0, .22, y))
    # Bill: blue grey leather, a pink lip and a paler base
    bill_top = loft(q, BILL, (.27, .285, .262, .262, .292, .305, .270, .150), (.23, .190, .115, .060, .028, .008, -.018, -.045), (-.25, -.240, -.222, -.205, -.188, -.170, -.145, -.11), .026)
    shield = loft(q, (.20, .28, .36, .44, .50), (.20, .25, .27, .25, .20), (.27, .27, .225, .165, .11), (.0, .0, .0, .0, .0), .03)
    on = smooth(.065, .045, np.minimum(bill_top, shield)) * smooth(.35, .40, y + .12 * n - .9 * np.maximum(x - .17, 0) * smooth(.60, .45, y))
    mottle = cloud(p, .10, 41) - .5
    leather = mix(rgb("5b5f6b") * np.ones(p.shape), rgb("868c98"), smooth(-.15, .25, mottle + .6 * smooth(.16, .0, x) - .25))
    leather = mix(leather, rgb("6f5a54"), .55 * smooth(.95, 1.12, y + .2 * mottle))
    leather = mix(leather, rgb("4a4a53"), .55 * smooth(.50, .34, y))
    speck = smooth(.66, .72, cloud(p, .022, 47))
    leather = mix(leather, rgb("3d3f49"), .6 * speck)
    line = curve(y, BILL, BILL_LINE)
    leather = mix(leather, rgb("b98479"), .75 * smooth(.030, .012, np.abs(z - line - .012)))
    leather = mix(leather, rgb("a07c70"), .70 * smooth(-.02, -.045, z - line))
    leather = mix(leather, rgb("2a1a1a"), .95 * smooth(.010, .004, np.abs(z - line + .004)))
    leather = mix(leather, rgb("1c1a1f"), smooth(.028, .016, np.linalg.norm((q - (.058, .965, .010)) * (1, .7, .5), axis=-1)))
    c = mix(c, leather * (1 + .5 * (cloud(p, .03, 43) - .5))[..., None], on)
    at = np.array(EYES["SMP"][0])
    around = np.linalg.norm(q - at, axis=-1)
    c = mix(c, rgb("e3c79a"), .85 * smooth(.062, .035, np.linalg.norm((q - at - (.03, .035, -.085)) * (1, 1, 1.3), axis=-1)))
    c = mix(c, rgb("24160f"), .9 * smooth(.078, .064, around))
    c = mix(c, rgb("2c1b14"), .9 * smooth(.030, -.010, ellipsoid(q, (.452, -.02, .10), (.050, .060, .095), 0, 14)))
    return eyeball(c, p, "SMP", "4a2a15")


def mul_paint(p, piece):
    if piece == "tail":
        at = along(p * (0, 1, 1), [(0, *a) for a in TAILS["MUL"][0]])[1]
        n = strands(p, (0, -1, .5), .05, 31)
        c = mix(rgb("9b6c66") * np.ones(p.shape), rgb("c08a82"), smooth(-.1, .2, cloud(p, .08, 33) - .5))
        return mix(c, rgb("2a2628"), .9 * smooth(.06, .16, n + .25 * (at - .45)))
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    n = strands(p, (0, -1, -.3), .06, 71)
    c = fur(p, "19171a", "2d2a2e", "4e4a50", 51)
    c = mix(c, rgb("5a555a"), .35 * smooth(.48, .66, y + .4 * n))
    pink = mix(rgb("c98079") * np.ones(p.shape), rgb("e6aaa0"), smooth(-.2, .2, cloud(p, .07, 53) - .5))
    nose = smooth(.755, .845, y + .22 * n)
    lips = smooth(.050, .022, along(q, [(0, .775, -.063), (.055, .735, -.068), (.115, .60, -.078)])[0] + .05 * n)
    c = mix(c, pink, .96 * np.maximum(nose, .85 * lips))
    c = mix(c, rgb("f0beb4"), .45 * smooth(.965, .995, y))
    for s, r in (((.046, .998, .108), .026),):
        c = mix(c, rgb("571f20"), smooth(r + .004, r - .008, np.linalg.norm((q - s) * (1, .5, .85), axis=-1)))
    c = mix(c, rgb("8f4c49"), .7 * smooth(.016, .006, x) * smooth(.80, .86, y) * smooth(.075, .05, z))
    mouth = along(q, [(0, .775, -.063), (.055, .735, -.068), (.115, .60, -.078), (.150, .48, -.060)])
    c = mix(c, rgb("2b1012"), .95 * smooth(.016, .008, mouth[0] + .008 * mouth[1]))
    spots = np.array([(.075 + .022 * (i % 2), .80 - .055 * i, .035 - .03 * (i % 3)) for i in range(5)])
    for s in spots:  # Roots of the whiskers
        c = mix(c, rgb("121013"), .7 * smooth(.011, .006, np.linalg.norm((q - s) * (.25, 1, 1), axis=-1)) * smooth(.04, .07, x))
    around = np.linalg.norm(q - np.array(EYES["MUL"][0]), axis=-1)
    c = mix(c, rgb("7d5c58"), .55 * smooth(.050, .036, around))
    return eyeball(c, p, "MUL", "1a1113")


PAINTS = {"KAP": kap_paint, "SMP": smp_paint, "MUL": mul_paint}


# --- Steps outside Blender --------------------------------------------------------------

def sculpt(tag):
    Y.STEP = .0095
    data = {}
    for k, field in fields(tag).items():
        if k == "skin":
            low, high = np.array((-.72, -.62, -.66)), np.array((.72, 1.24, .88))
        elif k == "neck":
            low, high = np.array((-.45, -.62, BASE - .06)), np.array((.45, .40, .36))
        else:
            points = np.array(TAILS[tag][0])
            wide = max(TAILS[tag][1]) + .05
            low = np.array((-wide, *points.min(0) - .2))
            high = np.array((wide, *points.max(0) + .2))
        v, f = Y.surface(field, low, high)
        if k == "skin":  # Leave out what the helmet hides.
            u = under(v)
            hidden = u[:, 2] > rim(u) + .13
            f = f[~hidden[f].all(1)]
            used, f = np.unique(f, return_inverse=True)
            v, f = v[used], f.reshape(-1, 3)
        data[k + "_v"], data[k + "_f"] = v, f
    np.savez(OUT / tag / "cut.npz", **data)


def texture(tag):
    """Every texel of the reduced model is moved onto the sculpt, then coloured and shaded there."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    d = np.load(OUT / tag / "low.npz")
    v, f, uv, piece = d["v"], d["f"], d["uv"], d["piece"]
    where, share = np.full((SIZE, SIZE), -1), np.zeros((SIZE, SIZE, 3))
    for i, (a, b, c) in enumerate(uv * (SIZE, -SIZE) + (0, SIZE)):
        t = np.array((a, b, c))
        (x0, y0), (x1, y1) = np.floor(t.min(0)).astype(int).clip(0), np.ceil(t.max(0)).astype(int).clip(0, SIZE)
        xx, yy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9 or not xx.size:
            continue
        w1 = ((xx - a[0]) * (c[1] - a[1]) - (yy - a[1]) * (c[0] - a[0])) / area
        w2 = ((b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])) / area
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        ok = (w > -1e-6).all(-1)
        where[y0:y1, x0:x1][ok], share[y0:y1, x0:x1][ok] = i, w[ok]
    full = where >= 0
    color = np.zeros((SIZE, SIZE, 3))
    for k, (name, field) in enumerate(fields(tag).items()):
        mask = full.copy()
        mask[full] = piece[where[full]] == k
        p = (v[f[where[mask]]] * share[mask][..., None]).sum(1)
        start = p.copy()
        for _ in range(4):
            p = p - .8 * field(p)[:, None] * Y.slope(field, p, .003)
        far = np.linalg.norm(p - start, axis=1) > .03
        p[far] = start[far]
        n = Y.slope(field, p, .004)
        shade = np.ones(len(p))
        for h, strength in ((.012, .30), (.035, .28), (.09, .28), (.18, .22)):
            shade *= 1 - strength * np.clip((h - field(p + n * h)) / h, 0, 1)
        c = PAINTS[tag](p, name)
        if name == "skin":  # Shade of the helmet
            shade *= 1 - .45 * smooth(-.08, .06, under(p)[:, 2] - rim(under(p)))
        if name == "neck":  # Shade of the head
            for h in (.05, .16):
                shade *= 1 - .35 * np.clip((h - SKINS[tag](p + n * h)) / h, 0, 1)
        color[mask] = c * (.34 + .66 * shade)[:, None]
    near = distance_transform_edt(~full, return_distances=False, return_indices=True)
    Image.fromarray(np.rint(color[tuple(near)].clip(0, 1) * 255).astype(np.uint8)).save(OUT / tag / f"lok_{NAMES[tag]}_head_diffuse.png")


def move_helmet(mesh, M):
    """The same move as under(), in the file's space: y up, front -z."""
    c, s = np.cos(TIP), np.sin(TIP)
    turn = np.array([(1, 0, 0), (0, c, s), (0, -s, c)])  # Row vectors: the front rises.
    middle = np.array((0, ORIGIN[2] + PIVOT[1], -PIVOT[0]))
    p = (mesh[1]["p"].reshape(-1, 3) - middle) @ turn + middle + (0, 0, BACK)
    mesh[1]["p"] = p.astype("f4").ravel()
    mesh[1]["n"] = (mesh[1]["n"].reshape(-1, 3) @ turn).astype("f4").ravel()
    ta = mesh[1]["ta"].reshape(-1, 4).copy()
    ta[:, :3] = ta[:, :3] @ turn
    mesh[1]["ta"] = ta.astype("f4").ravel()
    if "boundingsphere" in mesh[1]:
        centre = (p.min(0) + p.max(0)) / 2
        mesh[1]["boundingsphere"] = np.array((*centre, np.linalg.norm(p - centre, axis=1).max()), "f4")
    box = M.sub(mesh, "aabb")[0][1]
    box["min"], box["max"] = p.min(0).astype("f4"), p.max(0).astype("f4")


def export(tag):
    """The Procione soldier's file with its head replaced and a tail on the hip."""
    from scipy.spatial import cKDTree
    import soldier_parts as P
    import species_infantry as M
    d = np.load(OUT / tag / "low.npz")
    v, f, uv, piece = d["v"], d["f"], d["uv"], d["piece"]
    normal = np.zeros_like(v)
    flat = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(normal, f[:, k], flat)
    normal = P.unit(normal)
    for k, field in enumerate(fields(tag).values()):
        own = np.unique(f[piece == k])
        exact = Y.slope(field, v[own], .012)
        none = np.linalg.norm(normal[own], axis=1) < .5  # In a pinched crease opposite faces cancel out.
        normal[own] = np.where((((exact * normal[own]).sum(1) > .5) | none)[:, None], exact, normal[own])
    corner = np.hstack([f.reshape(-1, 1), np.round(uv.reshape(-1, 2), 5)])
    _, first, tri = np.unique(corner, axis=0, return_index=True, return_inverse=True)
    at = f.reshape(-1)[first]
    # File space: y up, front -z.
    p = v[at][:, [0, 2, 1]] * (1, 1, -1) + (0, ORIGIN[2], 0)
    n = normal[at][:, [0, 2, 1]] * (1, 1, -1)
    made = dict(p=p, n=n, u0=uv.reshape(-1, 2)[first] * (1, -1) + (0, 1), tri=tri.reshape(-1, 3))
    for role in ("", "_exoskeleton"):
        root = M.read((UNITS / f"infantry_procione/lok_infantry_procione{role}.mesh").read_bytes())
        shapes = {}
        for shape, mesh in M.surfaces(root):
            shapes.setdefault(shape[0], (shape, mesh))  # The first mesh of the head, not the nape
        old, mesh = shapes["procione_0"]
        sample = {k: mesh[1][k].reshape(-1, w) for k, w in (("p", 3), ("n", 3), ("ta", 4), ("u0", 2), ("tri", 3))}
        part = P.finish(dict(made), P.winding(sample) * P.winding(made), np.sign((P.mirrored(sample) * sample["ta"][sample["tri"][:, 0], 3]).sum()))
        across = np.cross(part["n"], part["ta"][:, :3])
        bad = np.linalg.norm(across, axis=1) < .2  # Squeezed texture corners: the shader needs any direction in the surface.
        axis = np.eye(3)[np.abs(part["n"][bad]).argmin(1)]
        part["ta"][bad, :3] = P.unit(axis - part["n"][bad] * (axis * part["n"][bad]).sum(1, keepdims=True))
        names = np.array(list(fields(tag)))[np.repeat(piece, 3)[first]]
        behind = names == "tail"
        bones = [b[0] for b in M.sub(old, "skeleton")[0][2]]
        assert (bones[HIP], bones[HEAD]) == ("Hip", "head")
        assert bones == [b[0] for b in M.sub(shapes["procione_2"][0], "skeleton")[0][2]]
        # The neck moves with the nearest cloth of the collar. Its top hides in the head.
        cloth = (names == "neck").astype(float)
        body = shapes["procione_2"][1]
        worn = M.sub(body, "skin")[0][1]
        near = cKDTree(body[1]["p"].reshape(-1, 3)).query(p, k=6)[1]
        weight = np.zeros((len(p), len(bones)))
        for k in range(near.shape[1]):
            ix, w = worn["ix"].reshape(-1, 4)[near[:, k]], worn["w"].reshape(-1, 4)[near[:, k]]
            np.add.at(weight, (np.arange(len(p))[:, None], np.maximum(ix, 0)), np.where(ix < 0, 0, w) / near.shape[1])
        weight *= (cloth / weight.sum(1))[:, None]
        weight[np.arange(len(p)), np.where(behind, HIP, HEAD)] += 1 - cloth
        order = np.argsort(-weight, axis=1)[:, :4]
        best = np.take_along_axis(weight, order, 1)
        best /= best.sum(1, keepdims=True)
        part["ix"], part["w"] = np.where(best > 0, order, -1), best
        for k in ("p", "n", "ta", "u0"):
            mesh[1][k] = part[k].astype("f4").ravel()
        mesh[1]["tri"] = part["tri"].astype("i4").ravel()
        mesh[1].pop("u1", None)
        if "boundingsphere" in mesh[1]:
            middle = (p.min(0) + p.max(0)) / 2
            mesh[1]["boundingsphere"] = np.array((*middle, np.linalg.norm(p - middle, axis=1).max()), "f4")
        skinning = M.sub(mesh, "skin")[0][1]
        skinning["ix"], skinning["w"] = part["ix"].astype("i4").ravel(), part["w"].astype("f4").ravel()
        box = M.sub(mesh, "aabb")[0][1]
        box["min"], box["max"] = p.min(0).astype("f4"), p.max(0).astype("f4")
        for shape, shell in M.surfaces(root):
            if shape[0] == "procione_1":
                move_helmet(shell, M)
        M.sub(mesh, "material")[0][1]["diff"] = [f"lok_{NAMES[tag]}_head_diffuse.dds"]
        old[2] = [c for c in old[2] if c[0] != "mesh" or c is mesh]
        for shape in M.sub(root, "object")[0][2]:
            shape[0] = shape[0].replace("procione", NAMES[tag])
        path = OUT / tag / f"lok_infantry_{NAMES[tag]}{role}.mesh"
        path.write_bytes(M.write(root))
        total = sum(len(m[1]["tri"]) // 3 for _, m in M.surfaces(M.read(path.read_bytes())))
        print(path.stem, "head and tail", len(part["tri"]), "triangles, soldier", total, flush=True)
    from install_power_armor import dds
    dds(OUT / tag / f"lok_{NAMES[tag]}_head_diffuse.png", OUT / tag / f"lok_{NAMES[tag]}_head_diffuse.dds", "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=10")


def install(tags, source="agent_tools/arivoejo_infantry.py, after the leader portraits"):
    """Copy the models into the game folders and write their entity files from the Procione soldier's."""
    import shutil
    import unit_layout as L
    for tag in tags:
        name = NAMES[tag]
        folder = UNITS / f"infantry_{name}"
        folder.mkdir(exist_ok=True)
        for file in (f"lok_infantry_{name}.mesh", f"lok_infantry_{name}_exoskeleton.mesh", f"lok_{name}_head_diffuse.dds"):
            shutil.copyfile(OUT / tag / file, folder / file)
        credits = (UNITS / "infantry_procione/credits.txt").read_text(encoding="utf-8").splitlines()
        start = next(i for i, line in enumerate(credits) if line.startswith("Military Helmet"))
        text = [f"{name.title()} infantry", f"Head and tail made for Legacy of Kattail by {source}.",
                *(line.replace("Axolin fitted with the same shell and side rails.", "").replace("Rebuilt rear head surfaces.", "").rstrip() for line in credits[start:])]
        text = [line for line in text if not line.startswith("Head separated")]
        text.insert(-1, "Uses the existing human uniform and exoskeleton. See the project credits for the original unit meshes and shared equipment.")
        (folder / "credits.txt").write_bytes("\r\n".join(text + [""]).encode())
        for end in (".gfx", ".asset"):
            text = (L.ENTITIES / f"z_lok_infantry_procione{end}").read_bytes().decode().replace("\r\n", "\n")
            # install_camo.py and install_power_armor.py add each nation's lines below their own marks.
            text = text.split("\n# Generated by")[0].rstrip("\n") + "\n"
            (L.ENTITIES / f"z_lok_infantry_{name}{end}").write_bytes(text.replace("procione", name).replace("\n", "\r\n").encode())
    path = L.ENTITIES / "zz_lok_species_attachments.asset"
    lines = path.read_bytes().decode().splitlines()
    mine = tuple(f'name = "lok_infantry_{NAMES[t]}_' for t in tags)
    lines = [line for line in lines if not any(key in line for key in mine)]
    sample = [line for line in lines if 'name = "lok_infantry_procione_' in line]
    lines += [line.replace("procione", NAMES[t]) for t in tags for line in sample]
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode())
    print("installed", *tags)


def blender(job, *tags):
    log = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", job, *tags], capture_output=True, text=True, errors="replace")
    if log.returncode:
        sys.exit(log.stdout[-2500:] + log.stderr[-2500:])


SHOTS = ("woodland", "desert", "snow", "grey", "back", "exo_front", "exo_back", "run", "death", "face", "profile", "truck", "crouch", "crouch_back", "crouch_top")


def sheet(tags):
    """One row for each nation."""
    from PIL import Image
    rows = [[Image.open(OUT / tag / f"{n}.png").convert("RGB") for n in SHOTS] for tag in tags]
    high = rows[0][0].height
    page = Image.new("RGB", (sum(i.width for i in rows[0]), high * len(rows)))
    for y, images in enumerate(rows):
        x = 0
        for image in images:
            page.paste(image, (x, y * high))
            x += image.width
    page.save(OUT / "Review.png")


# --- Blender ----------------------------------------------------------------------------

def blender_side():
    import bmesh
    import bpy
    from mathutils import Vector
    job, *tags = sys.argv[sys.argv.index("--") + 1:]
    folder = OUT / tags[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, view = bpy.context.scene, bpy.context.view_layer

    def only(obj, *others):
        for o in view.objects:
            o.select_set(False)
        for o in (obj, *others):
            o.select_set(True)
        view.objects.active = obj

    if job == "reduce":
        d = np.load(folder / "cut.npz")
        parts = []
        for k in TRIANGLES:
            if k + "_v" not in d:
                continue
            mesh = bpy.data.meshes.new(k)
            mesh.from_pydata((d[k + "_v"] * (1, -1, 1)).tolist(), [], d[k + "_f"][:, ::-1].tolist())
            obj = bpy.data.objects.new(k, mesh)
            scene.collection.objects.link(obj)
            form = bmesh.new()
            form.from_mesh(mesh)
            bmesh.ops.remove_doubles(form, verts=form.verts, dist=.0008)  # Slivers and a ragged edge tear when reduced.
            if k == "neck":
                bmesh.ops.bisect_plane(form, geom=[*form.verts, *form.edges, *form.faces], plane_co=(0, 0, BASE), plane_no=(0, 0, -1), clear_outer=True)
            bmesh.ops.triangulate(form, faces=form.faces)
            form.to_mesh(mesh)
            form.free()
            less = obj.modifiers.new("less", "DECIMATE")
            less.ratio = TRIANGLES[k] / len(mesh.polygons)
            less.use_collapse_triangulate = True
            only(obj)
            bpy.ops.object.modifier_apply(modifier="less")
            obj.data.materials.append(bpy.data.materials.new(k))
            parts.append(obj)
        only(*parts)
        if len(parts) > 1:
            bpy.ops.object.join()
        obj = view.objects.active
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris()
        bpy.ops.uv.smart_project(angle_limit=np.radians(72), island_margin=.006, area_weight=.3)
        bpy.ops.object.mode_set(mode="OBJECT")
        mesh = obj.data
        count = len(mesh.polygons)
        v, f = np.zeros(len(mesh.vertices) * 3, "f4"), np.zeros(count * 3, "i4")
        uv, piece = np.zeros(count * 6, "f4"), np.zeros(count, "i4")
        mesh.vertices.foreach_get("co", v)
        mesh.polygons.foreach_get("vertices", f)
        mesh.uv_layers.active.data.foreach_get("uv", uv)
        mesh.polygons.foreach_get("material_index", piece)
        np.savez(folder / "low.npz", v=v.reshape(-1, 3) * (1, -1, 1), f=f.reshape(-1, 3)[:, ::-1], uv=uv.reshape(count, 3, 2)[:, ::-1], piece=piece)
        return

    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
    from mathutils import Matrix
    # Places of the soldier and the truck in the base game's transport frame
    path = str(GAME / "gfx/models/units/vehicles/motorized_frame")
    pdx.import_meshfile(path + ".mesh", join_materials=False)
    pdx.import_animfile(path + "_idle.anim")
    bpy.context.scene.frame_set(1)
    frame = {}
    for o in bpy.context.scene.objects:
        if o.type == "ARMATURE":
            frame |= {b.name: o.matrix_world @ b.matrix for b in o.pose.bones}
    for o in bpy.context.scene.objects:
        if o.type == "EMPTY":
            frame[o.name] = o.matrix_world.copy()

    def dress(obj, file, rough=.68):
        mat = bpy.data.materials.new(Path(file).stem)
        mat.use_nodes = True
        tree = mat.node_tree
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(file), check_existing=True)
        shader = tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = rough
        tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)

    def soldier(tag, role):
        """Render one mesh. The scene starts empty each time."""
        folder, name = OUT / tag, NAMES[tag]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene, view = bpy.context.scene, bpy.context.view_layer
        pdx.import_meshfile(str(folder / f"lok_infantry_{name}{role}.mesh"), join_materials=False)
        rig = scene.objects["io_pdx_rig"]
        mine = [o for o in scene.objects if o.type == "MESH"]
        find = lambda file: next(UNITS.glob("*/" + file))

        def colour(look):
            suffix = {"desert": "_desert", "snow": "_snow"}.get(look, "")
            for o in mine:
                piece, count = o.name[len(name) + 1], len(o.data.polygons)
                if piece == "0":
                    own = folder / f"lok_{name}_head_diffuse_{look}.png"  # The Yinjite helmet is part of the head.
                    dress(o, own if own.exists() else folder / f"lok_{name}_head_diffuse.png", .62)
                elif piece == "1" and count > 2200:  # The rails have 2316 triangles, the shell 2152.
                    dress(o, find("lok_axolin_helmet_rail.dds"))
                elif piece == "1":
                    dress(o, find("lok_axolin_sobaki_grey.dds" if look == "grey" else f"lok_sobaki_infantry_diffuse{suffix}.dds"))
                elif piece == "2":
                    dress(o, find("lok_axolin_generic_grey.dds" if look == "grey" else f"lok_generic_infantry_diffuse{suffix}.dds"))
                else:
                    dress(o, find("lok_exoskeleton_grey_diffuse.dds" if look == "grey" else f"lok_exoskeleton_woodland_diffuse{suffix}.dds"), .45)
        colour("woodland")
        before = set(scene.objects)
        pdx.import_meshfile(str(UNITS / "weapons/lok_m16.mesh"), join_materials=False)
        rifle = next(o for o in scene.objects if o.type == "MESH" and o not in before)
        dress(rifle, UNITS / "weapons/lok_m16_diff.dds", .5)
        floor = bpy.data.meshes.new("floor")
        floor.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
        scene.collection.objects.link(bpy.data.objects.new("floor", floor))
        ground = bpy.data.materials.new("floor")
        ground.use_nodes = True
        ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.20, .22, .17, 1)
        ground.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
        floor.materials.append(ground)
        scene.world = bpy.data.worlds.new("World")
        scene.world.use_nodes = True
        sky = scene.world.node_tree.nodes["Background"].inputs
        sky[0].default_value, sky[1].default_value = (.60, .66, .74, 1), .6
        for at, power, size, color in (((-5, -7, 5), 650, 3, (1, .95, .88)), ((6, -4, 2), 260, 4, (.8, .9, 1)), ((3, 7, 5), 540, 3, (.85, .93, 1))):
            light = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA"))
            light.data.energy, light.data.size, light.data.color = power, size, color
            light.location = Vector((0, 0, 4)) + Vector(at)
            light.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(light)
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(camera)
        scene.camera = camera
        camera.data.lens = 85
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 8
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = "Standard"

        def shot(file, turn, rise, look, width, size=(360, 560)):
            """turn: 0 from the front, negative shows his right."""
            a, e = np.radians(turn), np.radians(rise)
            way = Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)))
            camera.location = Vector(look) + way * (width / (36 / 85))
            camera.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
            scene.render.resolution_x, scene.render.resolution_y = size
            scene.render.filepath = str(folder / f"{file}.png")
            bpy.ops.render.render(write_still=True)

        def play(clip, number):
            pdx.import_animfile(str(GAME / f"gfx/models/units/GER_infantry_{clip}.anim"))
            scene.frame_set(number if number > 0 else scene.frame_end)
            view.update()
            rifle.parent = None
            rifle.matrix_world = rig.matrix_world @ rig.pose.bones["Right_Hand_node"].matrix
            bone = rig.pose.bones["head"]
            return rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted()

        def crouch():
            way = play("attack_crouch_mg", 20)
            head = way @ Vector((0, 0, 6.35))
            front = way.to_3x3() @ Vector((0, -1, 0))
            turn = np.degrees(np.arctan2(front.x, -front.y))
            for file, side in (("crouch", -70), ("crouch_back", 160), ("crouch_top", 40)):
                shot(file, turn + side, 20, head, 3.4, (560, 560))

        if role and job == "crouch":
            return
        way = play("idle_mg", 1)
        if role:
            shot("exo_front", -35, 8, (0, 0, 3.75), 8.4)
            shot("exo_back", -145, 10, (0, .4, 3.75), 8.4)
            return
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{name}.blend"), compress=True)
        shot("back", -145, 10, (0, .4, 3.75), 8.4)
        head = way @ Vector((0, -.22, 6.60))
        front = way.to_3x3() @ Vector((0, -1, 0))
        turn = np.degrees(np.arctan2(front.x, -front.y))
        for file, side in (("face", -38), ("profile", -90)):
            shot(file, turn + side, 4, head, 2.5, (560, 560))
        if job == "crouch":
            return crouch()
        for look in ("woodland", "desert", "snow", "grey"):
            colour(look)
            shot(look, -35, 8, (0, 0, 3.75), 8.4)
        colour("woodland")
        play("moving_mg", 8)
        shot("run", -125, 14, (0, .4, 3.6), 9)
        crouch()
        play("death_mg", 0)
        shot("death", -60, 35, (0, 4.5, .5), 14)
        play("idle_mg", 1)
        # Beside the truck, at the base game's own places.
        before = set(scene.objects)
        pdx.import_meshfile(str(UNITS / "motorized/lok_motorized.mesh"), join_materials=False)
        for o in [o for o in scene.objects if o not in before and not o.parent]:
            o.matrix_world = frame["vehicle"] @ Matrix.Scale(.6, 4) @ o.matrix_world
        for o in [o for o in scene.objects if o not in before and o.type == "MESH"]:
            o.hide_render = len(o.data.polygons) < 20
            dress(o, UNITS / "motorized/lok_motorized_woodland.dds")
        for o in (rig, rifle, *(m for m in mine if m.parent != rig)):
            o.matrix_world = frame["infantry"] @ o.matrix_world
        view.update()
        shot("truck", 150, 35, frame["infantry"].translation + Vector((0, 0, 1.5)), 11, (560, 560))

    for tag in tags:
        for role in ("", "_exoskeleton"):
            soldier(tag, role)


if IN_BLENDER and __name__ == "__main__":
    blender_side()
elif __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    tags = [t for t in NAMES if t in sys.argv[1:]] or list(NAMES)
    if "install" in sys.argv:
        sys.exit(install(tags))
    if "crouch" in sys.argv:  # A quick look at the neck when the head turns furthest from the chest
        sys.exit(blender("crouch", *tags))
    for t in tags:
        (OUT / t).mkdir(parents=True, exist_ok=True)
    if "render" not in sys.argv:
        with ProcessPoolExecutor(3) as pool:
            for step, job in ((sculpt, None), (blender, "reduce"), (texture, None), (export, None)):
                list(pool.map(step, [job] * len(tags), tags) if job else pool.map(step, tags))
    blender("render", *tags)  # One process: several with io_pdx_mesh at once race on its settings file.
    sheet([t for t in NAMES if (OUT / t / "truck.png").exists()])
