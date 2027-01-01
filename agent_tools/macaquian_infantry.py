"""The Macaquian soldier of SAR, FMT and ELC: a four-eyed head and a long furred tail on the shared infantry body.

    python agent_tools/macaquian_infantry.py            sculpt, reduce, paint, export and render
    python agent_tools/macaquian_infantry.py paint      the same without sculpting, for changes of colour
    python agent_tools/macaquian_infantry.py install    put the built meshes into the game folders
    python agent_tools/macaquian_infantry.py quick      add to either: render only the face, back and crouch
    python agent_tools/macaquian_infantry.py render     render the existing meshes again

Output goes to agent_tools/output/macaquian/MAC, with Review.png above it. After install run
install_camo.unit_entities() and install_power_armor.py entities, which give the nations their soldiers.
The head and tail are sculpted here after gfx/leaders/large_portraits/generic/species_9. The steps, body, helmet,
skeleton and clips are those of arivoejo_infantry.py, which also explains the sculpting space.
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent_tools"))
import arivoejo_infantry as A

TAG = "MAC"
A.OUT = ROOT / "agent_tools/output/macaquian"
A.NAMES = {TAG: "macaquian"}
A.TRIANGLES = {"skin": 2100, "neck": 140, "tail": 320}
EYES = (((.218, .392, .262), .050), ((.318, .335, .158), .056))  # Inner upper and outer lower eye of each side
# The face is a tall slab, kept slim (user decision: the snout must not look massive): half width, front and back at each height from the brow down to the chin.
SLAB = (-.280, -.19, -.10, .03, .15, .24, .31, .375)
WIDE = (.095, .140, .156, .148, .145, .152, .148, .118)
FRONT = (.445, .520, .570, .592, .594, .588, .570, .510)
REAR = (.10, .10, .10, .10, .10, .14, .20, .26)
MOUTH = [(0, .604, -.198), (.065, .598, -.201), (.120, .560, -.212), (.158, .47, -.230)]
PADS = [(.092, .505, .158), (.112, .525, .098)], (.048, .032)  # Nostril pads at the top of the slab
NOSTRIL = (.113, .556, .145), (.024, .045, .036), -35, 0
EAR = [(.37, -.06, .150), (.50, -.10, .185), (.60, -.135, .222), (.685, -.165, .262)]
TUFTS = [[(.33, -.02, -.02), (.42, -.16, -.10)], [(.31, .02, -.13), (.385, -.11, -.23)], [(.26, .05, -.23), (.315, -.07, -.345)],
         [(.36, -.10, .08), (.44, -.25, .02)]]
A.TAILS[TAG] = ([(-.28, -3.08), (-.72, -3.34), (-1.20, -3.12), (-1.46, -2.45), (-1.42, -1.70), (-1.44, -1.12), (-1.74, -.80)],
                (.100, .118, .125, .125, .118, .100, .035), (.100, .118, .125, .125, .118, .100, .035))

if not A.IN_BLENDER:
    from arivoejo_infantry import along, cloud, cut, ellipsoid, fur, join, loft, mix, rgb, smooth, strands, sym, tube


def slab(q):
    """loft() runs along y, so the face is laid on its back for it."""
    return loft(np.stack([q[..., 0], -q[..., 2], q[..., 1]], -1), SLAB, WIDE, FRONT, REAR, .085, 2.6)


def ear_bowl(q):
    return tube((q - (0, .055, -.012)) * (1, .8, 1), np.array(EAR[:3]) * (1, .8, 1), (.062, .050, .012))


def skin(p):
    q = sym(p)
    d = ellipsoid(q, (0, .02, .25), (.425, .43, .43))
    d = join(d, ellipsoid(q, (0, .05, -.07), (.325, .35, .33)), .14)
    d = join(d, ellipsoid(q, (.262, .285, .205), (.130, .100, .145), -38), .07)  # Bony ring around the pair of eyes
    for t in TUFTS:
        d = join(d, tube(q, t, (.085, .006)), .05)
    d = join(d, slab(q), .045)
    d = join(d, tube(q, *PADS), .045)
    d = cut(d, ellipsoid(q, *NOSTRIL), .018)
    d = join(d, tube(q, [(0, .565, -.245), (.075, .555, -.249), (.115, .515, -.258)], (.032, .030, .018)), .035)  # Lower lip
    d = cut(d, tube(q, MOUTH, (.014, .014, .012, .004)), .020)
    for at, r in EYES:
        d = A.eye(d, q, at, r, ((.022, .046, .002), (.050, .056, .034), (-42, 6)), .012)
    flat = np.array((1, 1.9, 1))
    ear = tube(q * flat, np.array(EAR) * flat, (.125, .100, .058, .006)) * .72
    d = join(d, cut(ear, ear_bowl(q), .018), .045)
    return np.maximum(d, A.dome(q))


def stripes(p, q, seed=7):
    """Dark bands that run back and down over the cheeks."""
    warp = .20 * (cloud(p, .20, seed) - .5)
    hair = strands(p, (0, -1, -.4), .05, seed + 1)
    return smooth(.0, 1.1, np.sin((q[..., 2] + .55 * q[..., 1] + warp) * 27) + 1.9 * hair)


def coat(p):
    return fur(p, "2b1812", "6e3520", "b9652f", 91, 1.25)


def paint(p, piece):
    n = strands(p, (0, -1, -.4), .06, 71)
    if piece == "tail":
        at = along(p * (0, 1, 1), [(0, *a) for a in A.TAILS[TAG][0]])[1]
        n, fine = strands(p, (0, -.35, -1), .07, 31), strands(p, (0, -.35, -1), .024, 35)
        c = mix(rgb("5c2e1d") * np.ones(p.shape), rgb("9a5029"), .8 * smooth(.04, .24, n))
        c = mix(c, rgb("2c1813"), .85 * smooth(.45, .9, np.sin(at * 62) + 1.6 * n))
        c = mix(c, rgb("2c1813"), .85 * smooth(.80, .95, at + .3 * n))
        return c * (1 + 1.1 * fine)[..., None]
    q = sym(p)
    x, y, z = np.moveaxis(q, -1, 0)
    c = mix(coat(p), fur(p, "170d0b", "2e1914", "4d2a1e", 95), .80 * stripes(p, q) * smooth(.45, .25, y))
    if piece == "neck":  # Banded grey throat
        bands = .5 + .5 * np.sin(z * 75 + 4 * x)
        throat = mix(rgb("4b4744") * np.ones(p.shape), rgb("8d8780"), bands)
        return mix(c, throat, smooth(.17, .12, x + .3 * n) * smooth(-.05, .05, y + .35 * z + .16))
    # Pale skin around each pair of eyes
    pair = along(q, [EYES[0][0], EYES[1][0]])[0]
    pale = mix(rgb("b9aaa2") * np.ones(p.shape), rgb("b58a84"), smooth(.17, .06, z + .3 * n))
    c = mix(c, pale * (1 + .7 * n)[..., None], .95 * smooth(.140, .100, pair + .12 * n))
    # Grey hide of the long face
    near = np.minimum(slab(q), tube(q, *PADS) - .015)
    on = smooth(.070, .040, near + .12 * n) * smooth(.35, .42, y + .16 * n)
    mottle = cloud(p, .11, 41) - .5
    hide = mix(rgb("625e5a") * np.ones(p.shape), rgb("b0aaa1"), smooth(-.25, .25, mottle + .5 * smooth(.13, .015, x) - .22))
    hide = mix(hide, rgb("4b4644"), .75 * smooth(.565, .42, y))
    hide = mix(hide, rgb("78626e"), .6 * smooth(.16, .07, np.linalg.norm(q - (.125, .52, .10), axis=-1)))
    hide = mix(hide, rgb("77736a"), .6 * smooth(-.205, -.24, z))
    hide = hide * (1 + .45 * (cloud(p, .028, 43) - .5))[..., None]
    c = mix(c, hide, on)
    lip = along(q * (1, .25, 1), np.array(MOUTH) * (1, .25, 1))[0]  # Seen from the front, so that its groove counts too
    c = mix(c, rgb("8f6658"), .65 * smooth(.036, .020, lip) * on)
    c = mix(c, rgb("21110f"), .95 * smooth(.017, .010, lip + .008 * smooth(.10, .15, x)) * smooth(.37, .42, y))
    c = mix(c, rgb("17100f"), smooth(.012, -.006, ellipsoid(q, *NOSTRIL)))
    # Ears: dark hollow with a pale rim
    out = smooth(.40, .46, x)
    c = mix(c, rgb("6b3a29") * (1 + n)[..., None], .7 * out)
    c = mix(c, rgb("a58c80"), .8 * out * smooth(.035, .015, ear_bowl(q)))
    c = mix(c, rgb("3a2320"), .9 * out * smooth(.008, -.004, ear_bowl(q)))
    for i, (at, r) in enumerate(EYES):
        c = mix(c, rgb("2a1a17"), .9 * smooth(r + .020, r + .006, np.linalg.norm(q - np.array(at), axis=-1)))
        # Nearly black eyes with a brown rim of iris and one small light, as in the portrait
        off = np.linalg.norm(q - np.array(at) - r * np.array((.50, .84, .05)), axis=-1) / r
        ball = mix(rgb("0c0706") * np.ones(p.shape), rgb("4a2614"), smooth(.38, .55, off) * smooth(.95, .75, off))
        glint = np.linalg.norm(q - np.array(at) - r * np.array((.46, .74, .46)), axis=-1) / r
        ball = mix(ball, rgb("e8e4de"), smooth(.24, .15, glint))
        c = np.where((np.linalg.norm(q - np.array(at), axis=-1) < r + .0025)[..., None], ball, c)
    return c


A.SKINS[TAG], A.PAINTS[TAG] = skin, paint


def blender(job):
    import subprocess
    log = subprocess.run([A.BLENDER, "-b", "--python-exit-code", "1", "-P", __file__, "--", job, TAG], capture_output=True, text=True, errors="replace")
    if log.returncode:
        sys.exit(log.stdout[-2500:] + log.stderr[-2500:])


if A.IN_BLENDER:
    A.blender_side()
elif __name__ == "__main__" and "install" in sys.argv:
    A.install([TAG], "agent_tools/macaquian_infantry.py, after the species_9 portraits")
elif __name__ == "__main__":
    (A.OUT / TAG).mkdir(parents=True, exist_ok=True)
    if "render" not in sys.argv:
        if "paint" not in sys.argv:
            A.sculpt(TAG)
            blender("reduce")
        A.texture(TAG)
        A.export(TAG)
    blender("crouch" if "quick" in sys.argv else "render")
    if "quick" not in sys.argv:
        A.sheet([TAG])
