---
name: sprite-puppet
description: Turns one drawing of a creature or character into game animations (idle, walk, run, attack, hurt, fall) with code only. It cuts the drawing, paints what the legs hid, bends the skin over bones and keeps the feet planted on the ground, then exports a sprite sheet. Use it to animate a sprite, to fix feet that slide or legs that come loose, or to make a walk cycle from a single picture without an image generator or a graphics card.
license: MIT
compatibility: Needs uv (Python 3.10 or newer). ffmpeg only for mp4 films.
---

# Sprite puppet

One approved drawing, seen from the side, becomes a puppet with bones. Every drawing of every clip comes out of that same picture, so the face, the colors and the line never change between frames.

It does not turn the creature around. A side view gives side clips, and each other view needs a drawing of its own.

## Files

| File | What it is |
|---|---|
| `scripts/puppet.py` | The engine. Read it before writing a rig, it is short and each function says what it takes |
| `scripts/sprite_puppet.py` | The commands below |
| `assets/rig_template.py` | A rig with four legs that already works. Copy it beside the drawing and change the numbers |

```sh
T=<this skill>/scripts/sprite_puppet.py
uv run $T prepare picture.jpg drawing.png --lift --mirror   # off its plain background, looking to the left, with room around
uv run $T ruler drawing.png r.png --box 200,300,600,700 --zoom 3
uv run $T pieces creature.py pieces.png
uv run $T still creature.py still.png
uv run $T sheet creature.py walk walk.png --scale 0.4
uv run $T check creature.py
uv run $T film creature.py film.webp --zoom 2
uv run $T export creature.py out/
```

## Steps

1. **Look at the drawing.** Count the legs that are seen, and write down what each one hides. If two legs are fused in the drawing, say so to the user before going on, because no rig fixes that
2. **Prepare it.** The creature looks to the left, with transparency and some 80 empty points around. `--lift` takes a plain background, and `--hole x,y` takes the background closed between two legs. A busy background is cut with a polygon
3. **Read the numbers.** Open `ruler` views at zoom 2 to 4 of each leg, the neck, the tail and the belly. Mark joints and outlines from them. Numbers guessed from the whole picture are always wrong
4. **Write the rig** from the template: polygons, bones, legs, layers. Then see `pieces` and `still`. The puppet that stands has to be the drawing
5. **Write the clips.** Start with the walk. See the whole `sheet`, and then the legs alone with `--box` at a bigger scale
6. **Run `check`** until every line says ok
7. **See the film**, or open `play.html` from `export` and walk with the keys. Numbers do not see an ugly movement
8. **Show it to the user** next to the original before making the rest of a series

## Building the puppet

- A leg goes under or over the body, never beside it. Its top reaches inside the body, and `Leg.skin(low, high)` lets it bend from the body little by little, so that there is no seam
- What a leg, an ear or a tail hid is painted on the body below: `paint` for plain color, `clone` for a skin with a texture, and `ink` for the line at the edge
- The far legs are usually the near ones with `twin` and a `shade`. Use the ones of the drawing when they are whole
- `bends` says to where the knee goes: -1 for the front legs of an animal and for a human knee, 1 for the hock of a hind leg. Give four joints instead of three to a leg that folds in a Z
- A plate, a skirt or a thigh over a leg gets its own bone and turns with it, by about a third of the angle of the leg
- `rigid` bones do not stretch with their parent. Put the head there when the body squashes
- A thick outline breaks where pieces meet. Take it out with `bare` and let `Puppet(outline=...)` draw it again around each pose

## Movement

The distance chooses the drawing of a walk or a run, never the clock. `step` gives a foot on the ground exactly the speed of the ground, as long as `half = stride * stance / 2`.

| Gait | On the ground | Landing: near hind, near front, far hind, far front | Stride, in lengths of the body |
|---|---|---|---|
| Walk | 0.62 of the cycle | 0, 0.25, 0.5, 0.75 | 0.4 to 0.5 |
| Trot | 0.54 | 0, 0.53, 0.5, 0.03 | 0.5 |
| Gallop, heavy | 0.30 to 0.33 | 0, 0.42, 0.10, 0.53 | 0.8 to 1 |
| Bound, light | 0.22 to 0.26 | 0, 0.58, 0.04, 0.63 | 1.5 |

- 16 drawings for a walk and 12 for a run. Between 0.9 and 3.4 cycles in a second. A big animal is slow
- The body is lowest just after a foot lands. It goes up and down twice in a walk and once in a gallop
- What hangs comes late: the head after the body, the ears after the head, the end of the tail after its root. Give each one `wave` a little more delay
- A blow is a slow warning (3 to 5 drawings), one very fast drawing with the body stretched, a hit that is held, and a soft way back
- `idle` begins and ends at the drawing as it was approved. Small moves are enough
- Each species moves in its own way. Look at how the real one walks before choosing numbers

## When it looks wrong

| What is seen | What to do |
|---|---|
| `a foot stays N px from its place` | The leg is too short for the step. Lower the body, make the stride smaller, or raise `reach` so that the shoulder goes along |
| A leg looks detached when it is far back | Move the middle of its step forward, lower `swing`, and let the thigh turn with it |
| A bright or dark strip at the edge of a leg | The polygon took background with it. Look at that edge with `ruler` at zoom 6 |
| A hole where a leg was | Paint or clone that place on the body |
| The top of a leg shows as a box | Extend it with `clone` further under the body, and draw its edge with `ink` |
| The skin folds at the knee | Raise `soft` in `Leg.skin`, or bend that knee less |
| It moves like a machine | Every part has the same phase. Delay them, and give different heights to the two halves of the cycle |

## In the game

`export` writes `sheet.png`, `sheet.json` in the format of Aseprite, the single drawings and `play.html`. `meta.puppet` has the point of the feet, and the stride and the speed of each gait in pixels:

```js
cycle = (cycle + distance / puppet.stride.walk) % 1
frame = walk[Math.floor(cycle * walk.length)]
```

Start a walk at `puppet.rest`, and when the creature stops let the cycle go on until it is back there, so that it never freezes with a foot in the air.
