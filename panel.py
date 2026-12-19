"""Small garden and pocket journal, drawn on the same input-shaped surface."""

import math
import random

import cairo
import gi

from pilot import pilot

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo

from art import (
    BLUSH,
    CREAM,
    GOLD,
    INK,
    LEMON,
    LINE,
    MINT,
    PINK,
    SKY,
    WHITE,
    box,
    dot,
    icon,
    rgb,
    soft,
)
from art import SCARVES as COLORS
from life import SCARVES, WIDGETS, clamp

PAPER = "#fff3db"
FAINT = "#eed9bd"
MUTED = "#756076"
DARK = "#372b52"
WIDTH, HEIGHT = 342, 388


def label(c, text, x, y, size=14, color=INK, bold=True, width=None, center=False, wrap=False):
    layout = PangoCairo.create_layout(c)
    font = Pango.FontDescription("Lato Heavy" if bold else "Lato Semibold")
    font.set_absolute_size(size * Pango.SCALE)
    layout.set_font_description(font)
    layout.set_text(text, -1)
    if width:
        layout.set_width(width * Pango.SCALE)
        if wrap:
            layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        else:
            layout.set_ellipsize(Pango.EllipsizeMode.END)
        if center:
            layout.set_alignment(Pango.Alignment.CENTER)
    if x is not None:
        c.set_source_rgb(*rgb(color))
        c.move_to(round(x), round(y))
        PangoCairo.show_layout(c, layout)
    return layout.get_pixel_size()


def frame(c, x, y, w, h, fill=PAPER, shadow=True):
    for off, col in ((0, INK), (2, CREAM), (4, fill)):
        if not off and shadow:
            soft(c, x + 3, y + 5, w, h, 5, INK)
        soft(c, x + off, y + off, w - 2 * off, h - 2 * off, 5 - off, col)


def garden(c, x, y, t, m, night):
    """A 160 x 52 pixel home that gains plants as the friendship grows."""
    c.save()
    c.translate(x, y)
    c.scale(2, 2)
    c.rectangle(0, 0, 160, 52)
    c.clip()
    c.set_antialias(cairo.ANTIALIAS_NONE)
    rng = random.Random(274)
    sky = (
        ["#423d80", "#584d94", "#6965ae", "#8983be", "#b99ac9", "#f6c1be"]
        if night
        else ["#64bce7", "#78cbed", "#94ddfa", "#b5eafa", "#cdf7f4", "#fff0d6"]
    )
    for i, clr in enumerate(sky):
        box(c, 0, i * 6, 160, 7, clr)
    soft(c, 105, 6, 14, 14, 4, LEMON)
    if night:
        soft(c, 110, 4, 12, 12, 3, sky[1])
        for i in range(24):
            a, b = rng.randrange(160), rng.randrange(25)
            dot(c, a, b, LEMON if math.sin(t * 2 + a) > 0.1 else "#e2d4ed")
    for x0, y0 in ((14, 12), (64, 6), (123, 16), (83, 19), (38, 9)):
        x0 += int(math.sin(t * 0.12 + y0) * 3)
        color = "#b4a1d9" if night else WHITE
        soft(c, x0, y0, 20, 3, 1, color)
        soft(c, x0 + 4, y0 - 3, 8, 4, 1, color)
        box(c, x0 + 10, y0 - 1, 6, 3, color)
    for i in range(2):
        for a in range(0, 160, 2):
            top = int(24 + 7 * i + math.sin(a * 0.108 + i * 7) * 4 + math.cos(a * 0.21 + i * 6) * 2)
            box(c, a, top, 2, 20, (("#70699c", "#464b80") if night else ("#83bfbb", "#569b95"))[i])
    # Pond, reflections, grassy banks.
    box(c, 0, 34, 160, 18, "#667cd0" if night else "#59c3e3")
    for i in range(30):
        box(c, rng.randrange(160), rng.randrange(35, 51), rng.randrange(2, 10), 1, "#a4e7ef", 0.6)
    for a in range(0, 160, 2):
        top = 34 + int(math.sin(a * 0.08) * 2) + (7 if 72 < a < 99 else 0)
        if 77 < a < 99:
            top += int(8 * math.sin((a - 78) / 21 * math.pi))
        box(c, a, top, 2, 18, "#41797c" if night else "#49a886")
        box(c, a, top, 2, 2, "#93cc95" if night else "#b1e583")
        box(c, a, top + 3, 2, 1, "#62b88f")
    # Path with stepping stones, and a berry-roofed cottage.
    for i in range(8):
        box(c, 38 + round(math.sin(i * 0.65) * 5) - i // 2, 36 + 2 * i, 9 + i, 2, "#f7ca90")
    box(c, 27, 19, 29, 19, INK)
    box(c, 28, 21, 27, 16, "#ed997a")
    box(c, 28, 25, 26, 10, "#ffd690")
    box(c, 50, 10, 5, 10, LINE)
    box(c, 49, 10, 7, 2, INK)
    for j in range(16):
        width = 4 + 2 * j
        box(c, 41 - width // 2, 9 + j, width, 1, INK)
        if j > 0 and j < 15:
            box(
                c,
                43 - width // 2,
                9 + j,
                width - 4,
                1,
                ("#ff8799" if j % 4 else "#d45070") if j < 12 else "#b7406a",
            )
            dot(c, 43 - width // 2, 9 + j, BLUSH)
    for i in range(3):
        q = (t * 0.35 + i * 0.33) % 1
        box(c, 51 + int(q * 7), 8 - int(10 * q), 3, 2, CREAM, 1 - q)
    soft(c, 36, 26, 9, 12, 2, INK)
    soft(c, 37, 27, 7, 10, 1, "#874655")
    dot(c, 42, 32, GOLD)
    for a, b in ((29, 27), (47, 27), (38, 16)):
        soft(c, a, b, 6, 6, 1, LINE)
        box(c, a + 1, b + 1, 4, 4, LEMON)
        box(c, a + 3, b + 1, 1, 4, GOLD)
        box(c, a + 1, b + 2, 4, 1, GOLD)
    # Trees
    for a, b in ((7, 19), (142, 12), (126, 23)):
        box(c, a + 5, b + 6, 4, 17, LINE)
        box(c, a + 6, b + 7, 2, 16, "#ad6a68")
        for u, v in ((-3, 5), (3, 3), (7, 6), (1, 0)):
            soft(c, a + u, b + v, 13, 12, 3, "#244d65")
            soft(c, a + u, b + v, 12, 10, 3, "#36887b")
            soft(c, a + u + 1, b + v, 9, 6, 2, "#5cc494")
            box(c, a + u + 3, b + v + 1, 3, 1, "#ade788")
        for u, v in ((1, 9), (5, 5), (11, 11)):
            box(c, a + u, b + v, 2, 2, "#ff7b88")
    for i in range(24):
        a, b = rng.randrange(160), rng.randrange(39, 51)
        if 26 < a < 50 or 72 < a < 105:
            continue
        box(c, a, b, 1, 2, "#b5e891")
        dot(c, a + 1, b + 1, "#b5e891")
    for i in range(min(9, m.level + 1)):
        a, b = [
            (18, 39),
            (119, 41),
            (59, 42),
            (134, 38),
            (9, 45),
            (66, 38),
            (149, 42),
            (110, 40),
            (50, 40),
        ][i]
        box(c, a + 2, b + 3, 1, 4, "#205067")
        icon(c, "flower", a, b)
    pilot(c, 68, 39, 1, t, "idle", 1, m.scarf)
    for j in range(5):
        a = round(14 + 32 * j + math.cos(t + j * 7) * 5)
        b = round(27 + math.sin(t * 1.7 + j * 7) * 7)
        if math.sin(t * 2 + j * 13) > 0.55:
            icon(c, "spark", a, b)
    c.restore()


def bubble(c, p):
    if not p.speech:
        return
    limit = min(p.w - 50, 236)
    w0, _ = label(c, p.speech, None, 0, 15)
    tw = min(w0 + 2, limit)
    _, th = label(c, p.speech, None, 0, 15, width=tw, wrap=True)
    w, h = tw + 28, th + 20
    x = round(clamp(p.x - w / 2, 6, p.w - w - 9))
    above = p.y - p.size * 27 - h - 14 > 3
    y = round(p.y - p.size * 27 - h - 14 if above else p.y + 14)
    frame(c, x, y, w, h, CREAM, False)
    tx = round(clamp(p.x, x + 16, x + w - 16))
    for j in range(6):
        yy = y + h + 2 * j - 2 if above else y - 2 * j
        box(c, tx + j * 2 - 10, yy, 22 - 4 * j, 2, INK)
        if j < 5:
            box(c, tx + j * 2 - 8, yy, 18 - 4 * j, 2, CREAM)
    label(c, p.speech, x + 14, y + 9, 15, INK, True, tw, True, True)


class Panel:
    def __init__(self):
        self.opened = False
        self.page = "Home"
        self.hover = None
        self.buttons = {}
        self.x = self.y = 0
        self.garden_key = None

    def place(self, p):
        x = p.x + 17 * p.m.scale + 14
        if x + WIDTH > p.w - 8:
            x = p.x - 17 * p.m.scale - WIDTH - 14
        self.x = round(clamp(x, 8, p.w - WIDTH - 10))
        self.y = round(clamp(p.y - HEIGHT * 0.65, 8, p.floor - HEIGHT - 10))

    def hit(self, x, y):
        for k, (a, b, w, h) in self.buttons.items():
            if a <= x - self.x < a + w and b <= y - self.y < b + h:
                return k

    def draw(self, c, p):
        self.buttons.clear()
        c.save()
        c.translate(self.x, self.y)
        frame(c, 0, 0, WIDTH, HEIGHT)
        m = p.m

        def button(key, x, y, w, h, name, art=None, fill="#ffe5bf", text=INK):
            self.buttons[key] = (x, y, w, h)
            active = self.hover == key
            soft(c, x, y + 2, w, h, 3, INK)
            soft(c, x, y, w, h, 3, INK)
            soft(c, x + 2, y + 2, w - 4, h - 4, 2, WHITE if active else fill)
            if art:
                icon(c, art, x + 9, y + (h - 18) // 2, 2)
            left = 26 if art else 0
            label(
                c,
                name,
                x + left,
                y + (h - 17) // 2,
                14,
                text if not active else INK,
                True,
                w - left,
                True,
            )

        icon(c, "heart", 15, 17, 2)
        label(c, "Pip", 39, 11, 20)
        label(c, f"Lv. {m.level}   ·   {m.mood}", 82, 15, 14, MUTED)
        icon(c, "star", 235, 13, 2)
        label(c, str(m.stars), 258, 15, 14, INK, width=37)
        button("close", 300, 10, 28, 25, "×", fill=BLUSH)
        soft(c, 9, 43, 324, 108, 2, INK)
        key = (int(p.t * 3), m.level, m.scarf, p.night)
        if key != self.garden_key:
            self.scene = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 104)
            garden(cairo.Context(self.scene), 0, 0, p.t, p.m, p.night)
            self.garden_key = key
        c.set_source_surface(self.scene, 11, 45)
        c.paint()
        for i, page in enumerate(("Home", "Journal", "Settings")):
            x = 13 + 106 * i
            self.buttons[page] = (x, 157, 104, 27)
            if self.page == page or self.hover == page:
                soft(c, x, 157, 104, 27, 3, INK if self.page == page else FAINT)
            label(c, page, x, 161, 14, CREAM if self.page == page else INK, True, 104, True)
        if self.page == "Home":
            for i, (name, amt, color) in enumerate(
                (("Food", m.food, "#ff8786"), ("Energy", m.energy, GOLD), ("Fun", m.fun, MINT))
            ):
                x = 17 + i * 105
                label(c, name, x, 196, 13)
                label(c, str(round(amt)), x + 66, 196, 13, MUTED)
                soft(c, x, 216, 95, 11, 2, INK)
                box(c, x + 2, 218, 91, 7, FAINT)
                box(c, x + 2, 218, round(91 * amt / 100), 7, color)
            for i, (act, name, art, fill) in enumerate(
                (
                    ("eat", "Feed", "berry", "#ffbfac"),
                    ("duel", "Lasers", "play", MINT),
                    (
                        "wake" if p.pose == "sleep" else "sleep",
                        "Wake" if p.pose == "sleep" else "Nap",
                        "moon",
                        "#d3c4ff",
                    ),
                    ("follow", "Follow", "wing", "#b8e3fc"),
                    ("dance", "Dance", "note", "#ffc7d9"),
                    ("fly", "Explore", "leaf", "#c6e7ad"),
                )
            ):
                button(act, 14 + i % 3 * 106, 240 + i // 3 * 39, 100, 31, name, art, fill)
            button("chat", 14, 321, 312, 34, "Chat with Pip     ·     Super + Alt + P", "chat", GOLD)
            self.buttons["hide"] = (15, 357, 312, 26)
            if self.hover == "hide":
                soft(c, 15, 358, 312, 24, 3, FAINT)
            label(c, "Dismiss Pip    ·    Super + Alt + H", 0, 361, 14, LINE, True, WIDTH, True)
        elif self.page == "Journal":
            label(c, "Friendship", 17, 194, 15)
            label(c, f"{m.xp % 40} / 40 XP", 238, 196, 13, MUTED)
            soft(c, 16, 218, 309, 10, 2, LINE)
            box(c, 18, 220, round(305 * (m.xp % 40) / 40), 6, PINK)
            found = [WIDGETS[key][3] for key in m.visited]
            label(c, f"Widget finds  ·  {len(found)}", 17, 239, 14)
            label(
                c,
                "   ·   ".join(found[-4:]) or "Visit a widget to find a keepsake.",
                17,
                262,
                14,
                MUTED,
                False,
                305,
                False,
                True,
            )
            button("discover", 15, 311, 150, 33, "Find a spot", "wing", SKY)
            button("scarf", 177, 311, 149, 33, SCARVES[m.scarf] + " scarf", fill=COLORS[m.scarf][0])
            label(c, "Level up with visits, games and high fives.", 0, 358, 13, MUTED, True, WIDTH, True)
        else:
            for i, (key, name) in enumerate(
                (
                    ("roam" if m.parked else "stay", "Staying put" if m.parked else "Roaming"),
                    ("quiet", "Quiet" if m.quiet else "Chatty"),
                    ("scale", "Size   " + str(m.scale) + "×"),
                    ("login", "At login   " + ("On" if m.login else "Off")),
                    (
                        "front" if m.background else "desktop",
                        "Bring to front" if m.background else "Go behind apps",
                    ),
                    ("quit", "Quit Pip"),
                )
            ):
                button(
                    key,
                    15 + i % 2 * 157,
                    199 + i // 2 * 42,
                    151,
                    33,
                    name,
                    fill=BLUSH if key == "quit" else "#ffdfb4",
                )
            button("repair", 15, 325, 151, 33, "Fix suit", fill=SKY)
            button("play", 172, 325, 151, 33, "Catch stars", fill=MINT)
        c.restore()
