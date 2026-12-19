"""Original pixel sprites. One drawing unit is one unscaled pixel."""

import math
from functools import lru_cache

import cairo

INK = "#292442"
LINE = "#49375d"
CREAM = "#fff8e6"
SHADE = "#e4d7ed"
PINK = "#ff91a9"
BLUSH = "#ffb5af"
GOLD = "#ffca59"
LEMON = "#fff7a1"
SKY = "#8edfff"
MINT = "#70e6c6"
TEAL = "#298e98"
VIOLET = "#ab95e6"
WHITE = "#ffffff"
SCARVES = (
    (MINT, TEAL),
    ("#ff956e", "#c74f65"),
    ("#cf95fa", "#8050ba"),
    ("#ffcf51", "#da782f"),
    ("#7acaff", "#4973cb"),
)


@lru_cache(maxsize=256)
def rgb(code):
    return tuple(int(code[i : i + 2], 16) / 255 for i in (1, 3, 5))


def box(c, x, y, w, h, color, alpha=1):
    c.set_source_rgba(*rgb(color), alpha)
    c.rectangle(x, y, w, h)
    c.fill()


def dot(c, x, y, color):
    box(c, x, y, 1, 1, color)


def soft(c, x, y, w, h, r, color):
    # Stepped corners keep the silhouette sharp on both light and dark wallpapers.
    box(c, x + r, y, w - 2 * r, h, color)
    box(c, x, y + r, r, h - 2 * r, color)
    box(c, x + w - r, y + r, r, h - 2 * r, color)
    if r > 1:
        box(c, x + 1, y + 1, w - 2, h - 2, color)


def icon(c, what, x, y, s=1):
    c.save()
    c.translate(round(x), round(y))
    c.scale(s, s)
    c.set_antialias(cairo.ANTIALIAS_NONE)
    pattern, colors = ICONS[what]
    for j, row in enumerate(pattern):
        for i, k in enumerate(row):
            if k != ".":
                dot(c, i, j, colors[k])
    c.restore()


ICONS = {
    "heart": (
        (".##..##.", "#wwr#rr#", "#wrrrrr#", "#rrrrrr#", ".#rrrp#.", "..#rp#..", "...##..."),
        {"#": LINE, "w": "#fff0ee", "r": "#ff7292", "p": "#c84868"},
    ),
    "star": (
        (
            "....#....",
            "...#w#...",
            "...#y#...",
            "###yyy###",
            "#wwyyyyo#",
            ".#yywyo#.",
            "..#yyo#..",
            ".#yyoyo#.",
            ".#o###o#.",
            ".##...##.",
        ),
        {"#": LINE, "w": LEMON, "y": GOLD, "o": "#f28947"},
    ),
    "berry": (
        (
            "....#..#.",
            "...#m##g#",
            ".###ggg#.",
            "#ppr#r###",
            "#pwrrprr#",
            "#rrrrrrd#",
            ".#rprrd#.",
            "..#rrd#..",
            "...###...",
        ),
        {"#": LINE, "p": BLUSH, "m": MINT, "g": "#45b591", "w": WHITE, "r": "#ff5e76", "d": "#bc384f"},
    ),
    "moon": (
        (
            "...####..",
            "..#ww#...",
            ".#ww#....",
            "#yww#..#.",
            "#yww#....",
            "#yyyw###.",
            ".#yyyyyw#",
            "..#oyyy#.",
            "...####..",
        ),
        {"#": LINE, "w": LEMON, "y": GOLD, "o": "#e88637"},
    ),
    "play": (
        (
            "...###...",
            ".##wwr##.",
            ".#wwrrw#.",
            "#wwrrwwr#",
            "#wrrrrrr#",
            "#rrrwbbr#",
            ".#rwbbr#.",
            ".##rrr##.",
            "...###...",
        ),
        {"#": LINE, "w": CREAM, "r": "#ff8b89", "b": SKY},
    ),
    "leaf": (
        (
            "......##.",
            "....##m#.",
            "...#mmg#.",
            ".##mmgg#.",
            "#mmmg#g#.",
            "#mmg#gg#.",
            ".#g#gg#..",
            "..####...",
            ".#.......",
        ),
        {"#": LINE, "m": MINT, "g": "#53b58c"},
    ),
    "note": (
        ("..#####", "..#ppp#", "..#####", "..#...#", "..#.###", "###.#p#", "#p#.###", "###...."),
        {"#": LINE, "p": PINK},
    ),
    "chat": (
        (
            ".#######.",
            "#wwwwwww#",
            "#wwwwwww#",
            "#w#w#w#w#",
            "#wwwwwww#",
            ".##ww###.",
            "..#w#....",
            "..##.....",
        ),
        {"#": LINE, "w": CREAM},
    ),
    "wing": (
        (
            "......###.",
            "....##ww#.",
            "..##wwww#.",
            ".#wwwbb###",
            "#wwbbwwwb#",
            "#bbwbb###.",
            ".#wbwwwb#.",
            "..#bbb##..",
            "...###....",
        ),
        {"#": LINE, "b": SKY, "w": CREAM},
    ),
    "fish": (
        ("..####..#.", ".#bcbb##c#", "#b#cccbcc#", "#bbbbbb##.", ".#ccc##.##", "..###....."),
        {"#": LINE, "b": SKY, "c": MINT},
    ),
    "flower": (
        ("..##..", ".#pp#.", "#pyyp#", "#pyyp#", ".#pp#.", "..##.."),
        {"#": LINE, "p": PINK, "y": LEMON},
    ),
    "spark": (("..y..", "..y..", "yywyy", "..y..", "..y.."), {"y": GOLD, "w": WHITE}),
}


def companion(c, p):
    from pilot import launch_fx, pilot, workshop

    if p.pose == "repair":
        workshop(c, p)
        return
    if p.pose == "launch":
        launch_fx(c, p)
    x, y, s, t, pose = p.x, p.y, p.size, p.t, p.pose
    gaze = int(50 < abs(x - p.cursor[0]) < 250 and p.t - p.last_move < 2)
    if pose == "watch":
        gaze = int(math.sin(3 * t) > 0.1)
    if pose == "sleep":
        for i in range(2):
            off = (t * 0.48 + i * 0.5) % 1
            xx = x + 7 * s + round(off * 5) * s
            yy = y - (19 + round(off * 12)) * s
            for j in range(5):
                box(
                    c,
                    xx + (0 if j % 4 == 0 else 4 - j) * 2,
                    yy + 2 * j,
                    10 if j % 4 == 0 else 2,
                    2,
                    CREAM,
                    1 - off * 0.7,
                )
    if pose == "butterfly":
        xx = x + round(math.cos(t * 2) * 16 * s)
        yy = y - 24 * s + round(math.sin(t * 4) * 6 * s)
        ww = round(2 + abs(math.sin(t * 16)) * 6)
        for i in (-1, 1):
            soft(c, xx + i * ww - ww // 2, yy - 5, ww + 1, 8, 2, PINK)
            soft(c, xx + i * ww - ww // 2, yy + 3, ww + 1, 5, 1, VIOLET)
        box(c, xx, yy - 2, 2, 7, INK)
    pilot(c, x, y, s, t, pose, p.face, p.m.scarf, gaze)
    if pose == "sing":
        icon(c, "note", x + 10 * s, y - 28 * s + round(math.sin(t * 5) * 6), 2)
    if pose == "play" and p.star:
        a, b = p.star
        for i in range(4):
            angle = t * 3 + i * math.pi / 2
            icon(c, "spark", a + math.cos(angle) * 24 - 2, b + math.sin(angle) * 24 - 2)
        icon(c, "star", a - 13, b - 16 + round(math.sin(t * 6) * 3), 3)
    if pose in ("fly", "follow"):
        for i in range(3):
            phase = (t * 2 + i / 3) % 1
            icon(
                c,
                "spark",
                x - p.face * (12 + phase * 13) * s,
                y - s * (9 + math.sin(phase * 6 + i) * 4),
                1 if phase > 0.5 else 2,
            )
    for kind, born, a, b, vx, vy in p.fx:
        age = p.t - born
        if age >= 0:
            icon(c, kind, a + age * vx - 6, b - age * vy, 2 if age < 0.76 else 1)
