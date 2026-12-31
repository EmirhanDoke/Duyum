# Üçüncü taraf bildirimleri

Duyum’un kaynak kodu ve arayüzü [MIT lisansı](LICENSE) ile sunulur. Aşağıdaki bileşenlerin kendi lisansları ve telif bildirimleri geçerlidir.

## Depodaki model

**Silero VAD v6.0** · Silero Team · [MIT lisansı ve telif bildirimi](licenses/Silero-VAD.txt)

`vad.onnx`, [WhisperLiveKit](https://github.com/QuentinFuxa/WhisperLiveKit/tree/main/whisperlivekit/silero_vad_models) üzerinden alınan [Silero VAD 16 kHz ONNX modelidir](https://github.com/snakers4/silero-vad/blob/v6.0/src/silero_vad/data/silero_vad_16k_op15.onnx). Yalnızca dosya adı değişmiştir. Model hem kaynak kod deposunda hem uygulama paketinde yer alır.

## Derleme sırasında indirilen model

**Streaming Sortformer v2.1** · NVIDIA ve Fluid Inference

Duyum, NVIDIA’nın [diar_streaming_sortformer_4spk-v2.1](https://huggingface.co/nvidia/diar_streaming_sortformer_4spk-v2.1) modelinin Fluid Inference tarafından Core ML biçimine dönüştürülen [Sortformer_v2.1.mlmodelc sürümünü](https://huggingface.co/FluidInference/diar-streaming-sortformer-coreml/tree/ae9a27ab45dc0aa3abede7d2d6bad2b7a69aa6d1) kullanır. Fluid Inference, bu sürümü [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ile yayımlamıştır. Duyum bu sürümü değiştirmeden uygulama paketine ekler. Model ağırlıkları Git deposunda yer almaz.

Özgün NVIDIA modeli için [NVIDIA Open Model License Agreement](licenses/NVIDIA-Open-Model-License.txt) ve [atıf bildirimi](licenses/Notice.txt) birlikte sunulur. [NVIDIA’nın yayımladığı sözleşme](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) 24 Ekim 2025 tarihli metnin kaynağıdır.

## İsteğe bağlı veya ilk kullanımda indirilen modeller

[MLX Community Whisper Large v3 Turbo](https://huggingface.co/mlx-community/whisper-large-v3-turbo), [OpenAI Whisper](https://github.com/openai/whisper) modelinin MLX için dönüştürülmüş sürümüdür. Duyum, model ağırlıklarını Mac’teki Hugging Face önbelleğinde bulamazsa ilk kullanımda indirir. Ağırlıklar Git deposuna veya kurulum paketine dahil edilmez.

[TinyASR](https://github.com/dkaraush/tinyasr/tree/c2e03f26442ab2e4b9e14c3919a85eede2f86d84) çalışma zamanı kaynak koddan derlenir. [Telegram Messenger TinyASR](https://huggingface.co/TelegramMessenger/TinyASR/tree/0b8ad96c026b90e3d47e20fa2b3d7b0c87a68239/models) dil paketleri [Apache 2.0](licenses/TinyASR.txt) ile sunulur. Seçilen dil paketiyle birlikte TinyASR'ın kullandığı ayrı Silero VAD dosyası da indirilir. [Silero Team MIT bildirimi](licenses/Silero-VAD.txt) uygulama paketinde yer alır.

## Uygulama bileşenleri

| Bileşen | Kullanım | Lisans veya bildirim |
| --- | --- | --- |
| [TinyASR](https://github.com/dkaraush/tinyasr) | Yerel transkripsiyon | [Apache 2.0](licenses/TinyASR.txt) |
| [FluidAudio 0.18.8](https://github.com/FluidInference/FluidAudio/tree/v0.18.8) | Konuşmacı ayrımı | [Apache 2.0](licenses/FluidAudio.txt) |
| [MLX](https://github.com/ml-explore/mlx) ve [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) | Yerel transkripsiyon | [MLX Examples MIT lisansı](licenses/MLX-Examples.txt), [OpenAI Whisper MIT lisansı](licenses/OpenAI-Whisper.txt) |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Konuşma algılama | MIT ve bileşen bildirimleri |
| [pywebview](https://github.com/r0x0r/pywebview) | Masaüstü penceresi | BSD 3-Clause |
| [React](https://react.dev/), [Mantine](https://mantine.dev/), [Tailwind CSS](https://tailwindcss.com/) | Arayüz | MIT |
| [Lucide](https://lucide.dev/) | Simgeler | ISC ve Feather kaynaklı simgeler için MIT |
| [Inter](https://github.com/rsms/inter) | Yazı tipi | SIL Open Font License 1.1 |

Uygulama paketinin `Contents/Resources/licenses/` klasöründe model bildirimleriyle birlikte arayüz ve Python bağımlılıklarından derleme sırasında toplanan lisans dosyaları bulunur.
