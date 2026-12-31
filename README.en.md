<p align="center">
  <img src="docs/duyum.png" width="88" height="88" alt="Duyum logo">
</p>

# Duyum – Offline speech-to-text for macOS and Windows

**Duyum** is an open-source desktop app for live meeting transcription. Transcribe Zoom and Google Meet calls, dictate through a microphone, or turn audio and video files into speaker-labeled transcripts and SRT subtitles.

Speech recognition runs on your computer. Duyum processes live audio in memory without saving a recording or sending audio to a transcription service. Once you download the models you need, you can transcribe offline.

**[Download for macOS and Windows](https://github.com/EmirhanDoke/Duyum/releases/latest)** · [Setup](#setup) · [Speech recognition models](#speech-recognition-models) · [Privacy](#privacy) · [Türkçe rehber](README.md)

![Duyum showing a live meeting transcript with timestamps and separate labels for two speakers and the local microphone](docs/screenshots/live-en.png)

## Setup

Open **Assets** on the [latest release](https://github.com/EmirhanDoke/Duyum/releases/latest) and choose the installer for your computer. The installers include the app runtime. You do not need to install Python, Rust or FFmpeg separately.

| Platform | Installer | Requirements |
| --- | --- | --- |
| macOS 15 or later | `Duyum-<version>-macOS-arm64.pkg` | Apple Silicon |
| Windows 10 or 11 (preview) | `Duyum-<version>-Windows-x64-Setup.exe` | x64, Edge WebView2 Runtime and Media Foundation |

Both installers are unsigned. The Mac app is ad-hoc signed and has not been notarized by Apple. Only run a package you trust. Compare its SHA-256 checksum with the matching `.sha256` file on the release page.

1. Open Duyum from **Applications** on macOS or the **Start** menu on Windows. To switch from Turkish to English, open **Ayarlar → Arayüz dili** and select **English**.
2. Open **Settings → Speech recognition engine**, choose a model and select **Download**. If you skip this step, Duyum downloads the missing model when you start. Live capture begins after the download.
3. If you plan to use speaker labels offline on Windows, enable **Label speakers** and run a short test while online. The first use downloads an additional 492 MB model.

## Live transcription for Zoom and Google Meet

Get permission from participants before transcribing. In **Live meeting**, choose the spoken language and an audio source.

| Audio source | When to use it |
| --- | --- |
| **System audio** | Transcribe remote participants. Sounds from other apps may also appear in the transcript. |
| **System + mic** | Include both sides of a call. With speaker labels enabled, your microphone appears as **You**. |
| **Microphone only** | Transcribe an in-person conversation or dictate without capturing system audio. |

Select **Start** and grant the requested audio permissions. Select **Stop** and wait for the last line to finish before copying or exporting the transcript.

Muting your microphone in Zoom or Meet does not mute it in Duyum. Choose **System audio** to exclude your microphone. On Windows, set the meeting app to use the default playback device.

### Speaker diarization

**Label speakers** uses Sortformer v2.1 to distinguish up to four speakers in a meeting or file. It assigns session-specific labels such as **Speaker 1** and **Speaker 2**. It does not identify people by name. Overlapping speech and echoes can affect the labels.

On macOS, Duyum includes the speaker model and runs it with FluidAudio and Core ML. On Windows, speaker labeling is off by default and uses ONNX Runtime.

## Transcribe audio files and create SRT subtitles

Open **Audio file → Choose file** and select a recording such as WAV, MP3, M4A or MP4. Available formats depend on your operating system and codecs. Enable **Label speakers** for an interview, then select **Transcribe**. Duyum leaves the original file unchanged.

Use **Export** to save a **PDF** for sharing, an editable **RTF**, a plain **TXT** file or **SRT** subtitles. Select **Omit timestamps** to remove timing from PDF, RTF and TXT. SRT requires start and end times, so clear this option to export subtitles.

## Speech recognition models

| Engine | Platform | Initial download | Language selection |
| --- | --- | ---: | --- |
| TinyASR | macOS and Windows (Windows default) | 33.3 MB for Turkish | Manual |
| MLX Whisper Large v3 Turbo | macOS default | 1.61 GB | Automatic or manual |
| whisper.cpp Large v3 Turbo Q5_0 | Windows | 574 MB | Automatic or manual |

Duyum offers manual selection for Turkish, English, German, French, Spanish, Italian, Russian, Arabic, Dutch, Japanese and Chinese. The same engine handles live speech and files.

In a [Turkish speech-to-text benchmark](docs/turkce-model-karsilastirmasi.md) on a 16 GB Apple M5 Mac, TinyASR processed a 333-second recording in **3.00 seconds** with a **12.73%** word error rate. MLX Whisper took **13.33 seconds** with an **11.59%** word error rate. These results describe one file and do not measure live latency.

## Privacy

Duyum saves completed transcripts, speaker labels, timestamps and session details in readable JSON files by default. Open **History → Open folder** to find them.

- **macOS** — `~/Library/Application Support/Duyum/`
- **Windows** — `%LOCALAPPDATA%\Duyum`

To skip local history, turn off **Settings → Automatically save to history** before starting. Check the setting again when you reopen the app. Downloaded speech models remain in the local Hugging Face cache.

## Development and license

The app uses Python, PyWebView, React and Mantine. See the [macOS build guide](docs/gelistirme.md) and the [Windows guide](docs/windows.md) in Turkish.

Duyum’s source code and interface are available under the [MIT License](LICENSE). Models and dependencies have [separate licenses](THIRD_PARTY_NOTICES.md).
