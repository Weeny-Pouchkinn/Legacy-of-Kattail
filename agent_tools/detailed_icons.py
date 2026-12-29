"""Component icons drawn with more detail, mostly from downloaded models. ship_icons.py and component_icons.py use these instead of their own drawing of the same name.

SHIP and TANK are {component: (function, view)}. Draw and install with those two tools. The models are listed in icon_models.py and credited in CREDITS.txt.
"""
from functools import partial

import numpy as np

import component_icons as C
import ship_icons as N
from component_icons import FRONT, RIGHT, SIDE, bolts, cyl, frame, moved, sight, slab, tube, turned
from blueprint_lines import box, dome
from icon_models import pieces, raised, solid

SHIP, TANK = {}, {}
SIEGE = N.ICONS["ship_armor_shbb"][0]  # The installed drawing, kept before it is replaced.


def join(*shapes):
    return N.join(*shapes)


def ship(name, view=RIGHT):
    return lambda f: SHIP.__setitem__(name, (f, view)) or f


def tank(name, view=RIGHT):
    return lambda f: TANK.__setitem__(name, (f, view)) or f


def rest(tri, length=4.):
    """Stands a cut-out piece at the origin at a known size."""
    lo, hi = tri.min((0, 1)), tri.max((0, 1))
    return (tri - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * (length / (hi - lo).max())


def crop(tri, low=(-9, -9, -9), high=(9, 9, 9)):
    middle = tri.mean(1)
    return tri[((middle > low) & (middle < high)).all(1)]


def only(name, *groups, length=4.):
    return rest(pieces(name, list(groups))[1], length)


def big_turret():
    tri = pieces("superheavy", ["Turret_", "MainGun_"])[1]
    return rest(tri[tri[..., 1].max(1) < 1.32])


def tyre(at, k=1.):
    return moved(rest(crop(pieces("hmmwv", ["KOLESO SLEVA SPEREDI"])[1]), 2.) - [0, 1, 0], k, to=at)


# --- Ship: weapons ---
@ship("ship_depth_charge_3")
def _():
    return join(rest(pieces("hawk", ["Tower", "Rocket"])[1]), cyl((0, -.15, -.2), .9, .35, "y"))


def twin_150(up):
    house = rest(crop(pieces("naval150", ["150mm_Base"])[1]), 4.)
    return house if not up else join(crop(house, high=(9, 9, .1)), raised(crop(house, low=(-9, -9, .1)), up, (.55, .1)))


ship("ship_secondaries_1")(partial(twin_150, 0))
ship("dp_ship_secondaries_1")(partial(twin_150, 28))


def auto_mount(up):
    return N.raised_gun("type_730", ["M006"], up, (1., .3), drop=["M004", "M002"])


ship("ship_secondaries_2")(partial(auto_mount, 4))
ship("dp_ship_secondaries_2")(partial(auto_mount, 26))


@ship("dp_ship_secondaries_3")
def _():
    return N.raised_gun("type_730", ["M006"], 26, (1., .3))


def doors(cols, rows, r, ready=()):
    """Bow tubes with hinged breech doors, clamps and pipework."""
    parts = [N.bow_tubes(cols, rows, r, ready)]
    w, h = cols * r * 2.7 + .3, rows * r * 2.7 + .3
    parts += bolts([(x, s * (h / 2 - .1), -.1) for x in np.linspace(-w / 2 + .12, w / 2 - .12, cols * 4) for s in (-1, 1)], .06, .1, "z")
    for i in range(cols):
        for j in range(rows):
            x, y = (i - (cols - 1) / 2) * r * 2.7, (j - (rows - 1) / 2) * r * 2.7
            parts += [turned([(1.15, r), (1.15, r * 1.16), (1.32, r * 1.16), (1.32, r)], at=(x, y, 0)), box((x, y + r * 1.12, .75), (r * .5, r * .22, 1.1))]
            parts += [cyl((x + np.cos(a) * r * 1.12, y + np.sin(a) * r * 1.12, .4), .07, .16, sides=8) for a in np.arange(0, 6.2, .785)]
            if (i, j) not in ready:  # A door swung open beside the tube.
                parts.append(moved(join(cyl((0, 0, 0), r * .95, .14), cyl((0, 0, .1), r * .35, .12)), turn=(0, 70, 0), to=(x - r * 1.15, y, 1.75)))
    return join(parts)


ship("ship_torpedo_sub_1", (-38, 12))(partial(doors, 2, 1, .62))
ship("ship_torpedo_sub_2", (-38, 12))(partial(doors, 2, 2, .5))


# --- Ship: sensors, engines, hull ---
def thicken(tri, by):
    """Moves the surface outwards, so that thin rods still show at icon size."""
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    points = tri.reshape(-1, 3)
    corner = np.unique(np.round(points, 4), axis=0, return_inverse=True)[1].reshape(-1)
    out = np.zeros((corner.max() + 1, 3))
    np.add.at(out, corner, np.repeat(normal, 3, 0))
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return (points + out[corner] * by).reshape(-1, 3, 3)


@ship("ship_radar_1", (-40, 20))
def _():
    aerial, post = pieces("p_18", [4, 5], [5])[1:]
    aerial = thicken((aerial - [0, aerial[..., 1].min(), post[..., 2].mean()]) * 1.25, .05)
    return join(aerial + [0, .55, 0], cyl((0, .6, 0), .16, 1.3, "y"), box((0, .25, 0), (1.1, .7, .9)), turned([(-.5, 1), (-.3, 1), (-.2, .6), (.1, .45), (.1, 0)], "y"))


@ship("sub_ship_engine_4", (-32, 10))
def _():
    screw = rest(solid("propeller"), 2.05) - [0, 1.02, 0]
    duct = turned([(-1.5, 1.2), (-1.3, 1.42), (.4, 1.36), (1., 1.12), (1., 1.), (.4, 1.2), (-1.3, 1.26), (-1.5, 1.2)], sides=40)
    return join(duct, screw + [0, 0, .75], turned([(-2.6, .8), (-1.4, .6), (.2, .5), (.2, 0)]), [moved(box((0, .9, -.9), (.09, .8, .7)), turn=(0, 14, a)) for a in range(0, 360, 45)],
                [turned([(z, 1.3), (z, 1.48), (z + .1, 1.48), (z + .1, 1.3)], sides=40) for z in (-1.1, -.2)], bolts([(np.cos(a) * 1.46, np.sin(a) * 1.46, -.65) for a in np.arange(0, 6.2, .52)], .07, .3, "z"))


@ship("ship_deck_space", (-30, 24))
def _():
    span = [(-2.7, 0), (-2.7, 1.6), (-1.9, 2.4), (1.9, 2.4), (2.7, 1.6), (2.7, 0)]
    ribs = [tube([(x * 1.02, y, z) for x, y in span], .09, 6) for z in np.arange(-2.1, 1.3, .66)]
    lamps = [box((x, 2.2, .9), (.35, .1, .25)) for x in (-1.2, 0, 1.2)]
    base = join(N.P.B.grid([[(x, y, z) for x, y in span] for z in (-2.2, 1.2)]), slab([*span], .1, "z") + [0, 0, -2.2], box((0, -.1, .6), (6, .2, 6)))
    lines = [box((0, .02, z), (.12, .05, .5)) for z in (1.6, 2.4, 3.2)] + [box((s * 2.2, .02, 1.6), (.1, .05, 3.6)) for s in (-1, 1)]
    return join(base, ribs, lamps, lines, N.fighter() * 1.05 + [0, .75, 1.])


def ship_plate(kind, thick):
    h = 2.6
    if kind == 1:  # Two plates with welt strips, double rivets, lifting eyes and a bevel.
        parts = [box((0, 0, 0), (3.8, h, thick)), box((0, 0, thick / 2), (.42, h, .1)), box((0, h * .42, thick / 2), (3.8, .3, .1)), box((0, -h * .42, thick / 2), (3.8, .3, .1))]
        parts += bolts([(x, s * h * .42, thick / 2 + .08) for x in np.linspace(-1.75, 1.75, 11) for s in (-1, 1)], .075, .12, "z") + bolts([(x, y, thick / 2 + .08) for x in (-.13, .13) for y in np.linspace(-.85, .85, 6)], .065, .12, "z")
        parts += [box((s * .95, 0, thick / 2 + .02), (1., 1.1, .08)) for s in (-1, 1)]
        return join(parts, [turned([(-.06, .1), (-.06, .2), (.06, .2), (.06, .1)], "x", (s * 1.1, h / 2 + .12, 0)) for s in (-1, 1)])
    return N.plate(kind, thick)


@ship("ship_armor_shbb", (34, 14))
def _():
    old = SIEGE()
    rim = [(x * .93, y * .93, .43) for a, b in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]) for x, y in np.linspace(a, b, 5)[:-1]]
    return join(old, bolts(rim, .09, .14, "z"), bolts([(x, y, .84) for x in (-1.3, -.45, .45, 1.3) for y in (-.72, .72)], .075, .12, "z"))


OUTLINE = [(-2.1, -1.4), (2.1, -1.4), (2.4, 0), (2.1, 1.4), (-2.1, 1.4), (-2.4, 0)]


@ship("ship_armor_cruiser_2", (34, 14))
def _():
    seams = [box((x, 0, .9), (.1, 1.2, .12)) for x in (-1.15, 0, 1.15)] + [box((0, s * .66, .72), (4.6, .14, .5)) for s in (-1, 1)]
    return join(N.belt([box((0, 0, .62), (4.6, 1.2, .5)), *seams]), bolts([(x, y, .9) for x in np.linspace(-2.1, 2.1, 12) for y in (-.45, .45)], .065, .12, "z"))


ship("ship_armor_bb_1", (36, 16))(partial(ship_plate, 1, .95))
ship("lok_light_plating_1", (36, 16))(partial(ship_plate, 1, .35))


# --- Tank: weapons ---
@tank("tank_high_velocity_cannon_4", SIDE)
def _():
    return rest(pieces("railgun_turret", ["Barrel_"])[1])


@tank("tank_rocket_launcher_2")
def _():
    head = rest(pieces("searam", ["Rotate_X"])[1], 3.4)
    return join(moved(head, turn=(-14, 0, 0), to=(0, .9, 0)), cyl((0, .5, 0), .55, 1., "y"), cyl((0, 0, 0), 1., .3, "y"), [box((s * .75, 1.2, 0), (.2, 1.3, .9)) for s in (-1, 1)], sight((1.25, 1.1, .1), .55))


@tank("tank_anti_air_cannon_3")
def _():
    return solid("phalanx", ["Stand"])


@tank("tank_anti_air_cannon_2")
def _():
    return N.raised_gun("type_730", ["M006"], 26, (1., .3))


@tank("tank_super_heavy_four_man_tank_turret")
def _():
    return big_turret()


@tank("lc_heavy_naval_guns", (-42, 20))
def _():
    return rest(solid("naval150"))


@tank("lc_medium_naval_guns")
def _():
    return N.destroyer_gun(1, 6)


@tank("lc_heavy_anti_air_platform", FRONT)
def _():
    one = solid("laser_turret", length=3.)
    return join([one + [s * 1.3, 0, 0] for s in (-1, 1)], box((0, -.15, 0), (5.4, .3, 3)))


@tank("lc_heavy_anti_air_battery")
def _():
    return solid("type_1130")


@tank("lc_light_anti_air_battery", (-60, 12))
def _():
    return solid("phalanx", ["Stand"])


@tank("lc_medium_cannon_turret")
def _():
    return N.deck_gun(2, 4)


@tank("lc_high_velocity_cannon_turret")
def _():
    return big_turret()


@tank("lc_rocket_launcher", (-35, 30))
def _():
    return N.open_cells()


@tank("lc_high_impact_obliterator_cannon")
def _():
    one = rest(pieces("railgun_turret", ["Barrel_"])[1], 5.)
    return join(moved(one, turn=(-16, 0, 0), to=(0, .9, 1.2)), box((0, .9, -.9), (1.9, 1.7, 1.9)), [cyl((s * .55, 2., -.5 - .7 * k), .26, .8, "y", 14) for s in (-1, 1) for k in range(2)], cyl((0, -.1, -.6), 1.5, .35, "y"))


# --- Tank: engines, running gear, the rest ---
@tank("tank_wheeled_suspension", (-50, 24))
def _():
    parts = [box((s * .42, .1, 0), (.16, .34, 7.6)) for s in (-1, 1)] + [box((0, .1, z), (.9, .2, .2)) for z in (-3.6, -2, 0, 2, 3.6)] + [cyl((0, .1, 0), .1, 6.4)]
    for z in (-3, -1, 1, 3):
        parts += [cyl((0, 0, z), .13, 2.6, "x"), N.ball((0, 0, z), .36), tyre((1.45, 0, z), .95), tyre((-1.45, 0, z), .95) * [1, 1, 1]]
        parts += [C.spring(.2, .7, 4, .05) + [s * .75, .05, z] for s in (-1, 1)]
    return join(parts)


@tank("amphibious_drive", (-35, 12))
def _():
    screw = rest(solid("propeller"), 1.75) - [0, .87, 0]
    ring = turned([(-1.1, 1.), (-.9, 1.2), (.7, 1.15), (.8, 1.05), (.8, .97), (-.8, 1.02), (-1.1, 1.)], sides=36)
    one = join(ring, screw + [0, 0, .25], [turned([(z, 1.1), (z, 1.24), (z + .1, 1.24), (z + .1, 1.1)], sides=36) for z in (-.7, .3)], turned([(-2., .5), (-1., .45), (-.2, .3), (-.2, 0)]))
    return join([one + [s * 1.3, 0, 0] for s in (-1, 1)], box((0, .95, -.5), (1.4, .3, .8)), tube([(-.5, 1.1, -.4), (0, 1.5, -.6), (.5, 1.1, -.4)], .1, 8))


@tank("lc_command_center", (-30, 22))
def _():
    one = solid("control_console", length=3.)
    return join(one, [moved(one, .92, turn=(0, -s * 38, 0), to=(s * 2.6, 0, .75)) for s in (-1, 1)])


@tank("lc_helipad", (-30, 28))
def _():
    pad = join(cyl((0, 0, 0), 2.6, .22, "y", 40), turned([(.1, 2.2), (.16, 2.2), (.16, 2.35), (.1, 2.35)], "y", sides=40), [box((s * .5, .14, 0), (.2, .06, 1.6)) for s in (-1, 1)], box((0, .14, 0), (.9, .06, .2)))
    return join(pad, [tube([(np.cos(a) * 2.5, 0, np.sin(a) * 2.5), (np.cos(a) * 3, -.25, np.sin(a) * 3)], .07, 6) for a in np.arange(0, 6.2, .628)], solid("hexacopter", length=3.6) + [0, .75, 0])


@tank("lc_internal_fuel_tanks", (-36, 20))
def _():
    one = solid("pressure_tank") - [0, .5, 0]
    return join([one + [x, 0, 0] for x in (-1.2, 0, 1.2)], frame(4, 2.1, 4.5, .14) + [0, .75, 0])


# --- Engines, guns and equipment ---
def v8(k=1., gearbox=False):
    tri = solid("v8")
    return (tri if gearbox else rest(crop(tri, low=(-9, -9, -.15)))) * k


def turbofan(k=1.):
    return (solid("turbofan") - [0, .8, 0]) * k


def ring_of(one, size, bed=True):
    """One engine, one with its gearbox, two side by side, or three."""
    wide, high, deep = np.ptp(one, axis=(0, 1))
    low = one[..., 1].min()
    if size < 3:
        z = one[..., 2].min()
        return one if size == 1 else join(one, box((0, low + high * .45, z - .35), (wide * .5, high * .7, .8)), cyl((0, low + high * .4, z - 1.1), .22, .9), box((0, low - .1, -.3), (wide * .8, .2, deep + 1.4)))
    parts = [one + [s * wide * .5, 0, 0] for s in (-1, 1)] + [box((0, low - .1, 0), (wide * 2, .2, deep))]
    return join(parts, one + [0, high * .8, -deep * .35]) if size == 4 else join(parts)


def ship_hybrid(size):
    return join(v8(.62) + [0, 0, -1.3], [v8(.62) + [0, 0, -2.8]] if size == 2 else [], N.motor(2.2, 1.05) + [0, 1.05, 1.2], box((0, -.1, -.7 * (size == 2)), (2.6, .2, 5 + 1.5 * (size == 2))))


for size, group in enumerate(("light", "cruiser", "heavy", "carrier"), 1):
    view = (-40, 16) if size < 3 else (-34, 20)
    ship(f"{group}_ship_engine_1", view)(lambda size=size: ring_of(v8(), size) if size != 2 else join(v8(), v8() + [0, 0, -2.4], box((0, -.1, -1.2), (3, .2, 5.6))))
    ship(f"{group}_ship_engine_2", view)(lambda size=size: ring_of(turbofan(), size))
    ship(f"{group}_ship_engine_3", view)(lambda size=size: ship_hybrid(2) if size == 2 else ring_of(ship_hybrid(size), size))


@ship("sub_ship_engine_1")
def _():
    return join(v8(.68) + [0, 0, 1.2], N.batteries() * 1.15 + [0, .55, -1.5], box((0, -.1, 0), (2.4, .2, 5)))


@ship("ship_radar_3", (-30, 16))
def _():
    head = rest(pieces("sentinel", ["Object_24", "Object_22", "Object_15"])[1])
    return join(head, N.panel((0, 2.25, .55), 2.9, 2.7, 6, (-14, 0, 0)))


@ship("ship_fire_control_system_1", (-28, 24))
def _():
    one = solid("terminal", length=2.4)
    return join([moved(one, turn=(0, -a, 0), to=(x, 0, abs(x) * .3)) for x, a in ((-2.3, -24), (0, 0), (2.3, 24))], box((0, -.1, .3), (7, .2, 3)))


def lying(tri):
    """A round with its tail at z = 0 and its axis on y = 0."""
    return tri - [0, (tri[..., 1].min() + tri[..., 1].max()) / 2, tri[..., 2].min()]


def fired(old, name, length, drop, at):
    """The gun of the installed icon, with a modelled round below it."""
    return C.with_round(old(), lying(solid(name, length=length)), (0, -drop, at))


for name, weapon, length, drop, at in (
        ("tank_high_velocity_cannon", lambda: C.gun(6, .19, "double", .55), 2., 1, 2.8), ("tank_high_velocity_cannon_2", lambda: C.gun(7, .21, None, .55, True), 2.5, 1.1, 3),
        ("tank_high_velocity_cannon_3", lambda: C.gun(7.2, .27, None, .62, True, 1.1), 3.1, 1.4, 2.8), ("lc_heavy_high_velocity_cannons", lambda: C.gun(7, .33, "double", .5, True, 1.1), 3.2, 1.7, 2.6)):
    tank(name, SIDE)(partial(fired, weapon, "apfsds", length, drop, at))
tank("tank_heavy_cannon_2", SIDE)(partial(fired, lambda: C.gun(5.2, .33, None, .62, breech=1.1), "spike", 2.7, 1.65, 1.8))
tank("tank_heavy_cannon_3", SIDE)(partial(fired, lambda: C.gun(4.4, .42, None, .6, breech=1.05), "spike", 3.1, 2, 1.1))


@tank("squeezebore_adaptor", SIDE)
def _():
    return C.aimed(lying(solid("apfsds")), 10)


def browning():
    return rest(solid("m2", ["lambert4SG"]))


@tank("tank_heavy_machine_gun", SIDE)
def _():
    return C.aimed(browning(), 6)


@tank("secondary_turret_hmg")
def _():
    return join(C.pedestal(.8, 1.), browning() + [0, .75, .5], sight((-.85, .8, .2), .8), box((-.4, .95, 0), (.9, .3, .5)))


@tank("additional_machine_guns", (-55, 14))
def _():
    return join([browning() + [x, 0, z] for x, z in ((-.8, .3), (.8, -.3))], box((0, .1, 0), (2.4, .3, .8)), cyl((0, -.3, 0), .3, .6, "y"), cyl((0, -.6, 0), .9, .2, "y"))


@tank("tank_auto_cannon", SIDE)
def _():
    return C.aimed(solid("gatling"), 8)


def big_howitzer(ring):
    tri = solid("m1_howitzer") if ring else pieces("m1_howitzer", ["SM_"])[1]
    middle = tri.mean(1)
    tri = tri[(middle[:, 2] > -.72) & ~((middle[:, 1] > .85) & (middle[:, 2] < -.1)) & (ring | (middle[:, 1] > .32))]
    return rest(tri[tri[..., 1].max(1) < 1.13])


@tank("tank_heavy_howitzer")
def _():
    return join(big_howitzer(False), cyl((0, -.1, -.7), .9, .3, "y"))


tank("lc_super_heavy_howitzer", (-44, 18))(partial(big_howitzer, True))


@tank("tank_gasoline_engine", FRONT)
def _():
    return v8()


@tank("tank_diesel_engine", (-40, 16))
def _():
    return join(v8(), v8() + [0, 0, -2.3], solid("turbo", length=1.7) + [-1.5, .9, 1.3])


@tank("tank_petrol_electric_engine")
def _():
    return ship_hybrid(0)


@tank("tank_gas_turbine_engine")
def _():
    return turbofan()


@tank("lc_radio_2", FRONT)
def _():
    return join(C.rack(1, 3.8, .85, 2.2), rest(crop(solid("satcom"), low=(-9, 1.1, -9)), 3.) + [0, .85, 0])


@tank("lc_stabilizers", (-34, 14))
def _():
    return join(solid("gyro"), turned([(-.25, 0), (-.25, .62), (.25, .62), (.25, 0)], "y", (0, 2.2, 0)), cyl((0, 2.2, 0), .08, 2., "y"))


@tank("armor_skirts", FRONT)
def _():
    brick = moved(solid("kontakt"), turn=(90, 0, 0)) * [.235, .4, .5]
    brick = brick - [0, (brick[..., 1].min() + brick[..., 1].max()) / 2, brick[..., 2].min()]
    return C.leaning(join(box((0, 0, 0), (4.3, 2.6, .16)), [brick + [-1.5 + i, -.82 + .82 * j, .08] for i in range(4) for j in range(3)]))


@tank("lc_wet_ammunition_storage", (-30, 18))
def _():
    return solid("vault")


@tank("tank_bogie_suspension", (-60, 14))
def _():
    return solid("bogie")
