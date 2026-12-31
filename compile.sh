#!/bin/bash
set -eu
cd -P "$(dirname "$0")"
mkdir -p work
bash build-tinyasr.sh
swiftc -parse-as-library -target arm64-apple-macosx15.0 -O -module-cache-path "$(cd work && pwd -P)/SwiftModules" platforms/macos/Capture.swift platforms/macos/FileAudio.swift -o work/DuyumCapture

swift build --package-path platforms/macos/Speakers -c release --product DuyumSpeakers --disable-automatic-resolution
cp platforms/macos/Speakers/.build/release/DuyumSpeakers work/
if [ ! -f work/models/Sortformer_v2.1.mlmodelc/model1/weights/1-weight.bin ]; then
    .venv/bin/python platforms/macos/prepare_model.py
fi
