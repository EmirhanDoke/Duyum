#!/bin/bash
# Mevcut Duyum.app paketinden macOS kurulum dosyası üretir.
set -euo pipefail

usage() {
    cat <<'EOF'
Kullanım: bash build-pkg.sh [Duyum.app yolu]

Varsayılan kaynak /Applications/Duyum.app
Çıktı           work/dist/Duyum-<sürüm>.pkg

Önce güncel sürümü bash install.sh ile derleyip kurun.
Bu betik kaynak kodu derlemez ve kurulu uygulamayı değiştirmez.
Duyum'un imzasını korur. Kurulum dosyasını imzalamaz veya noter onayına göndermez.
EOF
}

fail() { printf 'Hata: %s\n' "$*" >&2; exit 1; }
[[ $# -le 1 ]] || { usage >&2; exit 1; }
case "${1:-}" in
    -h|--help) usage; exit 0 ;;
    -*) usage >&2; exit 1 ;;
esac

source_app=${1:-/Applications/Duyum.app}
[[ $(uname -s) == Darwin ]] || fail 'Bu betik macOS gerektirir.'
[[ -d "$source_app" && ! -L "$source_app" ]] || fail "Duyum bulunamadı. Önce bash install.sh çalıştırın veya Duyum.app yolunu verin."
[[ $(/usr/bin/plutil -extract CFBundleIdentifier raw "$source_app/Contents/Info.plist" 2>/dev/null) == local.duyum.transcript ]] ||
    fail 'Kaynak Duyum uygulaması değil.'
source_app=$(cd -P "$source_app" && pwd -P)
root=$(cd -P "$(dirname "$0")" && pwd -P)
out="$root/work/dist"
mkdir -p "$out"
tmp=$(mktemp -d "$out/.duyum-pkg.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT

# Yalnızca uygulama kopyasını paketle. Kaynak kod, anahtarlar ve geçmiş dışarıda kalır.
payload="$tmp/payload.noindex"
app="$payload/Duyum.app"
mkdir "$payload"
/usr/bin/ditto --noextattr --noqtn --norsrc "$source_app" "$app"
info="$app/Contents/Info.plist"
value() { /usr/bin/plutil -extract "$1" raw "$info"; }
[[ $(value CFBundleIdentifier) == local.duyum.transcript ]] || fail 'Kaynak Duyum uygulaması değil.'
version=$(value CFBundleShortVersionString)
build=$(value CFBundleVersion)
minimum=$(value LSMinimumSystemVersion)
for number in "$version" "$build" "$minimum"; do
    [[ $number =~ ^[0-9]+(\.[0-9]+)*$ ]] || fail "Geçersiz sürüm değeri: $number"
done
for executable in MacOS/Duyum Frameworks/DuyumCapture Frameworks/DuyumSpeakers; do
    [[ -x "$app/Contents/$executable" ]] || fail "Eksik bileşen: $executable"
done
/usr/bin/codesign --verify --strict --deep -R='identifier "local.duyum.transcript"' "$app" ||
    fail 'Uygulama imzası doğrulanamadı. Paketi oluşturmadan önce Duyum’u yeniden derleyin.'

# Kurulu bir kopyayı başka dizinlerde arama. Güncellemede eski dosyaları bırakma.
cat > "$tmp/components.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><array><dict>
  <key>RootRelativeBundlePath</key><string>Duyum.app</string>
  <key>BundleIsRelocatable</key><false/>
  <key>BundleIsVersionChecked</key><true/>
  <key>BundleHasStrictIdentifier</key><true/>
  <key>BundleOverwriteAction</key><string>upgrade</string>
</dict></array></plist>
PLIST

id=local.duyum.transcript.pkg
printf 'Duyum %s (%s) paketleniyor…\n' "$version" "$build"
/usr/bin/pkgbuild --root "$payload" --install-location /Applications \
    --identifier "$id" --version "$version.$build" --ownership recommended \
    --component-plist "$tmp/components.plist" "$tmp/Duyum.pkg"

cat > "$tmp/Distribution.xml" <<XML
<?xml version="1.0" encoding="UTF-8"?>
<installer-gui-script minSpecVersion="2">
  <title>Duyum $version</title>
  <options customize="never" require-scripts="false" hostArchitectures="arm64"/>
  <domains enable_localSystem="true" enable_currentUserHome="false" enable_anywhere="false"/>
  <volume-check>
    <allowed-os-versions><os-version min="$minimum"/></allowed-os-versions>
  </volume-check>
  <choices-outline><line choice="duyum"/></choices-outline>
  <choice id="duyum" visible="false" title="Duyum"><pkg-ref id="$id"/></choice>
  <pkg-ref id="$id" version="$version.$build" onConclusion="none">Duyum.pkg</pkg-ref>
  <pkg-ref id="$id"><must-close><app id="local.duyum.transcript"/></must-close></pkg-ref>
</installer-gui-script>
XML

dest="$out/Duyum-$version.pkg"
[[ ! -d "$dest" && ! -L "$dest" ]] || fail "Geçersiz çıktı yolu: $dest"
/usr/bin/productbuild --distribution "$tmp/Distribution.xml" --package-path "$tmp" "$tmp/product.pkg"
# Önceki çıktıyı ancak yeni arşiv okunabiliyorsa değiştir.
/usr/sbin/pkgutil --expand "$tmp/product.pkg" "$tmp/expanded"
[[ -s "$tmp/expanded/Duyum.pkg/Payload" ]] || fail 'Paket içeriği eksik.'
/bin/mv -f "$tmp/product.pkg" "$dest"
printf 'Hazır: %s\n' "$dest"
echo 'Uygulama imzası korundu. .pkg imzasızdır ve Apple noter onayı yoktur.'
