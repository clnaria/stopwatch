# clna-stopwatch

**English** | [Deutsch](README.de.md)

Several stopwatches side by side, for Windows, macOS and Linux. Written in Python with Qt (PySide6).

> **Status.** Developed and tested on Linux with KDE Plasma. The build scripts for Windows and macOS are included but have not been tried yet.

> **Written with AI.** The code, scripts, documentation and translation of this project were written by an AI model (Claude by Anthropic). See [AI disclosure](#ai-disclosure).

Running stopwatches keep counting while the app is closed: each one remembers when it was started,
so the time is right again the next time you open the app.

## Usage

- **New** adds a stopwatch. Click its name to rename it, the ✕ removes it.
- Each stopwatch has three buttons: start/pause, lap and reset. Laps are listed below it, with the fastest
  and the slowest one marked.
- **Start all** and **Pause all** act on every stopwatch at the same instant, so they stay in sync.
- The pin button on the right keeps the window on top of all other windows.

The app follows the light or dark theme of your desktop and is shown in German on a German system,
in English everywhere else.

## Shortcuts

Shortcuts act on the selected stopwatch, the one with the highlighted border.

| Key | Action |
|---|---|
| N | New stopwatch |
| Space | Start / pause |
| L | Lap |
| R | Reset |
| Del (Backspace on a Mac) | Remove |

## Install on Linux

`./install.sh` installs the app for your user only, without root rights:

| What | Where |
|---|---|
| Command `clna-stopwatch` | `~/.local/bin/clna-stopwatch` |
| Program files | `~/.local/lib/clna-stopwatch` |
| App menu entry | `~/.local/share/applications/clna-stopwatch.desktop` |
| Icon | `~/.local/share/icons/hicolor/256x256/apps/clna-stopwatch.png` |

After that the app shows up in the app menu and in the desktop search.

If the system has PySide6 installed, the app is installed from source and runs with the system's own Qt,
which gives it the look of your desktop. Otherwise the script installs the standalone build from `dist`,
which you have to create with `./build.sh` first.

Run `./install.sh` again after changing the code. `./uninstall.sh` removes everything except your stopwatches.

## Good to know

- The stopwatches are stored in `state.json` in the app's data folder:

  | System | Folder |
  |---|---|
  | Windows | `%APPDATA%\clna-stopwatch` |
  | macOS | `~/Library/Application Support/clna-stopwatch` |
  | Linux | `~/.local/share/clna-stopwatch` |

- Linux with Wayland: a Wayland window cannot keep itself on top, so the app runs through XWayland there.
  To force native Wayland, start it with `QT_QPA_PLATFORM=wayland`; the pin button is hidden then, and you
  can use your desktop's own "Keep Above Others" window action instead.

## Build

The standalone program has to be built on the system it should run on.

- **Windows**: run `build.bat`. It creates `.venv`, installs the dependencies and builds `dist\clna-stopwatch.exe`.
  `run.bat` starts the app from source using that `.venv`.
- **Linux and macOS**: run `./build.sh`. It creates `.venv-linux` or `.venv-darwin`, installs the dependencies
  and builds `dist/clna-stopwatch` (Linux) or `dist/clna-stopwatch.app` (macOS).
  `./run.sh` starts the app from source, using that venv or, without one, the system's Python and PySide6.

## AI disclosure

This project was written with AI, and that should be clear before you rely on it.

- **What the AI did:** Claude, an AI model by Anthropic, wrote the code, the scripts, the documentation and the German translation, working through Claude Code. The commits name it as co-author.
- **What the maintainer did:** Decided what the app should do, directed the work and uses the app on Linux.
- **What has not happened:** No independent code review. The Windows and macOS builds have not been tried.

## Licence

MIT – anyone may use, copy, modify and distribute the software freely, including commercially. The only condition: the licence text from `LICENSE` stays with copies. There is no warranty.
