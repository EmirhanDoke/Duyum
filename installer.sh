#!/bin/bash
# Kurulum menüsünü ve seçeneklerini install.sh ile ortak tut.
set -euo pipefail
cd -P "$(dirname "$0")"
exec /bin/bash ./install.sh "$@"
