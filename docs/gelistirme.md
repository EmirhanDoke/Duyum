# Duyum geliştirici rehberi

[← Duyum](../README.md) · [Kurulum ve güncelleme](#kurulum-ve-güncelleme) · [Derleme](#derleme) · [Testler](#testler) · [Sürüm yayımlama](#sürüm-yayımlama)

Bu sayfada macOS derlemesi anlatılır. Windows x64 için [Windows geliştirme ve kurulum rehberine](windows.md) bakın.

## Kurulum ve güncelleme

Kurulum hedefi `/Applications/Duyum.app` klasörüdür. Apple Silicon üzerinde yerel bir arm64 Terminal oturumu açın. macOS 15 veya üzeri, ilk derleme için internet ve `/Applications` klasörüne yazma yetkisi gerekir. Kurulumdan önce Duyum’u ⌘Q ile kapatın. Betikleri kendi hesabınızla çalıştırın, `sudo` kullanmayın.

| Araç | Gereksinim |
| --- | --- |
| Xcode Command Line Tools | Swift 6.2 veya üzeri. Araçlar eksikse `xcode-select --install` çalıştırın ve kurulumu bekleyin. |
| Rust ve Cargo | TinyASR çalışma zamanını derlemek için güncel kararlı sürüm |
| uv | Apple Silicon için Python 3.12 ve proje içindeki `.venv` ortamı |
| Node.js ve npm | Node.js 24 önerilir. 20.x serisinde en az 20.19, 22.x serisinde en az 22.12 gerekir. |

Depoyu [GitHub’dan](https://github.com/EmirhanDoke/Duyum) klonlayın veya ZIP arşivini açın. Proje kökünde `bash install.sh` çalıştırın. Betik eksik araçları denetler. Homebrew kuruluysa eksik `uv`, Rust veya Node.js için yükleme onayı ister. Homebrew kullanmıyorsanız eksikleri kendiniz kurduktan sonra betiği yeniden çalıştırın.

| Menü | Doğrudan komut | Sonuç |
| --- | --- | --- |
| **1** veya **Enter** | `bash install.sh --standard` | Ad-hoc imzalı uygulama kurar. İmzalama için Anahtar Zinciri’ne erişmez. |
| **2** | `bash install.sh --persistent` | Bu Mac’e ait kalıcı imzayla kurar. macOS onay isteyebilir. |

Menüde **0** ile iptal edebilirsiniz. `bash install.sh --help` seçenekleri gösterip çıkar.

### Mevcut kurulumu güncelleme

Git ile kurulmuş bir kopyada proje kökünden çalıştırın.

```bash
git pull --ff-only
bash install.sh
```

ZIP kullanıyorsanız yeni arşivi açıp içindeki `install.sh` betiğini çalıştırın. Aynı imzalama seçeneğini kullanın. Betik mevcut uygulamayı günceller. Geçmiş ve tercihler uygulamanın dışında kalır.

- **Standart imza** ile güncellemeden sonra macOS izinleri yeniden isteyebilir. Kalıcı imzaya geçmek için **2**’yi seçin. Geçişte de izinleri yenilemeniz gerekebilir.
- **Kalıcı imza** için [setup-signing.sh](../setup-signing.sh), ilk kurulumda giriş Anahtar Zinciri’nde on yıl geçerli `Duyum Local Code Signing` sertifikasını ve dışa aktarılamayan özel anahtarı oluşturur. İmzalama kuralı, sertifikayı ve `local.duyum.transcript` kimliğini birlikte doğrular. Sonraki derlemeler için bu kimliği koruyun.
- `install.sh`, sertifikalı uygulamanın üzerine standart sürümü kurmaz. Kalıcı imza için gerekli kimlik bulunamaz veya eşleşmezse kurulu sürümü değiştirmeden durur. GitHub’daki hazır paket farklı bir imza kullanır.

## Derleme

### Uygulamayı kaynak koddan çalıştırma

Aşağıdaki komutlar geliştirme ortamını hazırlar ve uygulamayı proje klasöründen açar. Uygulamalar klasöründeki kopyayı değiştirmez.

```bash
mkdir -p work
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-macos.lock
(cd ui && npm ci && npm run build)
bash compile.sh
.venv/bin/python app.py
```

[compile.sh](../compile.sh), Swift yardımcılarını ve Rust kütüphanesini derler. İlk çalıştırmada [build-tinyasr.sh](../build-tinyasr.sh) yalnızca sabitlenmiş TinyASR kaynaklarını alır. SwiftPM, FluidAudio 0.18.8’i getirir. [prepare_model.py](../platforms/macos/prepare_model.py), eksikse Sortformer v2.1’i `work/models` altına indirir.

Silero VAD ve Sortformer uygulamaya dahildir. Whisper ve TinyASR tanıma modellerini Ayarlar’dan veya ilk kullanımda indirirsiniz. Geliştirme ortamında `mlx-whisper` bağımlılığı olarak bulunan PyTorch, [Duyum.spec](../platforms/macos/Duyum.spec) ile uygulama paketinin dışında tutulur.

### Kalıcı imzayla yeniden derleme

Geliştirme ortamı ve yerel imza hazırsa Duyum’u kapatıp şu komutu çalıştırın.

```bash
bash package.sh
```

[package.sh](../package.sh) simgeyi ve React arayüzünü oluşturur, `compile.sh` ile yerel bileşenleri derler. PyInstaller uygulamayı geçici bir klasörde oluşturur. [install_macos.py](../install_macos.py) uygulamayı ve iki Swift yardımcısını aynı yerel sertifikayla imzalar, imzaları doğrular ve `/Applications/Duyum.app` kopyasını tek işlemde değiştirir.

Derleme veya imza doğrulaması başarısız olursa kurulu sürüm korunur. Betik izinleri sıfırlamaz ve proje klasöründe ikinci bir uygulama bırakmaz. Standart kurulumda yeniden derlemek için `bash install.sh --standard` kullanın.

### Kurulum paketi oluşturma

```bash
bash build-pkg.sh
```

[build-pkg.sh](../build-pkg.sh) mevcut `/Applications/Duyum.app` kopyasını `work/dist/Duyum-<sürüm>.pkg` olarak paketler. Kaynakları yeniden derlemez, kurulu uygulamayı değiştirmez. Başka bir kopyayı paketlemek için `bash build-pkg.sh "/klasör/Duyum.app"` çalıştırın.

Uygulamanın imzası korunur. Kurulum paketinin kendi imzası ve Apple noter onayı yoktur. Paylaşmadan önce güncel kaynakları derleyin. Finder’da **Paket İçeriğini Göster → Contents → Resources** altında `LICENSE`, `THIRD_PARTY_NOTICES.md` ve `licenses/` dosyalarının yer aldığını kontrol edin.

## Canlı ses akışı

| Aşama | Uygulama |
| --- | --- |
| Ses girişi | [Capture.swift](../platforms/macos/Capture.swift) sistem sesini ve isteğe bağlı mikrofonu ScreenCaptureKit ile alır. Görüntü çıkışı eklemez. Yalnızca mikrofon seçildiğinde AVCaptureSession kullanır ve sistem sesi izni istemez. [FileAudio.swift](../platforms/macos/FileAudio.swift) ses dosyalarında AVAudioFile, videoların ilk ses parçasında AVAssetReader kullanır. AVAudioConverter sesi 16 kHz mono Float32 PCM’e dönüştürür. |
| Konuşmacılar | [speakers.py](../core/speakers.py) sistem sesini veya dosyadan çözülen sesi bellek içi borularla [Swift yardımcısına](../platforms/macos/Speakers/) aktarır. FluidAudio ve Sortformer v2.1, Core ML üzerinden CPU ve Neural Engine kullanır. Mikrofon ayrı işlenir. Dosyalarda yalnızca kesinleşen bölümler seçili motora iletilir. Oturum bitince yardımcı kapanır. |
| Konuşma algılama | [engine.py](../core/engine.py), Silero VAD ile konuşma sınırlarını bulur. Standart ve Optimize modları aynı bitiş kurallarını kullanır. |
| Metne çevirme | [engine.py](../core/engine.py) seçilen motoru başlatır. [whisper_mlx.py](../platforms/macos/whisper_mlx.py) macOS için MLX Whisper’ı yönetir. [tiny_asr.py](../core/tiny_asr.py) dil paketlerinin bütünlüğünü denetler ve TinyASR için kaynak başına ayrı akış tutar. |
| Arayüz | [app.py](../app.py) PyWebView köprüsünü, geçmişi ve dışa aktarmayı yönetir. [React, Mantine ve Tailwind CSS arayüzü](../ui/src/) yeni satırları ve geçici taslakları mevcut metne ekler. |

**Optimize modda** ses analizi ve tanıma paralel çalışır. Yoğunlukta yalnızca en yeni taslak bekler ve kesinleşen bölümler önce işlenir. Whisper uzun konuşmalarda son 6 saniyeyi önceki taslakla ortak kelimeler üzerinden birleştirir. Eşleşme belirsizse mevcut taslak görünür kalır ve sonraki istekte bölümün tamamı yeniden işlenir. TinyASR taslaklara yalnızca yeni sesi ekler. İki motor da metni kesinleştirirken konuşma bölümünün tamamını kullanır.

**Bellek göstergesi** ana süreci ve doğrudan başlattığı yardımcıları yaklaşık 2,5 saniyede bir ölçer. Ayrı WebKit servisleri ölçüme girmez. MLX’in 512 MiB sınırı yalnızca yeniden kullanılabilir boş tamponlar içindir. Oturum sonunda boş önbellek temizlenir. Whisper modeli sonraki oturum için bellekte kalır ve TinyASR’a geçildiğinde serbest bırakılır. TinyASR modeli her oturumun sonunda bellekten çıkar.

## Testler

Önce [geliştirme ortamını hazırlayın](#uygulamayı-kaynak-koddan-çalıştırma). Testler mikrofon veya sistem sesi izni istemez. Dosya testi geçici klasöründe yapay ses oluşturur ve ardından klasörü siler.

```bash
export PYTHONPATH=.
.venv/bin/python tests/check.py
.venv/bin/python tests/test_asr.py
.venv/bin/python tests/test_live_modes.py
node --test tests/transcript.test.mjs
.venv/bin/python tests/test_file_audio.py
.venv/bin/python tests/test_speakers.py
```

Kalıcı imzayla kurulmuş uygulamanın ve yardımcılarının imzalarını doğrulamak için `.venv/bin/python tests/test_install_macos.py` çalıştırın.

Aşağıdaki testler macOS’un Samantha ve Daniel seslerini bellekte üretir. Entegrasyon testi iki canlı modu, konuşmacı etiketlerini ve geçmişi sınar. Paket içindeki Swift yardımcısı ve Sortformer modeli yerine kaynak dizinindekileri kullanmak için son komuttan uygulama yolunu çıkarın.

```bash
export PYTHONPATH=.
swiftc -module-cache-path "$(cd work && pwd -P)/SwiftModules" tests/Voice.swift -o work/Voice
.venv/bin/python tests/test_stream_model.py
.venv/bin/python tests/test_integration.py /Applications/Duyum.app
```

Hız, bellek ve kelime hata oranını kendi kaydınızla ölçmek için [Türkçe model karşılaştırmasına](turkce-model-karsilastirmasi.md) bakın.

## Sürüm yayımlama

[Duyum Release](../.github/workflows/release.yml) iş akışı yalnızca GitHub’a yeni bir `vX.Y.Z` etiketi gönderildiğinde çalışır. Her bölüm, gereksiz baştaki sıfırlar olmadan yazılmış bir tam sayı olmalıdır. Dal gönderimleri ve `v1.7.0-beta.1` gibi etiketler yayın başlatmaz.

1. GitHub Actions’ın etkin olduğunu ve yayın işinin depoya yazabildiğini kontrol edin.
2. `main` dalında yayımlanacak commit’i doğrulayın. Aşağıdaki örnekte yeni ve kullanılmamış bir sürüm numarası seçin.

   ```bash
   git switch main
   git log -1 --oneline
   surum=v1.7.1
   git tag -a "$surum" -m "Duyum $surum"
   git push --atomic origin main "refs/tags/$surum"
   ```

3. [Actions üzerinden](https://github.com/EmirhanDoke/Duyum/actions/workflows/release.yml) derlemeyi izleyin. Başarıyla tamamlanınca [Releases](https://github.com/EmirhanDoke/Duyum/releases) altında sürüm notları, `Duyum-<sürüm>-macOS-arm64.pkg`, `Duyum-<sürüm>-Windows-x64-Setup.exe` ve iki paketin `.sha256` dosyaları yayımlanır.

Yerel derlemeler varsayılan sürümü [VERSION](../VERSION) dosyasından alır. GitHub Actions sürümü etiketten alır ve macOS için dahili derleme numarasını iş akışının çalıştırma numarasına 9 ekleyerek belirler.

macOS derlemesi Apple Silicon macOS ortamında Python 3.12, Node.js 24, Swift ve Rust kullanır. Kilitli bağımlılıkları yükler, geçici klasörde ad-hoc imzalı uygulamayı derler ve testleri çalıştırır. Paketi açıp sürümü, imzayı, model dosyasını ve lisans bildirimlerini doğrular.

[Windows iş akışı](../.github/workflows/windows.yml) aynı etiketten Windows x64 kurulumunu paralel olarak üretir. Kurulum, güncelleme, arayüz, transkripsiyon ve kaldırma testlerinden sonra kurulum dosyasını ve SHA-256 özetini yayın işine aktarır.

Yalnızca yayın işi depoya yazabilir. Yayından önce iki paketin SHA-256 değerlerini, aynı commit’ten derlendiklerini ve etiketin hâlâ bu commit’i gösterdiğini doğrular. GitHub’ın sağladığı `GITHUB_TOKEN` yeterlidir. Yerel imza anahtarını veya kişisel erişim belirtecini paylaşmanız gerekmez.

Derleme veya testler başarısız olursa yayın durur. Geçici bir sorun için aynı iş akışını yeniden çalıştırın. Kod değiştiyse yeni bir sürüm etiketi kullanın.
