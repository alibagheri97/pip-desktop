# Pip, a pocket pilot

Pip is a tiny pixel companion for Hyprland. He flies between windows, perches on end4-pC desktop widgets, and occasionally takes off his jet boots to repair his suit. You can play laser tag, teach him tricks, and chat with him using a local language model. His sprites and animations are drawn in Python.

![Pip on a repair break](repairs.gif)

## Try Pip

Run Pip in a Hyprland Wayland session with system Python 3, PyGObject, GTK 3, Pango, pycairo and GTK Layer Shell. On Debian-based systems the relevant packages include `python3-gi`, `python3-gi-cairo`, `python3-cairo`, `gir1.2-gtk-3.0`, `gir1.2-pango-1.0` and `libgtk-layer-shell0`. Lato is the preferred font.

```sh
git clone https://github.com/alibagheri97/pip-desktop.git
cd pip-desktop
./pet.py
```

Right-click Pip to open his garden. You can try the games and commands without a model or login hook. Window and bar perches work independently of the optional end4-pC widget integration.

### Optional launcher and shortcuts

If your Hyprland Lua setup already loads `~/.config/hypr/custom/execs.lua`, run `python3 install.py` from the checkout. It links the launcher to this directory, adds the two shortcuts below and starts Pip on login. Keep the checkout in place. For other configurations, bind `pet.py --chat` and `pet.py --toggle` using the absolute path to the script.

### Optional offline chat

Provide your own `llama-server` executable and a compatible GGUF model. Set `SERVER` and `MODEL` near the top of [brain.py](brain.py) to their paths. Pip was tested with llama.cpp build b11936 and Qwen3 1.7B Q4 on CPU. Neither the model nor the server is bundled.

## First flight

| Control | What happens |
| --- | --- |
| **Super + Alt + H** | Dismiss Pip completely. Press again to bring him back in roaming mode. |
| **Super + Alt + P** | Open or close text chat. Works when Pip is dismissed or behind apps. |
| **Right-click Pip** | Open Home, Journal and Settings. |
| **Left-click or drag** | Give him a high five, wake him, or move him. Try dropping him near a widget. |
| **Middle-click** | Open chat. |
| **Wiggle your pointer near Pip** | He looks over and waves back. |
| **Esc** | Close chat or end the laser game when its window is focused. |

The app launcher also has a **Pip** entry. If you quit from Settings, the **At login** switch determines whether he returns at the next login. Dismissing Pip with **Super + Alt + H** or typing **go away** overrides login until you deliberately reopen him. His process and local model stop. He does not wake himself up.

## Things to say

| Message | Effect |
| --- | --- |
| `hide` or `go to background` | Sit on a desktop widget underneath your windows. Pip goes quiet and stays active there. |
| `come back` | Fly in front of windows and resume exploring. |
| `stay here` / `roam` | Hold your position / start moving around again. |
| `go away` | Stop the whole app and save progress. |
| `fly to Weather`, `visit Cyberdeck`, `go to Codex Usage` | Fly to a widget's saved position. Open an empty workspace to see the actual widget. |
| `follow me`, `fly up`, `fly down`, `go home` | Follow your pointer for 26 seconds or change position. |
| `eat`, `nap`, `wake up`, `dance`, `stretch`, `read`, `sing` | Animate a particular activity. Singing uses notes on screen. All sound stays off. |
| `fix your suit` | Visit the bottom-left corner for a 23-second repair underneath other windows. |
| `let's play`, `I want to play`, `laser tag` | Start a laser duel. |
| `play stars` | Sweep the pointer over five gold stars in 36 seconds. No clicks needed. |
| `open Firefox`, `open Calculator`, `apps` | Animate a launch or list the apps. |
| `help`, `tricks` | See examples or list tricks. |

For a new trick, type **learn sunrise = fly up, stretch, sing**. Then just type **sunrise**. Use **forget sunrise** to remove it. Choose up to five moves per trick and up to twelve names. Try a widget visit followed by a dance. Tricks can only perform Pip's animations.

## Life on your desktop

Pip eats berries, watches the pointer, naps longer at night, reads, dances, follows butterflies, visits the bar and checks the edges of windows. When exploring he occasionally takes his suit off and works on it in the corner behind your apps. The first automatic repair is due in roughly two to four minutes. It waits for a visible widget or background mode. The rest of the time the little garden tracks the time of day. Fullscreen apps temporarily hide the sprite.

Meals, games, visits and high fives build friendship. Each 40 XP gives a level. Early levels unlock scarf colors and add flowers to the garden. Right-click, open **Journal**, and click the scarf to cycle colors. Unique widget visits earn souvenirs. **Quiet** suppresses unprompted chat. Time away restores energy and Pip can look after himself.

![Pip and the garden controls](preview.png)

## Laser tag

Click once in the game to begin. Move your mouse sideways to steer the pink ship. Get underneath Pip, then click or press Space to shoot straight up. He aims his glove at your ship. Dodge sideways when the blue line locks on. Five hits win. Click **Play again** or **Done** at the end of the round. The game pauses when its window loses focus.

![Playing laser tag](laser-tag.png)

## Local behavior

- The local server starts on the first conversational message, runs in offline mode on a private Unix socket, and shuts down after about 2½ minutes without model use. Pip never downloads a model and requires no API key. Direct commands still work if the model is missing.
- Chat messages stay in process memory. **Clear** clears the chat and recent conversation context. Your saved tricks, position, preferences, needs, levels and finds live in `~/.local/state/pip-pet/life.json`.
- Pip uses Hyprland's cursor and layout information and the saved geometry of enabled freely placed widgets in `~/.config/illogical-impulse/config.json`. He uses one monitor. Landing widths are estimates for some widget styles. No screenshots, document contents or window titles are sent to the model.
- Only a direct typed request can launch an app. The eight choices are Firefox ESR, Chromium, Files (Thunar), Mousepad, Terminal (Kitty), Foot, Calculator and VS Code. Pip launches installed desktop entries without passing text, file names, flags or URLs. The model and saved tricks have no app-launch or shell access.

## Develop and maintain

The launcher `~/.local/bin/pip-pet` links to `pet.py` here. Edit the sources and restart Pip to try changes. `pilot.py` and `art.py` draw sprites, `panel.py` draws the garden, `world.py` maps perches, and `life.py` controls needs and timing. `brain.py` handles local chat and tricks, `commands.py` handles explicit desktop requests, and `duel.py` contains game physics and artwork.

From the project directory, check the installed app, run the tests and regenerate previews with these commands.

```sh
pip-pet --status
python3 -m unittest -v
python3 preview.py --clip
```

The optional preview clip uses FFmpeg. For shortcuts from scripts, use `pip-pet --chat`, `--menu`, `--desktop`, `--front`, `--repair`, `--duel`, `--toggle`, `--hide` or `--do dance`. The launcher entry is `~/.local/share/applications/pip-pet.desktop`. The startup hook and two shortcuts are in a marked block in `~/.config/hypr/custom/execs.lua`. The installer backs up that file under `~/.local/state/pip-pet/` before edits.

Run `python3 install.py --remove` to remove Pip's shortcuts, launcher and login hook while keeping the code and saved progress. Use `python3 install.py` to restore them.
