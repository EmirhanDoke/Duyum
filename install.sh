#!/bin/bash
# Duyum için macOS kaynak kod kurulumu ve güncellemesi. Bash 3.2 ile uyumlu.
set -euo pipefail
cd -P "$(dirname "$0")"

fail() { printf 'Hata: %s\n' "$*" >&2; exit 1; }

options() {
    cat <<'EOF'
Duyum · Kurulum ve güncelleme

  1) Standart kurulum (varsayılan)
     Ad-hoc imza kullanır. İmzalama için Anahtar Zinciri'ne erişmez.
     Güncellemeden sonra ekran, sistem sesi ve mikrofon izinlerini
     yeniden vermeniz gerekebilir.

  2) Kalıcı imzalama
     İlk kurulumda giriş Anahtar Zinciri'ne yerel bir sertifika ve
     özel anahtar ekler. Sonraki kurulumlarda aynı kimliği kullanır.
     macOS onay isteyebilir. Standarttan geçerken izinler yenilenebilir.

  0) İptal

Her iki seçenek de /Applications/Duyum.app konumuna kurar.
İlk derleme için internet bağlantısı ve Swift 6.2+ gerekir.
Güncellemek için Duyum'u kapatıp aynı seçeneği tekrar kullanın.
EOF
}

[[ $# -le 1 ]] || fail 'Kullanım: bash install.sh [--standard | --persistent | --help]'
case "${1:-}" in
    --help|-h)
        options
        echo 'Kullanım: bash install.sh [--standard | --persistent | --help]'
        exit 0 ;;
    --standard) mode=standard ;;
    --persistent) mode=persistent ;;
    '')
        options
        while true; do
            printf '\nSeçiminiz [1]: '
            IFS= read -r choice || exit 1
            case "$choice" in
                1|'') mode=standard; break ;;
                2) mode=persistent; break ;;
                0|q|Q) echo 'Kurulum iptal edildi.'; exit 0 ;;
                *) echo 'Lütfen 1, 2 veya 0 girin.' ;;
            esac
        done ;;
    *) fail 'Geçersiz seçenek. Yardım için bash install.sh --help çalıştırın.' ;;
esac

[[ $(uname -s) == Darwin && $(uname -m) == arm64 ]] || fail 'Apple Silicon ve yerel arm64 Terminal oturumu gerekir.'
[[ $(sw_vers -productVersion | cut -d. -f1) -ge 15 ]] || fail 'macOS 15 veya üzeri gerekir.'
[[ $EUID != 0 ]] || fail 'Kurulumu sudo kullanmadan kendi hesabınızla çalıştırın.'
app=/Applications/Duyum.app
[[ -w /Applications ]] || fail 'Bu hesap Uygulamalar klasörüne yazamıyor.'

check_target() {
    if /usr/bin/pgrep -x Duyum >/dev/null; then
        fail 'Önce Duyum’u ⌘Q ile kapatın.'
    elif [[ $? != 1 ]]; then
        fail 'Duyum’un çalışıp çalışmadığı denetlenemedi.'
    fi
    [[ ! -L "$app" ]] || fail 'Uygulama yolu bir sembolik bağlantı.'
    [[ -e "$app" ]] || return 0
    local identifier details
    identifier=$(/usr/bin/plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist") || fail 'Mevcut uygulama tanınamadı.'
    [[ $identifier == local.duyum.transcript ]] || fail 'Hedefte başka bir uygulama var.'
    details=$(/usr/bin/codesign -dv "$app" 2>&1) || fail 'Kurulu sürümün imzası okunamadı.'
    if ! grep -qx 'Signature=adhoc' <<< "$details"; then
        [[ $mode == persistent ]] || fail 'Kurulu Duyum sertifikalı. Kimliğini korumak için 2. seçeneği kullanın.'
        signed_install=1
    fi
}

signed_install=0
check_target
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
xcode-select -p >/dev/null 2>&1 || fail 'Önce xcode-select --install çalıştırın.'
swift_version=$(swift --version 2>&1) || fail 'Swift çalıştırılamadı.'
[[ $swift_version =~ Swift[[:space:]]version[[:space:]]([0-9]+)\.([0-9]+) ]] || fail 'Swift sürümü okunamadı.'
(( BASH_REMATCH[1] > 6 || (BASH_REMATCH[1] == 6 && BASH_REMATCH[2] >= 2) )) || fail 'Swift 6.2 veya üzeri gerekir.'

missing=()
command -v uv >/dev/null || missing+=(uv)
if ! command -v node >/dev/null || ! command -v npm >/dev/null; then missing+=(node); fi
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then missing+=(ffmpeg); fi
if (( ${#missing[@]} )); then
    command -v brew >/dev/null || fail "Önce şu araçları kurun: ${missing[*]}. Homebrew ile: brew install ${missing[*]}"
    printf 'Eksik araçlar Homebrew ile kurulsun mu? (%s) [e/H] ' "${missing[*]}"
    IFS= read -r answer || exit 1
    case "$answer" in
        e|E|evet|Evet) brew install "${missing[@]}" ;;
        *) fail 'Eksik araçlar kurulmadı.' ;;
    esac
fi
node -e 'const [m,n] = process.versions.node.split(".").map(Number); process.exit((m === 20 && n >= 19) || (m === 22 && n >= 12) || m > 22 ? 0 : 1)' ||
    fail 'Node.js 20.19+, 22.12+ veya 24 kurun.'

echo 'Python 3.12 ortamı ve arayüz bağımlılıkları hazırlanıyor…'
if [[ ! -e .venv && ! -L .venv ]]; then
    uv venv --python 3.12 .venv
fi
[[ -f .venv/pyvenv.cfg && -x .venv/bin/python ]] || fail 'Mevcut .venv geçersiz. Klasör korundu.'
.venv/bin/python -c 'import sys, platform; sys.exit(sys.version_info[:2] != (3, 12) or platform.machine() != "arm64" or sys.prefix == sys.base_prefix)' ||
    fail 'Mevcut .venv, Apple Silicon için Python 3.12 ortamı olmalı.'
uv pip install --python .venv/bin/python -r requirements.lock
(cd ui && npm ci --no-audit --no-fund)

if [[ $mode == persistent ]]; then
    echo 'Kalıcı imzalama için Duyum kimliği kullanılacak.'
    # Kurulu sertifikalı sürümün anahtarı kayıpsa yeni bir kimlik üretme.
    if (( ! signed_install )); then
        bash setup-signing.sh
    fi
    .venv/bin/python -c 'import install_macos as m; m.check_destination(m.identity())'
    exec bash package.sh
fi

# package.sh daima Anahtar Zinciri'nden kimlik ister. Standart akışta
# aynı kaynakları derle, PyInstaller paketini geçici olarak imzala.
echo 'Standart kurulum hazırlanıyor…'
mkdir -p work/Duyum.iconset
W="$(cd work && pwd -P)"
export PYINSTALLER_CONFIG_DIR="$W/pyi-cache"
swift -module-cache-path "$W/SwiftModules" Icon.swift "$W/Duyum.iconset"
iconutil -c icns "$W/Duyum.iconset" -o "$W/Duyum.icns"
(cd ui && npm run build)
bash compile.sh

stage=$(mktemp -d /private/tmp/duyum-install.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
.venv/bin/python -m PyInstaller --distpath "$stage" --workpath "$W/freeze" --noconfirm Duyum.spec
bundle="$stage/Duyum.app"
for helper in DuyumCapture DuyumSpeakers; do
    /usr/bin/codesign --force --sign - --timestamp=none "$bundle/Contents/Frameworks/$helper"
done
/usr/bin/codesign --force --sign - --timestamp=none "$bundle"
/usr/bin/codesign --verify --strict --deep -R='identifier "local.duyum.transcript"' "$bundle"
check_target
# Mevcut sürümü yalnızca doğrulamadan sonra tek işlemde değiştir.
.venv/bin/python - "$bundle" "$app" <<'PY'
from pathlib import Path
import sys
from install_macos import replace

staged, target = map(Path, sys.argv[1:])
replace(staged, target, target.exists())
PY
printf 'Kuruldu: %s\n' "$app"
