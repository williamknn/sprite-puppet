"""
Dürer's rhinoceros (1515) gets up and walks: its pieces, its bones and its moves. The numbers are points of drawing.webp.
"""
from pathlib import Path

import puppet as P

DRAWING = Path(__file__).with_name("drawing.webp")
TALL = 208  # its height in the game, in pixels
GROUND = (840, 1248)  # the point that stands on its place in the world: the middle of the body, at the soles
SPEED = {"walk": 105, "run": 330}  # pixels of the game in a second
STRIDE = {"walk": 560, "run": 1180}  # points of the drawing that it goes in a cycle

PAPER, HATCH = (244, 231, 211), (62, 50, 46)

# What is under the plates: the four legs. They go behind the body, so the edge of the plates is where they are cut
UNDER = [(460, 1340), (460, 1000), (580, 960), (585, 950), (590, 938), (591, 925), (597, 903), (603, 887), (606, 865), (607, 840), (606, 822), (620, 832), (630, 842), (640, 855), (645, 862), (650, 876), (662, 875), (672, 879), (680, 881),
         (734, 881), (780, 888), (818, 899), (849, 911), (859, 908), (864, 886), (880, 892), (900, 904), (920, 910), (980, 916), (1040, 918), (1080, 916), (1110, 907), (1125, 909), (1135, 904), (1150, 883), (1175, 870), (1192, 857), (1210, 842),
         (1227, 825), (1238, 811), (1240, 820), (1239, 845), (1241, 865), (1246, 880), (1252, 892), (1260, 899), (1263, 922), (1270, 940), (1280, 956), (1292, 967), (1307, 980), (1315, 990), (1319, 1007), (1322, 1024), (1327, 1030), (1332, 1029),
         (1350, 1020), (1366, 1011), (1393, 1000), (1424, 985), (1450, 971), (1477, 956), (1493, 940), (1503, 928), (1509, 912), (1513, 898), (1517, 884), (1519, 867), (1520, 850), (1516, 825), (1523, 803), (1534, 784), (1550, 770), (1564, 745),
         (1600, 740), (1660, 740), (1660, 1340)]
FLAP = [(490, 825), (512, 797), (520, 796), (530, 805), (540, 809), (548, 805), (555, 790), (561, 773), (568, 763), (580, 768), (592, 785), (600, 805), (606, 822), (607, 840), (606, 865), (603, 887), (597, 903), (591, 925), (589, 940), (581, 952),
        (571, 956), (553, 946), (530, 928), (513, 906), (502, 880), (497, 856)]
NEAR_FRONT = [(676, 870), (858, 870), (861, 912), (866, 960), (870, 1150), (880, 1190), (850, 1260), (650, 1262), (660, 1200), (675, 1170), (681, 1158), (683, 1147), (702, 1136), (722, 1133), (737, 1130), (740, 1120), (741, 1100), (741, 1080), (741, 1040),
              (735, 1028), (727, 1010), (720, 1005), (711, 980), (706, 966), (700, 960), (695, 940), (692, 920), (688, 902)]
FAR_FRONT = [(560, 800), (680, 860), (685, 902), (689, 920), (692, 940), (697, 960), (703, 966), (708, 980), (718, 1005), (725, 1010), (734, 1028), (740, 1040), (740, 1062), (728, 1080), (712, 1090), (704, 1108), (708, 1128), (702, 1136),
             (683, 1147), (681, 1158), (675, 1170), (670, 1180), (500, 1200), (500, 1050)]
FAR_HIND = [(1110, 780), (1330, 780), (1330, 1010), (1290, 1070), (1260, 1130), (1250, 1160), (1200, 1200), (1020, 1200), (1020, 1060), (1120, 1040)]
NEAR_HIND = [(1366, 1000), (1540, 900), (1540, 1100), (1530, 1262), (1300, 1262), (1300, 1160), (1380, 1130), (1400, 1090)]
TAIL = [(1512, 830), (1523, 803), (1534, 784), (1550, 770), (1564, 745), (1600, 740), (1600, 1080), (1540, 1080), (1532, 960), (1515, 935)]


def make():
    raw = P.load(DRAWING)
    under = P.shape(raw.shape, UNDER)[..., None]
    size = raw.shape

    def limb(outline, *patches):
        """A leg as it is drawn, and what the plates hide of it: the same skin, taken from a place of the leg that is seen."""
        piece = P.cut(raw * under, outline)
        for points, away in patches:
            P.clone(piece, points, away)
        return piece

    near_front = limb(NEAR_FRONT, ([(676, 884), (676, 800), (856, 800), (860, 912), (816, 902), (734, 884)], (0, 95)))
    far_front = limb(FAR_FRONT, ([(590, 905), (604, 780), (690, 780), (690, 900), (652, 880)], (0, 100)), ([(676, 860), (738, 860), (748, 1080), (700, 1100), (690, 960)], (-62, 14)))
    far_hind = limb(FAR_HIND, ([(1240, 800), (1330, 880), (1352, 1000), (1322, 1040), (1300, 980), (1262, 930)], (-84, 66)), ([(1128, 912), (1150, 800), (1260, 780), (1270, 940)], (36, 84)))
    near_hind = limb(NEAR_HIND, ([(1368, 1014), (1354, 960), (1346, 900), (1350, 840), (1440, 830), (1450, 985)], (40, 74)), ([(1430, 990), (1430, 850), (1524, 800), (1520, 870), (1500, 940)], (-6, 96)))
    for piece, edge in ((near_front, [(679, 800), (682, 880), (690, 925), (699, 962), (712, 992), (727, 1016), (738, 1040)]), (far_front, [(740, 862), (746, 940), (748, 1010), (742, 1060), (722, 1086)]),
                        (near_hind, [(1350, 840), (1346, 900), (1354, 960), (1368, 1014)]), (near_hind, [(1524, 800), (1522, 870), (1508, 930)])):
        P.ink(piece, edge, (3, 5, 4), color=HATCH)  # the edge that the drawing hid gets its line
    tail = P.cut(raw * under, TAIL)
    P.clone(tail, [(1500, 860), (1512, 760), (1560, 730), (1572, 760), (1530, 800), (1522, 840)], (26, 24))
    flap = P.cut(raw, FLAP)
    P.clone(flap, [(486, 830), (505, 770), (570, 740), (604, 790), (604, 812), (580, 772), (540, 812), (500, 812)], (6, 44))
    groin, breast = P.cut(far_hind, [(1120, 900), (1128, 790), (1270, 790), (1345, 985), (1318, 1002), (1270, 978), (1200, 950), (1140, 928)], 2), P.cut(far_front, [(596, 800), (704, 800), (700, 872), (678, 890), (650, 893), (622, 880), (606, 860)], 2)

    body = raw * (1 - under)
    P.erase(body, FLAP)

    blink = P.cut(raw * 0, UNDER)
    P.paint(blink, [(262, 812), (270, 798), (286, 792), (302, 797), (310, 808), (304, 822), (288, 829), (270, 825)], PAPER, 1.5)
    for low in (0, 8, 16):
        P.ink(blink, [(266 + low / 2, 806 + low), (286, 802 + low), (306 - low / 2, 808 + low)], (2, 3, 2))
    P.ink(blink, [(262, 814), (274, 825), (290, 828), (308, 818)], (4, 6, 4))

    bones = {
        "root": (None, (840, 1248)),
        "body": ("root", (860, 640)),
        "chest": ("body", (780, 640)),
        "hips": ("body", (1300, 640)),
        "neck": ("chest", (580, 640)),
        "head": ("neck", (440, 660)),
        "ears": ("head", (312, 548)),
        "flap": ("neck", (570, 780)),
        "shoulder": ("chest", (772, 640)),
        "haunch": ("hips", (1420, 640)),
        "tail": ("hips", (1548, 775)),
        "tip": ("tail", (1542, 880)),
    }
    near = {"front": P.Leg("near_front", "chest", [(772, 720), (778, 1020), (782, 1172)], -1), "hind": P.Leg("near_hind", "hips", [(1420, 720), (1484, 1010), (1452, 1172)], 1)}
    far = {"front": P.Leg("far_front", "chest", [(716, 720), (682, 985), (664, 1112)], -1), "hind": P.Leg("far_hind", "hips", [(1330, 720), (1262, 985), (1205, 1118)], 1)}
    legs = [far["hind"], far["front"], near["hind"], near["front"]]

    def torso(x, y):
        """The folds of the neck bend little by little, and the plates of the back almost do not."""
        along = (x - 370) * 0.954 - (y - 470) * 0.30  # 0 behind the ears and the cheek, and growing to the shoulder
        head, neck = 1 - P.smooth(-10, 90, along), 1 - P.smooth(70, 190, along)
        neck = neck * (1 - head)
        ears = head * P.smooth(0.15, 1.0, ((x - 312) * -0.29 + (y - 548) * -0.957) / 130) * (1 - P.smooth(345, 372, x))
        hips = P.smooth(880, 1200, x)
        rest, low = 1 - head - neck, P.smooth(620, 880, y)
        shoulder, haunch = rest * low * P.smooth(620, 700, x) * (1 - P.smooth(840, 930, x)), rest * low * P.smooth(1200, 1290, x)  # the plates over a leg go along with it
        return {"head": head - ears, "ears": ears, "neck": neck, "shoulder": shoulder, "haunch": haunch, "chest": (rest - shoulder - haunch) * (1 - hips), "hips": (rest - shoulder - haunch) * hips}

    layers = [
        P.Layer("far_hind", far_hind, 14, far["hind"].skin(780, 860)),
        P.Layer("far_front", far_front, 14, far["front"].skin(780, 860)),
        P.Layer("groin", groin, 20, P.only("hips")),
        P.Layer("breast", breast, 20, P.only("chest")),
        P.Layer("tail", tail, 12, lambda x, y: {"tail": 1 - P.smooth(830, 940, y), "tip": P.smooth(830, 940, y)}),
        P.Layer("near_hind", near_hind, 14, near["hind"].skin(860, 930)),
        P.Layer("near_front", near_front, 14, near["front"].skin(800, 870)),
        P.Layer("flap", flap, 16, P.only("flap")),
        P.Layer("body", body, 22, torso),
        P.Layer("blink", blink, 16, torso),
    ]
    return P.Puppet(bones, legs, layers)



# How it moves. Each foot: where it stands in the drawing, and the middle of its step

PLATES = {"near_front": "shoulder", "near_hind": "haunch"}
STAND = {"near_front": (782, 1172), "far_front": (664, 1112), "near_hind": (1452, 1172), "far_hind": (1205, 1118)}


def feet(t, clip, stance, plan, reach, **how):
    """All four on their steps. plan: leg -> (when it lands, middle, lift). reach: how much of the step the shoulder and the hip do."""
    pose = {}
    for leg, (phase, middle, lift) in plan.items():
        x, y, foot = P.step(t, phase, stance, STRIDE[clip] * stance / 2, lift, middle, STAND[leg][1], **how)
        pose[leg] = (x, y, foot, (x - middle) * reach)
        if leg in PLATES:
            pose[PLATES[leg]] = ((middle - x) * 0.04,)
    return pose


def walk(t):
    """Heavy: one foot at a time, and at least two of them always on the ground."""
    plan = {"near_hind": (0.0, 1395, 50), "near_front": (0.25, 768, 66), "far_hind": (0.5, 1300, 46), "far_front": (0.75, 708, 62)}
    return {
        "body": (0.7 * P.wave(t, 0.12, 2), 0, 16 + 9 * P.wave(t, 0.30, 2)), "chest": (0.8 * P.wave(t, 0.36, 2),), "hips": (-0.8 * P.wave(t, 0.10, 2),),
        "neck": (-1.0 + 2.0 * P.wave(t, 0.40, 2),), "head": (-1.0 + 2.2 * P.wave(t, 0.47, 2),), "ears": (6 * P.wave(t, 0.60, 2),), "flap": (4 * P.wave(t, 0.55, 2),),
        "tail": (7 * P.wave(t, 0.2),), "tip": (10 * P.wave(t, 0.34),),
        **feet(t, "walk", 0.64, plan, 0.28, fold=30, swing=0.6),
    }


def run(t):
    """A gallop: the hind feet, the front ones, and an instant in the air."""
    plan = {"near_hind": (0.0, 1385, 90), "far_hind": (0.10, 1292, 84), "near_front": (0.42, 760, 122), "far_front": (0.53, 700, 114)}
    return {
        "body": (3.4 * P.wave(t, 0.10), 0, 14 + 34 * P.wave(t, 0.38)), "chest": (2.4 * P.wave(t, 0.20),), "hips": (-3.2 * P.wave(t, 0.98),),
        "neck": (-3 + 4.5 * P.wave(t, 0.62),), "head": (-2 + 5.0 * P.wave(t, 0.70),), "ears": (12 + 9 * P.wave(t, 0.9),), "flap": (10 * P.wave(t, 0.86),),
        "tail": (-24 + 10 * P.wave(t, 0.30),), "tip": (-20 + 16 * P.wave(t, 0.45),),
        **feet(t, "run", 0.33, plan, 0.36, fold=44, swing=0.6),
    }


def idle(t):
    """Breathes, moves the tail, and the ears once."""
    breath = 0.5 - 0.5 * P.wave(t)
    return {
        "chest": (0.3 * breath, 0, -4 * breath, 1, 1 + 0.010 * breath), "hips": (0, 0, 0, 1, 1 + 0.005 * breath), "neck": (0.9 * breath,), "head": (-1.4 * breath,),
        "ears": (-14 * P.bump(t, 0.30, 0.55),), "flap": (2.2 * P.wave(t, 0.62) - 2.2 * P.wave(0, 0.62),), "tail": (7 * P.wave(t, 0.25),), "tip": (9 * P.wave(t, 0.40) - 9 * P.wave(0, 0.40),),
    }


# The horn: a slow warning, a very fast change, a hit that is held, and a soft way back
BACK = dict(body=(-1.0, 34, 20), chest=(-1.5,), neck=(-5, 0, 6), head=(-8,), ears=(12,), flap=(-5,), tail=(-18,), tip=(-12,))
LOADED = dict(body=(-3.2, 62, 44), chest=(-3.5, 6, 18), neck=(-10, 6, 16), head=(-14,), ears=(20,), flap=(-10,), tail=(-42,), tip=(-26,), hips=(2, 0, 6))
SCRAPE = {**LOADED, "near_front": (716, 1106, -26, -24), "head": (-11,)}
DIG = {**LOADED, "near_front": (850, 1162, -12, 16), "head": (-16,), "body": (-3.8, 68, 50)}
SMEAR = dict(body=(-0.6, -92, 32, 1.08, 0.95), chest=(-2, -34, 8), neck=(-8, -26, 12), head=(-10, -10, 6), ears=(26,), flap=(20,), tail=(-52,), tip=(-30,),
             near_front=(606, 1112, -28, -50), far_front=(520, 1036, -36, -40), near_hind=(1500, 1172, 0, 24), far_hind=(1330, 1118, 0, 24))
HIT = dict(body=(5.6, -122, -14, 1.03, 0.98), chest=(3.5, -20, -14), neck=(9, -10, -12), head=(15, -8, -12), ears=(-18,), flap=(26,), tail=(-40,), tip=(22,),
           near_front=(640, 1040, -46, -40), far_front=(560, 966, -56, -30), near_hind=(1510, 1172, 0, 20), far_hind=(1346, 1118, -6, 20))
OVER = dict(body=(6.8, -110, -16), chest=(4, -12, -14), neck=(12, -8, -12), head=(20, -6, -12), ears=(-24,), flap=(12,), tail=(-22,), tip=(28,),
            near_front=(660, 1016, -54, -34), far_front=(580, 946, -62, -24), near_hind=(1496, 1172, 0, 18), far_hind=(1330, 1118, 0, 18))
LAND = dict(body=(-2.0, -50, 40), chest=(-2, 0, 12), neck=(-4,), head=(-7,), ears=(16,), flap=(-14,), tail=(9,), tip=(15,), near_front=(716, 1172, 0, -14), far_front=(610, 1112, 0, -10))
SETTLE = dict(body=(0.5, -12, 12), neck=(2,), head=(3,), ears=(-8,), flap=(6,), tail=(-6,), tip=(-10,))

HURT = dict(body=(2.4, 46, 18, 0.98, 1.01), chest=(3,), neck=(7, 10, -8), head=(11,), ears=(-20,), flap=(-16,), tail=(-28,), tip=(-18,), near_front=(766, 1150, -14, 0))
KNEEL = dict(body=(-6.5, -10, 120), chest=(-4, 0, 36), neck=(-3, 0, 8), head=(-3,), ears=(14,), flap=(8,), tail=(-16,), near_front=(930, 1180, -76, 0), far_front=(840, 1120, -80, 0))
SINK = dict(body=(-3.5, -16, 226), chest=(-1.5, 0, 22), neck=(-4, 0, 10), head=(-5,), ears=(-10,), flap=(-8,), tail=(-24,), tip=(-14,),
            near_front=(1000, 1190, -88, 0), far_front=(930, 1130, -88, 0), near_hind=(1300, 1190, -10, 0), far_hind=(1120, 1130, -10, 0))
DOWN = dict(body=(0, -14, 292), chest=(0, 0, 8), neck=(-1, 0, 4), head=(-2, 0, 4), ears=(-16,), tail=(16,), tip=(12,),
            near_front=(470, 1226, 16, 0), far_front=(420, 1166, 16, 0), near_hind=(1130, 1222, 70, 0), far_hind=(1010, 1166, 70, 0))

FEET = {leg: (*where, 0.0, 0.0) for leg, where in STAND.items()}
CLIPS = {
    "idle": [idle(i / 12) for i in range(12)],
    "walk": [walk(i / 16) for i in range(16)],
    "run": [run(i / 12) for i in range(12)],
    "attack": [BACK, P.between([BACK, LOADED], 0.6, FEET), LOADED, SCRAPE, DIG, SMEAR, HIT, OVER, LAND, SETTLE],
    "hurt": [HURT, P.between([HURT, {}], 0.55, FEET)],
    "fall": [HURT, P.between([HURT, KNEEL], 0.6, FEET), KNEEL, SINK, DOWN],
}
TIMES = {"idle": 0.20, "attack": [0.09, 0.08, 0.10, 0.10, 0.10, 0.04, 0.15, 0.07, 0.09, 0.11], "hurt": [0.10, 0.10], "fall": [0.09, 0.10, 0.13, 0.14, 0.20]}  # seconds of each drawing
BLINKS = {("idle", 8), ("hurt", 0), ("fall", 0), ("fall", 3), ("fall", 4)}  # with the eye shut
