#!/bin/bash
set -euo pipefail
cd -P "$(dirname "$0")"
mkdir -p work
W="$(cd work && pwd -P)"
export PYINSTALLER_CONFIG_DIR="$W/pyi-cache"
mkdir -p "$W/Duyum.iconset"
swift -module-cache-path "$W/SwiftModules" Icon.swift "$W/Duyum.iconset"
iconutil -c icns "$W/Duyum.iconset" -o "$W/Duyum.icns"
(cd ui && npm run build)
bash compile.sh
exec .venv/bin/python install_macos.py
