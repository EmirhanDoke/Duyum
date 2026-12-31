#!/bin/bash
# One-time setup for this Mac. Do not replace a missing key during normal builds.
set -euo pipefail
umask 077
name='Duyum Local Code Signing'
keychain="$HOME/Library/Keychains/login.keychain-db"
if /usr/bin/security find-certificate -c "$name" "$keychain" >/dev/null 2>&1; then
    echo "Duyum sertifikası zaten var. Yeni anahtar oluşturulmadı."
    exit 0
fi

tmp=$(mktemp -d /private/tmp/duyum-signing.XXXXXXXX)
trap 'rm -f "$tmp/key.pem" "$tmp/cert.pem" "$tmp/identity.p12"; rmdir "$tmp"' EXIT
export DUYUM_TEMP_PASS="$(/usr/bin/openssl rand -hex 32)"
/usr/bin/openssl req -x509 -newkey rsa:3072 -passout env:DUYUM_TEMP_PASS -sha256 -days 3650 \
    -subj "/CN=$name/" -addext 'basicConstraints=critical,CA:FALSE' \
    -addext 'keyUsage=critical,digitalSignature' -addext 'extendedKeyUsage=critical,codeSigning' \
    -keyout "$tmp/key.pem" -out "$tmp/cert.pem"
/usr/bin/openssl pkcs12 -export -name "$name" -passout env:DUYUM_TEMP_PASS \
    -passin env:DUYUM_TEMP_PASS -inkey "$tmp/key.pem" -in "$tmp/cert.pem" -out "$tmp/identity.p12"
/usr/bin/security import "$tmp/identity.p12" -f pkcs12 -k "$keychain" -P "$DUYUM_TEMP_PASS" -x -T /usr/bin/codesign
