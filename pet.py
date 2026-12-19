#!/usr/bin/python3
"""Wayland front end. Only a sprite-sized input region and the open menu take clicks."""

import argparse
import ctypes
import fcntl
import http.client
import json
import math
import os
import random
import signal
import socket
import sys
import threading
import time

import commands
from brain import (
    ACTIONS,
    RUNTIME,
    Brain,
    command,
    interpret,
    trick_request,
    wants_space,
)
from life import WIDGETS, Life, Memory
from world import Desktop, clamp

SOCKET = RUNTIME / "control.sock"


def main():
    parser = argparse.ArgumentParser(description="Pip the pocket pilot")
    opts = parser.add_mutually_exclusive_group()
    for flag in (
        "chat",
        "status",
        "menu",
        "quit",
        "login",
        "toggle",
        "hide",
        "desktop",
        "front",
        "duel",
        "repair",
    ):
        opts.add_argument("--" + flag, action="store_true")
    opts.add_argument("--do", dest="action", choices=[*ACTIONS[1:], *WIDGETS])
    args = parser.parse_args()
    msg = args.action or next((key for key, value in vars(args).items() if value), "show")
    os.umask(0o077)
    RUNTIME.mkdir(exist_ok=True, mode=0o700)
    lock = (RUNTIME / "instance.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        if msg == "login":
            return
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sender:
            sender.bind(f"\0pip-client-{os.getpid()}")
            sender.settimeout(3)
            for _ in range(25):
                try:
                    sender.sendto(msg.encode(), str(SOCKET))
                    break
                except (FileNotFoundError, ConnectionRefusedError):
                    time.sleep(0.04)
            result = sender.recv(8192).decode()
            if msg == "status":
                print(result)
        return
    memory = Memory.load()
    if msg == "status":
        print(
            json.dumps(
                {"running": False, "hidden": memory.hidden, "login": memory.login, "level": memory.level}
            )
        )
        return
    if msg == "hide" and not memory.hidden:
        memory.hidden = True
        memory.save()
    if msg in ("quit", "hide") or (msg == "login" and (memory.hidden or not memory.login)):
        return
    if msg == "toggle" and memory.hidden:
        memory.parked = False
    if msg in ("toggle", "front", "show", "menu"):
        memory.background = False
    elif msg == "desktop":
        memory.background = True
    memory.hidden = False
    os.environ["GDK_BACKEND"] = "wayland"
    global Gtk, Gdk, GLib, cairo, Chat, Panel, HEIGHT, WIDTH, art, bubble
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import GLib

    GLib.set_prgname("pip-pet")
    GLib.set_application_name("Pip")
    import cairo
    from gi.repository import Gdk, Gtk

    import art
    from chat import Chat
    from panel import HEIGHT, WIDTH, Panel, bubble

    app = App(memory)
    app.pet.store()
    try:
        if msg not in ("show", "login", "toggle"):
            GLib.timeout_add(260, lambda: (app.handle(msg), False)[1])
        Gtk.main()
    finally:
        app.close()


def layer_shell(win, monitor):
    # On Debian the library is installed without its optional GIR typelib.
    lib = ctypes.CDLL("libgtk-layer-shell.so.0")
    ptr = ctypes.c_void_p(hash(win))
    if not lib.gtk_layer_is_supported():
        raise RuntimeError("Pip needs a Wayland compositor with layer-shell support.")
    lib.gtk_layer_init_for_window(ptr)
    lib.gtk_layer_set_namespace(ptr, b"pip-pet")
    lib.gtk_layer_set_monitor(ptr, ctypes.c_void_p(hash(monitor)))
    lib.gtk_layer_set_layer(ptr, 2)  # top, below system overlays
    lib.gtk_layer_set_keyboard_mode(ptr, 0)
    lib.gtk_layer_set_exclusive_zone(ptr, -1)
    for edge in range(4):
        lib.gtk_layer_set_anchor(ptr, edge, 1)
    return lambda n: lib.gtk_layer_set_layer(ptr, n)


class App:
    def __init__(self, memory):
        self.brain = Brain()
        self.history = []
        self.generation = 0
        self.chat = None
        self.arcade = None
        self.layer = 0
        self.launch_timer = None
        self.panel = Panel()
        self.grab = None
        self.hidden = False
        self.menu_active = 0
        self.last_shape = None
        self.old = None
        self.seen_layout = None
        self.last = time.monotonic()
        self.win = w = Gtk.Window(title="Pip")
        display = w.get_display()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        self.pet = Life(memory, geo.width, geo.height)
        self.desktop = Desktop(monitor.get_model(), geo.width, geo.height)
        self.desktop.thread.start()
        w.set_visual(w.get_screen().get_rgba_visual())
        w.set_decorated(False)
        w.set_app_paintable(True)
        w.set_accept_focus(False)
        w.set_focus_on_map(False)
        w.set_skip_taskbar_hint(True)
        w.set_skip_pager_hint(True)
        w.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
        )
        self.change_layer = layer_shell(w, monitor)
        self.sync_layer()
        w.connect("draw", self.draw)
        w.connect("size-allocate", self.resize)
        w.connect("button-press-event", self.press)
        w.connect("button-release-event", self.release)
        w.connect("motion-notify-event", self.motion)
        w.connect("leave-notify-event", self.leave)
        w.connect("destroy", self.end)
        w.input_shape_combine_region(cairo.Region())
        w.show_all()
        w.get_window().set_cursor(Gdk.Cursor.new_from_name(display, "pointer"))
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        SOCKET.unlink(missing_ok=True)
        self.sock.bind(str(SOCKET))
        self.sock.setblocking(False)
        GLib.io_add_watch(self.sock.fileno(), GLib.PRIORITY_DEFAULT, GLib.IO_IN, self.receive)
        from gi.repository import GLibUnix

        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, sig, self.end)
        GLib.timeout_add_seconds(25, self.autosave)
        self.tick()

    def resize(self, win, allocation):
        if allocation.width > 200 and allocation.height > 200:
            p = self.pet
            if (p.w, p.h) != (allocation.width, allocation.height):
                p.w, p.h = allocation.width, allocation.height
                p.floor = p.h - 34
                self.desktop.size = (p.w, p.h)
                self.panel.place(p)
        self.last_shape = None

    def sync_layer(self):
        p = self.pet
        layer = 1 if (p.before_repair or (p.m.background and not self.launch_timer)) else 2
        if self.layer != layer:
            self.change_layer(layer)
            self.layer = layer

    def depth(self, background):
        self.open_panel(False)
        p = self.pet
        p.cancel_repair()
        p.m.background = background
        if not background:
            p.m.parked = False
        p.here = None
        p.routine.clear()
        p.set_pose("wave", 2.5)
        p.speech = ""
        p.speech_end = 0
        p.next_hop = p.t + 5
        if self.desktop.layout:
            p.layout(self.desktop.layout)
        self.sync_layer()
        self.autosave()
        if self.chat:
            self.chat.hide()
        if not background:
            p.say("Back on top, copilot!")
        self.refresh()

    def play(self):
        if self.arcade:
            self.arcade.present()
            return
        from arcade import Arcade

        if self.chat:
            self.chat.hide()
        self.open_panel(False)
        self.pet.pause = True
        self.pet.speech = ""
        self.arcade = Arcade(self)
        self.refresh()

    def launch(self, key):
        if self.launch_timer:
            self.chat.add_text("One launch at a time, copilot.")
            return
        p = self.pet
        p.cancel_repair()
        p.routine.clear()
        p.set_pose("launch", 1.9)
        p.face = 1 if p.x < p.w / 2 else -1
        p.sparkle("star", 4)
        name = commands.APPS[key][0]
        p.say(f"Launching {name}!", 2.5)
        self.chat.add_text(p.speech)
        self.chat.hide()

        def run():
            self.launch_timer = None
            try:
                ok = commands.open_app(key)
            except GLib.Error:
                ok = False
            self.sync_layer()
            if ok:
                p.sparkle("star", 6)
            else:
                p.say(f"I couldn't launch {name}.")
                self.chat.add_text(p.speech)
            return False

        self.launch_timer = GLib.timeout_add(1250, run)
        self.sync_layer()

    def desktop_action(self, action, key=None):
        p = self.pet
        if action in ("desktop", "front"):
            self.depth(action == "desktop")
        elif action == "duel":
            self.play()
        elif action == "launch":
            self.launch(key)
        elif action == "repair":
            self.open_panel(False)
            if self.chat:
                self.chat.hide()
            p.repair()
            self.sync_layer()
        elif action == "stars":
            if p.m.background:
                self.depth(False)
            self.reply("play stars", "play", None)
        elif action in ("apps", "unknown"):
            msg = "I can open " + ", ".join(v[0] for v in commands.APPS.values()) + "."
            self.chat.add_text(msg)
            p.say(msg)
        self.refresh()

    def hide(self):
        # Exiting drops all input regions, polling, timers and the model.
        self.pet.m.hidden = True
        self.win.hide()
        if self.chat:
            self.chat.hide()
        self.end()

    def open_panel(self, opened):
        q, p = self.panel, self.pet
        q.opened = opened
        p.pause = opened
        q.hover = None
        if opened:
            self.menu_active = p.t
            q.page = "Home"
            q.place(p)
            p.speech = ""
            p.speech_end = 0
        self.refresh()

    def press(self, win, e):
        if e.type != Gdk.EventType.BUTTON_PRESS:
            return True
        q, p = self.panel, self.pet
        if p.before_repair:
            p.cancel_repair()
            self.sync_layer()
        if e.button == 3:
            self.open_panel(not q.opened)
        elif q.opened:
            self.button(q.hit(e.x, e.y))
        elif e.button == 1:
            self.grab = (e.x, e.y, p.x, p.y)
        elif e.button == 2:
            self.toggle_chat()
        return True

    def leave(self, *args):
        self.panel.hover = None

    def motion(self, win, e):
        p, q = self.pet, self.panel
        if self.grab:
            a, b, x, y = self.grab
            if math.hypot(e.x - a, e.y - b) > 4 or p.dragging:
                p.drag(e.x - a + x, e.y - b + y)
                self.refresh()
        elif q.opened:
            key = q.hit(e.x, e.y)
            if q.hover != key:
                q.hover = key
                self.refresh()
        return True

    def release(self, win, e):
        if self.grab and e.button == 1:
            self.grab = None
            if self.pet.dragging:
                self.pet.drop()
            else:
                self.pet.pet()
            self.refresh()
        return True

    def button(self, key):
        q, p = self.panel, self.pet
        m = p.m
        if key in ("Home", "Journal", "Settings"):
            q.page = key
        elif key == "chat":
            self.toggle_chat()
        elif key in ("duel", "desktop", "front", "repair"):
            self.desktop_action(key)
        elif key == "hide":
            self.hide()
        elif key == "quit":
            self.end()
        elif key == "scarf":
            m.scarf = (m.scarf + 1) % min(m.level + 1, len(art.SCARVES))
            p.sparkle()
        elif key == "scale":
            m.scale = 2 if m.scale >= 4 else m.scale + 1
            p.x, p.y = p.bounds((p.x, p.y))
            q.place(p)
        elif key == "quiet":
            m.quiet = not m.quiet
        elif key == "login":
            m.login = not m.login
        elif key == "discover":
            self.open_panel(False)
            visible = [s.key for s in p.sites if s.kind == "widget"]
            left = [k for k in visible if k not in m.visited]
            if visible:
                p.perform([random.choice(left or visible)])
            else:
                p.say("Show me an empty workspace to find widget treasures.")
        elif key == "close" or key is None:
            self.open_panel(False)
        else:
            self.open_panel(False)
            if m.background and key in ("follow", "play", "roam"):
                self.depth(False)
            p.perform([key])
        self.refresh()
        self.autosave()

    def toggle_chat(self):
        if self.arcade:
            self.arcade.finish()
        self.open_panel(False)
        if self.chat is None:
            self.chat = Chat(self)
        self.chat.toggle()

    def ask(self, text):
        p = self.pet
        if wants_space(text):
            self.hide()
            return
        request = commands.direct(text)
        if request:
            self.desktop_action(*request)
            return
        widgets = {key: WIDGETS[key][0] for key in p.known}
        trick = trick_request(text, p.m, widgets)
        if trick:
            response, actions = trick
            if actions:
                p.perform(actions)
                self.chat.hide()
            self.chat.add_text(response)
            p.say(response)
            self.autosave()
            self.refresh()
            return
        intent = command(text, widgets)
        if intent:
            self.reply(text, intent, None)
            return
        if not self.brain.available:
            self.reply(text, "chat", "My model is offline. Try “follow me” or “play”.")
            return
        p.busy = True
        self.chat.thinking(True)
        p.say("…", 60)
        m = p.m
        state = f"{m.mood}, {p.pose}, food {m.food:.0f}%, energy {m.energy:.0f}%, fun {m.fun:.0f}%, level {m.level}, {m.stars} stars."
        history = list(self.history)
        gen = self.generation

        def infer():
            try:
                action, answer = self.brain.answer(text, history, state, widgets)
                action = interpret(text, action, widgets)
            except (
                OSError,
                RuntimeError,
                http.client.HTTPException,
                LookupError,
                TypeError,
                ValueError,
                AttributeError,
            ) as exc:
                print("Chat error:", type(exc).__name__, file=sys.stderr, flush=True)
                action, answer = "chat", "My thoughts got tangled. Please try again or ask me to dance."
            GLib.idle_add(self.reply, text, action, answer, gen)

        threading.Thread(target=infer, daemon=True).start()

    def reply(self, text, action, answer, gen=None):
        p = self.pet
        p.busy = False
        self.chat.thinking(False)
        if gen is not None and gen != self.generation:
            p.speech = ""
            p.speech_end = 0
            return False
        if action == "play" and gen is not None:
            self.chat.add_text("Let's play laser tag!")
            self.play()
            return False
        if action in ("follow", "play", "roam") and p.m.background:
            self.depth(False)
        actual = p.perform([action]) if action != "chat" else ""
        answer = actual or answer or "I can't find that perch right now."
        self.history.append((text, {"action": action, "reply": answer}))
        self.history = self.history[-4:]
        self.chat.add_text(answer)
        p.say(answer)
        if action in ("play", "follow", "fly", "up", "down", "home") or action in WIDGETS:
            self.chat.hide()
        self.refresh()
        return False

    def receive(self, fd, cond):
        try:
            data, addr = self.sock.recvfrom(1024)
            response = self.handle(data.decode("ascii", errors="ignore"))
            if addr:
                self.sock.sendto(response.encode(), addr)
        except OSError:
            pass
        return True

    def handle(self, msg):
        p = self.pet
        if msg == "status":
            return json.dumps(
                {
                    "running": True,
                    "background": p.m.background,
                    "layer": self.layer,
                    "duel": bool(self.arcade),
                    "pose": p.pose,
                    "feet": [round(p.x), round(p.y)],
                    "size": [p.w, p.h],
                    "scale": p.m.scale,
                    "level": p.m.level,
                    "widgets": list(p.known),
                    "visible": [s.key for s in p.sites if s.kind == "widget"],
                    "menu": self.panel.opened,
                    "chat": bool(self.chat and self.chat.get_visible()),
                    "thinking": p.busy,
                    "model": self.brain.available,
                    "hidden": self.hidden,
                    "ipc_error": self.desktop.error,
                    "input": self.last_shape,
                },
                ensure_ascii=False,
            )
        if msg in ("toggle", "hide"):
            self.hide()
            return "ok"
        if msg == "play":
            self.play()
        elif msg in ("duel", "repair", "desktop", "front"):
            self.desktop_action(msg)
        elif msg == "quit":
            self.end()
        elif msg == "chat":
            self.toggle_chat()
        elif msg in ("menu", "show"):
            if p.m.background:
                self.depth(False)
            self.open_panel(not self.panel.opened if msg == "menu" else True)
        elif msg in ACTIONS or msg in p.known:
            self.open_panel(False)
            p.perform([msg])
        self.refresh()
        return "ok"

    def refresh(self):
        p, q = self.pet, self.panel
        s = p.size
        x, y = round(p.x), round(p.y)
        shape = []
        rects = []
        if not self.hidden and not self.arcade:
            # GTK's Wayland input region is independent of the paint damage.
            top = 6 if p.pose == "sleep" else 0
            shape = [
                (x - 10 * s, y - (23 - top) * s, 21 * s, 13 * s),
                (x - 7 * s, y - (26 - top) * s, 15 * s, 3 * s),
                (x - 8 * s, y - (10 - top) * s, 17 * s, (10 - top) * s),
            ]
            rects = [(x - 42 * s, y - 40 * s, 84 * s, 54 * s)]
            if p.pose == "repair":
                shape = [(x - 34 * s, y - 26 * s, 62 * s, 26 * s)]
            if p.star:
                rects.append((x - 55, y - s * 27 - 38, 110, 40))
            if p.speech:
                rects.append((clamp(x - 150, 0, p.w - 300), max(0, y - s * 27 - 260), 300, 535 + s * 27))
            if p.star:
                a, b = map(round, p.star)
                rects.append((a - 45, b - 45, 90, 90))
            for _, _, a, b, *_ in p.fx:
                rects.append((round(a) - 54, round(b) - 82, 110, 110))
            if q.opened:
                shape.append((q.x, q.y, WIDTH, HEIGHT))
                rects.append((q.x - 2, q.y - 2, WIDTH + 12, HEIGHT + 12))
        if self.last_shape != shape:
            region = cairo.Region()
            for rect in shape:
                region.union(cairo.RectangleInt(*rect))
            self.win.input_shape_combine_region(region)
            self.last_shape = shape
        for rect in set(rects + (self.old or [])):
            self.win.queue_draw_area(*rect)
        self.old = rects

    def draw(self, w, c):
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_rgba(0, 0, 0, 0)
        c.paint()
        c.set_operator(cairo.OPERATOR_OVER)
        if self.hidden or self.arcade:
            return True
        art.companion(c, self.pet)
        if self.pet.star and not self.pet.speech:
            p = self.pet
            x, y = round(p.x - 28), round(p.y - 27 * p.size - 28)
            if y < 0:
                y = round(p.y + 8)
            art.soft(c, x, y, 56, 24, 3, art.INK)
            art.icon(c, "star", x + 5, y + 2, 2)
            from panel import label

            label(c, f"{p.score}/5", x + 27, y + 3, 14, art.CREAM)
        if self.panel.opened:
            self.panel.draw(c, self.pet)
        else:
            bubble(c, self.pet)
        return True

    def tick(self):
        p, d = self.pet, self.desktop
        now = time.monotonic()
        dt = clamp(now - self.last, 0, 0.42)
        self.last = now
        layout = d.layout
        if layout is not None and layout is not self.seen_layout:
            self.seen_layout = layout
            self.hidden = layout[3]
            if self.hidden and self.panel.opened:
                self.open_panel(False)
            p.layout(layout)
        p.night = time.localtime().tm_hour not in range(7, 19)
        d.fast = p.pose in ("follow", "play")
        p.mouse(d.cursor)
        if self.panel.opened:
            q = self.panel
            if q.x - 15 < d.cursor[0] < q.x + WIDTH + 15 and q.y - 15 < d.cursor[1] < q.y + HEIGHT + 15:
                self.menu_active = p.t
            elif p.t - self.menu_active > 17:
                self.open_panel(False)
        p.tick(dt)
        self.sync_layer()
        self.refresh()
        wait = (
            370
            if self.hidden or self.arcade
            else 225
            if self.panel.opened
            else 32
            if p.moving or p.fx
            else 80
            if p.pose in ("dance", "wash", "wave", "sing", "butterfly", "eat", "launch", "repair")
            else 190
            if p.pose == "sleep"
            else 115
        )
        GLib.timeout_add(wait, self.tick)
        return False

    def autosave(self):
        self.pet.store()
        if self.brain.proc and not self.brain.busy and time.monotonic() - self.brain.last > 140:
            threading.Thread(target=self.brain.stop, daemon=True).start()
        return True

    def end(self, *_):
        if Gtk.main_level():
            Gtk.main_quit()
        return False

    def close(self):
        self.desktop.stop.set()
        self.sock.close()
        SOCKET.unlink(missing_ok=True)
        self.pet.store()
        self.brain.stop(close=True)


if __name__ == "__main__":
    main()
