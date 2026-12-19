"""Translate Hyprland and end4-pC layout into landing sites in monitor coordinates."""

import json
import os
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path

CONFIG = Path(os.getenv("XDG_CONFIG_HOME", Path.home() / ".config")) / "illogical-impulse/config.json"
# Name, default logical width, a thought on arrival, keepsake.
WIDGETS = {
    "cyberdeck": ("Cyberdeck", 420, "Look, the little waves are racing!", "Neon shell"),
    "codexUsage": ("Codex Usage", 340, "Do you think we could code a rocket?", "Brass key"),
    "clock": ("Clock", 280, "Tick, tock... my boots keep time.", "Minute hand"),
    "calendar": ("Calendar", 420, "Let's make today a berry day.", "Pressed daisy"),
    "notes": ("Notes", 276, "I left a little doodle in the margin.", "Paper crane"),
    "todo": ("To-do", 276, "One thing at a time. I'll keep watch.", "Gold pencil"),
    "media": ("Media", 420, "I can feel the bass in my toes!", "Vinyl disc"),
    "timers": ("Timers", 420, "Ready, set... stretch!", "Hourglass"),
    "weather": ("Weather", 420, "Sniff sniff. Smells like clouds.", "Dewdrop"),
    "resources": ("Resources", 420, "Those meters look like little heartbeats.", "Copper coil"),
    "worldClock": ("World clock", 276, "It's breakfast somewhere.", "Compass"),
    "images": ("Images", 276, "Hold still! This is my good side.", "Film roll"),
    "visualizer": ("Visualizer", 420, "Surfing the sound waves!", "Music box"),
    "imageCard": ("Photo", 276, "This would make a nice postcard.", "Postcard"),
    "sticker": ("Sticker", 200, "Sticky gloves!", "Star sticker"),
    "userCard": ("Profile", 276, "That's my favorite human.", "Locket"),
    "customImage": ("Picture", 240, "A little window into another world.", "Prism"),
    "customText": ("Text", 200, "I like the shape of letters.", "Ink bottle"),
}


def clamp(n, low, high):
    return min(max(n, low), max(low, high))


@dataclass(frozen=True)
class Site:
    key: str
    x: int
    y: int
    kind: str = "widget"


def widgets(config, monitor, w, h):
    bg = config.get("background", {})
    if bg.get("screenList") and monitor not in bg["screenList"]:
        return []
    result = []
    for key, entry in bg.get("widgets", {}).items():
        if key not in WIDGETS or not entry.get("enable") or entry.get("showOnlyWhenLocked"):
            continue
        if entry.get("placementStrategy", "free") != "free":
            continue
        width = WIDGETS[key][1]
        mode = entry.get("sizeMode", "")
        if mode in ("1x1", "1x2", "1x3", "2x2", "2x3"):
            width = int(mode[-1]) * 144 - 12
        if entry.get("vertical"):
            width = 132
        x, y = int(entry.get("x", 0)), int(entry.get("y", 0))
        if key == "visualizer" and entry.get("style") != "ring":
            x, y, width = 0, h - int(entry.get("height", 240)), w
        x = clamp(x, 0, w - width)
        result.append(Site(key, x + width // 2, clamp(y, 0, h - 20)))
    return result


def map_sites(m, clients, config, w, h):
    """No client titles or contents are used. Prefer exposed, reachable edges."""
    bottom = m.get("reserved", (0, 0, 0, 0))[3]
    floor = h - max(bottom, 5)
    spaces = {m["activeWorkspace"]["id"]}
    special = m.get("specialWorkspace", {}).get("id")
    if special:
        spaces.add(special)
    boxes, edges = [], []
    fullscreen = False
    for c in clients:
        if (c.get("workspace", {}).get("id") not in spaces and not c.get("pinned")) or (
            c.get("hidden") or not c.get("mapped") or c.get("class") == "pip-pet"
        ):
            continue
        x, y = c["at"][0] - m["x"], c["at"][1] - m["y"]
        a, b = c["size"]
        if x + a <= 0 or y + b <= 0 or x >= w or y >= h or a < 75 or b < 60:
            continue
        fullscreen |= bool(c.get("fullscreen", 0) & 2)
        boxes.append((x, y, x + a, y + b))
        # Tiled windows may touch the ceiling. In that case grip a side.
        addr = c.get("address", str(len(boxes)))
        if y >= 55:
            edges.append(Site("roof" + addr, x + a // 2, y - 1, "roof"))
        if b >= 230:
            for n, (side, ratio) in enumerate(((x + 24, 0.38), (x + a - 24, 0.72))):
                if 20 <= side <= w - 20:
                    edges.append(Site(f"edge{n}" + addr, side, int(y + ratio * b), "edge"))
    all_widgets = widgets(config, m["name"], w, h)
    exposed = [
        p
        for p in all_widgets
        if not any(x - 16 < p.x < r + 16 and y < p.y + 6 and p.y - 35 < b for x, y, r, b in boxes)
    ]
    spots = [
        Site("bar" + str(i), int(w * ratio), floor, "bar")
        for i, ratio in enumerate((0.08, 0.31, 0.68, 0.92))
    ]
    return all_widgets, exposed + edges + spots, floor, fullscreen or not m.get("dpmsStatus", True)


class Desktop:
    """Read-only IPC on a worker. No subprocesses in the animation loop."""

    def __init__(self, monitor, width, height):
        self.monitor, self.size = monitor, (width, height)
        self.sock = str(
            Path(os.environ["XDG_RUNTIME_DIR"])
            / "hypr"
            / os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
            / ".socket.sock"
        )
        self.cursor = (-1000, -1000)
        self.layout = None
        self.fast = False
        self.stop = threading.Event()
        self.error = None
        self.thread = threading.Thread(target=self.worker, daemon=True)

    def query(self, what):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(0.35)
            s.connect(self.sock)
            s.sendall(b"j/" + what)
            parts = []
            while part := s.recv(65536):
                parts.append(part)
            return json.loads(b"".join(parts))

    def worker(self):
        stamp = refresh = 0
        cfg, ox, oy = {}, 0, 0
        still = time.monotonic()
        while not self.stop.is_set():
            now = time.monotonic()
            try:
                if now >= refresh:
                    monitors = self.query(b"monitors")
                    mon = next((m for m in monitors if m["name"] == self.monitor), monitors[0])
                    ox, oy = mon["x"], mon["y"]
                    try:
                        newstamp = CONFIG.stat().st_mtime_ns
                        if stamp != newstamp:
                            with CONFIG.open() as f:
                                bg = json.load(f)["background"]
                            cfg = {
                                "background": {
                                    "screenList": bg.get("screenList"),
                                    "widgets": {
                                        key: {
                                            k: v
                                            for k, v in entry.items()
                                            if k
                                            in (
                                                "enable",
                                                "showOnlyWhenLocked",
                                                "placementStrategy",
                                                "sizeMode",
                                                "vertical",
                                                "style",
                                                "height",
                                                "x",
                                                "y",
                                            )
                                        }
                                        for key, entry in bg["widgets"].items()
                                        if key in WIDGETS
                                    },
                                }
                            }
                            stamp = newstamp
                    except (OSError, KeyError, ValueError):
                        pass
                    self.layout = map_sites(mon, self.query(b"clients"), cfg, *self.size)
                    refresh = now + (1.25 if now - still < 15 else 2.5)
                pos = self.query(b"cursorpos")
                local = (pos["x"] - ox, pos["y"] - oy)
                if local != self.cursor:
                    still = now
                self.cursor = local
                self.error = None
            except (OSError, ValueError, KeyError, IndexError, TypeError) as e:
                self.error = type(e).__name__
                self.stop.wait(1)
            self.stop.wait(0.04 if self.fast else 0.1 if now - still < 6 else 0.32)
