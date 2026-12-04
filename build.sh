#!/bin/sh
# Builds the standalone clna-stopwatch program into the "dist" folder (Linux and macOS).
set -e
cd "$(dirname "$0")"

os=$(uname -s | tr '[:upper:]' '[:lower:]')
# Named per system, so it never collides with the Windows .venv if this folder is shared.
venv=".venv-$os"

[ -d "$venv" ] || python3 -m venv "$venv"
. "$venv/bin/activate"
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements.txt pyinstaller

if [ "$os" = darwin ]; then
    python -m pip install pillow  # converts the PNG into a Mac app icon
    pyinstaller --noconfirm --onedir --windowed --name clna-stopwatch --icon assets/icon.png \
        --add-data "assets:assets" --workpath "build/$os" stopwatch.py
    result="dist/clna-stopwatch.app"
else
    pyinstaller --noconfirm --onefile --name clna-stopwatch \
        --add-data "assets:assets" --workpath "build/$os" stopwatch.py
    result="dist/clna-stopwatch"
fi
echo
echo "Done: $result"
