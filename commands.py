"""Desktop effects require explicit user input. This module never accepts model text."""

import re

# Desktop file id, display name, exact spoken aliases. Never accept arguments or URLs.
APPS = {
    "firefox-esr": ("Firefox", "firefox esr|fire fox|browser|web browser|فایرفاکس"),
    "thunar": ("Files", "thunar|file manager|my files|فایل منیجر"),
    "org.xfce.mousepad": ("Mousepad", "text editor|editor|notepad"),
    "kitty": ("Terminal", "kitty|ترمینال"),
    "foot": ("Foot", "foot terminal"),
    "mate-calc": ("Calculator", "calc|calculator app|ماشین حساب"),
    "com.microsoft.VSCode": ("VS Code", "code|vscode|visual studio code"),
    "chromium": ("Chromium", "chromium browser"),
}


def direct(text):
    """Return a command and optional desktop ID, or None for pet conversation."""
    s = " ".join(text.lower().split()).strip(" .?!؟،,")
    s = re.sub(
        r"^(?:(?:hey )?pip[, ]+|please |(?:can|could|would|will) you |(?:i want you to |i need you to )|لطفا )+",
        "",
        s,
    )
    s = re.sub(r"[, ]+(?:please|for me|for me please|please for me)$", "", s)
    if re.fullmatch(
        r"(?:hide(?: yourself)?(?: in the background)?|(?:go |move |sit |stay |fly |get |switch |go sit )?(?:(?:to|in|into|on) )?(?:(?:the|my) )?(?:background|desktop|widgets)(?: mode)?|behind (?:my |the )?windows|برو پس زمینه|برو پشت پنجره ها|برو رو دسکتاپ|قایم شو)",
        s,
    ):
        return "desktop", None
    if re.fullmatch(
        r"(?:come back|come (?:to the )?front|show(?: yourself)?|foreground|on top|stay on top|بیا جلو|برگرد)",
        s,
    ):
        return "front", None
    if re.fullmatch(
        r"(?:(?:let['’]?s|let us|want to|i (?:want to|wanna|would like to)|i['’]d like to|can we|wanna|do you want to|we should|let me) )?play(?: (?:a |the |some )?(?:(?:game of )?lasers?(?: tag| fight| duel| game| battle)?|game|with (?:me|you|lasers?)))?(?: (?:now|with (?:me|you)|together))?|lasers?(?: (?:tag|fight|duel|game|battle))?|start (?:the )?game|بازی کن|بیا بازی کنیم|بیا بازی|میخوام بازی کنم|بازی لیزری",
        s,
    ):
        return "duel", None
    if re.fullmatch(
        r"(?:(?:go |start )?(?:repair|service|fix|tune up|work on|maintain)(?:ing)?(?: (?:the|your|my))?(?: (?:suit|armor|armour|jet boots|jets|sute))?|workshop|تعمیر کن)",
        s,
    ):
        return "repair", None
    if s in ("play stars", "catch stars", "star hunt", "stars", "play star hunt"):
        return "stars", None
    if s in ("apps", "what can you open", "list apps", "which apps can you open"):
        return "apps", None
    match = re.fullmatch(
        r"(?:open|launch|start|run|pull up|bring up) (?:up )?(?:(?:the|my|a) )?(.+?)(?: (?:app|for me|now))?",
        s,
    )
    persian = re.fullmatch(r"(.+?)(?: رو| را)? باز کن", s)
    if match or persian:
        target = (match or persian)[1]
        for key, (title, names) in APPS.items():
            if target in [title.lower(), *names.split("|")]:
                return "launch", key
        return "unknown", None
    return None


def open_app(key):
    from gi.repository import GioUnix

    if key not in APPS:
        return False
    try:
        # Use the system's specific installed desktop entry, with no supplied arguments.
        app = GioUnix.DesktopAppInfo.new_from_filename("/usr/share/applications/" + key + ".desktop")
        return bool(app and app.launch([], None))
    except (OSError, ValueError, TypeError):
        return False
