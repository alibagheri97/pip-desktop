"""Flight suit, expressions and movement for Pip, the pocket pilot."""

import math

import cairo

from art import (
    CREAM,
    GOLD,
    INK,
    LEMON,
    PINK,
    SCARVES,
    WHITE,
    box,
    dot,
    icon,
    soft,
)

SKIN = "#ffbf8e"
CHEEK = "#ef896d"
SHADOW = "#ba5c55"
HAIR = "#392643"
BROWN = "#744045"
CHESTNUT = "#ad5d41"
BRONZE = "#ee823e"
ORANGE = "#ffab49"
SLATE = "#315070"
STEEL = "#6194a0"
PETROL = "#16677c"
OCEAN = "#219ba1"
TURQ = "#4de2cd"
ICE = "#b4fff2"
FIRE = "#54cbff"


def head(c, t, pose, gaze):
    # Wind-swept hair. The first four rows stick up over the goggles.
    for y, a, b in (
        (0, 6, 9),
        (0, 14, 16),
        (1, 5, 12),
        (1, 13, 16),
        (2, 2, 18),
        (3, 3, 19),
        (4, 3, 20),
        (5, 2, 21),
        (6, 2, 21),
        (7, 2, 21),
        (8, 2, 21),
        (9, 2, 21),
        (10, 3, 20),
        (11, 3, 20),
        (12, 4, 19),
        (13, 5, 18),
        (14, 7, 16),
    ):
        box(c, a, y, b - a, 1, INK)
        if y and b - a > 3:
            box(c, a + 1, y, b - a - 2, 1, BROWN if y < 5 else HAIR)
    box(c, 7, 1, 2, 1, BROWN)
    box(c, 8, 2, 3, 1, CHESTNUT)
    box(c, 10, 3, 4, 1, CHESTNUT)
    box(c, 4, 3, 3, 1, CHESTNUT)
    box(c, 6, 4, 3, 1, BROWN)
    box(c, 15, 2, 1, 2, CHESTNUT)
    # Face, ears, shadow under hair and angular sideburns.
    for j, left in enumerate((6, 5, 5, 5, 5, 5, 6, 7, 9)):
        y = 7 + j
        box(c, left - 1, y, 25 - left * 2, 1, INK)
        box(c, left, y, 23 - left * 2, 1, CHEEK if j in (0, 7, 8) else SKIN)
        dot(c, left, y, SHADOW if j in (0, 7, 8) else CHEEK)
    box(c, 9, 15, 5, 1, INK)
    for x in (4, 17):
        box(c, x, 8, 2, 3, HAIR)
    box(c, 5, 12, 3, 1, CHEEK)
    box(c, 15, 12, 3, 1, CHEEK)
    # Amber-framed flight goggles. Bright lens glints travel independently.
    box(c, 2, 5, 19, 3, INK)
    box(c, 2, 6, 19, 1, BRONZE)
    for x in (4, 12):
        soft(c, x, 4, 7, 5, 1, INK)
        box(c, x + 1, 4, 5, 4, BRONZE)
        box(c, x + 1, 4, 5, 1, GOLD)
        box(c, x + 1, 5, 5, 2, PETROL)
        box(c, x + 2, 5, 3, 2, FIRE)
        dot(c, x + 2 + int(t * 0.6) % 3, 5, WHITE)
        dot(c, x + 1 + int(t * 0.6) % 3, 6, ICE)
    # Small headset on one side and a copper earpad on the other.
    for x in (1, 18):
        soft(c, x, 8, 4, 6, 1, INK)
        box(c, x + 1, 9, 2, 4, BRONZE)
        box(c, x + 1, 9, 2, 2, ORANGE)
        dot(c, x + 1, 10, LEMON)
    box(c, 2, 13, 2, 2, SLATE)
    box(c, 3, 14, 5, 1, INK)
    box(c, 6, 13, 3, 2, INK)
    dot(c, 7, 13, TURQ)
    # Expressive eyes and brows, including surprise when lifted.
    blink = t % 4.3 < 0.13 or 2.45 < t % 9.4 < 2.57
    for i, x in enumerate((7, 13)):
        if pose in ("sleep", "wash", "yawn") or blink:
            box(c, x, 11, 3, 1, HAIR)
            dot(c, x, 10, HAIR)
        elif pose in ("love", "sing", "dance", "stretch", "wave") or (pose == "eat" and int(t * 4) % 3):
            dot(c, x, 11, INK)
            dot(c, x + 1, 10, INK)
            dot(c, x + 2, 11, INK)
        else:
            xx = x + gaze
            yy = 11 if pose == "read" else 10
            box(c, x, 9, 2, 1, CHESTNUT)
            box(c, xx, yy, 3, 3, INK)
            dot(c, xx, yy, WHITE)
            dot(c, xx + 1, yy + 2, SLATE)
            dot(c, xx + 2, yy + 2, SKIN)
    if pose in ("yawn", "held", "sing", "eat") and (pose == "held" or int(t * 4) % 3 != 0):
        box(c, 10, 12, 3, 2, INK)
        dot(c, 11, 13, PINK)
    elif pose == "sleep":
        box(c, 11, 13, 2, 1, SHADOW)
    else:
        box(c, 10, 13, 3, 1, HAIR)
        dot(c, 13, 13, HAIR)
        dot(c, 13, 12, HAIR)
        if pose in ("love", "wave", "dance"):
            dot(c, 9, 12, HAIR)
            box(c, 10, 12, 4, 1, WHITE)


def jet(c, x, y, t, i):
    # Paired exhausts change length, with a bright core and sparks.
    n = 3 + int(t * 21 + i * 3) % 4
    box(c, x - 2, y, 5, 3, FIRE, 0.4)
    box(c, x - 1, y, 3, n, FIRE)
    box(c, x - 1, y, 3, 2, ICE)
    box(c, x, y, 1, n - 1, WHITE)
    dot(c, x, y + n, FIRE)
    if n % 2:
        dot(c, x - 1, y + n + 2, ICE)


def glove(c, x, y, hand):
    soft(c, x, y, 5, 5, 1, INK)
    box(c, x + 1, y + 1, 3, 3, BRONZE)
    box(c, x + 1, y + 1, 3, 1, GOLD)
    box(c, x + 1 + hand, y + 2, 2, 1, ORANGE)
    dot(c, x + 2, y + 3, SHADOW)


def pilot(c, x, y, s, t, pose="idle", direction=1, scarf=0, gaze=0):
    c.save()
    c.translate(round(x), round(y))
    c.scale(s * direction, s)
    c.translate(-11, -26)
    c.set_antialias(cairo.ANTIALIAS_NONE)
    fly = pose in ("fly", "follow", "play")
    sleep = pose == "sleep"
    bounce = round(math.sin(t * 5) * 0.6) if fly else 0
    if pose == "dance":
        bounce = -round(3 * abs(math.sin(t * 6)))
    if pose == "walk":
        bounce = -round(1.3 * abs(math.sin(t * 9)))
    if not fly and pose != "held":
        box(c, 3, 25, 17, 1, INK, 0.26)
        box(c, 1, 26, 21, 1, INK, 0.14)
    c.translate(0, bounce)
    if sleep:
        c.translate(0, 6)
    if pose == "sit":
        c.translate(0, 4)
        soft(c, 2, 21, 19, 2, 1, INK)
    if not sleep:
        # Boots, shin guards and a subtle bend in the trailing knee.
        for i, bx in enumerate((5, 12)):
            by = 20
            if pose in ("walk", "dance"):
                by -= round(max(0, math.sin(t * 9 + i * math.pi)) * 2)
            if pose == "sit":
                bx += -1 if i == 0 else 1
                by += round(math.sin(t * 4 + i * math.pi))
            if fly:
                bx -= 2 if i == 0 else 0
                by -= 2 if i == 0 else 0
                jet(c, bx + 3, by + 6, t, i)
            box(c, bx + 1, by, 5, 5, INK)
            box(c, bx + 2, by + 1, 3, 3, SLATE)
            soft(c, bx, by + 2, 6, 4, 1, INK)
            box(c, bx + 1, by + 3, 4, 2, PETROL)
            box(c, bx + 1, by + 3, 4, 1, TURQ)
            dot(c, bx + 4, by + 4, OCEAN)
    # Short scarf streams behind the flight pack.
    a, b = SCARVES[scarf]
    for j in range(10 if fly else 7):
        dy = round(math.sin(t * 8 - j * 0.7) * (1 if fly else 0.75))
        px, py = 5 - j, 15 + dy + (0 if fly else j // 3)
        box(c, px, py - 1, 2, 5, INK)
        box(c, px + 1, py, 1, 3, b)
        box(c, px + 1, py, 1, 2, a)
    soft(c, 4, 13, 15, 9, 2, INK)
    soft(c, 6, 14, 11, 7, 1, PETROL)
    box(c, 7, 16, 9, 3, OCEAN)
    box(c, 8, 17, 7, 1, TURQ)
    box(c, 10, 17, 3, 2, SLATE)
    box(c, 11, 17, 1, 2, ICE)
    box(c, 7, 20, 9, 1, SLATE)
    box(c, 10, 20, 3, 1, GOLD)
    box(c, 6, 14, 11, 2, a)
    box(c, 7, 16, 9, 1, b)
    # Rounded armor on the shoulders.
    for i, px in enumerate((3, 15)):
        soft(c, px, 15, 5, 6, 1, INK)
        box(c, px + 1, 16, 3, 3, OCEAN)
        box(c, px + 1, 16, 3, 1, TURQ)
        dot(c, px + 1, 16, ICE)
    c.save()
    dy = int(math.sin(t * 2.9) > 0.52)
    if pose in ("eat", "sniff", "wash"):
        dy = int(math.sin(t * 11) > 0)
    if pose in ("land", "yawn", "sleep"):
        dy = 1
    if pose == "stretch":
        dy = -1
    c.translate(0, dy)
    head(c, t, pose, gaze)
    c.restore()
    if pose == "read":
        for i in range(2):
            px = 5 + i * 6
            soft(c, px, 16, 7, 6, 1, INK)
            box(c, px + 1, 17, 5, 4, "#8561a8")
            box(c, px + 1, 16, 5, 1, CREAM)
            dot(c, px + 3, 18, GOLD)
        box(c, 14, 16, 1, 3, PINK)
    if pose == "eat":
        icon(c, "berry", 7, 13 + round(math.sin(11 * t)))
    if sleep:
        soft(c, 1, 16, 21, 4, 1, INK)
        box(c, 3, 17, 17, 2, STEEL)
        box(c, 5, 18, 14, 1, TURQ)
    for i, px in enumerate((3, 15)):
        py = 18
        if pose in ("eat", "read", "love", "sleep"):
            px += 2 if i == 0 else -2
            py = 16 if sleep else 17
        if pose == "wash" and i:
            py = 10 + round(math.sin(t * 8))
            px = 15
        if fly:
            px += (-2, 2)[i]
            py = 16 if i else 18
        if (
            (pose in ("wave", "launch") and i)
            or pose == "stretch"
            or (pose == "dance" and i == int(t * 4) % 2)
        ):
            px = 20 if i else -2
            py = 11 + int(math.sin(t * 12) > 0)
            box(c, px + 1, py + 4, 3, 3, INK)
            box(c, px + 2, py + 4, 1, 2, TURQ)
            if i:
                box(c, 18, 16, 4, 2, INK)
            else:
                box(c, 1, 16, 4, 2, INK)
        glove(c, px, py, i)
    c.restore()


def workshop(c, p):
    """Pip steps left from the dock, works out of armor, then steps back in."""
    t = p.t - p.since
    step = min(t, p.until - p.t)
    s = p.size
    c.save()
    c.translate(round(p.x), round(p.y))
    c.scale(s, s)
    c.set_antialias(cairo.ANTIALIAS_NONE)
    # Position is the middle of Pip's bench.
    box(c, -36, 0, 72, 1, INK, 0.32)
    soft(c, 0, -3, 31, 4, 1, INK)
    box(c, 2, -2, 27, 1, STEEL)
    box(c, 4, -2, 5, 1, GOLD)
    box(c, 22, -2, 5, 1, GOLD)
    box(c, 14, -28, 3, 26, SLATE)
    box(c, 15, -26, 1, 20, STEEL)
    box(c, 12, -27, 7, 2, INK)
    box(c, 14, -27, 3, 1, TURQ)
    # Toolbox.
    soft(c, -35, -6, 12, 6, 1, INK)
    box(c, -34, -5, 10, 4, BRONZE)
    box(c, -34, -4, 10, 1, SHADOW)
    box(c, -30, -4, 2, 2, LEMON)
    box(c, -32, -8, 6, 2, INK)
    box(c, -31, -7, 4, 1, STEEL)
    if step < 0.75:
        pilot(c, 15, -2, 1, t, "idle", 1, p.m.scarf)
        for k in range(3):
            icon(c, "spark", 6 + 8 * k, -5 - round(step * 29) - k)
        c.restore()
        return
    # Empty armor with separated pauldrons, open chest hatch and power cells.
    soft(c, 7, -24, 17, 13, 2, INK)
    box(c, 9, -23, 13, 10, PETROL)
    box(c, 10, -22, 11, 2, TURQ)
    soft(c, 12, -21, 7, 8, 1, SLATE)
    box(c, 13, -20, 5, 6, INK)
    for i in range(3):
        box(c, 14, -19 + i * 2, 3, 1, ICE if i <= int(t) % 4 else STEEL)
    for x in (4, 21):
        soft(c, x, -23, 6, 12, 1, INK)
        box(c, x + 1, -22, 4, 4, OCEAN)
        box(c, x + 1, -22, 4, 1, ICE)
        box(c, x + 2, -17, 2, 4, STEEL)
        glove(c, x, -14, 0)
    for x in (9, 16):
        soft(c, x, -13, 6, 11, 1, INK)
        box(c, x + 1, -12, 4, 5, SLATE)
        box(c, x + 1, -10, 4, 2, OCEAN)
        box(c, x + 1, -6, 4, 3, PETROL)
        box(c, x + 1, -5, 4, 1, TURQ)
    # White undershirt, navy coveralls and boots.
    dist = min(1, (step - 0.75) / 1.15)
    c.save()
    c.translate(round(4 - dist * 26), -26 + round(dist * 3))
    soft(c, 5, 13, 13, 8, 1, INK)
    box(c, 6, 14, 11, 6, CREAM)
    for x in (6, 12):
        box(c, x + 2, 15, 2, 4, SLATE)
        box(c, x, 19, 5, 4, INK)
        box(c, x + 1, 19, 3, 3, SLATE)
    box(c, 8, 18, 8, 2, PETROL)
    box(c, 4, 16, 3, 4, SKIN)
    box(c, 16, 16, 6, 3, SKIN)
    c.save()
    c.translate(0, int(math.sin(t * 7) > 0.24))
    head(c, t, "work", 1)
    c.restore()
    a = math.sin(t * 7)
    if dist > 0.95:
        # A spanner swings about his hand, sparks appear only on contact.
        c.save()
        c.translate(21, 17)
        c.rotate(a * 0.55 + 0.57)
        box(c, -1, -9, 3, 11, INK)
        box(c, 0, -9, 1, 11, STEEL)
        box(c, -2, -10, 5, 3, STEEL)
        for x in (-2, 2):
            box(c, x, -12, 1, 3, CREAM)
        c.restore()
        if a > 0.65:
            icon(c, "spark", 29, 8)
            icon(c, "spark", 26, 3)
    soft(c, 19, 15, 4, 4, 1, INK)
    box(c, 20, 16, 2, 2, SKIN)
    c.restore()
    c.restore()


def launch_fx(c, p):
    # He taps the holographic launch tile with a gloved hand.
    t = p.t - p.since
    x = p.x + p.face * p.size * 16
    y = p.y - p.size * (14 + round(3 * math.sin(3 * t)))
    c.save()
    c.translate(round(x), round(y))
    c.scale(p.size, p.size)
    soft(c, -5, -5, 11, 10, 1, INK)
    box(c, -4, -4, 9, 8, PETROL)
    box(c, -4, -4, 9, 1, TURQ)
    icon(c, "spark", -2, -2)
    for i in range(3):
        dot(c, 5 - i * 5, -6 - int(t * 8) % 5, ICE)
    c.restore()
