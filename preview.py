"""Render the actual art and controls offline, without capturing the desktop."""

import cairo

from art import box, companion
from duel import Duel, H, W
from life import Life, Memory
from panel import Panel, bubble
from pilot import pilot


def render():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1024, 580)
    c = cairo.Context(surf)
    box(c, 0, 0, 1024, 580, "#49416d")
    m = Memory(xp=51, stars=12, visited=["notes", "weather", "clock"])
    p = Life(m, 1024, 580)
    p.x, p.y = 487, 301
    p.night = True
    p.pose = "idle"
    p.t = 1.6
    p.say("Is the cursor a tiny kite?")
    q = Panel()
    for i, page in enumerate(("Home", "Journal")):
        q.x, q.y = 30 + i * 618, 28
        q.page = page
        q.draw(c, p)
    companion(c, p)
    bubble(c, p)
    for i, pose in enumerate(["idle", "fly", "wave", "dance", "sleep", "read", "eat", "stretch"]):
        pilot(c, 70 + i * 126, 536, 3, 1.3, pose, 1, i % 5)
    surf.write_to_png("preview.png")
    img = cairo.ImageSurface(cairo.FORMAT_ARGB32, 128, 128)
    pilot(cairo.Context(img), 64, 116, 4, 1.1)
    img.write_to_png("pip.png")
    p.m.scale = 4
    p.x, p.y = 200, 190
    p.set_pose("repair", 22)
    p.t += 4.7
    shop = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 240)
    c = cairo.Context(shop)
    box(c, 0, 0, 400, 240, "#49416d")
    companion(c, p)
    shop.write_to_png("workshop.png")
    game = Duel()
    game.click(387, 0)
    for _ in range(67):
        game.update(0.03)
    game.aim(304)
    for _ in range(4):
        game.update(0.03)
    game.click(304, 0)
    scene = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    game.draw(cairo.Context(scene))
    scene.write_to_png("laser-tag.png")


def clip():
    """Short replay of the suit animation, rendered over the laser tag skyline."""
    import math
    import subprocess

    from duel import scenery

    pet = Life(Memory(scale=4), 512, 288)
    pet.x, pet.y = 240, 245
    pet.set_pose("repair", 8)
    background = scenery()
    art = cairo.ImageSurface(cairo.FORMAT_ARGB32, 512, 288)
    c = cairo.Context(art)
    opts = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        "512x288",
        "-r",
        "15",
        "-i",
        "pipe:0",
        "-filter_complex",
        "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none",
        "-gifflags",
        "0",
        "-loop",
        "0",
        "repairs.gif",
    ]
    with subprocess.Popen(opts, stdin=subprocess.PIPE) as encoder:
        for i in range(150):
            t = i / 15
            pet.t = t - 1
            c.set_source_surface(background, -187, -165)
            c.paint()
            box(c, 0, 0, 512, 244, "#1d1738", 0.4)
            if 1 <= t < 9:
                companion(c, pet)
            else:
                u = 1 - t if t < 1 else t - 9
                pilot(
                    c,
                    300 + round(330 * u * u),
                    243 - round(170 * math.sin(1.57 * u)),
                    4,
                    t,
                    "fly",
                    1 if t > 9 else -1,
                )
            encoder.stdin.write(art.get_data())
    if encoder.returncode:
        raise RuntimeError("Could not encode the preview")


if __name__ == "__main__":
    import sys

    render()
    if "--clip" in sys.argv:
        clip()
