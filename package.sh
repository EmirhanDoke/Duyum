#!/bin/bash
set -euo pipefail
cd -P "$(dirname "$0")"
# Standard installation and CI share the same ad-hoc build. The caller owns the staging directory.
if [[ $# -ne 0 ]]; then
    if [[ $# -ne 2 || $1 != --stage-adhoc || $2 != /* || ! -d $2 || -L $2 ]]; then
        echo 'Kullanım: bash package.sh [--stage-adhoc /boş/geçici/klasör]' >&2
        exit 1
    fi
    stage=$2
    [[ -z $(ls -A "$stage") ]] || { echo 'Geçici derleme klasörü boş olmalı.' >&2; exit 1; }
fi
mkdir -p work
W="$(cd work && pwd -P)"
export PYINSTALLER_CONFIG_DIR="$W/pyi-cache"
mkdir -p "$W/Duyum.iconset"
swift -module-cache-path "$W/SwiftModules" platforms/macos/Icon.swift "$W/Duyum.iconset"
iconutil -c icns "$W/Duyum.iconset" -o "$W/Duyum.icns"
(cd ui && npm run build)
bash compile.sh
if [[ $# -eq 0 ]]; then
    exec .venv/bin/python install_macos.py
fi

.venv/bin/python -m PyInstaller --distpath "$stage" --workpath "$W/freeze" --noconfirm platforms/macos/Duyum.spec
bundle="$stage/Duyum.app"
for helper in DuyumCapture DuyumSpeakers; do
    /usr/bin/codesign --force --sign - --timestamp=none "$bundle/Contents/Frameworks/$helper"
done
/usr/bin/codesign --force --sign - --timestamp=none "$bundle"
/usr/bin/codesign --verify --strict --deep -R='identifier "local.duyum.transcript"' "$bundle"
