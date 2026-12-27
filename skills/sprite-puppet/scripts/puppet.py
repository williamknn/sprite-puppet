"""
One drawing of a creature becomes a puppet: bones, a skin that bends without seams, and feet that stay where they step.

Everything is in points of the drawing, with y down. The creature looks to the left, so forward is -x.
An angle grows clockwise: a head that turns by +10 goes up.
Images are RGBA from 0 to 1, with the color already multiplied by the alpha.
"""
import math
from pathlib import Path

import cv2
import numpy as np

INK = (24, 18, 15)


# The drawing

def load(path):
    """Any picture. One without transparency comes whole: see lift() and cut()."""
    raw = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)  # imread does not open a path with accents on Windows
    if raw is None:
        raise SystemExit(f"{path} is not a picture")
    if raw.ndim == 2:
        raw = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGR)
    raw = cv2.cvtColor(raw, cv2.COLOR_BGRA2RGBA if raw.shape[2] == 4 else cv2.COLOR_BGR2RGBA).astype(np.float32) / 255
    raw[..., :3] *= raw[..., 3:4]
    return raw


def save(path, image):
    alpha = np.clip(image[..., 3:4], 0, 1)
    color = np.where(alpha > 0.002, image[..., :3] / np.maximum(alpha, 0.002), 0)
    plain = (np.clip(np.dstack([color, alpha]), 0, 1) * 255 + 0.5).astype(np.uint8)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(".png", cv2.cvtColor(plain, cv2.COLOR_RGBA2BGRA))[1].tofile(str(path))


def lift(image, holes=(), near=0.12):
    """Takes the figure off a plain background, flooded from the four corners. holes: points of background closed inside the figure."""
    rgb = (image[..., :3] * 255).round().astype(np.uint8).copy()
    tall, wide = rgb.shape[:2]
    flood = np.zeros((tall + 2, wide + 2), np.uint8)
    for seed in [(1, 1), (wide - 2, 1), (1, tall - 2), (wide - 2, tall - 2), *holes]:
        cv2.floodFill(rgb, flood, seed, 0, (near * 255,) * 3, (near * 255,) * 3, 4 | cv2.FLOODFILL_FIXED_RANGE | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
    ground = flood[1:-1, 1:-1] > 0
    color = image[..., :3]
    back = np.median(color[ground], axis=0)
    edge = cv2.dilate(ground.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~ground
    away = np.linalg.norm(color - back, axis=2)
    alpha = np.where(ground, 0, np.where(edge, np.clip(away / max(0.2, float(np.percentile(away[edge], 80))), 0, 1), 1)).astype(np.float32)
    own = np.clip((color - (1 - alpha[..., None]) * back) / np.maximum(alpha[..., None], 0.05), 0, 1)  # without the light of the background
    return np.dstack([np.where(edge[..., None], own, color) * alpha[..., None], alpha]).astype(np.float32)


def curve(points, steps=12):
    """A smooth line that goes by every point."""
    points = np.array(points, np.float64)
    whole = np.vstack([points[0] * 2 - points[1], points, points[-1] * 2 - points[-2]])
    line = []
    for a, b, c, d in zip(whole, whole[1:], whole[2:], whole[3:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            line.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(line + [points[-1]])


def shape(size, points, soft=0.0):
    """A mask from 0 to 1 of a polygon."""
    mask = np.zeros(size[:2], np.uint8)
    cv2.fillPoly(mask, [np.round(np.array(points, np.float64) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    mask = mask.astype(np.float32) / 255
    return cv2.GaussianBlur(mask, (0, 0), soft) if soft else mask


def cut(image, points, soft=0.6):
    return image * shape(image.shape, points, soft)[..., None]


def erase(image, points, soft=0.6):
    image *= (1 - shape(image.shape, points, soft))[..., None]


def lay(under, over):
    return under * (1 - over[..., 3:4]) + over


def paint(image, points, color, soft=0.8, only=None):
    """Fills a polygon, to put back what a leg or an ear hid. color: red, green and blue from 0 to 255. only: a mask that it does not leave."""
    mask = shape(image.shape, points, soft)[..., None]
    if only is not None:
        mask = mask * only[..., None]
    image *= 1 - mask
    image += mask * np.array([*np.array(color) / 255, 1], np.float32)


def clone(image, points, away, soft=1.0):
    """Fills a polygon under what is already there with the drawing of another place, for a skin with a texture. away: where that place is, seen from the polygon."""
    moved = cv2.warpAffine(image, np.array([[1, 0, -away[0]], [0, 1, -away[1]]], np.float32), image.shape[1::-1])
    image[:] = lay(moved * shape(image.shape, points, soft)[..., None], image)


def ink(image, points, wide, ends=(0.35, 0.35), color=INK, only=None):
    """A smooth line by some points. wide: one number, or one for each point. ends: how much of the width is left where it begins and ends."""
    line = curve(points)
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-6)
    side = np.stack([-way[:, 1], way[:, 0]], axis=1)
    share = np.linspace(0, 1, len(line))
    wide = np.interp(share, np.linspace(0, 1, max(2, np.size(wide))), np.broadcast_to(wide, max(2, np.size(wide))))
    half = (wide / 2 * np.minimum(1, np.minimum(ends[0] + share * 5, ends[1] + (1 - share) * 5)))[:, None]
    fan = np.radians(np.linspace(90, -90, 9))[:, None]
    last, first = (line[i] + half[i] * (np.sin(fan) * side[i] + sign * np.cos(fan) * way[i]) for i, sign in ((-1, 1), (0, -1)))
    paint(image, np.vstack([line + side * half, last, (line - side * half)[::-1], first[::-1]]), color, 0.5, only)


def bare(image, wide):
    """The figure without the line that goes all around it. Give the same width to Puppet(outline=...), which draws it again after each pose."""
    inside = cv2.distanceTransform((image[..., 3] > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    return image * np.clip(inside - wide + 0.5, 0, 1)[..., None]


# The bones

def smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0.0, 1.0)
    return share * share * (3 - 2 * share)


def turned(pivot, angle, move=(0, 0), size=(1, 1)):
    """Turns by an angle and stretches around a point, and then moves."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    out = np.eye(3)
    out[:2, :2] = [[c * size[0], -s * size[1]], [s * size[0], c * size[1]]]
    out[:2, 2] = np.array(pivot) - out[:2, :2] @ pivot + move
    return out


def at(matrix, point):
    return matrix[:2, :2] @ point + matrix[:2, 2]


def angle_of(way):
    return math.degrees(math.atan2(way[1], way[0]))


def spun(angle, way):
    return turned((0, 0), angle)[:2, :2] @ way


def stiff(matrix, pivot):
    """The same place and the same turn, without the stretch."""
    u, _, v = np.linalg.svd(matrix[:2, :2])
    out = np.eye(3)
    out[:2, :2] = u @ v
    out[:2, 2] = at(matrix, pivot) - out[:2, :2] @ pivot
    return out


class Leg:
    """
    Bones that reach for a place, and a foot. joints: where they are in the drawing, from the top down.
    Three (shoulder, knee, ankle) make two bones, and bends says to where the knee goes: -1 forward, 1 back.
    Four (hip, stifle, hock, ankle) make the hind leg of an animal that walks on its toes: the first and the last bone turn together, so it folds in a Z.
    """
    PIECES = {3: ("_up", "_low", "_foot"), 4: ("_up", "_mid", "_low", "_foot")}

    def __init__(self, name, body, joints, bends=1, shift=(0, 0)):
        self.name, self.body, self.bends, self.shift = name, body, bends, np.array(shift, np.float64)
        self.joints = [np.array(one, np.float64) for one in joints]
        self.pieces = [name + piece for piece in self.PIECES[len(joints)]]
        self.error = 0.0  # how far the ankle stayed from its place the last time

    def twin(self, name, shift):
        """The leg of the far side, when the same drawing serves for both. Its places are given as if it were the near one."""
        return Leg(name, self.body, self.joints, self.bends, shift)

    def solve(self, body, x, y, foot=0.0, reach=0.0):
        """The matrix of each piece, with the ankle at x, y. foot: the angle of the foot. reach: how much the shoulder or the hip goes along."""
        joints = self.joints
        top, goal = at(body, joints[0]) + self.shift + (reach, 0), np.array((x, y), np.float64) + self.shift
        away = goal - top
        far = max(np.linalg.norm(away), 1e-6)
        way = away / far
        bones = [b - a for a, b in zip(joints, joints[1:])]
        one, two = (np.linalg.norm(bones[0]), np.linalg.norm(bones[1])) if len(bones) == 2 else (np.linalg.norm(bones[0] + bones[2]), np.linalg.norm(bones[1]))
        straight = max(0.998, min(np.linalg.norm(joints[-1] - joints[0]) / (one + two), 0.99999))  # never bends more than it was drawn
        long = min(max(1.0, far / ((one + two) * straight)), 1.06)  # a leg that is almost there gives a little
        one, two = one * long, two * long
        self.error = max(0.0, far - one - two, abs(one - two) - far)
        far = min(max(far, abs(one - two) * 1.001 + 1e-6), (one + two) * straight)
        open_ = math.degrees(math.acos(np.clip((one * one + far * far - two * two) / (2 * one * far), -1, 1)))
        if len(bones) == 2:
            first = angle_of(way) + open_ * -self.bends - angle_of(bones[0])
            second = angle_of(way * far - spun(first, bones[0]) * long) - angle_of(bones[1])
            turns = [first, second]
        else:
            first = angle_of(way) + open_ - angle_of(bones[0] + bones[2])
            second = angle_of(way * far - spun(first, bones[0] + bones[2]) * long) - angle_of(bones[1])
            turns = [first, second, first]
        out, now, before = {}, top, None
        for name, was, bone, turn in zip(self.pieces, joints, bones, turns):
            c, s = bone / np.linalg.norm(bone)
            along = np.array([[c, -s], [s, c]])
            out[name] = np.eye(3)
            out[name][:2, :2] = turned((0, 0), turn)[:2, :2] @ along @ np.diag([long, 1.0]) @ along.T  # stretches only along the bone
            out[name][:2, 2] = now - out[name][:2, :2] @ was
            self._joint(out, name, was, now, before, turn)
            now, before = now + spun(turn, bone) * long, turn
        out[self.pieces[-1]] = turned(joints[-1], foot, now - joints[-1])
        self._joint(out, self.pieces[-1], joints[-1], now, before, foot)
        return out

    @staticmethod
    def _joint(out, name, was, now, before, after):
        """Each joint has a bone of its own that turns half of it, so that a folded knee keeps its volume."""
        if before is not None:
            out[name + "_joint"] = turned(was, before + ((after - before + 180) % 360 - 180) / 2, now - was)

    def skin(self, low, high, toe=None, soft=None):
        """The weights of its Layer. Above y = low it goes with the body, and from y = high on it is all of the leg. toe: a point beyond the ankle. soft: half of the skin that bends at a joint."""
        marks = [*self.joints, np.array(toe if toe is not None else self.joints[-1] + (0, 40), np.float64)]
        far = []
        for i, (a, joint, b) in enumerate(zip(marks, marks[1:], marks[2:])):
            into, out_of = joint - a, b - joint
            near = soft or 0.2 * min(np.linalg.norm(into), np.linalg.norm(self.joints[-1] - self.joints[-2]))
            across = into / np.linalg.norm(into) + out_of / np.linalg.norm(out_of)
            far.append((joint, across / np.linalg.norm(across) / (near * (0.5 if i == len(marks) - 3 else 1))))

        def weigh(x, y):
            left, piece = smooth(low, high, y), self.pieces[0]
            out = {self.body: 1 - left}
            for after, (joint, across) in zip(self.pieces[1:], far):
                beyond = (x - joint[0]) * across[0] + (y - joint[1]) * across[1]  # from -1 to 1 around the joint
                into, gone = smooth(-1, 0, beyond), smooth(0, 1, beyond)
                out[piece], out[after + "_joint"] = left * (1 - into), left * (into - gone)
                left, piece = left * gone, after
            out[piece] = left
            return out
        return weigh


# The skin

def only(bone):
    """The weights of a piece that goes whole with one bone."""
    return lambda x, y: {bone: np.ones_like(x)}


class Layer:
    """A piece of the drawing over a net of points. weigh(x, y) says how much each point follows each bone. step: the size of the net. shade: darkens the far side."""

    def __init__(self, name, image, step, weigh, shade=None):
        self.name = name
        self.image = np.ascontiguousarray(image * np.array([*(shade or (1, 1, 1)), 1], np.float32))
        solid = image[..., 3] > 0.004
        ys, xs = np.nonzero(solid)
        if not len(ys):
            raise SystemExit(f"the layer {name} is empty: look at its cut")
        ends = [(xs.min() - 2, xs.max() + 3), (ys.min() - 2, ys.max() + 3)]
        gx, gy = (np.linspace(a, b, max(2, round((b - a) / step) + 1)) for a, b in ends)
        self.points = np.array([(x, y) for y in gy for x in gx], np.float64)
        near = cv2.dilate(solid.astype(np.uint8), np.ones((5, 5), np.uint8))
        self.faces, full, wide = [], [], len(gx)
        for j in range(len(gy) - 1):
            for i in range(wide - 1):
                rows, columns = slice(max(0, int(gy[j])), int(gy[j + 1]) + 2), slice(max(0, int(gx[i])), int(gx[i + 1]) + 2)
                if near[rows, columns].any():
                    k = j * wide + i
                    self.faces += [(k, k + 1, k + wide), (k + 1, k + wide + 1, k + wide)]
                    full += [float(image[rows, columns, 3].mean())] * 2
        order = np.argsort(full, kind="stable")  # where a deep fold lies over itself, what is solid stays over what is empty
        self.faces, self.full = np.array(self.faces)[order], np.array(full)[order]
        weights = weigh(self.points[:, 0], self.points[:, 1])
        self.bones = list(weights)
        table = np.array([np.broadcast_to(one, len(self.points)) for one in weights.values()], np.float64)
        self.weights = table / table.sum(axis=0)

    def placed(self, matrices):
        """Where each point goes."""
        out = np.zeros_like(self.points)
        for weight, bone in zip(self.weights, self.bones):
            m = matrices[bone]
            out += weight[:, None] * (self.points @ m[:2, :2].T + m[:2, 2])
        return out

    def draw(self, canvas, origin, matrices):
        """Over the canvas. origin: the point of the drawing that is at its corner."""
        to = self.placed(matrices) - origin
        tall, wide = canvas.shape[:2]
        left, top = np.maximum(np.floor(to.min(axis=0)).astype(int) - 1, 0)
        right, bottom = np.minimum(np.ceil(to.max(axis=0)).astype(int) + 2, (wide, tall))
        if right <= left or bottom <= top:
            return
        source = np.full((bottom - top, right - left, 2), -10.0, np.float32)
        for face in self.faces:
            a, b, c = to[face]
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            x0, x1 = max(left, math.floor(min(a[0], b[0], c[0]))), min(right - 1, math.ceil(max(a[0], b[0], c[0])))
            y0, y1 = max(top, math.floor(min(a[1], b[1], c[1]))), min(bottom - 1, math.ceil(max(a[1], b[1], c[1])))
            if x1 < x0 or y1 < y0 or abs(area) < 1e-6:
                continue
            xs, ys = np.arange(x0, x1 + 1)[None, :] - a[0], np.arange(y0, y1 + 1)[:, None] - a[1]
            v = (xs * (c[1] - a[1]) - (c[0] - a[0]) * ys) / area
            w = ((b[0] - a[0]) * ys - xs * (b[1] - a[1])) / area
            inside = (v >= -0.004) & (w >= -0.004) & (v + w <= 1.004)
            sa, sb, sc = self.points[face]
            part = source[y0 - top:y1 + 1 - top, x0 - left:x1 + 1 - left]
            for k in (0, 1):
                part[..., k][inside] = (sa[k] + v * (sb[k] - sa[k]) + w * (sc[k] - sa[k]))[inside]
        piece = cv2.remap(self.image, source[..., 0], source[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        canvas[top:bottom, left:right] = lay(canvas[top:bottom, left:right], piece)

    def folded(self, matrices):
        """The share of the solid skin that lies over itself, turned inside out."""
        a, b, c = self.placed(matrices)[self.faces].transpose(1, 0, 2)
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
        return float(((area <= 0) & (self.full > 0.9)).sum() / max(1, (self.full > 0.9).sum()))


def sealed(canvas):
    """Closes the hair lines where two pieces meet, so that the ground is not seen between them."""
    solid = (canvas[..., 3] > 0.5).astype(np.uint8)
    inside = cv2.erode(cv2.morphologyEx(solid, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), np.ones((3, 3), np.uint8)) > 0
    near = cv2.GaussianBlur(canvas, (0, 0), 2)
    filled = canvas + (1 - canvas[..., 3:4]) * near / np.maximum(near[..., 3:4], 1e-3)
    return np.where(inside[..., None], filled, canvas)


class Puppet:
    """
    bones: name -> (parent, pivot), the parents first. layers: from the back to the front.
    A pose says for a bone (angle, x, y, stretch along x, stretch along y), and for a leg (x and y of its ankle, angle of the foot, reach).
    What a pose does not name stays as it was drawn. rigid: bones that never stretch with their parent, as a head. outline: (color, width), see bare().
    """

    def __init__(self, bones, legs, layers, rigid=(), outline=None):
        self.bones, self.legs, self.layers, self.rigid, self.outline = bones, legs, layers, rigid, outline
        known = {*bones, *(name for leg in legs for piece in leg.pieces for name in (piece, piece + "_joint"))}
        for layer in layers:
            if set(layer.bones) - known:
                raise SystemExit(f"the layer {layer.name} follows bones that do not exist: {set(layer.bones) - known}")

    def matrices(self, pose):
        unknown = set(pose) - {*self.bones, *(leg.name for leg in self.legs)}
        if unknown:
            raise SystemExit(f"a pose moves what does not exist: {unknown}")
        out = {}
        for name, (parent, pivot) in self.bones.items():
            given = pose.get(name, ())
            turn, dx, dy, sx, sy = (*given, *(0, 0, 0, 1, 1)[len(given):])
            own = turned(pivot, turn, (dx, dy), (sx, sy))
            under = out[parent] if parent else np.eye(3)
            out[name] = (stiff(under, pivot) if name in self.rigid else under) @ own
        for leg in self.legs:
            out.update(leg.solve(out[leg.body], *pose.get(leg.name, leg.joints[-1])))
        return out

    def box(self, poses):
        """Room for all these poses: left, top, right, bottom."""
        spots = np.vstack([layer.placed(m) for m in map(self.matrices, poses) for layer in self.layers])
        return (*np.floor(spots.min(axis=0)).astype(int) - 12, *np.ceil(spots.max(axis=0)).astype(int) + 12)

    def draw(self, pose, box, hidden=()):
        canvas = np.zeros((box[3] - box[1], box[2] - box[0], 4), np.float32)
        matrices = self.matrices(pose)
        for layer in self.layers:
            if layer.name not in hidden:
                layer.draw(canvas, np.array(box[:2]), matrices)
        canvas = sealed(canvas)
        if self.outline:
            color, wide = self.outline
            away = cv2.distanceTransform((canvas[..., 3] < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            line = (1 - smooth(wide - 1.5, wide + 0.5, away)) * (1 - canvas[..., 3])
            canvas = canvas + line[..., None].astype(np.float32) * np.array([*np.array(color) / 255, 1], np.float32)
        return canvas


# The movement. t goes from 0 to 1 in a cycle

def step(t, phase, stance, half, lift, middle, ground, fold=48.0, early=0.8, swing=1.0):
    """
    Where an ankle is. On the ground it goes back exactly as fast as the body goes forward, so it does not slide.
    phase: when it lands. stance: the share of the cycle on the ground. half: from the middle to where it lands, which has to be stride * stance / 2. lift: how high it goes.
    fold: how much the foot hangs in the air. early: below 1 it goes up fast and comes down slowly. swing: below 1 it goes less far beyond its places in the air.
    Returns x, y and the angle of the foot.
    """
    u = (t - phase) % 1.0
    if u < stance:
        return middle - half + 2 * half * u / stance, ground, 0.0
    v = (u - stance) / (1 - stance)
    speed = 2 * half / stance * (1 - stance) * swing
    x = (2 * v ** 3 - 3 * v ** 2 + 1) * (middle + half) + (v ** 3 - 2 * v ** 2 + v) * speed + (3 * v ** 2 - 2 * v ** 3) * (middle - half) + (v ** 3 - v ** 2) * speed
    foot = -fold * math.sin(math.pi * min(1.0, v * 1.25)) + 9.0 * math.sin(math.pi * max(0.0, (v - 0.72) / 0.28))
    return x, ground - lift * math.sin(math.pi * v ** early), foot


def wave(t, late=0.0, times=1):
    """From 1 to -1 and back, once in a cycle. late: when it is at 1. What hangs comes later than what holds it."""
    return math.cos(2 * math.pi * times * (t - late))


def loop(t, *keys):
    """A soft line by some (when, value) of a cycle. It closes on itself and never goes beyond its keys."""
    n = len(keys)
    p, v = zip(*[(when - 1, value) for when, value in keys[-2:]], *keys, *[(when + 1, value) for when, value in keys[:2]])
    t = (t - p[2]) % 1 + p[2]
    slope = [(v[i + 1] - v[i]) / (p[i + 1] - p[i]) for i in range(n + 3)]
    lean = [0.0] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(slope, slope[1:])] + [0.0]
    i = max(k for k in range(2, n + 2) if p[k] <= t + 1e-9)
    wide = p[i + 1] - p[i]
    s = (t - p[i]) / wide
    return (2 * s ** 3 - 3 * s ** 2 + 1) * v[i] + (s ** 3 - 2 * s ** 2 + s) * wide * lean[i] + (3 * s ** 2 - 2 * s ** 3) * v[i + 1] + (s ** 3 - s ** 2) * wide * lean[i + 1]


def bump(t, begins, ends):
    """From 0 to 1 and back to 0 between two moments: an ear that flicks, a tail that shakes."""
    return math.sin(math.pi * min(1.0, max(0.0, (t - begins) / (ends - begins)))) ** 2


def standing(legs):
    """Every foot where it was drawn."""
    return {leg.name: (*leg.joints[-1], 0.0, 0.0) for leg in legs}


def between(poses, share, stand):
    """By a list of poses, softly from each one to the next. stand: from standing()."""
    share = min(1.0, max(0.0, share)) * (len(poses) - 1)
    i = min(int(share), len(poses) - 2)
    share, a, b, out = float(smooth(0, 1, share - i)), poses[i], poses[i + 1], {}
    for name in {**a, **b}:
        usual = stand.get(name, (0.0, 0.0, 0.0, 1.0, 1.0))
        p, q = ((*one, *usual[len(one):]) for one in (a.get(name, usual), b.get(name, usual)))
        out[name] = tuple(v + (w - v) * share for v, w in zip(p, q))
    return out
