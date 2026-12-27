# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""uv run tests/test_sprite_puppet.py"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills/sprite-puppet"
sys.path.insert(0, str(SKILL / "scripts"))
import puppet as P  # noqa: E402

FOLDER = Path(tempfile.mkdtemp())
RIG = FOLDER / "creature.py"
HEAD = [(60, 220), (120, 160), (200, 160), (250, 240), (220, 320), (120, 320), (60, 290)]


def tool(*words):
    done = subprocess.run([sys.executable, str(SKILL / "scripts/sprite_puppet.py"), *map(str, words)], capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def setUpModule():
    """The drawing that the numbers of the template are about."""
    shutil.copy(SKILL / "assets/rig_template.py", RIG)
    sys.path.insert(0, str(FOLDER))
    import creature as rig
    image = np.zeros((760, 1000, 4), np.float32)
    for leg, (dx, dy) in ((rig.HIND, (-34, -16)), (rig.FRONT, (-30, -16))):
        P.paint(image, [(x + dx, y + dy) for x, y in leg], [c * d for c, d in zip(rig.SKIN, (0.62, 0.58, 0.60))])
    for part in (HEAD, rig.TORSO, rig.HIND, rig.FRONT):
        P.paint(image, part, rig.SKIN)
    P.save(FOLDER / "drawing.png", image)


class Steps(unittest.TestCase):
    def test_a_foot_on_the_ground_goes_back_as_fast_as_the_body_goes_forward(self):
        stride, stance = 400, 0.6
        spots = [P.step(t / 100, 0.25, stance, stride * stance / 2, 40, 500, 600) for t in range(26, 84)]
        self.assertTrue(all(abs(b[0] - a[0] - stride / 100) < 1e-6 and a[1] == 600 for a, b in zip(spots, spots[1:])))

    def test_a_step_closes_on_itself_without_a_jump(self):
        where = lambda t: np.array(P.step(t, 0.3, 0.6, 120, 40, 500, 600)[:2])
        jumps = [np.linalg.norm(where((i + 1) / 400) - where(i / 400)) for i in range(400)]
        self.assertLess(max(jumps), 4)

    def test_a_loop_closes_and_stays_inside_its_keys(self):
        keys = (0.1, 3.0), (0.4, -2.0), (0.7, 5.0)
        line = [P.loop(i / 200, *keys) for i in range(201)]
        self.assertAlmostEqual(line[0], line[-1])
        self.assertTrue(-2.001 <= min(line) and max(line) <= 5.001)
        self.assertAlmostEqual(P.loop(0.4, *keys), -2.0)


class Legs(unittest.TestCase):
    def test_the_ankle_gets_to_its_place(self):
        for joints in ([(100, 100), (90, 200), (100, 290)], [(100, 100), (80, 170), (120, 230), (105, 300)]):
            leg = P.Leg("leg", "body", joints, 1)
            for goal in ((100, 260), (60, 250), (150, 240)):
                pieces = leg.solve(np.eye(3), *goal)
                self.assertLess(math.dist(P.at(pieces["leg_foot"], leg.joints[-1]), goal), 0.5)
                self.assertEqual(leg.error, 0)

    def test_the_knee_goes_to_the_side_it_was_told(self):
        for bends in (-1, 1):
            leg = P.Leg("leg", "body", [(100, 100), (100 + bends * 5, 200), (100, 300)], bends)
            knee = P.at(leg.solve(np.eye(3), 100, 260)["leg_low"], leg.joints[1])
            self.assertGreater((knee[0] - 100) * bends, 20)

    def test_a_leg_at_its_own_place_is_the_drawing(self):
        for joints in ([(772, 720), (778, 1020), (782, 1172)], [(100, 100), (80, 170), (120, 230), (105, 300)]):
            leg = P.Leg("leg", "body", joints, -1 if len(joints) == 3 else 1)
            for matrix in leg.solve(np.eye(3), *joints[-1]).values():
                for point in joints:
                    self.assertLess(math.dist(P.at(matrix, point), point), 1.5)

    def test_what_is_too_far_is_said(self):
        leg = P.Leg("leg", "body", [(100, 100), (90, 200), (100, 290)], 1)
        leg.solve(np.eye(3), 100, 500)
        self.assertGreater(leg.error, 100)


class Drawings(unittest.TestCase):
    def test_lift_takes_the_background_and_a_closed_hole(self):
        image = np.ones((200, 300, 4), np.float32) * np.array([0.9, 0.9, 0.85, 1], np.float32)
        P.paint(image, [(60, 40), (240, 40), (240, 160), (60, 160)], (150, 60, 40))
        P.paint(image, [(120, 80), (180, 80), (180, 120), (120, 120)], (229.5, 229.5, 216.75))
        alone = P.lift(image, holes=[(150, 100)])
        self.assertEqual([round(float(alone[y, x, 3])) for x, y in ((10, 10), (90, 100), (150, 100))], [0, 1, 0])

    def test_the_line_around_comes_back(self):
        square = [(60, 40), (240, 40), (240, 160), (60, 160)]
        image = np.zeros((200, 300, 4), np.float32)
        P.paint(image, [(52, 32), (248, 32), (248, 168), (52, 168)], P.INK)
        P.paint(image, square, (200, 120, 80))
        puppet = P.Puppet({"body": (None, (150, 100))}, [], [P.Layer("body", P.bare(image, 8), 20, P.only("body"))], outline=(P.INK, 8))
        again = puppet.draw({}, (0, 0, 300, 200))
        self.assertLess(float((np.abs(again - image).max(axis=2) > 0.3).mean()), 0.01)

    def test_a_wrong_name_is_said(self):
        image = np.zeros((50, 50, 4), np.float32)
        P.paint(image, [(10, 10), (40, 10), (40, 40), (10, 40)], (200, 0, 0))
        with self.assertRaises(SystemExit):
            P.Puppet({"body": (None, (25, 25))}, [], [P.Layer("body", image, 10, P.only("bodi"))])
        with self.assertRaises(SystemExit):
            P.Puppet({"body": (None, (25, 25))}, [], [P.Layer("body", image, 10, P.only("body"))]).matrices({"hed": (3,)})


class Tool(unittest.TestCase):
    def test_the_template_stands_as_the_drawing_and_walks_without_sliding(self):
        code, said = tool("check", RIG)
        self.assertEqual(code, 0, said)
        self.assertLess(float(said.split("standing still, ")[1].split("%")[0]), 2, said)
        self.assertEqual(said.count("slides 0.0"), 2, said)

    def test_a_foot_that_slides_is_found(self):
        wrong = FOLDER / "slides.py"
        wrong.write_text(RIG.read_text(encoding="utf-8").replace("STRIDE[clip] * stance / 2", "STRIDE[clip] * stance / 3"), encoding="utf-8")
        code, said = tool("check", wrong)
        self.assertEqual(code, 1)
        self.assertIn("a foot slides", said)

    def test_export_gives_what_a_game_needs(self):
        out = FOLDER / "out"
        code, said = tool("export", RIG, out)
        self.assertEqual(code, 0, said)
        data = json.loads((out / "sheet.json").read_text(encoding="utf-8"))
        self.assertEqual([(tag["name"], tag["to"] - tag["from"] + 1) for tag in data["meta"]["frameTags"]], [("idle", 10), ("walk", 16), ("run", 12)])
        self.assertEqual(len(list((out / "drawings").glob("*.png"))), 38)
        sheet, frame = P.load(out / "sheet.png"), data["frames"][10]["frame"]
        alone = P.load(out / "drawings/creature_walk_00.png")
        self.assertTrue(np.array_equal(sheet[frame["y"]:frame["y"] + frame["h"], frame["x"]:frame["x"] + frame["w"]], alone))
        x, y = data["meta"]["puppet"]["feet"]
        self.assertLess(abs(y - np.nonzero(P.load(out / "drawings/creature_idle_00.png")[..., 3] > 0.5)[0].max()), 3)
        self.assertNotIn("__", (out / "play.html").read_text(encoding="utf-8").split("base64")[0])

    def test_the_example_is_fine(self):
        code, said = tool("check", HERE.parent / "examples/rhinoceros/rhinoceros.py")
        self.assertEqual(code, 0, said)


if __name__ == "__main__":
    unittest.main(verbosity=2)
