"""
A creature with four legs, seen from the side and looking to the left. Copy it beside your drawing, and change every number.
The numbers are points of the drawing, read with the ruler command.
"""
from pathlib import Path

import puppet as P

DRAWING = Path(__file__).with_name("drawing.png")
TALL = 96  # its height in the game, in pixels
GROUND = (500, 640)  # the point that stands on its place in the world: the middle of the body, at the soles
SPEED = {"walk": 60, "run": 190}  # pixels of the game in a second
STRIDE = {"walk": 300, "run": 640}  # points of the drawing that it goes in a cycle

SKIN = (176, 128, 92)
FRONT = [(262, 330), (352, 330), (340, 470), (332, 560), (330, 612), (342, 640), (262, 640), (276, 612), (276, 560), (270, 470)]
HIND = [(650, 320), (770, 320), (768, 440), (745, 500), (740, 612), (752, 640), (672, 640), (686, 612), (690, 500), (660, 440)]
UNDER = [(180, 700), (180, 420), (232, 384), (300, 432), (500, 441), (700, 428), (778, 392), (860, 420), (860, 700)]  # below the belly, where only legs are
TORSO = [(200, 260), (300, 200), (500, 190), (700, 200), (780, 260), (790, 360), (740, 420), (500, 440), (300, 430), (220, 370)]


def make():
    raw = P.load(DRAWING)
    front, hind = P.cut(raw, FRONT), P.cut(raw, HIND)

    # The body without the legs, and with what they hid painted
    body = raw.copy()
    P.erase(body, UNDER)
    inside = P.shape(body.shape, TORSO, 0.6)
    for leg in (FRONT, HIND):
        P.paint(body, leg, SKIN, only=inside)

    bones = {  # name: (what holds it, where it turns)
        "root": (None, (500, 640)),
        "body": ("root", (500, 330)),
        "chest": ("body", (420, 330)),
        "hips": ("body", (600, 330)),
        "neck": ("chest", (240, 280)),
        "head": ("neck", (190, 260)),
    }
    near_front = P.Leg("near_front", "chest", [(308, 350), (304, 500), (303, 616)], bends=-1)
    near_hind = P.Leg("near_hind", "hips", [(706, 340), (722, 490), (713, 616)], bends=1)
    far_front, far_hind = near_front.twin("far_front", (-30, -16)), near_hind.twin("far_hind", (-34, -16))

    def torso(x, y):
        """Which bone holds each point of the body. The sum is always 1, and it changes little by little, so that the skin has no seam."""
        head = 1 - P.smooth(170, 235, x)
        neck = (1 - P.smooth(220, 320, x)) * (1 - head)
        hips = P.smooth(420, 620, x) * (1 - head - neck)
        return {"head": head, "neck": neck, "hips": hips, "chest": 1 - head - neck - hips}

    dark = (0.62, 0.58, 0.60)
    layers = [  # from the back to the front
        P.Layer("far_hind", hind, 12, far_hind.skin(340, 440), dark),
        P.Layer("far_front", front, 12, far_front.skin(340, 440), dark),
        P.Layer("body", body, 18, torso),
        P.Layer("near_hind", hind, 12, near_hind.skin(340, 440)),
        P.Layer("near_front", front, 12, near_front.skin(340, 440)),
    ]
    return P.Puppet(bones, [far_hind, far_front, near_hind, near_front], layers)


# How it moves. The far legs take the places of the near ones, and the twin adds its own distance

FRONT_FOOT, HIND_FOOT = (308, 616), (712, 616)  # the middle of the step, and the ankle on the ground


def feet(t, clip, stance, landing, lift, reach, **how):
    """landing: when each foot lands, in the order near hind, near front, far hind, far front."""
    pose = {}
    for name, phase in zip(("near_hind", "near_front", "far_hind", "far_front"), landing):
        middle, ground = HIND_FOOT if name.endswith("hind") else FRONT_FOOT
        x, y, foot = P.step(t, phase, stance, STRIDE[clip] * stance / 2, lift, middle, ground, **how)
        pose[name] = (x, y, foot, (x - middle) * reach)
    return pose


def walk(t):
    return {
        "body": (0.6 * P.wave(t, 0.10, 2), 0, 8 + 4 * P.wave(t, 0.30, 2)), "neck": (1.6 * P.wave(t, 0.38, 2),), "head": (1.8 * P.wave(t, 0.46, 2),),
        **feet(t, "walk", 0.62, (0.0, 0.25, 0.5, 0.75), 34, 0.2, fold=34),
    }


def run(t):
    return {
        "body": (3.2 * P.wave(t, 0.10), 0, 8 + 16 * P.wave(t, 0.38)), "neck": (4 * P.wave(t, 0.62),), "head": (4 * P.wave(t, 0.70),),
        **feet(t, "run", 0.30, (0.0, 0.42, 0.09, 0.52), 60, 0.3, fold=50),
    }


def idle(t):
    breath = 0.5 - 0.5 * P.wave(t)
    return {"chest": (0, 0, -2 * breath, 1, 1 + 0.012 * breath), "neck": (0.8 * breath,), "head": (-1.2 * breath,)}


CLIPS = {
    "idle": [idle(i / 10) for i in range(10)],
    "walk": [walk(i / 16) for i in range(16)],
    "run": [run(i / 12) for i in range(12)],
}
TIMES = {"idle": 0.18}  # seconds of each drawing, one number or a list. The walk and the run go by the distance
BLINKS = set()  # (clip, number) of the drawings with the eye shut, when there is a layer named "blink"
