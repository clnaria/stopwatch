#!/bin/sh
# Removes what install.sh put into the home folder. Your stopwatches (state.json) are kept.
set -e

name=clna-stopwatch
data_home=${XDG_DATA_HOME:-$HOME/.local/share}

rm -f "$HOME/.local/bin/$name" "$data_home/applications/$name.desktop" "$data_home/icons/hicolor/256x256/apps/$name.png"
rm -rf "$HOME/.local/lib/$name"

command -v update-desktop-database >/dev/null && update-desktop-database "$data_home/applications" || true
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true

echo "Removed $name. Your stopwatches are still in $data_home/$name."
