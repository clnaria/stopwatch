#!/bin/sh
# Installs clna-stopwatch for the current user on Linux: a command, an entry in the app menu and an icon.
# Everything goes into the home folder, no root rights are needed. uninstall.sh removes it again.
set -e
cd "$(dirname "$0")"

name=clna-stopwatch
data_home=${XDG_DATA_HOME:-$HOME/.local/share}
bin_dir=$HOME/.local/bin
lib_dir=$HOME/.local/lib/$name
desktop_file=$data_home/applications/$name.desktop
icon_file=$data_home/icons/hicolor/256x256/apps/$name.png

python=$(command -v python3 || true)
if [ -n "$python" ] && "$python" -c "import PySide6.QtSvg" 2>/dev/null; then
    mode=source
elif [ -x "dist/$name" ]; then
    mode=standalone
else
    echo "Neither the system's PySide6 nor a standalone build was found."
    echo "Install your distribution's PySide6 package, or run ./build.sh first."
    exit 1
fi

mkdir -p "$bin_dir" "$(dirname "$desktop_file")" "$(dirname "$icon_file")"
rm -rf "$lib_dir"
rm -f "$bin_dir/$name"
if [ "$mode" = source ]; then
    # Running from source with the system's own Qt gives the app the look of the desktop;
    # the standalone build brings its own Qt, which does not know the desktop's style.
    mkdir -p "$lib_dir"
    cp -r stopwatch.py assets "$lib_dir/"
    printf '#!/bin/sh\nexec "%s" "%s/stopwatch.py" "$@"\n' "$python" "$lib_dir" > "$bin_dir/$name"
    chmod +x "$bin_dir/$name"
    echo "Installed from source, run by $python with the system's PySide6."
else
    cp "dist/$name" "$bin_dir/$name"
    echo "Installed the standalone build."
fi

install -m 644 assets/icon.png "$icon_file"
cat > "$desktop_file" <<EOF
[Desktop Entry]
Type=Application
Name=$name
GenericName=Stopwatch
GenericName[de]=Stoppuhr
Comment=Several stopwatches side by side
Comment[de]=Mehrere Stoppuhren nebeneinander
Exec="$bin_dir/$name"
Icon=$name
Terminal=false
Categories=Utility;Clock;
Keywords=timer;lap;time;clock;
Keywords[de]=Timer;Runde;Zeit;Uhr;
StartupWMClass=$name
EOF

# Let the desktop pick up the new entry right away.
command -v update-desktop-database >/dev/null && update-desktop-database "$(dirname "$desktop_file")" || true
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true

echo "Command:    $bin_dir/$name"
echo "Menu entry: $desktop_file"
case ":$PATH:" in
    *":$bin_dir:"*) ;;
    *) echo "Note: $bin_dir is not in your PATH, so the command only works with its full path." ;;
esac
