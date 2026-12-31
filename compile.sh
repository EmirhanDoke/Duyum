#!/bin/bash
set -eu
cd -P "$(dirname "$0")"
if [ -d Duyum_Realtime_Transcription/Speakers ]; then cd Duyum_Realtime_Transcription; fi
mkdir -p work
swiftc -parse-as-library -target arm64-apple-macosx15.0 -O -module-cache-path "$(cd work && pwd -P)/SwiftModules" Capture.swift -o work/DuyumCapture

swift build --package-path Speakers -c release --product DuyumSpeakers --disable-automatic-resolution
cp Speakers/.build/release/DuyumSpeakers work/
if [ ! -f work/models/Sortformer_v2.1.mlmodelc/model1/weights/1-weight.bin ]; then
    .venv/bin/python prepare_model.py
fi
