"""Focus is confined to a normal floating GTK window, never the pet overlay."""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango

from pilot import pilot

CSS = b"""
#pip-chat { background: #fff3db; border: 3px solid #292442; }
#pip-chat * { font-family: Lato, sans-serif; font-size: 15px; color: #292442;
              box-shadow: none; text-shadow: none; }
#pip-chat #title {font-size: 21px; font-weight: 900;}
#pip-chat #sub {font-size: 13px; font-weight: 700; color: #756076;}
#pip-chat scrolledwindow, #pip-chat viewport {background: transparent; border: none;}
#pip-chat button {background: #ffe4bb; min-width: 24px; min-height: 23px;
  padding: 3px 8px; border: 2px solid #292442; border-radius: 6px; font-weight: 900;}
#pip-chat button:hover {background: #fffdf6;}
#pip-chat button#send {background: #70e6c6; padding: 6px 12px;}
#pip-chat button#send:hover {background: #a7f3d9;}
#pip-chat button#clear {background: transparent; border: none; font-size: 13px; color: #756076;}
#pip-chat button#clear:hover {color: #292442;}
#pip-chat button:disabled {background: #eed9bd; color: #83728b;}
#pip-chat entry {background: #fffcf3; color: #292442; caret-color: #292442;
  border: 2px solid #49375d; border-radius: 6px; padding: 5px 10px; min-height: 26px;}
#pip-chat entry placeholder {color: #756076;}
#pip-chat entry selection {background: #ac9be8; color: #292442;}
#pip-chat #mine, #pip-chat #theirs {border-radius: 9px; padding: 9px 13px; font-weight: 700;}
#pip-chat #mine {background: #49375d; color: #fff8e6;}
#pip-chat #theirs {background: #ffdfb4;}
#pip-chat scrollbar {background: transparent;}
#pip-chat scrollbar slider {background: #c5a9a0; min-width: 4px; border: none;}
"""


class Chat(Gtk.Window):
    def __init__(self, app):
        super().__init__(title="Chat with Pip")
        self.app = app
        self.set_name("pip-chat")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_resizable(False)
        self.set_default_size(420, 355)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("delete-event", self.close_chat)
        self.connect("key-press-event", self.on_key)
        self.connect("show", lambda *_: self.entry.grab_focus())
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), provider, 800)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        col.set_border_width(14)
        self.add(col)
        bar = Gtk.Box(spacing=8)
        move = Gtk.EventBox()
        move.add(bar)
        move.connect("button-press-event", self.pickup)
        col.pack_start(move, False, False, 0)
        avatar = Gtk.DrawingArea()
        avatar.set_size_request(60, 55)
        avatar.connect("draw", self.picture)
        bar.pack_start(avatar, False, False, 0)
        title = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title.set_valign(Gtk.Align.CENTER)
        bar.pack_start(title, True, True, 0)
        name = Gtk.Label(label="Pip", xalign=0)
        name.set_name("title")
        title.add(name)
        self.status = Gtk.Label(xalign=0)
        self.status.set_name("sub")
        title.add(self.status)
        self.thinking(False)
        for text, action in (("Clear", self.clear), ("×", self.close_chat)):
            b = Gtk.Button(label=text)
            b.set_valign(Gtk.Align.CENTER)
            if text == "Clear":
                b.set_name("clear")
            b.connect("clicked", action)
            bar.pack_start(b, False, False, 0)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_size_request(384, 191)
        col.pack_start(self.scroll, True, True, 0)
        self.log = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.scroll.add(self.log)
        self.log.connect("size-allocate", self.bottom)
        row = Gtk.Box(spacing=8)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("Message Pip…")
        self.entry.set_max_length(350)
        self.entry.connect("activate", self.submit)
        row.pack_start(self.entry, True, True, 0)
        self.send = Gtk.Button(label="Send")
        self.send.set_name("send")
        self.send.connect("clicked", self.submit)
        row.pack_start(self.send, False, False, 0)
        col.pack_start(row, False, False, 0)
        self.clear()
        self.connect("map-event", lambda *_: GLib.idle_add(self.focus_input))

    def focus_input(self):
        self.entry.grab_focus()
        self.entry.set_position(-1)
        return False

    def picture(self, widget, c):
        pilot(c, 30, 53, 2, 1.3, "idle", 1, self.app.pet.m.scarf)
        return True

    def pickup(self, widget, event):
        if event.button == 1:
            self.begin_move_drag(1, int(event.x_root), int(event.y_root), event.time)
            return True

    def clear(self, *_):
        self.app.history.clear()
        self.app.generation += 1
        for child in self.log.get_children():
            child.destroy()
        self.add_text(
            "Hi, copilot! Try “let’s play”, “open Firefox”, “fix your suit” or “hide”. Say “come back” to bring me up front."
        )
        self.entry.set_text("")
        self.focus_input()

    def add_text(self, text, mine=False):
        msg = Gtk.Label(label=text)
        msg.set_line_wrap(True)
        msg.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        msg.set_max_width_chars(34)
        msg.set_xalign(0)
        msg.set_halign(Gtk.Align.END if mine else Gtk.Align.START)
        msg.set_name("mine" if mine else "theirs")
        msg.set_selectable(True)
        self.log.pack_start(msg, False, False, 0)
        msg.show()
        if len(self.log.get_children()) > 32:
            self.log.get_children()[0].destroy()
        GLib.idle_add(self.bottom)

    def bottom(self, *_):
        adj = self.scroll.get_vadjustment()
        adj.set_value(max(0, adj.get_upper() - adj.get_page_size()))
        return False

    def thinking(self, busy):
        if hasattr(self, "send"):
            self.send.set_sensitive(not busy)
        status = (
            "Thinking…"
            if busy
            else ("Offline  ·  Qwen3 1.7B" if self.app.brain.available else "Offline  ·  Commands only")
        )
        self.status.set_text(status)

    def on_key(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            return self.close_chat()

    def close_chat(self, *_):
        self.hide()
        return True

    def toggle(self):
        if self.get_visible() and self.is_active():
            self.hide()
        else:
            if self.get_visible():
                self.hide()
            self.show_all()
            self.present()
            self.focus_input()

    def submit(self, *_):
        text = self.entry.get_text().strip()
        if not text or self.app.pet.busy:
            return
        self.entry.set_text("")
        self.add_text(text, True)
        self.app.ask(text)
        self.focus_input()
