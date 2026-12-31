#!/bin/bash
set -eu
cd -P "$(dirname "$0")"
mkdir -p work
swiftc -parse-as-library -target arm64-apple-macosx15.0 -O -module-cache-path work/SwiftModules Capture.swift -o work/DuyumCapture
