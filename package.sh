#!/bin/bash
set -eu
cd -P "$(dirname "$0")"
mkdir -p work
W="$(cd work && pwd -P)"
export PYINSTALLER_CONFIG_DIR="$W/pyi-cache"
mkdir -p "$W/Duyum.iconset"
swift -module-cache-path "$W/SwiftModules" Icon.swift "$W/Duyum.iconset"
[ -f "$W/Duyum.icns" ] || iconutil -c icns "$W/Duyum.iconset" -o "$W/Duyum.icns"
bash compile.sh
"./.venv/bin/pyinstaller" --distpath "$W/dist" --workpath "$W/freeze" --noconfirm Duyum.spec
codesign --force --deep --sign - "$W/dist/Duyum.app"
codesign --verify --deep --strict "$W/dist/Duyum.app"
