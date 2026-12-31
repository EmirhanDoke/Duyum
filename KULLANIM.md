# Duyum

Türkçe arayüzlü, Apple Silicon için yerel transkripsiyon uygulaması. Hazır paketi açmak için bu klasördeki **Duyum.app** dosyasına çift tıklayın. Terminal veya tarayıcı gerekmez. Paket bu Mac için yerel olarak imzalandı. Başka Mac’lere dağıtım için Apple noter onayı alınmadı.

## Toplantı

1. Katılımcıların iznini alın. Zoom veya Google Meet’i açın.
2. **Canlı toplantı** ekranında konuşma dilini seçin. Varsayılan dil Türkçe. **Sistem sesi** Mac’ten çalınan tüm sesleri kapsar. Diğer uygulamaların bildirimlerini ve müziği kapatın.
3. Kendi sesinizi de istiyorsanız **Sistem + mikrofon** seçeneğini kullanın. Kulaklık yankıyı azaltır. Zoom veya Meet’te sessize almak Duyum’un mikrofonunu kapatmaz.
4. **Başlat** düğmesine basın. İlk kullanımda macOS izin ister. Gerekirse Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünde Duyum’a izin verin. Mikrofon açıksa Mikrofon bölümünü de kontrol edin. Uygulamayı yeniden açmanız gerekebilir.
5. Dinleniyor durumunu bekleyin. Konuşma devam ederken taslaklar güncellenir, duraklamada kesinleşir. **Durdur** düğmesine basın ve tamamlanmasını bekleyin. Kopyalama ve dışa aktarma kesinleşmiş satırları kullanır.

Sistem ve mikrofon ayrı etiketlenir. Aynı toplantıdaki farklı kişilerin kimlikleri ayrıştırılmaz. Sessizliğin uzunluğu, arka plan sesleri, dil ve bilgisayar yükü gecikmeyi ve doğruluğu etkiler.

## Dosya

**Ses dosyası → Dosya seç → Metne çevir** yolunu izleyin. WAV, M4A, MP3, FLAC, OGG ve desteklenen video dosyalarının ilk ses kanalı işlenir. Metni kopyalayabilir, zaman damgalı TXT veya SRT olarak dışa aktarabilirsiniz. Kaynak dosya değişmez.

## Veriler

Ses ve görüntü kaydı oluşturulmaz. Ses kısa süreli olarak bellekte işlenir. Tamamlanan transkriptler varsayılan olarak `~/Library/Application Support/Duyum/` altında düz metin içeren JSON dosyalarında tutulur. **Geçmiş** ekranında kaydı açıp **Sil** ile kaldırabilirsiniz. **Ayarlar** üzerinden otomatik kaydı o oturum için kapatabilirsiniz. Bu durumda yeni iş başlatmadan veya ekranı değiştirmeden önce sonucu dışa aktarın.

Uygulama MLX Whisper Large v3 Turbo modelini Hugging Face önbelleğinden okur. Bu Mac’te mevcut. Eksikse ilk kullanımda model indirilir. Transkripsiyon için ses herhangi bir sunucuya gönderilmez.

## Geliştirme

macOS 15 veya üstü, Apple Silicon, Xcode Command Line Tools, Python 3.12, uv ve Node.js 24 kullanıldı. Dosya okumak için Homebrew FFmpeg ve ffprobe gerekir. Hazır uygulama Python ile React arayüzünü içerir. Model ve FFmpeg ayrı kalır.

Aşağıdaki komutlar bu README ile aynı dizinde çalıştırılır. Projenin içindeki `work` klasörü derleme alanıdır. Mevcut kurulumda geliştirme ortamı hazırdır. Kaynak koddan başlatmak için `cd ~/Desktop/Workspace/Duyum` ve ardından `.venv/bin/python app.py` çalıştırın. Yeni bir ortam kurmak için şu adımları kullanın.

```bash
mkdir -p work
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
(cd ui && npm ci && npm run build)
bash compile.sh
.venv/bin/python app.py
```

Uygulama paketini yeniden oluşturmak için `bash package.sh` çalıştırın. Çıktı `work/dist/Duyum.app` olur. Canlı kullanımda izinlerin Duyum adına görünmesi için paketli sürümü tercih edin.

- `Capture.swift` ScreenCaptureKit ile sistem sesi ve isteğe bağlı mikrofonu alır. Görüntü çıkışı eklenmez. Her kaynağı 16 kHz mono PCM’e dönüştürür.
- `engine.py` FFmpeg, Silero VAD ve MLX Whisper ile ses parçalarını işler.
- `app.py` PyWebView köprüsünü, geçmişi ve dışa aktarmayı yönetir.
- `ui/src` React, Mantine UI ve Tailwind CSS arayüzünü içerir.
- `vad.onnx` WhisperLiveKit ile sağlanan Silero VAD 16 kHz modelidir. [Silero VAD](https://github.com/snakers4/silero-vad) · [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) · [Whisper Large v3 Turbo](https://huggingface.co/mlx-community/whisper-large-v3-turbo)

## Kontroller

```bash
PYTHONPATH=. .venv/bin/python tests/check.py
./Duyum.app/Contents/MacOS/Duyum --check-file work/test/konusma.wav
```

Test örneği macOS Yelda sesinden üretildi. İkinci komut sonucu terminale yazar ve geçmiş oluşturmaz. Swift dönüştürücüsü ve canlı ses paketlerini mikrofon açmadan yeniden sınamak için aşağıdaki komutlar kullanılabilir.

```bash
mkdir -p work/test
say -v Yelda -o work/test/ornek.aiff 'Merhaba, bugün toplantıda yeni projemizi konuşacağız. Herkese iyi çalışmalar dilerim.'
ffmpeg -v error -i work/test/ornek.aiff -ac 2 -ar 48000 work/test/ornek.wav
sed '/@main struct Capture/,$d' Capture.swift > work/test/Converter.swift
swiftc -parse-as-library -target arm64-apple-macosx15.0 work/test/Converter.swift tests/Sample.swift -o work/test/Sample
work/test/Sample work/test/ornek.wav > work/test/audio.pcm
PYTHONPATH=. .venv/bin/python tests/stream.py work/test/audio.pcm
```
