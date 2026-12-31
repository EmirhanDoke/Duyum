# Duyum

Duyum, Apple Silicon işlemcili Mac’lerde toplantıları ve ses dosyalarını yerel olarak yazıya çeviren Türkçe arayüzlü bir uygulamadır. MLX Whisper konuşmayı metne dönüştürür. FluidAudio ve Sortformer v2.1, Core ML ile sistem sesindeki dört konuşmacıyı ayırabilir. Mikrofon ayrı işlenir. Duyum canlı sesi diske yazmaz.

## Başlarken

macOS 15 veya üzeri yüklü Mac’inizde Uygulamalar klasöründeki **Duyum.app** dosyasına çift tıklayın. Terminal veya tarayıcı gerekmez. Paket bu Mac için yerel olarak imzalandı. Başka Mac’lere dağıtım için Apple noter onayı alınmadı.

Uygulama **Canlı toplantı** ekranında, sol menü kapalıyken açılır. Sol üstteki panel simgesiyle menüyü açıp kapatabilirsiniz. **Ses dosyası**, **Geçmiş**, **Nasıl kullanılır?** ve **Ayarlar** bu menüdedir.

Pencereyi 435 × 315 boyutuna kadar küçültebilirsiniz. Dar pencerelerde dil ve ses kaynağı ikinci sıraya geçer.

- **Tema** seçmek için sol alttaki simgeyi veya **Ayarlar → Görünüm** bölümünü kullanın. Açık, Hafif karanlık ve Karanlık seçeneklerinden son seçiminiz bir sonraki açılışta korunur.
- **Bellek** göstergesi Duyum’un ve doğrudan başlattığı yardımcı süreçlerin macOS tarafından ölçülen toplam bellek kullanımını yaklaşık 2,5 saniyede bir günceller. Ayrı WebKit servislerini kapsamaz.
- **Geçmiş → Klasörü aç** düğmesi, transkriptlerin kaydedildiği `~/Library/Application Support/Duyum/` klasörünü Finder’da açar.

## Toplantı

1. Katılımcıların iznini alın. Zoom veya Google Meet’i açın.
2. **Canlı toplantı** ekranında konuşma dilini seçin. Varsayılan dil Türkçe. **Sistem sesi** Mac’ten çalınan tüm sesleri kapsar. Diğer uygulamaların bildirimlerini ve müziği kapatın.
3. Kendi sesinizi de istiyorsanız **Sistem + mikrofon** seçeneğini kullanın. Kulaklık yankıyı azaltır. Zoom veya Meet’te sessize almak Duyum’un mikrofonunu kapatmaz.
4. **Başlat** düğmesine basın. İlk kullanımda macOS izin ister. Gerekirse Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünde Duyum’a izin verin. Mikrofon açıksa Mikrofon bölümünü de kontrol edin. Uygulamayı yeniden açmanız gerekebilir.
5. Geçen süre sayacının başlamasını bekleyin. Konuşma devam ederken taslaklar güncellenir, duraklamada kesinleşir. **Durdur** düğmesine basın ve tamamlanmasını bekleyin. Metin alanının sağ altındaki **Kopyala** ve **Dışa aktar** düğmeleri kesinleşmiş satırları kullanır.

### Kişileri ayır

**Kişileri ayır** her açılışta canlı toplantılar için açıktır. İsterseniz Başlat’a basmadan önce bu seçeneği kapatabilirsiniz. Sistem sesindeki konuşmacılar **Kişi 1** ile **Kişi 4** arasında etiketlenir. Mikrofon açıksa **Sen** etiketi ayrıca gösterilir. Numaralar yalnızca o oturum için geçerlidir. Duyum gerçek adları belirlemez. Normal dosya transkripsiyonu bu özelliği kullanmaz.

Core ML ilk kullanımda modeli hazırlarken biraz bekleyebilirsiniz. Ses alımı başladığında geçen süre sayacı ilerler. Ayrıştırıcı yüklenemezse bir uyarı görünür ve transkripsiyon Sistem etiketiyle sürer. Duyum konuşmacıyı güvenle ayıramadığında satırda **Sistem** etiketi kalabilir. Çok kısa yanıtlar, üst üste konuşma, dörtten fazla uzak konuşmacı ve hoparlör yankısı yanlış etiketlere yol açabilir. Aynı anda konuşanlardan baskın olan kişi tercih edilir. Konuşmacı değişiminin doğrulanması metne kısa bir gecikme ekler.

Kopyala, TXT ve SRT çıktılarında kişi etiketleri korunur. Geçmişe kaydetme açıksa yalnızca kesinleşmiş metin, etiketler, zamanlar ve oturum bilgileri kaydedilir. Ses veya kişisel ses profili dosyası oluşturulmaz. Duyum toplantı bitince Swift yardımcı sürecini kapatır.

## Dosya

**Ses dosyası → Dosya seç → Metne çevir** yolunu izleyin. WAV, M4A, MP3, FLAC, OGG ve desteklenen video dosyalarının ilk ses kanalı işlenir. Metni kopyalayabilir, zaman damgalı TXT veya SRT olarak dışa aktarabilirsiniz. Kaynak dosya değişmez.

## Veriler

Ses ve görüntü kaydı oluşturulmaz. Ses kısa süreli olarak bellekte işlenir. Tamamlanan transkriptler varsayılan olarak `~/Library/Application Support/Duyum/` altında düz metin içeren JSON dosyalarında tutulur. **Geçmiş** ekranında kaydı açıp **Sil** ile kaldırabilirsiniz. **Ayarlar** üzerinden otomatik kaydı o oturum için kapatabilirsiniz. Bu durumda yeni iş başlatmadan veya ekranı değiştirmeden önce sonucu dışa aktarın.

Uygulama MLX Whisper Large v3 Turbo modelini Hugging Face önbelleğinden okur. Bu Mac’te model hazırdır. Önbellekte yoksa Duyum modeli ilk kullanımda indirir. Transkripsiyon için ses herhangi bir sunucuya gönderilmez.

## Geliştirme

macOS 15 veya üstü, Apple Silicon, Xcode Command Line Tools, Python 3.12, uv ve Node.js 24 kullanıldı. Dosya okumak için Homebrew FFmpeg ve ffprobe gerekir. Hazır uygulama Python ile React arayüzünü içerir. Sortformer paketin içindedir. Whisper modeli ve FFmpeg ayrı kalır. Swift 6.2 veya daha yeni bir araç zinciri gerekir.

Komutları proje kökünde çalıştırın. Projenin içindeki `work` klasörü derleme alanıdır. Mevcut kurulumda geliştirme ortamı hazırdır. Kaynak koddan başlatmak için `cd ~/Desktop/Workspace/Duyum` ve ardından `.venv/bin/python app.py` çalıştırın. Yeni bir ortam kurmak için şu adımları kullanın.

```bash
mkdir -p work
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
(cd ui && npm ci && npm run build)
bash compile.sh
.venv/bin/python app.py
```

İlk derlemede SwiftPM, FluidAudio 0.18.8 kaynaklarını getirir. `prepare_model.py`, Sortformer modelinin sabitlenmiş sürümünü `work/models` dizinine indirir. Bunlar Git geçmişinde yer almaz.

### `bash package.sh` ile derleme ve güncelleme

`bash package.sh`, Duyum’u kaynak koddan derleyip **`/Applications/Duyum.app`** konumuna kurar. Duyum zaten kuruluysa aynı konumdaki uygulamayı günceller.

Önce Duyum’u **⌘Q** ile kapatın. Ardından Terminal’de şu komutları çalıştırın.

```bash
cd ~/Desktop/Workspace/Duyum
bash package.sh
```

Betik sırasıyla şu işlemleri yapar.

1. Uygulama simgesini oluşturur.
2. React, Mantine ve Tailwind CSS arayüzünü derler.
3. `bash compile.sh` ile ses yakalama ve konuşmacı ayrıştırma için Swift yardımcılarını derler. Sortformer modeli eksikse indirir.
4. PyInstaller ile Python kodunu, bağımlılıkları, arayüzü ve Sortformer modelini geçici bir klasörde paketler.
5. Duyum’u ve iki Swift yardımcısını aynı yerel sertifikayla imzalar ve imzaları doğrular.
6. Doğrulanan paketi tek işlemde Uygulamalar klasörüne yükler. Proje klasöründe ikinci bir `.app` kopyası bırakmaz.

Derleme veya imza doğrulaması başarısız olursa kurulu sürüm korunur. Güncelleme, `~/Library/Application Support/Duyum/` klasöründeki **transkripsiyon geçmişine** dokunmaz ve macOS izinlerini sıfırlamaz.

### İmzalama ve macOS izinleri

Bu Mac’te **Duyum Local Code Signing** kimliği giriş anahtar zincirinde hazırdır. Yeni bir Mac’te ilk paketlemeden önce bir kez `bash setup-signing.sh` çalıştırın. Betik on yıllık yerel bir kod imzalama sertifikası oluşturur. Özel anahtar dışa aktarılamaz. Anahtarı silmeyin. Derleme kimliği bulamazsa veya kurulu sertifikayla eşleşmezse durur.

macOS’un güncellemeleri tanıması için Duyum’un imzalama kuralı sabit uygulama kimliğini (`local.duyum.transcript`) ve sertifikayı birlikte doğrular. Eski sürümden geçişte ilk canlı kullanım için **Ekran ve Sistem Sesi Kaydı** iznini, kendi sesinizi de seçtiyseniz **Mikrofon** iznini tekrar vermeniz gerekebilir. Eski izin açık göründüğü hâlde erişim reddedilirse ilgili listeden Duyum’u kaldırıp Uygulamalar klasöründeki sürümü ekleyin ve yeniden açın. Canlı kullanımda paketli uygulamayı açın.

### Proje yapısı

- `Capture.swift` ScreenCaptureKit ile sistem sesi ve isteğe bağlı mikrofonu alır. Görüntü çıkışı eklenmez. Her kaynağı 16 kHz mono PCM’e dönüştürür.
- `speakers.py` sistem sesini kısa parçalar halinde Swift yardımcısına aktarır ve konuşmacı değişimlerini Whisper’a iletir. Mikrofon bu modelden geçmez.
- `Speakers/` [FluidAudio](https://github.com/FluidInference/FluidAudio/tree/v0.18.8) ve [Sortformer v2.1](https://huggingface.co/FluidInference/diar-streaming-sortformer-coreml) kullanır. Core ML için CPU ve Neural Engine seçilmiştir. Ana programla iletişim bellek içi borulardan yapılır.
- `engine.py` FFmpeg, Silero VAD ve MLX Whisper ile ses parçalarını işler.
- `app.py` PyWebView köprüsünü, geçmişi ve dışa aktarmayı yönetir.
- `ui/src` React, Mantine UI ve Tailwind CSS arayüzünü içerir.
- `vad.onnx` WhisperLiveKit ile sağlanan Silero VAD 16 kHz modelidir. [Silero VAD](https://github.com/snakers4/silero-vad) · [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) · [Whisper Large v3 Turbo](https://huggingface.co/mlx-community/whisper-large-v3-turbo)

## Kontroller

Aşağıdaki testler sistem sesi veya mikrofon izni gerektirmez. Son iki test Samantha ve Daniel seslerini doğrudan belleğe üretir. Testler ses kaydı oluşturmaz.

```bash
export PYTHONPATH=.
.venv/bin/python tests/check.py
.venv/bin/python tests/test_speakers.py
.venv/bin/python tests/test_install_macos.py
swiftc -module-cache-path "$(cd work && pwd -P)/SwiftModules" tests/Voice.swift -o work/Voice
.venv/bin/python tests/test_stream_model.py
.venv/bin/python tests/test_integration.py /Applications/Duyum.app
```

Kurulum ve entegrasyon testleri için önce paketi derleyin. Kurulum testi, uygulamanın ve yardımcıların imzalarını salt okunur olarak doğrular. Test, uygulama paketinin içindeki Swift yardımcısını ve modeli kullanır. Kaynaktan denemek için son komuttaki uygulama yolunu çıkarın.
