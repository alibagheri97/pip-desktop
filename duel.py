"""A short, pointer-controlled laser tag match. Game logic also runs off screen."""

import math
import random

import cairo

from art import (
    CREAM,
    GOLD,
    INK,
    LEMON,
    MINT,
    PINK,
    SKY,
    WHITE,
    box,
    icon,
    rgb,
    soft,
)
from panel import label
from pilot import ICE, PETROL, TURQ, glove, pilot
from world import clamp

W, H = 792, 496
DEEP = "#16142f"
NAVY = "#262448"
HOT = "#ff648e"
BLUE = "#58dfef"
BASE = 422
FLOOR = 454


def beam(c, source, target, color, power=1):
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for size, alpha, shade in ((19, 0.14, color), (9, 0.32, color), (5, 0.95, color), (2, 0.96, WHITE)):
        c.set_line_width(size)
        c.set_source_rgba(*rgb(shade), alpha * power)
        c.move_to(*source)
        c.line_to(*target)
        c.stroke()
    c.restore()


def scenery():
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(bg)
    r = random.Random(582)
    c.set_antialias(cairo.ANTIALIAS_NONE)
    for n, color in enumerate(
        (
            "#211d46",
            "#292255",
            "#30245f",
            "#392965",
            "#4a3476",
            "#60428b",
            "#804e95",
            "#ad619d",
            "#d275a0",
            "#f0989c",
            "#ffc098",
        )
    ):
        box(c, 0, n * 34, W, 34, color)
    for _ in range(90):
        x, y = r.randrange(W), r.randrange(50, 300)
        box(c, x, y, 2, 2, WHITE, r.uniform(0.22, 0.75))
    # Sunset, clouds, and three layers of the city at dusk.
    for j in range(-39, 40):
        d = round(math.sqrt(39**2 - j * j)) * 2
        if j < 0 or j % 5 > j // 14:
            box(c, 597 - d, 286 + 2 * j, 2 * d, 2, LEMON if j < 0 else "#ffbd76")
    for x, y in ((42, 170), (282, 222), (659, 154), (458, 252), (89, 249), (366, 115)):
        for i in range(4):
            box(c, x + 10 * i, y + 4 * i, r.randrange(32, 108), 4, "#efadd6", 0.22)
    for j, clr in enumerate(("#664c86", "#423467", "#282447")):
        x = -4
        while x < W:
            w = r.randrange(8, 21) * 2
            y = r.randrange(255 + j * 48, 354 + j * 37)
            box(c, x, y, w, H - y, clr)
            if r.random() < 0.45:
                box(c, x + w // 2, y - 14, 2, 15, clr)
                box(c, x + w // 2, y - 16, 2, 2, GOLD)
            for a in range(x + 4, x + w - 5, 8):
                for b in range(y + 6, 419, 10):
                    if r.random() < 0.36:
                        box(c, a, b, 4, 4, r.choice((SKY, PINK, LEMON)), 0.28 + j * 0.15)
            x += w + 2
    box(c, 0, 410, W, 50, DEEP)
    for x in range(-160, W + 160, 44):
        c.set_source_rgb(*rgb("#493568"))
        c.set_line_width(2)
        c.move_to(x, 410)
        c.line_to(x + (x - 396) * 0.35, 457)
        c.stroke()
    for y in (410, 418, 432, 452):
        box(c, 0, y, W, 2, "#735197")
    return bg


def ship(c, x, y, t):
    c.save()
    c.translate(round(x), round(y))
    c.scale(2, 2)
    for side in (-1, 1):
        c.save()
        c.scale(side, 1)
        for i in range(10):
            box(c, 2 + i, -5 + i, 1, 11 - i // 2, INK)
            box(c, 2 + i, -4 + i, 1, 8 - i // 2, HOT if i < 7 else "#c04177")
        box(c, 5, 4, 4, 4, INK)
        box(c, 6, 6, 2, 3 + int(t * 18) % 3, GOLD)
        box(c, 6, 6, 2, 2, LEMON)
        box(c, 9, -2, 2, 7, INK)
        box(c, 9, -2, 2, 3, CREAM)
        c.restore()
    soft(c, -4, -10, 9, 16, 2, INK)
    soft(c, -3, -9, 7, 12, 2, CREAM)
    soft(c, -2, -6, 5, 7, 1, PETROL)
    box(c, -1, -5, 3, 4, SKY)
    box(c, -1, -5, 1, 3, WHITE)
    box(c, -2, 3, 5, 1, HOT)
    c.restore()


class Duel:
    def __init__(self, scarf=0):
        self.scarf = scarf
        self.t = 0.0
        self.x = 220
        self.y = 154
        self.sx = W / 2
        self.sx_goal = W / 2
        self.lives = [5, 5]
        self.stage = "ready"
        self.next_lock = 2.3
        self.lock = None
        self.shots = []
        self.particles = []
        self.cool = 0
        self.hurt = [-5.0, -5.0]
        self.bg = scenery()
        self.face = 1

    def aim(self, x):
        self.sx_goal = clamp(x, 30, W - 30)

    @property
    def hand(self):
        return self.x + self.face * 40, self.y - 11

    def hit(self, side, x, y, color):
        self.hurt[side] = self.t
        self.lives[side] = max(0, self.lives[side] - 1)
        for i in range(19):
            a = random.uniform(0, math.tau)
            v = random.uniform(55, 210)
            self.particles.append(
                (self.t, x, y, v * math.cos(a), v * math.sin(a), random.choice((WHITE, color, GOLD)))
            )
        if self.lives[side] == 0:
            self.stage = "won" if side == 0 else "lost"

    def click(self, x, y):
        if x >= W - 48 and y <= 50:
            return "exit"
        self.aim(x)
        if self.stage in ("won", "lost"):
            if 257 <= x <= 389 and 275 <= y <= 314:
                return "again"
            if 403 <= x <= 535 and 275 <= y <= 314:
                return "exit"
            return
        if self.stage == "ready":
            self.stage = "play"
            self.next_lock = self.t + 1.6
            self.sx = self.sx_goal
            return
        if self.t < self.cool:
            return
        self.cool = self.t + 0.39
        hit = abs(self.sx - self.x) <= 36 and self.t - self.hurt[0] > 0.62
        self.shots.append((self.t, (self.sx, BASE - 17), (self.sx, self.y if hit else 52), HOT))
        if hit:
            self.hit(0, self.x, self.y, HOT)

    def update(self, dt):
        self.t += dt
        t = self.t
        self.particles = [f for f in self.particles if t - f[0] < 0.5]
        self.shots = [a for a in self.shots if t - a[0] < 0.23]
        self.sx += clamp(self.sx_goal - self.sx, -dt * 1120, dt * 1120)
        if self.stage != "play":
            return
        if self.lock is None:
            self.x += clamp(
                W / 2 + 273 * math.sin(t * 1.35) + 27 * math.cos(t * 2.7) - self.x, -dt * 300, dt * 300
            )
            self.y = 141 + 29 * math.sin(t * 3.1)
            self.face = 1 if self.x < self.sx else -1
            if t >= self.next_lock:
                self.lock = self.sx
                self.fire_at = t + 0.78 - 0.05 * (5 - self.lives[0])
        elif t >= self.fire_at:
            self.shots.append((t, self.hand, (self.lock, BASE + 15), BLUE))
            if abs(self.lock - self.sx) < 37:
                self.hit(1, self.sx, BASE, BLUE)
            self.next_lock = t + 1.12
            self.lock = None

    def draw(self, c):
        c.set_source_surface(self.bg)
        c.paint()
        t = self.t
        for i in range(14):
            if math.sin(t * 2 + i * 19) > 0.38:
                icon(c, "spark", 36 + (i * 137) % 739, 64 + (i * 77) % 183, 1)
        if self.stage == "play":
            for y in range(65, 400, 16):
                box(c, round(self.sx) - 1, y, 2, 6, HOT, 0.52)
        if self.lock is not None and self.stage == "play":
            remain = max(0, self.fire_at - t)
            c.save()
            c.set_source_rgba(*rgb(BLUE), 0.85)
            c.set_line_width(2)
            c.set_dash((5, 7))
            c.move_to(*self.hand)
            c.line_to(self.lock, BASE)
            c.stroke()
            c.arc(self.lock, BASE, max(16, 54 * remain), 0, math.tau)
            c.stroke()
            c.restore()
            label(c, "MOVE!", self.lock - 40, 365, 14, ICE, True, 80, True)
        px, py = round(self.x), round(self.y)
        if t - self.hurt[0] < 0.25:
            py -= round(10 * math.sin((t - self.hurt[0]) * 12))
        pilot(c, px, py + 38, 3, t, "fly", self.face, self.scarf)
        if self.lock is not None or any(a[3] == BLUE for a in self.shots):
            hx, hy = self.hand
            c.save()
            c.translate(round(hx), round(hy))
            c.scale(self.face * 3, 3)
            box(c, -4, -1, 5, 4, INK)
            box(c, -4, 0, 6, 2, TURQ)
            glove(c, -1, -1, 1)
            box(c, 1, 1, 2, 2, WHITE)
            c.restore()
            icon(c, "spark", hx - 6, hy - 6, 3)
        ship(c, self.sx, BASE, t)
        for born, a, b, col in self.shots:
            beam(c, a, b, col, max(0, 1 - (t - born) * 3.9))
        for born, x, y, vx, vy, col in self.particles:
            dt = t - born
            box(c, round(x + dt * vx), round(y + dt * vy + dt * dt * 240), 4, 4, col, 1 - dt * 1.9)
        box(c, 0, 0, W, 49, DEEP)
        box(c, 0, 48, W, 2, "#534477")
        label(c, "PIP", 20, 14, 16, BLUE)
        label(c, "YOU", 553, 14, 16, PINK)
        for n in range(5):
            for j, color in enumerate((BLUE, HOT)):
                soft(c, 65 + 543 * j + n * 23, 18, 19, 14, 2, color if n < self.lives[j] else "#4b395e")
        label(c, "LASER TAG", 0, 10, 21, CREAM, True, W, True)
        soft(c, W - 42, 9, 31, 31, 3, "#51446c")
        label(c, "×", W - 42, 10, 20, CREAM, True, 31, True)
        box(c, 0, FLOOR, W, H - FLOOR, DEEP)
        label(
            c,
            "Move to dodge   ·   Line up below Pip and click to fire   ·   Esc to exit",
            0,
            466,
            15,
            CREAM,
            True,
            W,
            True,
        )
        if self.stage == "ready":
            soft(c, 206, 214, 380, 84, 6, DEEP)
            label(c, "Think you can dodge my glove beams?", 0, 228, 17, CREAM, True, W, True)
            label(c, "CLICK TO START", 0, 258, 17, GOLD, True, W, True)
        elif self.stage in ("won", "lost"):
            soft(c, 208, 184, 376, 150, 6, DEEP)
            label(
                c,
                "You won!" if self.stage == "won" else "Pip wins this round",
                0,
                202,
                26,
                GOLD,
                True,
                W,
                True,
            )
            label(
                c,
                "Nice flying, copilot."
                if self.stage == "won"
                else "Try moving when the blue line locks on.",
                0,
                239,
                15,
                CREAM,
                True,
                W,
                True,
            )
            for x, name in ((257, "Play again"), (403, "Done")):
                soft(c, x, 275, 132, 39, 4, MINT if x == 257 else CREAM)
                label(c, name, x, 284, 16, INK, True, 132, True)
