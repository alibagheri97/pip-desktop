"""Small deterministic tests. No network, desktop changes, app starts or real pet data."""

import math
import random
import tempfile
import unittest
from pathlib import Path

import cairo

import art
from brain import command, interpret, trick_request, wants_space
from commands import direct
from duel import Duel, W
from life import POSES, Life, Memory
from panel import Panel, bubble
from world import WIDGETS, Site, map_sites

CFG = {
    "background": {
        "widgets": {
            "weather": {"x": 200, "y": 500, "enable": True},
            "notes": {"x": 20, "y": 140, "enable": True},
            "calendar": {"enable": False},
        }
    }
}
MON = {"x": 0, "y": 0, "activeWorkspace": {"id": 1}, "reserved": [0, 0, 0, 34], "name": "test"}
APP = {"mapped": True, "at": [0, 0], "size": [1280, 760], "workspace": {"id": 1}}
WORDS = {name: v[0] for name, v in WIDGETS.items()}


def advance(p, seconds):
    for i in range(math.ceil(seconds * 20)):
        p.tick(0.05)


class TestPet(unittest.TestCase):
    def setUp(self):
        random.seed(53)
        self.p = p = Life(Memory(), 1280, 800)
        p.layout(map_sites(MON, [], CFG, p.w, p.h))

    def test_widget(self):
        p = self.p
        p.perform(["weather"])
        advance(p, 4)
        self.assertEqual(p.here.key, "weather")
        self.assertEqual((p.x, p.y), (410, 500))
        self.assertEqual(p.m.visited, ["weather"])
        moved = Site("weather", 440, 200)
        p.layout(([moved], [moved], 766, False))
        self.assertEqual((p.x, p.y), (440, 200))
        p.perform(["weather"])
        advance(p, 1)
        self.assertEqual(p.m.xp, 5)

    def test_background_and_workspace(self):
        p = self.p
        layout = map_sites(MON, [APP], CFG, p.w, p.h)
        self.assertFalse(any(s.kind == "widget" for s in layout[1]))
        self.assertTrue(map_sites(MON, [dict(APP, fullscreen=2)], CFG, p.w, p.h)[3])
        self.assertTrue(
            any(
                s.kind == "widget"
                for s in map_sites(MON, [dict(APP, workspace={"id": 3})], CFG, p.w, p.h)[1]
            )
        )
        p.m.background = True
        p.layout(layout)
        advance(p, 9)
        self.assertEqual(p.here.kind, "widget")
        self.assertEqual(p.pose, "sit")
        self.assertEqual(p.y, 500)
        self.assertEqual(p.speech, "")

    def test_repair(self):
        p = self.p
        p.m.background = True
        p.layout(map_sites(MON, [APP], CFG, p.w, p.h))
        advance(p, 9)
        start = p.here
        p.repair()
        advance(p, 5)
        self.assertEqual(p.pose, "repair")
        self.assertLess(p.x, 200)
        self.assertGreater(p.y, 720)
        advance(p, 26)
        self.assertIsNone(p.before_repair)
        self.assertEqual(start, p.here)
        p.next_repair = 0
        p.decide()
        self.assertTrue(p.before_repair)
        p.perform(["dance"])
        self.assertIsNone(p.before_repair)
        self.assertEqual(p.pose, "dance")

    def test_need_and_wake(self):
        p = self.p
        p.m.food = 14
        p.decide()
        self.assertEqual(p.pose, "eat")
        self.assertGreater(p.m.food, 40)
        p.m.energy = 10
        p.decide()
        self.assertEqual(p.pose, "sleep")
        advance(p, 20)
        self.assertGreater(p.m.energy, 20)
        p.pet()
        self.assertEqual(p.pose, "stretch")

    def test_mouse(self):
        p = self.p
        p.drag(450, 480)
        p.drop()
        advance(p, 2)
        for x in (480, 410, 470, 410, 480):
            p.mouse((x, 445))
            p.tick(0.1)
        self.assertEqual(p.pose, "wave")
        p.perform(["follow"])
        p.mouse((200, 400))
        advance(p, 3)
        self.assertAlmostEqual(p.x, 275)
        p.perform(["play"])
        for i in range(5):
            p.mouse(p.star)
            p.tick(0.05)
        self.assertEqual((p.score, p.m.stars, p.pose), (5, 5, "dance"))
        self.assertIsNone(p.star)

    def test_tricks_save_reload(self):
        p = self.p
        message, actions = trick_request("learn sunrise = fly up, stretch, sing", p.m, WORDS)
        self.assertIn("learned", message)
        p.m.hidden = True
        p.m.background = True
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "test.json"
            p.store(state)
            m = Memory.load(state)
            self.assertTrue(m.hidden and m.background)
            actions = trick_request("sunrise", m, WORDS)[1]
            self.assertEqual(actions, ["up", "stretch", "sing"])
            p.perform(actions)
            advance(p, 11)
            self.assertEqual(p.pose, "sing")
            self.assertNotIn("open", trick_request("learn open = open firefox", m, WORDS)[1])
            self.assertNotIn("open", m.tricks)
            state.write_text("invalid")
            self.assertEqual(Memory.load(state).xp, 0)

    def test_controls(self):
        for phrase in (
            "let's play",
            "let’s play",
            "want to play?",
            "lets play",
            "i want to play",
            "can we play?",
            "play with me",
            "play laser tag",
        ):
            self.assertEqual(direct(phrase), ("duel", None), phrase)
        for phrase in ("hide", "go to background", "please go to the background", "sit on my widgets"):
            self.assertEqual(direct(phrase), ("desktop", None))
            self.assertFalse(wants_space(phrase))
        self.assertTrue(wants_space("please go away"))
        self.assertEqual(direct("come back")[0], "front")
        self.assertEqual(direct("fix your suit")[0], "repair")
        self.assertEqual(command("fly to Codex Usage", WORDS), "codexUsage")
        self.assertEqual(command("could you perch by the weather for a bit?", WORDS), "weather")
        self.assertEqual(interpret("What would you like to eat?", "eat", WORDS), "chat")
        self.assertEqual(interpret("please move higher", "fly", WORDS), "up")

    def test_launcher(self):
        for phrase in ("open firefox", "Could you open Firefox for me?", "فایرفاکس رو باز کن"):
            self.assertEqual(direct(phrase), ("launch", "firefox-esr"))
        for request in (
            "open firefox https://example.com",
            "don't open firefox",
            "say open firefox",
            "open firefox; ls",
            "run this thing",
            "open ../app",
        ):
            self.assertNotEqual((direct(request) or [None])[0], "launch")
        for a in ("launch", "firefox-esr", "desktop", "repair", "quit", "hide"):
            self.assertEqual(interpret("test", a, WORDS), "chat")

    def test_long_run(self):
        p = self.p
        for i in range(9000):
            if i % 134 == 0:
                p.layout(map_sites(MON, [APP] if i % 268 else [], CFG, p.w, p.h))
            p.tick(0.3)
            self.assertTrue(0 < p.x < p.w and 50 <= p.y <= p.floor)
            self.assertTrue(all(0 <= a <= 100 for a in (p.m.energy, p.m.food, p.m.fun)))
        self.assertTrue(p.m.visited)

    def test_duel(self):
        d = Duel()
        d.click(200, 100)
        for i in range(600):
            d.update(0.03)
        self.assertEqual(d.stage, "lost")
        self.assertEqual(d.lives[1], 0)
        self.assertEqual(d.click(309, 300), "again")
        d = Duel()
        d.click(350, 350)
        for i in range(500):
            d.aim(d.x)
            d.update(0.02)
            if abs(d.sx - d.x) < 30 and d.t - d.hurt[0] > 0.64:
                d.click(d.x, d.y)
            if d.stage == "won":
                break
        self.assertEqual(d.stage, "won")
        self.assertEqual(d.lives[0], 0)
        self.assertEqual(d.click(W - 10, 15), "exit")

    def test_graphics(self):
        p = self.p
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 800)
        c = cairo.Context(surface)
        q = Panel()
        for pose in (*POSES, "fly", "repair", "sleep", "sit", "launch", "eat", "held", "wave", "play"):
            p.set_pose(pose, 20)
            p.t += 3
            art.companion(c, p)
            bubble(c, p)
        q.place(p)
        for q.page in ("Home", "Journal", "Settings"):
            q.draw(c, p)
            self.assertEqual(q.hit(q.x + 303, q.y + 15), "close")
        d = Duel()
        for d.stage in ("ready", "play", "won", "lost"):
            d.draw(c)


if __name__ == "__main__":
    unittest.main()
