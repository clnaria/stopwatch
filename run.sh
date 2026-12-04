#!/bin/sh
# Runs the app from source: with the venv created by build.sh, or else with the system's Python and PySide6.
dir=$(dirname "$0")
python="$dir/.venv-$(uname -s | tr '[:upper:]' '[:lower:]')/bin/python"
[ -x "$python" ] || python=python3
exec "$python" "$dir/stopwatch.py" "$@"
