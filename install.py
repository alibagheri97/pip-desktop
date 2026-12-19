#!/usr/bin/python3
"""Add a user launcher and one removable section of Hyprland's custom config."""

import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
BIN = HOME / ".local/bin/pip-pet"
DESKTOP = HOME / ".local/share/applications/pip-pet.desktop"
LUA = HOME / ".config/hypr/custom/execs.lua"
START = "-- BEGIN pip-pet (managed by pip-desktop/install.py)"
END = "-- END pip-pet"
BLOCK = f"""{START}
hl.on("hyprland.start", function()
    hl.exec_cmd("$HOME/.local/bin/pip-pet --login")
end)
hl.bind("SUPER + ALT + P", hl.dsp.exec_cmd("$HOME/.local/bin/pip-pet --chat"), {{description = "Chat with Pip"}})
hl.bind("SUPER + ALT + H", hl.dsp.exec_cmd("$HOME/.local/bin/pip-pet --toggle"), {{description = "Hide or show Pip"}})
{END}
"""
ENTRY = f"""[Desktop Entry]
Type=Application
Name=Pip
GenericName=Desktop companion
Comment=Meet your pixel pilot with jet boots
Exec={BIN}
Icon={ROOT}/pip.png
Terminal=false
Categories=Game;Amusement;
Keywords=pet;pilot;desktop;chat;
StartupNotify=false
StartupWMClass=pip-pet
Actions=Chat;Menu;Duel;Desktop;Hide;Quit;

[Desktop Action Chat]
Name=Chat with Pip
Exec={BIN} --chat

[Desktop Action Menu]
Name=Open garden
Exec={BIN} --menu

[Desktop Action Duel]
Name=Laser tag
Exec={BIN} --duel

[Desktop Action Desktop]
Name=Sit behind windows
Exec={BIN} --desktop

[Desktop Action Hide]
Name=Hide Pip until I return
Exec={BIN} --hide

[Desktop Action Quit]
Name=Quit Pip
Exec={BIN} --quit
"""


def install(remove=False):
    if not LUA.parent.is_dir():
        sys.exit("This installer expects a Hyprland custom Lua configuration.")
    original = LUA.read_text() if LUA.exists() else ""
    if START in original and END not in original:
        sys.exit("Incomplete Pip config section. Check custom/execs.lua.")
    clean = original
    if START in original:
        pre, rest = original.split(START, 1)
        clean = pre + rest.split(END, 1)[1].removeprefix("\n")
    data = clean if remove else clean + ("" if not clean or clean.endswith("\n") else "\n") + BLOCK
    if BIN.exists() and BIN.resolve() != ROOT / "pet.py":
        sys.exit("An unrelated pip-pet executable exists.")
    if DESKTOP.exists() and f"Exec={BIN}\n" not in DESKTOP.read_text():
        sys.exit("An unrelated pip-pet desktop entry exists.")
    if remove:
        if BIN.is_symlink():
            subprocess.run([BIN, "--quit"], check=False)
            BIN.unlink()
        DESKTOP.unlink(missing_ok=True)
    else:
        BIN.parent.mkdir(exist_ok=True, parents=True)
        if not BIN.is_symlink():
            BIN.symlink_to(ROOT / "pet.py")
        DESKTOP.parent.mkdir(exist_ok=True, parents=True)
        DESKTOP.write_text(ENTRY)
    if original != data:
        if LUA.exists():
            backup = HOME / ".local/state/pip-pet" / ("execs.lua." + str(time.time_ns()) + ".bak")
            backup.parent.mkdir(exist_ok=True, mode=0o700, parents=True)
            shutil.copy2(LUA, backup)
            print("Backup", backup)
        LUA.write_text(data)
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(DESKTOP.parent)], check=False)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--remove"]):
        sys.exit("Usage: python3 install.py [--remove]")
    install("--remove" in sys.argv)
