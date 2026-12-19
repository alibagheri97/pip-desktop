"""Pip's clock, needs, movement and play. All animation times are in seconds."""

import json
import math
import os
import random
import time
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from world import WIDGETS, Site, clamp

STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "pip-pet" / "life.json"
POSES = ("stretch", "wash", "sniff", "read", "sing", "dance", "watch", "yawn", "butterfly")
SCARVES = ("Mint", "Peach", "Lilac", "Gold", "Sky")
WISPS = (
    "Is the cursor a tiny kite?",
    "I found a perfectly round pixel.",
    "If I sit here, can I help?",
    "One day I'll catch that arrow.",
    "I tuned the jets. Want a test flight?",
    "Ever seen a cloud from above?",
    "You work. I'll guard the corners.",
    "I saved the softest star for you.",
    "Did you see that shooting star?",
    "Let's chase a star sometime.",
)


@dataclass
class Memory:
    food: float = 76
    energy: float = 84
    fun: float = 69
    xp: int = 0
    stars: int = 0
    scarf: int = 0
    visited: list = field(default_factory=list)
    tricks: dict = field(default_factory=dict)
    quiet: bool = False
    parked: bool = False
    scale: int = 3
    x: int = -1
    y: int = -1
    saved: float = 0
    birthday: float = field(default_factory=time.time)
    login: bool = True
    hidden: bool = False
    background: bool = False

    @property
    def level(self):
        return 1 + self.xp // 40

    @property
    def mood(self):
        return (
            "Sleepy"
            if self.energy < 30
            else "Peckish"
            if self.food < 32
            else "Playful"
            if self.fun < 38
            else "Delighted"
            if self.fun > 85
            else "Curious"
        )

    @classmethod
    def load(cls, path=STATE):
        try:
            raw = json.loads(path.read_text())
            m = cls()
            for f in fields(cls):
                val = raw.get(f.name)
                if type(val) is f.type or (f.type is float and type(val) is int):
                    setattr(m, f.name, val)
            m.tricks = {
                k: v
                for k, v in m.tricks.items()
                if isinstance(k, str)
                and isinstance(v, list)
                and 1 <= len(v) <= 5
                and all(isinstance(a, str) for a in v)
            }
            m.scale = clamp(m.scale, 2, 4)
            m.xp, m.stars = max(m.xp, 0), max(m.stars, 0)
            m.scarf = clamp(m.scarf, 0, min(m.level, len(SCARVES) - 1))
            m.visited = [k for k in WIDGETS if k in m.visited]
            # Time away counts as a rest. Pip never starves while you're away.
            elapsed = clamp(time.time() - m.saved, 0, 3 * 3600)
            m.energy = clamp(m.energy + elapsed / 40, 0, 100)
            m.food = clamp(m.food - elapsed / 240, 16, 100)
            m.fun = clamp(m.fun - elapsed / 270, 18, 100)
            return m
        except (ValueError, OSError, TypeError, AttributeError):
            return cls()

    def save(self, path=STATE):
        self.saved = time.time()
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2) + "\n")
        tmp.replace(path)


class Life:
    def __init__(self, m, w, h):
        self.m, self.w, self.h, self.floor = m, w, h, h - 34
        self.t = 0.0
        self.x, self.y = self.bounds((m.x, m.y) if m.x >= 0 else (w * 0.88, self.floor))
        self.known, self.sites = {}, []
        self.here = self.target = None
        self.pose, self.until, self.since = "wave", 6, 0
        self.speech, self.speech_end, self.next_talk = "", 0, 26
        self.face = -1
        self.cursor = (-1000, -1000)
        self.last_move = self.last_pet = self.last_wave = -100.0
        self.wiggle = 0
        self.mouse_dx = 0
        self.star, self.score = None, 0
        self.fx = []
        self.dragging = False
        self.pause = False
        self.busy = False
        self.routine = []
        self.step_at = 0
        self.next_hop = 7
        self.next_repair = random.uniform(130, 250)
        self.before_repair = None
        self.visits = []
        self.night = False
        greeting = "Hi, I'm Pip! Right-click me or press Super + Alt + P."
        if m.saved:
            greeting = (
                "Say “roam” when you want me to fly!"
                if m.parked
                else "Back on duty! Super + Alt + P to chat."
            )
        self.say(greeting, 8, ambient=True)

    @property
    def size(self):
        # Shrink the suit on high shelves such as the Cyberdeck at y=48.
        return min(self.m.scale, max(2, int((self.y - 1) // 26)))

    @property
    def moving(self):
        return self.pose in ("fly", "follow", "play", "walk") or self.dragging

    def bounds(self, pos):
        s = self.m.scale
        return (clamp(pos[0], 12 * s + 3, self.w - 12 * s - 3), clamp(pos[1], 53, self.floor))

    def store(self, path=STATE):
        if self.before_repair:
            self.m.x, self.m.y = self.before_repair.x, self.before_repair.y
        else:
            self.m.x, self.m.y = round(self.x), round(self.y)
        self.m.save(path)

    def layout(self, layout):
        widgets, sites, self.floor, _ = layout
        self.known = {p.key: p for p in widgets}
        self.sites = sites
        if self.before_repair:
            return
        if self.m.background:
            self.sites = widgets or [s for s in sites if s.kind == "bar"]
            sites = self.sites
            if (
                not self.target
                and not self.here
                and self.sites
                and not self.routine
                and self.pose not in ("follow", "play", "held", "sleep", "launch")
                and not self.pause
            ):
                self.fly(min(self.sites, key=lambda a: math.dist((self.x, self.y), (a.x, a.y))))
        self.x, self.y = self.bounds((self.x, self.y))
        if self.pause or self.dragging or (self.m.parked and not self.m.background):
            return
        current = self.target or self.here
        if not current:
            return
        new = next((p for p in sites if p.key == current.key), None)
        if new and new != current:
            if self.target:
                self.target = new
            else:
                self.x, self.y = self.bounds((new.x, new.y))
                self.here = new
        elif not new and current.kind in ("widget", "roof", "edge"):
            self.here = None
            if self.target is None and self.pose not in ("sleep", "play", "follow"):
                self.next_hop = self.t + 1.6

    def say(self, text, duration=None, ambient=False):
        if ambient and (self.m.quiet or self.m.background or self.t < self.speech_end):
            return
        self.speech = text
        self.speech_end = self.t + (duration or clamp(2.4 + len(text) * 0.063, 4, 13))
        self.next_talk = self.t + random.uniform(52, 107)

    def set_pose(self, name, duration):
        self.pose, self.since, self.until = name, self.t, self.t + duration
        self.target = self.star = None

    def sparkle(self, kind="star", count=4, pos=None):
        x, y = pos or (self.x, self.y - 20 * self.size)
        for i in range(count):
            self.fx.append(
                (
                    kind,
                    self.t + i * 0.075,
                    x + random.randint(-22, 22),
                    y,
                    random.uniform(-25, 25),
                    random.uniform(26, 52),
                )
            )

    def gain(self, xp, fun=0):
        old = self.m.level
        self.m.xp += xp
        self.m.fun = min(100, self.m.fun + fun)
        if self.m.level > old:
            self.sparkle("star", 8)
            self.say(
                f"Level {self.m.level}! My garden grew!"
                if self.m.level >= len(SCARVES)
                else f"Level {self.m.level}! I can wear {SCARVES[self.m.level]} now!"
            )

    def pet(self):
        if self.pose == "sleep":
            return self.perform(["wake"])
        self.routine.clear()
        self.set_pose("love", 2.8)
        self.sparkle("heart", 4)
        self.say(
            random.choice(
                (
                    "High five!",
                    "You're my favorite copilot.",
                    "I like you too.",
                    "My favorite human!",
                    "Fist bump!",
                    "Boop!",
                )
            )
        )
        if self.t - self.last_pet > 4:
            self.gain(2, 7)
            self.last_pet = self.t
        return self.speech

    def mouse(self, cursor):
        dx, dy = cursor[0] - self.cursor[0], cursor[1] - self.cursor[1]
        if dx == dy == 0:
            return
        self.cursor = cursor
        distance = math.dist(cursor, (self.x, self.y - 13 * self.size))
        if distance < 190 and abs(dx) > 9 and dx * self.mouse_dx < 0 and self.t - self.last_move < 0.45:
            self.wiggle += 1
        if self.t - self.last_move > 0.6:
            self.wiggle = 0
        if abs(dx) > 9:
            self.mouse_dx = dx
        self.last_move = self.t
        if (
            self.dragging
            or self.pause
            or self.before_repair
            or self.pose in ("sleep", "play", "eat", "follow", "launch")
        ):
            return
        if self.wiggle >= 3 and self.t - self.last_wave > 9 and not self.moving:
            self.wiggle, self.last_wave = 0, self.t
            self.set_pose("wave", 2.5)
            self.sparkle("heart", 2)
            self.say("Hi! Is that a wave?", ambient=True)
            self.gain(1, 3)
        if distance < 280 and abs(cursor[0] - self.x) > 8 and not self.moving:
            self.face = 1 if cursor[0] > self.x else -1

    def drag(self, x, y):
        self.routine.clear()
        self.dragging = True
        self.here = None
        self.set_pose("held", 1)
        self.x, self.y = self.bounds((x, y))

    def drop(self):
        self.dragging = False
        self.sparkle("star", 3)
        self.set_pose("land", 0.45)
        self.next_hop = self.t + 19
        if self.sites:
            nearest = min(self.sites, key=lambda p: math.dist((self.x, self.y), (p.x, p.y)))
            if math.dist((self.x, self.y), (nearest.x, nearest.y)) < 100:
                self.fly(nearest)

    def fly(self, p):
        dx, dy = self.bounds((p.x, p.y))
        distance = math.dist((dx, dy), (self.x, self.y))
        self.set_pose(
            "walk" if abs(dy - self.y) < 3 and distance < 240 else "fly",
            clamp(distance / 430 + 0.44, 0.6, 3.8),
        )
        self.start = (self.x, self.y)
        self.arc = min(102, distance * 0.19, max(0, min(dy, self.y) - 24 * self.m.scale))
        self.here = None
        self.target = p
        self.face = 1 if dx > self.x else -1

    def choose(self):
        options = [p for p in self.sites if math.dist((p.x, p.y), (self.x, self.y)) > 105]
        if not options:
            return Site(
                "sky",
                int(self.w * random.uniform(0.13, 0.87)),
                int(self.h * random.uniform(0.27, 0.8)),
                "sky",
            )
        weights = {"widget": 10, "edge": 2, "roof": 6, "bar": 3}
        return random.choices(
            options, weights=[weights[p.kind] * (0.12 if p.key in self.visits else 1) for p in options]
        )[0]

    def arrive(self):
        p = self.target
        self.x, self.y = self.bounds((p.x, p.y))
        self.here = p
        self.visits = (self.visits + [p.key])[-4:]
        self.set_pose("land", 0.4)
        self.next_hop = self.t + random.uniform(12, 27) * (
            1 if any(s.kind == "widget" for s in self.sites) else 1.75
        )
        if p.kind == "bench":
            self.set_pose("repair", 23)
            self.face = 1
            return
        if p.key in WIDGETS:
            if p.key not in self.m.visited:
                self.m.visited.append(p.key)
                self.sparkle("star", 5)
                self.gain(5, 3)
            if self.t > self.next_talk - 25 or random.random() < 0.25:
                self.say(WIDGETS[p.key][2], ambient=True)
            if self.m.background:
                self.set_pose("sit", random.uniform(15, 35))
                return
            self.set_pose(
                {
                    "media": "sing",
                    "weather": "sniff",
                    "notes": "read",
                    "todo": "read",
                    "visualizer": "dance",
                    "cyberdeck": "watch",
                    "clock": "wave",
                }.get(p.key, "watch"),
                4,
            )
        elif p.kind == "bar" and random.random() < 0.55 and not self.m.parked:
            self.set_pose("stretch", 2.6)

    def next_star(self):
        x = self.w * random.uniform(0.15, 0.85)
        y = self.floor * random.uniform(0.22, 0.85)
        self.star = (x, y)
        self.here = None

    def repair(self):
        if self.before_repair:
            return
        self.next_repair = self.t + random.uniform(240, 430)
        self.before_repair = self.here or Site("return", round(self.x), round(self.y), "return")
        self.routine.clear()
        self.speech = ""
        self.fly(Site("bench", 42 * self.m.scale, self.floor - 3, "bench"))

    def cancel_repair(self):
        if self.before_repair:
            self.x, self.y = self.bounds((self.before_repair.x, self.before_repair.y))
            self.here = self.before_repair if self.before_repair.kind != "return" else None
            self.before_repair = None
            self.set_pose("idle", 3)

    def act(self, action):
        m = self.m
        self.next_hop = self.t + 18
        if action in self.known:
            self.fly(self.known[action])
            text = f"Off to {WIDGETS[action][0]}!"
        elif action in ("up", "down", "home", "fly"):
            if action == "home":
                p = Site("home", int(self.w * 0.88), self.floor, "bar")
            elif action == "fly":
                p = self.choose()
            else:
                sign = 1 if action == "down" else -1
                choices = [p for p in self.sites if sign * (p.y - self.y) > 80]
                p = (
                    min(choices, key=lambda p: abs(p.x - self.x) + 0.32 * abs(p.y - self.y))
                    if choices
                    else Site("sky", int(self.x), self.floor if sign == 1 else 90, "sky")
                )
            self.fly(p)
            text = {
                "up": "Up we go!",
                "down": "Coming in to land!",
                "home": "Home sweet home.",
                "fly": "Boot jets online!",
            }[action]
        elif action == "follow":
            self.here = None
            self.set_pose("follow", 26)
            text = "Lead the way! I'll follow your arrow."
        elif action == "play":
            self.set_pose("play", 36)
            self.score = 0
            self.next_star()
            text = "Sweep your pointer over 5 golden stars!"
        elif action == "eat":
            m.food = min(100, m.food + 34)
            self.set_pose("eat", 4.5)
            self.gain(3, 3)
            text = random.choice(
                ("Berry break!", "A snack for the road.", "Nom nom nom!", "Saved you the last bite.")
            )
        elif action == "sleep":
            self.set_pose("sleep", 135 if self.night else 95)
            text = "Nap time. Tap me to wake me."
        elif action == "wake":
            self.set_pose("stretch", 3.2)
            text = "Big stretch! I'm back."
        elif action in ("stay", "roam"):
            m.parked = action == "stay"
            self.set_pose("watch", 2)
            self.next_hop = self.t + 2
            text = "I'll stay right here." if m.parked else "Back to exploring!"
        elif action == "love":
            return self.pet()
        elif action in ("dance", "sing", "stretch", "read"):
            self.set_pose(action, 6)
            self.gain(2, 6)
            text = {
                "dance": "One, two, wiggle!",
                "sing": "La la la... ♪",
                "stretch": "All the way to my toes!",
                "read": "Just one more chapter.",
            }[action]
        else:
            return ""
        self.say(text)
        return text

    def approach(self, dest, dt, speed):
        x, y = self.bounds(dest)
        d = math.dist((x, y), (self.x, self.y))
        if abs(x - self.x) > 4:
            self.face = 1 if x > self.x else -1
        step = min(1, dt * speed / max(1, d))
        self.x += (x - self.x) * step
        self.y += (y - self.y) * step

    def perform(self, actions):
        self.cancel_repair()
        self.routine = list(actions[1:5])
        text = self.act(actions[0])
        self.step_at = self.until + 0.55
        return text

    def decide(self):
        m = self.m
        if self.pose == "repair" and self.before_repair:
            back = self.before_repair
            self.before_repair = None
            self.fly(back)
            self.sparkle("star", 4)
        elif self.pose == "sleep":
            self.set_pose("stretch", 3.8)
            self.say("I dreamed I could fly. Oh, wait!", ambient=True)
        elif m.energy < 21 or (self.night and m.energy < 48):
            self.set_pose("sleep", random.uniform(115, 170))
            self.say("Just resting my eyes...", ambient=True)
        elif m.food < 26:
            m.food += 43
            self.set_pose("eat", 5)
            self.say("Found a berry in my bag!", ambient=True)
        elif (
            self.t >= self.next_repair
            and not self.routine
            and (not m.parked or m.background)
            and (m.background or any(s.kind == "widget" for s in self.sites))
        ):
            self.repair()
        elif not m.parked and not m.background and self.t >= self.next_hop:
            if random.random() < 0.18 and self.t - self.last_move < 1 and self.t - self.last_wave > 24:
                self.here = None
                self.set_pose("follow", 4.8)
                self.last_wave = self.t
            else:
                self.fly(self.choose())
        elif m.fun < 30:
            self.set_pose("butterfly", 8)
            self.say("I made a tiny friend!", ambient=True)
            m.fun += 30
        elif m.background and self.pose != "sit":
            self.set_pose("sit", random.uniform(15, 35))
        elif self.pose not in ("idle", "sit"):
            if self.pose == "follow" and not m.parked:
                self.next_hop = self.t + 4
            self.set_pose("idle", random.uniform(2, 5))
        else:
            self.set_pose(random.choice(POSES), random.uniform(3, 6))
            if self.t >= self.next_talk:
                self.say(random.choice(WISPS), ambient=True)

    def tick(self, dt):
        self.t += dt
        m = self.m
        self.fx = [f for f in self.fx if self.t - f[1] < 1.15]
        if self.t > self.speech_end:
            self.speech = ""
        if self.pause or self.dragging or self.busy:
            self.since += dt
            self.until += dt
            self.next_hop += dt
            self.step_at += dt
            return
        if self.routine and self.t > self.step_at:
            self.perform(self.routine)
        m.food = max(0, m.food - dt * 0.022)
        m.fun = max(0, m.fun - dt * 0.018)
        m.energy = clamp(
            m.energy + dt * (0.65 if self.pose == "sleep" else -0.034 if self.moving else -0.014), 0, 100
        )
        if self.target:
            t = clamp((self.t - self.since) / (self.until - self.since), 0, 1)
            k = t * t * (3 - 2 * t)
            x, y = self.bounds((self.target.x, self.target.y))
            sx, sy = self.start
            self.x, self.y = self.bounds(
                (sx + (x - sx) * k, sy + (y - sy) * k - self.arc * math.sin(math.pi * t))
            )
            if t >= 1:
                self.arrive()
            return
        if self.pose == "follow":
            x, y = self.cursor
            if 0 <= x < self.w and 0 <= y < self.h:
                self.approach(
                    (x + (-75 if x > self.w / 2 else 75), y + 28 + 8 * math.sin(self.t * 4)), dt, 480
                )
                if abs(x - self.x) < 90:
                    self.face = 1 if x > self.x else -1
        if self.pose == "play":
            x, y = self.star
            self.approach((x + (-76 if x > self.w / 2 else 76), y + 30), dt, 395)
            if math.dist(self.cursor, self.star) < 33:
                self.score += 1
                m.stars += 1
                self.sparkle("star", 6, self.star)
                self.gain(3, 6)
                if self.score < 5:
                    self.next_star()
                else:
                    self.until = self.t
            if self.t >= self.until:
                self.set_pose("dance" if self.score == 5 else "wave", 4)
                self.say(
                    f"{self.score} of 5 stars! " + ("We did it!" if self.score == 5 else "Another round?")
                )
                self.next_hop = self.t + 6
                return
        if self.t >= self.until:
            self.decide()
