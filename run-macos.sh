#!/bin/bash
# Launch the desktop app when macOS hides files in the virtual environment.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

cocoa_plugin=$(uv run --locked python -c '
from pathlib import Path

import PySide6

print(Path(PySide6.__file__).parent / "Qt/plugins/platforms/libqcocoa.dylib")
')

plugin_dir=$(mktemp -d)
trap 'rm -rf -- "$plugin_dir"' EXIT

cp -X "$cocoa_plugin" "$plugin_dir/"
chflags nohidden "$plugin_dir/libqcocoa.dylib"

PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}" \
QT_QPA_PLATFORM_PLUGIN_PATH="$plugin_dir" \
    uv run --locked python -m quantum_simulator "$@"
