"""The ordinary floating game window owns only clicks inside its bounds."""

import time

from gi.repository import Gdk, GLib, Gtk

from duel import Duel, H, W


class Arcade(Gtk.Window):
    def __init__(self, app):
        super().__init__(title="Pip · Laser Tag")
        self.app = app
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(W, H)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect("motion-notify-event", self.aim)
        self.connect("button-press-event", self.shoot)
        self.connect("key-press-event", self.key)
        self.connect("draw", self.paint)
        self.connect("delete-event", self.finish)
        self.duel = Duel(app.pet.m.scarf)
        self.last = time.monotonic()
        self.timer = GLib.timeout_add(17, self.frame)
        self.show_all()
        self.present()

    def frame(self):
        now = time.monotonic()
        if self.is_active():
            self.duel.update(min(0.05, now - self.last))
            self.queue_draw()
        self.last = now
        return True

    def aim(self, w, e):
        self.duel.aim(e.x)
        return True

    def key(self, w, e):
        if e.keyval == Gdk.KEY_Escape:
            self.finish()
        elif e.keyval == Gdk.KEY_space:
            self.duel.click(self.duel.sx_goal, 400)
        return True

    def shoot(self, w, e):
        if e.type == Gdk.EventType.BUTTON_PRESS and e.button == 1:
            if e.y < 48 and 57 < e.x < W - 55:
                self.begin_move_drag(1, int(e.x_root), int(e.y_root), e.time)
                return True
            intent = self.duel.click(e.x, e.y)
            if intent == "exit":
                self.finish()
            elif intent == "again":
                self.reward()
                self.duel = Duel(self.app.pet.m.scarf)
                self.duel.click(W / 2, 300)
        return True

    def paint(self, w, c):
        self.duel.draw(c)
        return True

    def reward(self):
        if self.duel.stage in ("won", "lost"):
            p = self.app.pet
            won = self.duel.stage == "won"
            p.m.stars += 5 if won else 1
            p.gain(16 if won else 7, 28)
            p.say("Great shot, copilot! Five stars!" if won else "Rematch someday?")
            p.store()

    def finish(self, *_):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
            self.reward()
            self.app.arcade = None
            self.app.pet.pause = False
            self.app.refresh()
            self.destroy()
        return True
