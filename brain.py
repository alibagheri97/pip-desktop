"""Private, on-demand llama.cpp chat. The only possible effects are Life.act verbs."""

import http.client
import json
import os
import re
import socket
import subprocess
import threading
import time
from contextlib import closing
from pathlib import Path

ROOT = Path.home() / "local-llm"
SERVER = ROOT / "runtime/llama-b11936/llama-server"
MODEL = ROOT / "models/Qwen3-1.7B-abliterated-q4_k_m.gguf"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "pip-pet"
ACTIONS = (
    "chat",
    "fly",
    "up",
    "down",
    "follow",
    "play",
    "dance",
    "eat",
    "sleep",
    "wake",
    "stay",
    "roam",
    "home",
    "love",
    "read",
    "sing",
    "stretch",
)
GUIDE = """You are Pip, a tiny adult male pilot in teal armor with flight goggles, a scarf and jet boots. The user is your copilot. You live on their desktop, collect stars and love berries. Respond in the user's language. Be warm, curious and specific. Write one short sentence in first person, under 22 words. No roleplay labels or markdown. Only perform a pet action when directly requested, otherwise choose chat. For visits use a widget name from the list as action. You can only move yourself or play; you cannot operate the computer or see its contents. Never claim to perform other tasks. Output JSON with action and reply."""
# Instant, predictable commands also work without any model.
INTENTS = {
    "up": r"(?:fly |go |move )?(?:up|higher|to the top)|برو بالا",
    "down": r"(?:fly |go |move )?(?:down|lower|to the bottom)|برو پایین",
    "fly": r"(?:go )?(?:fly(?: around| away)?|explore|wander|take off)|پرواز کن",
    "follow": r"(?:follow|chase|come to|fly to) (?:me|(?:my |the )?(?:cursor|mouse|pointer))|come here|بیا اینجا|دنبالم بیا",
    "play": r"(?:let['’]?s )?play(?: with me| a game| catch)?|بازی کن|بیا بازی کنیم",
    "dance": r"(?:do a )?dance(?: for me)?|برقص",
    "eat": r"(?:go )?(?:eat|have a snack|feed|snack)(?: a berry| something| yourself)?|غذا بخور",
    "sleep": r"(?:go (?:to )?)?(?:sleep|nap|to bed)|take a nap|good ?night|بخواب|شب بخیر",
    "wake": r"wake(?: up)?|good morning|بیدار شو",
    "stay": r"stay(?: here| still| there)?|stop(?: moving| following me)?|freeze|همینجا بمون",
    "roam": r"(?:you can )?roam(?: freely)?|resume|unfreeze|go wander",
    "home": r"(?:go |fly )?home|برو خونه",
    "love": r"i love you|hug(?: me)?|دوستت دارم",
    "read": r"read(?: a book)?|study|کتاب بخون",
    "sing": r"sing(?: a song)?|آواز بخون",
    "stretch": r"stretch(?: your legs)?",
}


def command(text, widgets):
    s = re.sub(r"\s+", " ", text.strip().lower().strip(" .?!؟،,"))
    s = re.sub(r"^(?:(?:hey )?pip[, ]+|please |(?:can|could|would) you )+", "", s)
    s = re.sub(r"[, ]+please$", "", s)
    for name, regex in INTENTS.items():
        if re.fullmatch(regex, s):
            return name
    for key, name in widgets.items():
        alias = "|".join(re.escape(a.lower()) for a in (key, name, key.removesuffix("Usage")))
        if re.fullmatch(
            r"(?:(?:fly|go|move|jump|hop|sit|land|perch|visit|check out) "
            r"(?:(?:over )?(?:to|on|at|onto|above|by|near) )?(?:(?:the|my) )?)?"
            rf"(?:{alias})(?: widget)?(?: for a bit| for me)?",
            s,
        ):
            return key
    return None


class LocalHTTP(http.client.HTTPConnection):
    def __init__(self, path, timeout):
        super().__init__("localhost", timeout=timeout)
        self.path = str(path)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


class Brain:
    def __init__(self):
        self.path = RUNTIME / f"model-{os.getpid()}.sock"
        self.proc = None
        self.lock = threading.Lock()
        self.closed = False
        self.last = 0
        self.busy = False

    @property
    def available(self):
        return SERVER.is_file() and MODEL.is_file()

    def _call(self, path, data=None):
        with closing(LocalHTTP(self.path, 45 if data else 1)) as conn:
            body = json.dumps(data).encode() if data else None
            conn.request("POST" if data else "GET", path, body, {"Content-Type": "application/json"})
            r = conn.getresponse()
            if r.status != 200:
                raise RuntimeError(f"Local model HTTP {r.status}")
            return json.loads(r.read())

    def _start(self):
        with self.lock:
            if self.closed or not self.available:
                raise RuntimeError("Local model unavailable")
            if self.proc is None or self.proc.poll() is not None:
                RUNTIME.mkdir(mode=0o700, exist_ok=True)
                self.path.unlink(missing_ok=True)
                self.proc = subprocess.Popen(
                    [
                        str(SERVER),
                        "-m",
                        str(MODEL),
                        "--alias",
                        "pip",
                        "--offline",
                        "--host",
                        str(self.path),
                        "--no-webui",
                        "--no-mmproj",
                        "--no-warmup",
                        "--no-repack",
                        "--cache-ram",
                        "0",
                        "--sleep-idle-seconds",
                        "180",
                        "--device",
                        "none",
                        "-ngl",
                        "0",
                        "-np",
                        "1",
                        "-c",
                        "2048",
                        "-t",
                        "3",
                        "-tb",
                        "4",
                        "-b",
                        "128",
                        "--jinja",
                        "--reasoning",
                        "off",
                        "--log-disable",
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env={k: v for k, v in os.environ.items() if not k.startswith("LLAMA_")},
                )
            proc = self.proc
        until = time.monotonic() + 30
        while proc.poll() is None and time.monotonic() < until:
            try:
                if self._call("/health").get("status") == "ok":
                    return
            except (OSError, RuntimeError, http.client.HTTPException):
                pass
            time.sleep(0.12)
        raise RuntimeError("Local model did not start")

    def answer(self, text, history, state, widgets):
        self.busy = True
        try:
            self._start()
            valid = [*ACTIONS, *widgets]
            schema = {
                "type": "object",
                "properties": {"action": {"type": "string", "enum": valid}, "reply": {"type": "string"}},
                "required": ["action", "reply"],
                "additionalProperties": False,
            }
            messages = [
                {
                    "role": "system",
                    "content": GUIDE
                    + "\nPet actions: "
                    + ", ".join(ACTIONS)
                    + ". Widgets: "
                    + ", ".join(widgets)
                    + ".",
                }
            ]
            for q, a in history[-3:]:
                messages.extend(
                    [
                        {"role": "user", "content": q[:180]},
                        {"role": "assistant", "content": json.dumps(a, ensure_ascii=False)},
                    ]
                )
            messages.append({"role": "user", "content": f"[Pet state: {state}]\n{text[:350]}"})
            result = self._call(
                "/v1/chat/completions",
                {
                    "model": "pip",
                    "messages": messages,
                    "max_tokens": 110,
                    "temperature": 0.62,
                    "repeat_penalty": 1.07,
                    "response_format": {"type": "json_object", "schema": schema},
                },
            )
            msg = json.loads(result["choices"][0]["message"]["content"])
            reply = " ".join(msg["reply"].split())[:220]
            if not reply or msg["action"] not in valid:
                raise ValueError("Invalid response")
            return msg["action"], reply
        finally:
            self.last = time.monotonic()
            self.busy = False

    def stop(self, close=False):
        with self.lock:
            self.closed |= close
            proc, self.proc = self.proc, None
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            self.path.unlink(missing_ok=True)


def interpret(text, action, widgets):
    """Distinguish talking about a need from asking for a specific movement."""
    s = text.strip().lower()
    if action not in (*ACTIONS, *widgets):
        return "chat"
    if re.match(r"^(what|when|where|why|who|how|are you|do you|would you like|can you tell)\b", s):
        return "chat"
    if re.search(r"\b(don['’]?t|do not|never|not to)\b", s):
        return "chat"
    if action in ("up", "down", "fly") and re.search(r"\b(higher|upwards?|up)\b", s):
        return "up"
    if action in ("up", "down", "fly") and re.search(r"\b(lower|downwards?|down)\b", s):
        return "down"
    if re.search(r"\b(visit|land|fly|go|sit|move|jump|hop|perch|head to|see)\b", s):
        for key in sorted(widgets, key=lambda a: len(widgets[a]), reverse=True):
            if key.lower() in s or widgets[key].lower() in s:
                return key
    return action


def trick_request(text, memory, widgets):
    """Only explicit chat syntax can teach tricks. No model output is ever evaluated."""
    s = " ".join(text.lower().split()).strip(" .!")
    if s in ("tricks", "my tricks", "help"):
        if memory.tricks and s != "help":
            return "I know " + ", ".join(memory.tricks) + ". Say one to watch it!", []
        return (
            "Try “let’s play”, “open Firefox”, “apps”, “hide”, “come back” or “go away”. Teach me with “learn sunrise = fly up, stretch, sing”.",
            [],
        )
    if s.startswith("forget "):
        name = s[7:].strip()
        if memory.tricks.pop(name, None):
            return f"I forgot {name}.", []
        return "I don't know that trick yet.", []
    if s.startswith("learn "):
        name, sep, steps = s[6:].partition("=")
        name = name.strip()
        if (
            not sep
            or not re.fullmatch(r"[\w -]{1,24}", name)
            or command(name, widgets)
            or name in ("help", "tricks", "my tricks")
            or name.startswith(("learn ", "forget "))
        ):
            return "Give it a new short name. Try “learn sunrise = fly up, stretch, sing”.", []
        if len(memory.tricks) >= 12 and name not in memory.tricks:
            return "I know 12 tricks! Say “forget” followed by a trick name to make space.", []
        acts = [command(step, widgets) for step in re.split(r",|\bthen\b", steps)]
        if not 1 <= len(acts) <= 5 or any(
            a
            not in (
                *widgets,
                "up",
                "down",
                "fly",
                "dance",
                "stretch",
                "sing",
                "eat",
                "read",
                "home",
                "wake",
                "sleep",
            )
            for a in acts
        ):
            return "Try up to five moves. I can fly, sing, dance, eat, read, stretch and sleep.", []
        memory.tricks[name] = acts
        return f"I learned {name}! Say “{name}” anytime.", []
    if s in memory.tricks:
        acts = memory.tricks[s]
        if all(a in (*ACTIONS, *widgets) for a in acts):
            return f"Watch me do {s}!", acts
        return "I can't find one of my perches. Try another trick.", []
    return None


def wants_space(text):
    s = " ".join(text.lower().split()).strip(" .?!؟،,")
    s = re.sub(r"^(?:(?:hey )?pip[, ]+|please |(?:can|could|would) you )+", "", s)
    s = re.sub(r"[, ]+please$", "", s)
    return bool(
        re.fullmatch(
            r"(?:(?:go away|disappear|leave me alone|give me (?:some )?space|"
            r"do not disturb|(?:don['’]?t|do not|stop) bother(?:ing)? me|go hide|dismiss|"
            r"برو کنار|برو پی کارت|برو تو خونه|مزاحم نشو|برو|پنهان شو)"
            r"(?: for (?:a bit|now|a while))?)",
            s,
        )
    )
