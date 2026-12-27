# sprite-puppet

An agent skill that turns one drawing of a creature into game animations. Only code, on the processor: no image generator, no graphics card, no account.

![Dürer's rhinoceros walks, runs and attacks](examples/rhinoceros/film.webp)

Albrecht Dürer made this rhinoceros in 1515 from a letter and a sketch, without ever seeing the animal. The skill cut it out of the print, copied the skin that the plates hid, put bones in it and made the 57 drawings of the film.

## What it does

- Cuts the legs, the tail and whatever moves out of the drawing, and paints the body under them
- Bends the skin over bones, so that no seam shows at a shoulder or at a knee
- Plants the feet. A foot on the ground goes back exactly as fast as the body goes forward
- Measures it. `check` fails when a foot slides, when a leg does not reach its place or when a cycle does not close
- Exports a sprite sheet with JSON in the format of Aseprite, the single drawings, and a page to try the creature with the keys

Since every drawing comes from the same picture, the creature never changes its face or its colors between frames.

## Install

```sh
npx skills add williamknn/sprite-puppet
```

Or copy `skills/sprite-puppet` to the skills folder of your agent (`~/.claude/skills` in Claude Code). It needs [uv](https://docs.astral.sh/uv/), which brings Python and the three libraries by itself.

Then ask for it:

> Animate boar.png for my game. It walks, runs and charges, and it is 80 pixels tall

## Try the example

```sh
git clone https://github.com/williamknn/sprite-puppet
cd sprite-puppet
uv run skills/sprite-puppet/scripts/sprite_puppet.py export examples/rhinoceros/rhinoceros.py out
```

Open `out/play.html`. Arrows walk, Shift runs, and the space bar attacks.

`examples/rhinoceros/rhinoceros.py` is the whole rig, with some 200 lines. `skills/sprite-puppet/assets/rig_template.py` is a smaller one to begin with.

## Limits

- It needs a drawing seen from the side, with the legs apart. If two legs are one blot, nobody can move them
- It does not turn the creature. Another direction asks for another drawing
- Someone, or some agent, marks the joints and the outlines by hand. The `ruler` command makes that quick
- Small pixel art gets blurred when it bends. Animate the big drawing and make it small at the end

## Tests

```sh
uv run tests/test_sprite_puppet.py
```

## Credits

- The rules of movement (planted feet, few and strong poses, parts that arrive late, a report that measures) were learned from the guides of [agent-sprite-forge](https://github.com/0x0funky/agent-sprite-forge). That project paints new frames with an image model, and this one bends the drawing that you already have
- *The Rhinoceros*, Albrecht Dürer, 1515, from the [National Gallery of Art](https://commons.wikimedia.org/wiki/File:Albrecht_D%C3%BCrer_-_The_Rhinoceros_(NGA_1964.8.697).jpg), in the public domain. Mirrored and cut from its paper

MIT license, by [William Kennedy](https://williamkennedy.com.br)
