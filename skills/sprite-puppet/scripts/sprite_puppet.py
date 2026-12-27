# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""
The tools around puppet.py. Run it with: uv run sprite_puppet.py <command> ...

prepare <picture> <drawing.png> [--lift] [--hole x,y] [--near 0.12] [--mirror] [--pad 80] [--wide 1200]   the picture as a rig wants it
ruler   <drawing.png> <out.png> [--box left,top,right,bottom] [--zoom 2]   a close view with a ruler, to mark joints and cuts
pieces  <rig.py> <out.png>                 every layer on its own
still   <rig.py> <out.png>                 the drawing, the puppet that stands, and where they differ
sheet   <rig.py> <clip> <out.png> [--scale 0.4] [--box ...]   the drawings of a clip, with the line of the ground
check   <rig.py>                           measures the feet, the seam of the cycles and the folds. Exits 1 when something is wrong
film    <rig.py> <out.webp|gif|mp4> [--zoom 2] [--fps 30] [--ground 7e8454]   all the clips as a game plays them
export  <rig.py> <folder>                  sheet.png, sheet.json (as Aseprite writes it), the single drawings, and play.html to try it with the keys
"""
import argparse
import base64
import importlib.util
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import puppet as P  # noqa: E402

CYCLES = ("walk", "run")  # these follow the distance, and the others follow the time


class Rig:
    """What a file of a creature says, and its pictures in the size of the game."""

    def __init__(self, path):
        path = Path(path).resolve()
        spec = importlib.util.spec_from_file_location(path.stem, path)
        self.name, self.file = path.stem, importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.file)
        self.puppet, self.clips, self.ground = self.file.make(), self.file.CLIPS, self.file.GROUND
        self.drawing = P.load(self.file.DRAWING)
        self.scale = self.file.TALL / (self.ground[1] - np.nonzero(self.drawing[..., 3] > 0.5)[0].min())
        self.stand = P.standing(self.puppet.legs)
        self.box = self.puppet.box([{}, *(pose for poses in self.clips.values() for pose in poses)])

    def whole(self, clip, i, box=None):
        shut = (clip, i) in getattr(self.file, "BLINKS", ())
        return self.puppet.draw(self.clips[clip][i], box or self.box, () if shut else ("blink",))

    def small(self, image, zoom=1.0):
        return cv2.resize(image, (round(image.shape[1] * self.scale * zoom), round(image.shape[0] * self.scale * zoom)), interpolation=cv2.INTER_AREA)

    def pictures(self, zoom=1.0):
        """Every drawing in the size of the game, all with the same size, and the point of them that stands on its place in the world."""
        every = {clip: [self.small(self.whole(clip, i), zoom) for i in range(len(poses))] for clip, poses in self.clips.items()}
        ys, xs = np.nonzero(np.max([one[..., 3] for all_ in every.values() for one in all_], axis=0) > 0.01)
        room = np.s_[max(0, ys.min() - 1):ys.max() + 2, max(0, xs.min() - 1):xs.max() + 2]
        feet = [round(float(self.ground[k] - self.box[k]) * self.scale * zoom) - int(room[1 - k].start) for k in (0, 1)]
        return {clip: [one[room] for one in all_] for clip, all_ in every.items()}, feet

    def times(self, clip):
        """Seconds of each drawing."""
        many = len(self.clips[clip])
        if clip in CYCLES:
            return [self.file.STRIDE[clip] * self.scale / self.file.SPEED[clip] / many] * many
        given = getattr(self.file, "TIMES", {}).get(clip, 0.12)
        return [given] * many if isinstance(given, (int, float)) else list(given)

    def rest(self):
        """The share of the walk that is most like standing, to stop there."""
        if "walk" not in self.clips:
            return 0.0
        away = [sum(math.dist(pose[leg][:2], self.stand[leg][:2]) for leg in self.stand if leg in pose) for pose in self.clips["walk"]]
        return int(np.argmin(away)) / len(away)


# To look at

def words(image, text, x, y, size=18, color=(255, 255, 255)):
    ImageDraw.Draw(image).text((x, y), text, fill=color, font=ImageFont.load_default(size), stroke_width=2, stroke_fill=(20, 20, 20))


def on(image, color=(126, 132, 84)):
    """Over a plain color, as 8 bits."""
    ground = np.ones((*image.shape[:2], 3), np.float32) * np.array(color, np.float32) / 255
    return (np.clip(ground * (1 - image[..., 3:4]) + image[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)


def tiled(tiles, labels, out, wide=1900):
    columns = max(1, min(len(tiles), wide // (tiles[0].shape[1] + 4)))
    tall, across = max(one.shape[0] for one in tiles) + 4, tiles[0].shape[1] + 4
    whole = Image.new("RGB", (columns * across, math.ceil(len(tiles) / columns) * tall), (30, 30, 30))
    for i, (tile, label) in enumerate(zip(tiles, labels)):
        x, y = i % columns * across, i // columns * tall
        whole.paste(Image.fromarray(tile), (x, y))
        words(whole, label, x + 6, y + 4)
    whole.save(out)
    print(out, whole.size)


def prepare(o):
    image = P.load(o.picture)
    if o.wide and image.shape[1] > o.wide:
        image = cv2.resize(image, (o.wide, round(image.shape[0] * o.wide / image.shape[1])), interpolation=cv2.INTER_AREA)
    if o.lift:
        image = P.lift(image, [tuple(int(v) for v in one.split(",")) for one in o.hole], o.near)
    if o.mirror:
        image = image[:, ::-1]
    image = cv2.copyMakeBorder(image, *(o.pad,) * 4, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    P.save(o.out, image)
    print(o.out, f"{image.shape[1]} x {image.shape[0]}, {100 * float((image[..., 3] > 0.5).mean()):.0f}% of it is solid")


def ruler(o):
    raw = Image.open(o.drawing).convert("RGBA")
    left, top, right, bottom = [int(one) for one in o.box.split(",")] if o.box else (0, 0, *raw.size)
    under = Image.new("RGBA", raw.size, (205, 208, 210, 255))
    under.alpha_composite(raw)
    view = under.convert("RGB").crop((left, top, right, bottom)).resize((round((right - left) * o.zoom), round((bottom - top) * o.zoom)), Image.LANCZOS)
    pen, small = ImageDraw.Draw(view), ImageFont.load_default(13)
    every = next(one for one in (10, 20, 50, 100, 200) if one * o.zoom >= 34)
    for k, (begin, end) in enumerate(((left, right), (top, bottom))):
        for at in range(math.ceil(begin / every) * every, end, every):
            spot, strong = (at - begin) * o.zoom, at % (every * 5) == 0
            pen.line((spot, 0, spot, view.height) if k == 0 else (0, spot, view.width, spot), fill=(255, 60, 60) if strong else (150, 170, 190), width=2 if strong else 1)
            pen.text((spot + 2, 1) if k == 0 else (2, spot + 1), str(at), fill=(0, 0, 160), font=small)
    view.save(o.out)
    print(o.out, view.size)


def pieces(o):
    layers = Rig(o.rig).puppet.layers
    scale = min(1.0, 620 / layers[0].image.shape[1])
    tiled([cv2.resize(on(one.image), None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) for one in layers], [one.name for one in layers], o.out)


def still_of(rig):
    """The drawing, the puppet that stands, and how much each point differs."""
    tall, wide = rig.drawing.shape[:2]
    now = rig.puppet.draw({}, (0, 0, wide, tall), ("blink",))
    return now, np.abs(now - rig.drawing).max(axis=2)


def still(o):
    rig = Rig(o.rig)
    now, away = still_of(rig)
    scale = min(1.0, 620 / now.shape[1])
    views = [on(rig.drawing), on(now), (np.dstack([away] * 3) * 255).astype(np.uint8)]
    tiled([cv2.resize(one, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) for one in views], ["drawing", "puppet", "differs"], o.out)


def sheet(o):
    rig = Rig(o.rig)
    box = tuple(int(one) for one in o.box.split(",")) if o.box else rig.box
    tiles = []
    for i in range(len(rig.clips[o.clip])):
        tile = on(rig.whole(o.clip, i, box))
        line = round(rig.ground[1] - box[1])
        if 0 < line < tile.shape[0]:
            tile[line:line + 2] = tile[line:line + 2] // 2
        tiles.append(cv2.resize(tile, None, fx=o.scale, fy=o.scale, interpolation=cv2.INTER_AREA if o.scale <= 1 else cv2.INTER_CUBIC))
    tiled(tiles, [str(i) for i in range(len(tiles))], o.out)


# To measure

def check(o):
    rig = Rig(o.rig)
    puppet, scale, bad = rig.puppet, rig.scale, 0

    away = still_of(rig)[1]
    changed = 100 * float((away > 0.25).sum() / (rig.drawing[..., 3] > 0.5).sum())
    bad += changed > 12
    print(f"{rig.name}: standing still, {changed:.1f}% of it differs from the drawing. {'ok' if changed <= 12 else 'LOOK: run the command still'}")
    for clip, poses in rig.clips.items():
        many, misses, folds, says = len(poses), 0.0, (0.0, "", 0), []
        places = {leg.name: [] for leg in puppet.legs}
        for i, pose in enumerate(poses):
            matrices = puppet.matrices(pose)
            for leg in puppet.legs:
                places[leg.name].append(P.at(matrices[leg.pieces[-1]], leg.joints[-1]))
                misses = max(misses, leg.error * scale)
            folds = max(folds, *((layer.folded(matrices), layer.name, i) for layer in puppet.layers))
        if misses > 1:
            says.append(f"a foot stays {misses:.1f} px from its place")
        if folds[0] > 0.12:  # the inside of a bent knee folds a little, and that is not seen
            says.append(f"the skin of {folds[1]} folds over itself in drawing {folds[2]}")
        text = f"{clip}: {many} drawings"
        if clip in CYCLES:
            stride, slides, planted = rig.file.STRIDE[clip], 0.0, 0
            for spots in places.values():
                floor = max(y for _, y in spots)
                for i in range(many):
                    (x, y), (x2, y2) = spots[i], spots[(i + 1) % many]
                    if min(y, y2) > floor - 1:
                        slides, planted = max(slides, abs(x2 - x - stride / many) * scale), planted + 1
            views = [rig.small(rig.whole(clip, i)) for i in range(many)]
            steps = [float(np.abs(a - b).sum()) for a, b in zip(views, views[1:] + views[:1])]
            seam = steps[-1] / float(np.median(steps))
            if slides > 0.5:
                says.append(f"a foot slides {slides:.1f} px")
            if not planted:
                says.append("no foot is ever on the ground")
            if not 0.5 < seam < 1.8:
                says.append("the last drawing does not go into the first one as the others do")
            text += f", {stride * scale:.0f} px of ground in a cycle, {rig.file.SPEED[clip] / stride / scale:.1f} cycles in a second, slides {slides:.2f} px, seam {seam:.2f}"
        bad += bool(says)
        print(f"{text}. {'LOOK: ' + '; '.join(says) if says else 'ok'}")
    sys.exit(1 if bad else 0)


# To play

def over(ground, image, x, y):
    left, top, right, bottom = max(0, x), max(0, y), min(ground.shape[1], x + image.shape[1]), min(ground.shape[0], y + image.shape[0])
    if right > left and bottom > top:
        piece = image[top - y:bottom - y, left - x:right - x]
        ground[top:bottom, left:right] = ground[top:bottom, left:right] * (1 - piece[..., 3:4]) + piece[..., :3]


def played(rig, fps):
    """Every picture of the film: clip, drawing, and how far it has gone, in pixels of the game."""
    gone, cycle, rest = 0.0, rig.rest(), rig.rest()

    def once(clip, seconds=None):
        ends = np.cumsum(rig.times(clip))
        for i in range(round((seconds or ends[-1]) * fps)):
            now = i / fps % ends[-1] if seconds else i / fps
            yield clip, min(int(np.searchsorted(ends, now, side="right")), len(ends) - 1), gone

    def go(clip, seconds):
        nonlocal gone, cycle
        for _ in range(round(seconds * fps)):
            far = rig.file.SPEED[clip] / fps
            gone, cycle = gone + far, (cycle + far / (rig.file.STRIDE[clip] * rig.scale)) % 1  # the distance chooses the drawing
            yield clip, int(cycle * len(rig.clips[clip])), gone

    has = rig.clips.__contains__
    idle = (lambda seconds: once("idle", seconds)) if has("idle") else (lambda seconds: iter(()))
    yield from idle(1.4)
    if has("walk"):
        cycle = rest
        yield from go("walk", 2.6)
        while (rest - cycle) % 1 > 0.04:  # who stops finishes the step
            yield from go("walk", 1 / fps)
    yield from idle(0.6)
    if has("run"):
        cycle = 0.0
        yield from go("run", 2.4)
    yield from idle(0.5)
    for clip in [one for one in rig.clips if one not in ("idle", "walk", "run", "fall")] + ["fall"] * has("fall"):
        yield from once(clip)
        last = (clip, len(rig.clips[clip]) - 1, gone)
        yield from ([last] * round(0.8 * fps) if clip == "fall" else idle(0.6))


def film(o):
    rig = Rig(o.rig)
    pictures, feet = rig.pictures(o.zoom)
    height, across = pictures[next(iter(pictures))][0].shape[:2]
    wide, tall = (round(one / 2) * 2 for one in (across * 1.12, height * 1.16))
    x, y = round((wide - across) / 2), round(tall - height * 1.06)
    line = y + feet[1]
    ground = np.ones((tall, wide, 3), np.float32) * [int(o.ground[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    luck = np.random.default_rng(7)
    marks = [(luck.uniform(0, wide * 1.5), luck.uniform(-0.10, 0.10) * height, luck.uniform(3, 9) * o.zoom) for _ in range(26)]
    frames = []
    for clip, i, gone in played(rig, o.fps):
        view = ground.copy()
        for at, up, size in marks:  # so that the ground is seen going by
            spot = (at + gone * o.zoom) % (wide * 1.5) - wide * 0.25
            cv2.line(view, (round(spot), round(line + up)), (round(spot + size), round(line + up)), [float(v) for v in ground[0, 0] * 0.72], max(1, round(o.zoom)), cv2.LINE_AA)
        over(view, np.clip(pictures[clip][i], 0, 1), x, y)
        frame = Image.fromarray((np.clip(view, 0, 1) * 255 + 0.5).astype(np.uint8))
        words(frame, clip, 10, 8, 20)
        frames.append(frame)
    if o.out.lower().endswith(".mp4"):
        ffmpeg = shutil.which("ffmpeg") or sys.exit("an mp4 needs ffmpeg: ask for a .webp or a .gif")
        run = subprocess.Popen([ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{wide}x{tall}", "-r", str(o.fps), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                                "-movflags", "+faststart", o.out], stdin=subprocess.PIPE)
        run.communicate(b"".join(one.tobytes() for one in frames))
    else:
        frames[0].save(o.out, save_all=True, append_images=frames[1:], duration=round(1000 / o.fps), loop=0, **({"quality": 82, "method": 4} if o.out.lower().endswith(".webp") else {}))
    print(o.out, f"{len(frames) / o.fps:.1f} s, {wide} x {tall}")


def export(o):
    rig, folder = Rig(o.rig), Path(o.folder)
    pictures, feet = rig.pictures()
    every = [(clip, i, one) for clip, all_ in pictures.items() for i, one in enumerate(all_)]
    tall, wide = every[0][2].shape[:2]
    columns = math.ceil(math.sqrt(len(every) * tall / wide))
    whole = np.zeros((math.ceil(len(every) / columns) * tall, columns * wide, 4), np.float32)
    frames, tags = [], []
    for k, (clip, i, one) in enumerate(every):
        x, y = k % columns * wide, k // columns * tall
        whole[y:y + tall, x:x + wide] = one
        P.save(folder / "drawings" / f"{rig.name}_{clip}_{i:02d}.png", one)
        frames.append({"filename": f"{clip} {i}", "frame": {"x": x, "y": y, "w": wide, "h": tall}, "rotated": False, "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": wide, "h": tall},
                       "sourceSize": {"w": wide, "h": tall}, "duration": round(1000 * rig.times(clip)[i])})
    for clip, poses in rig.clips.items():
        first = tags[-1]["to"] + 1 if tags else 0
        tags.append({"name": clip, "from": first, "to": first + len(poses) - 1, "direction": "forward"})
    data = {"frames": frames, "meta": {"app": "sprite-puppet", "image": "sheet.png", "format": "RGBA8888", "size": {"w": columns * wide, "h": whole.shape[0]}, "scale": "1", "frameTags": tags,
            "puppet": {"looks": "left", "feet": feet, "stride": {clip: round(rig.file.STRIDE[clip] * rig.scale, 2) for clip in CYCLES if clip in rig.clips},
                       "speed": {clip: rig.file.SPEED[clip] for clip in CYCLES if clip in rig.clips}, "rest": rig.rest()}}}
    P.save(folder / "sheet.png", whole)
    (folder / "sheet.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    page = (HERE.parent / "assets/play.html").read_text(encoding="utf-8")
    page = page.replace("__NAME__", rig.name).replace("__DATA__", json.dumps(data)).replace("__SHEET__", "data:image/png;base64," + base64.b64encode((folder / "sheet.png").read_bytes()).decode())
    (folder / "play.html").write_text(page, encoding="utf-8")
    print(folder, f"{len(frames)} drawings of {wide} x {tall}, the feet at {feet[0]}, {feet[1]}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tool = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = tool.add_subparsers(required=True, metavar="command")
    wants = {
        prepare: ["picture", "out", ("--lift", dict(action="store_true")), ("--hole", dict(action="append", default=[])), ("--near", dict(type=float, default=0.12)), ("--mirror", dict(action="store_true")),
                  ("--pad", dict(type=int, default=80)), ("--wide", dict(type=int))],
        ruler: ["drawing", "out", ("--box", {}), ("--zoom", dict(type=float, default=2.0))],
        pieces: ["rig", "out"],
        still: ["rig", "out"],
        sheet: ["rig", "clip", "out", ("--scale", dict(type=float, default=0.4)), ("--box", {})],
        check: ["rig"],
        film: ["rig", "out", ("--zoom", dict(type=float, default=2.0)), ("--fps", dict(type=int, default=30)), ("--ground", dict(default="7e8454"))],
        export: ["rig", "folder"],
    }
    for run, arguments in wants.items():
        one = commands.add_parser(run.__name__)
        for argument in arguments:
            name, how = (argument, {}) if isinstance(argument, str) else argument
            one.add_argument(name, **how)
        one.set_defaults(run=run)
    o = tool.parse_args()
    o.run(o)


if __name__ == "__main__":
    main()
