#!/bin/bash
# Fetch only the pinned native runtime. Model files live under models/ and are never checked out.
set -euo pipefail
cd -P "$(dirname "$0")"
rev=c2e03f26442ab2e4b9e14c3919a85eede2f86d84
src="work/tinyasr-$rev"
if ! command -v cargo >/dev/null && [[ -x work/cargo/bin/cargo ]]; then
    export RUSTUP_HOME="$PWD/work/rustup" CARGO_HOME="$PWD/work/cargo" PATH="$PWD/work/cargo/bin:$PATH"
fi
command -v cargo >/dev/null || { echo 'TinyASR için Rust gerekli. brew install rust' >&2; exit 1; }
if [[ ! -d "$src/.git" ]]; then
    git clone --filter=blob:none --no-checkout --depth 1 https://github.com/dkaraush/tinyasr.git "$src"
fi
if [[ ! -f "$src/src/lib.rs" || $(git -C "$src" rev-parse HEAD) != "$rev" ]]; then
    git -C "$src" sparse-checkout set --no-cone '/src/' '/include/' '/Cargo.toml' '/LICENSE' '/.gitignore'
    git -C "$src" cat-file -e "$rev^{commit}" 2>/dev/null ||
        git -C "$src" fetch --depth 1 --filter=blob:none origin "$rev"
    git -C "$src" checkout --detach "$rev"
fi
MACOSX_DEPLOYMENT_TARGET=15.0 cargo rustc --offline --release --lib --features c-api \
    --manifest-path "$src/Cargo.toml" --crate-type cdylib -- -C link-arg=-Wl,-install_name,@rpath/libtinyasr.dylib
cp "$src/target/release/libtinyasr.dylib" work/
