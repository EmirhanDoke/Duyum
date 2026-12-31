# Duyum

Duyum, Apple Silicon işlemcili Mac’lerde toplantıları ve ses dosyalarını yerel olarak yazıya çevirir. Arayüzü Türkçe veya İngilizce kullanabilirsiniz. Konuşmayı metne çevirmek için MLX Whisper veya TinyASR seçebilirsiniz. FluidAudio ve Sortformer v2.1, Core ML ile sistem sesindeki dört konuşmacıyı ayırabilir. Mikrofon ayrı işlenir. Duyum canlı sesi diske yazmaz.

## Ekran görüntüleri

Duyum, her satırın başında konuşmanın başladığı zamanı gösterir. **Kişileri ayır** açıkken toplantıdaki konuşmacılar numaralandırılır ve mikrofon kanalı **Sen** etiketiyle görünür.

![Açık temada Türkçe canlı toplantı, Kişi 1 ve Sen etiketli konuşmalar ve zaman damgaları](docs/screenshots/live-tr.png)

| İngilizce arayüzde canlı toplantı | Ses dosyasını yazıya çevirme ve dışa aktarma |
| :---: | :---: |
| [![Karanlık temada Speaker 1, Speaker 2 ve You etiketli İngilizce transkript](docs/screenshots/live-en.png)](docs/screenshots/live-en.png) | [![Hafif karanlık temada ses dosyası transkripti ve PDF, RTF, TXT, SRT seçenekleri](docs/screenshots/audio-file.png)](docs/screenshots/audio-file.png) |

Ekran görüntüleri doğrudan Duyum’dan alındı. Uygulama, örnek transkriptleri yapay seslerle okunan metinlerden üretti.

## Lisans

Duyum’un kaynak kodu ve arayüzü [MIT lisansı](LICENSE) ile yayımlanır. Modeller ve diğer bağımlılıklar kendi lisanslarına tabidir. Kaynaklar, atıflar ve lisans metinleri [üçüncü taraf bildirimlerinde](THIRD_PARTY_NOTICES.md) yer alır.

| Model | Nasıl sağlanır? |
| --- | --- |
| Silero VAD 6.0 | `vad.onnx` olarak depoda ve uygulamada bulunur. [Silero Team’in MIT bildirimi](licenses/Silero-VAD.txt) dosyayla birlikte dağıtılır. |
| Sortformer v2.1 | Derlemede indirilir ve uygulamaya eklenir. Fluid Inference’ın Core ML dönüşümü [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ile yayımlanmıştır. [NVIDIA lisansı](licenses/NVIDIA-Open-Model-License.txt) ve [atıf bildirimi](licenses/Notice.txt) pakete dahildir. |
| MLX Whisper Large v3 Turbo | Ayarlar’dan veya ilk kullanımda indirilen çok dilli model (yaklaşık 1,61 GB). |
| [TinyASR](https://huggingface.co/TelegramMessenger/TinyASR) | Seçili konuşma dilinin paketi ve yardımcı Silero VAD dosyası indirilir. İlk Türkçe indirmesi yaklaşık 33,3 MB’tır. |

## Kurulum

Duyum için Apple Silicon işlemcili bir Mac ve macOS 15 veya üzeri gerekir.

### .pkg ile kurulum

[GitHub Releases](https://github.com/EmirhanDoke/Duyum/releases) sayfasında istediğiniz sürümün **Assets** bölümünden `Duyum-<sürüm>.pkg` dosyasını indirin. GitHub Actions ile üretilen uygulama ad-hoc imzalıdır. Kurulum paketi imzasızdır ve Apple noter onayı yoktur. macOS açarken uyarı gösterebilir.

İndirmeyi doğrulamak isterseniz aynı sürümün `.pkg.sha256` dosyasını da aynı klasöre indirin. Terminal’de o klasörde sürüm numarasını uyarlayarak `shasum -a 256 -c Duyum-1.5.2.pkg.sha256` çalıştırın. Sonuç `OK` olmalıdır.

`Duyum-<sürüm>.pkg` dosyasına çift tıklayın ve macOS Yükleyici’deki adımları izleyin. Duyum, Uygulamalar klasörüne kurulur. Bu yöntemde `install.sh` çalıştırmanız gerekmez.

Canlı toplantılar ve dosya transkripsiyonu için ek bir ses aracı kurmanız gerekmez. Duyum, macOS’un yerleşik ses araçlarını kullanır.

### Kaynak koddan kurulum

İlk derleme için internet bağlantısı, güncel kararlı Rust (Cargo dahil) ve Swift 6.2 veya üzeri gerekir. Hazır .pkg kullanıcılarının Rust kurması gerekmez. Xcode Command Line Tools yüklü değilse Terminal’de `xcode-select --install` çalıştırıp kurulumun tamamlanmasını bekleyin.

Depoyu klonlayın veya ZIP olarak indirip açın. Terminal’de `install.sh` dosyasının bulunduğu klasöre geçin. Duyum açıksa **⌘Q** ile kapatın ve kendi hesabınızla, `sudo` kullanmadan çalıştırın.

```bash
bash install.sh
```

Kaynak koddan yerel kurulum sırasında `.pkg` dosyası oluşturulmaz. Bu dosyayı ayrıca üretmek için `bash build-pkg.sh` çalıştırın.

### Kaynak koddan kurulum seçenekleri

| Menü | İmzalama | Güncelleme sırasında |
| --- | --- | --- |
| **1 · Standart kurulum** (varsayılan) | Ad-hoc imza kullanır. İmzalama için Anahtar Zinciri’ne erişmez. | macOS ekran, sistem sesi ve mikrofon izinlerini yeniden isteyebilir. |
| **2 · Kalıcı imzalama** | İlk kurulumda giriş Anahtar Zinciri’nize yerel bir sertifika ve özel anahtar ekler. macOS onay isteyebilir. | Aynı imzalama kimliğini kullanır. Bu, macOS’un önceki izinleri tanımasına yardımcı olur. |

**Enter** tuşu standart kurulumu seçer. İptal etmek için **0** girin. Menüyü atlamak için `bash install.sh --standard` veya `bash install.sh --persistent` kullanabilirsiniz. `bash install.sh --help` seçenekleri kurulum yapmadan gösterir.

Betik `uv`, Rust, Node.js ve npm kurulumlarını kontrol eder. Eksik araçlar varsa ve Homebrew kuruluysa bunları yüklemek için onay ister. Homebrew kullanmıyorsanız eksik araçları kurup betiği yeniden çalıştırın. Node.js 24 önerilir.

Her iki seçenek de proje içinde Python 3.12 için bir `.venv` ortamı hazırlar, bağımlılıkları kurar ve uygulamayı derleyip imzasını doğrular. Hesabınızın **`/Applications`** klasörüne yazma yetkisi olmalıdır. Kurulum tamamlandığında Uygulamalar klasöründeki **Duyum.app** dosyasını açın.

### Kaynak koddan güncelleme ve imzalama seçeneğini değiştirme

Duyum’u **⌘Q** ile kapatın. Depoyu Git ile klonladıysanız proje klasöründe şu komutları çalıştırın.

```bash
git pull --ff-only
bash install.sh
```

ZIP ile kurduysanız güncel arşivi açıp yeni klasörde `bash install.sh` çalıştırın. Güncellemede ilk kurulumdaki seçeneği kullanın. Betik aynı `/Applications/Duyum.app` paketini günceller. Geçmiş ve tema tercihiniz korunur.

- **Standarttan kalıcı imzalamaya geçmek** için **2** seçin. Geçişte macOS izinlerini yeniden vermeniz gerekebilir.
- **Kalıcı imzalama kullanıyorsanız** her güncellemede **2** seçin. Betik sertifikalı sürümün üzerine standart sürüm kurmaz. Mevcut kimlik bulunamazsa veya eşleşmezse kurulu uygulamayı değiştirmeden durur.

## Başlarken

Kurulumdan sonra Duyum’u açmak için Terminal veya tarayıcı gerekmez. Kaynak koddan kurulumda her iki imzalama seçeneği de yerel imza kullanır. Paket için Apple noter onayı alınmamıştır.

Uygulama **Canlı toplantı** ekranında, sol menü kapalıyken açılır. Sol üstteki panel simgesiyle menüyü açıp kapatabilirsiniz. **Ses dosyası**, **Geçmiş**, **Nasıl kullanılır?** ve **Ayarlar** bu menüdedir. Sol menünün en altında kurulu sürüm numarası görünür.

Pencereyi 435 × 315 boyutuna kadar küçültebilirsiniz. Dar pencerelerde dil ve ses kaynağı ikinci sıraya geçer.

- **Arayüz dili** varsayılan olarak Türkçedir. İngilizceye geçmek için **Ayarlar → Arayüz dili → English**, Türkçeye dönmek için **Settings → Interface language → Türkçe** seçin. Seçim hemen uygulanır ve sonraki açılışta korunur. Konuşma dili ve transkript metni değişmez. Kopyalanan veya dışa aktarılan metindeki konuşmacı etiketleri arayüz dilini izler.
- **Tema** seçmek için sol alttaki simgeyi veya **Ayarlar → Görünüm** bölümünü kullanın. Açık, Hafif karanlık ve Karanlık seçeneklerinden son seçiminiz bir sonraki açılışta korunur.
- **Bellek** göstergesi Duyum’un ve doğrudan başlattığı yardımcı süreçlerin macOS tarafından ölçülen toplam bellek kullanımını yaklaşık 2,5 saniyede bir günceller. Ayrı WebKit servislerini kapsamaz. MLX’in yeniden kullanmak üzere tuttuğu boş bellek için 512 MiB önbellek sınırı uygulanır. Toplam kullanım modelin ağırlıklarını ve işlem sırasında gereken belleği de içerir. Oturum bitince boş önbellek temizlenir. Whisper modeli sonraki oturum için bellekte kalır. TinyASR’a geçildiğinde Whisper ağırlıkları serbest bırakılır. TinyASR oturum sonunda modelini bellekten çıkarır.
- **Geçmiş → Klasörü aç** düğmesi, transkriptlerin kaydedildiği `~/Library/Application Support/Duyum/` klasörünü Finder’da açar.

## Konuşma tanıma motoru

**Ayarlar → Konuşma tanıma motoru** bölümünde **MLX Whisper** veya **TinyASR** seçin. Seçiminiz bu Mac’te saklanır ve hem canlı toplantılarda hem ses dosyalarında kullanılır. Motoru değiştirmeden önce devam eden oturumun veya indirmenin bitmesini bekleyin.

- **MLX Whisper** varsayılan motordur. Large v3 Turbo tüm desteklenen dilleri tek modelde içerir. Konuşma dilini otomatik algılayabilir.
- **TinyASR** daha düşük bellek tüketimi için dil paketleri kullanır. Konuşma dilini seçin. Otomatik algılamadan TinyASR’a geçerseniz başlangıç dili Türkçe olur. Aynı dil paketini paylaşan diller için tekrar indirme yapılmaz.

İki motorun tanıma ağırlıkları kuruluma dahil edilmez. Seçilen model eksikse Ayarlar’da gereken indirme boyutu ve **İndir** düğmesi görünür. **Başlat** veya **Metne çevir** ile de otomatik indirme yapılır. İlk indirme tamamlanana kadar canlı ses alınmaz. Toplantı öncesinde modeli indirirseniz çevrimdışı başlayabilirsiniz.

[Türkçe karşılaştırmasında](docs/turkce-model-karsilastirmasi.md) 5 dakika 33 saniyelik aynı dosyayı TinyASR 3,00 saniyede, Whisper 13,33 saniyede çevirdi. Bu örnekte Whisper daha az kelime hatası yaptı.

## Toplantı

1. Katılımcıların iznini alın. Zoom veya Google Meet’i açın.
2. **Canlı toplantı** ekranında konuşma dilini seçin. Varsayılan dil Türkçe. **Sistem sesi** Mac’ten çalınan tüm sesleri kapsar. Diğer uygulamaların bildirimlerini ve müziği kapatın.
3. Kendi sesinizi de istiyorsanız **Sistem + mikrofon** seçeneğini kullanın. Kulaklık yankıyı azaltır. Zoom veya Meet’te sessize almak Duyum’un mikrofonunu kapatmaz.
4. **Başlat** düğmesine basın. İlk kullanımda macOS izin ister. Gerekirse Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünde Duyum’a izin verin. Mikrofon açıksa Mikrofon bölümünü de kontrol edin. Uygulamayı yeniden açmanız gerekebilir.
5. Geçen süre sayacının başlamasını bekleyin. Konuşma devam ederken taslaklar güncellenir, duraklamada kesinleşir. **Durdur** düğmesine basın ve tamamlanmasını bekleyin. Metin alanının sağ altındaki **Kopyala** ve **Dışa aktar** düğmeleri kesinleşmiş satırları kullanır.

### Canlı transkripsiyon modu

Sol menüden **Ayarlar → Canlı transkripsiyon modu** bölümünü açın. Modu değiştirmek için önce devam eden oturumu durdurun. Seçiminiz bu Mac’te saklanır. Dosya transkripsiyonu bu ayardan etkilenmez.

- **Standart** varsayılan moddur. Ses analizi ve metne çevirme sırayla çalışır. Konuşma sürerken yaklaşık 2,1 saniyede bir taslak istenir.
- **Optimize** modunda seçili motor metin üretirken yeni sesin konuşma algılaması ve açıksa kişi ayrımı devam eder. Konuşma sürerken yaklaşık 1 saniyede bir taslak istenir. 160 ms sessizlikten sonra yeni taslak isteği durur ve konuşma devam edince yeniden başlar. Yoğunlukta son taslak tutulur ve kesinleşecek bölümlere öncelik verilir. Daha sık model çalıştırmak güç tüketimini artırabilir.

Optimize modda MLX Whisper, uzun konuşmaların taslağını güncellerken son 6 saniyeyi önceki taslakla örtüşen kelimelerden birleştirir. Güvenilir bir eşleşme bulamazsa mevcut taslak ekranda kalır ve sonraki güncellemede konuşma bölümünün tamamı yeniden işlenir. TinyASR taslaklarda yalnızca yeni sesi işler. İki motor da metni kesinleştirirken konuşma bölümünün tamamını kullanır.

Bu süreler taslakların hazırlanma aralığıdır. İlk metnin ekranda görünmesi Mac’in yüküne, konuşmacı ayrımına ve modelin işlem süresine de bağlıdır. İki mod da seçtiğiniz tanıma motorunu ve aynı konuşma bitiş kurallarını kullanır.

### Kişileri ayır

**Kişileri ayır** her açılışta canlı toplantılar için açıktır. İsterseniz Başlat’a basmadan önce bu seçeneği kapatabilirsiniz. Sistem sesindeki konuşmacılar **Kişi 1** ile **Kişi 4** arasında etiketlenir. Mikrofon açıksa **Sen** etiketi ayrıca gösterilir. Numaralar yalnızca o oturum için geçerlidir. Duyum gerçek adları belirlemez. Normal dosya transkripsiyonu bu özelliği kullanmaz.

Core ML ilk kullanımda modeli hazırlarken biraz bekleyebilirsiniz. Ses alımı başladığında geçen süre sayacı ilerler. Ayrıştırıcı yüklenemezse bir uyarı görünür ve transkripsiyon Sistem etiketiyle sürer. Duyum konuşmacıyı güvenle ayıramadığında satırda **Sistem** etiketi kalabilir. Çok kısa yanıtlar, üst üste konuşma, dörtten fazla uzak konuşmacı ve hoparlör yankısı yanlış etiketlere yol açabilir. Aynı anda konuşanlardan baskın olan kişi tercih edilir. Konuşmacı değişiminin doğrulanması metne kısa bir gecikme ekler.

Metni kopyaladığınızda veya dışa aktardığınızda kişi etiketleri korunur. Geçmişe kaydetme açıksa yalnızca kesinleşmiş metin, etiketler, zamanlar ve oturum bilgileri kaydedilir. Ses veya kişisel ses profili dosyası oluşturulmaz. Duyum toplantı bitince Swift yardımcı sürecini kapatır.

## Dosya

**Ses dosyası → Dosya seç → Metne çevir** yolunu izleyin. WAV, M4A, MP3 ve FLAC ses dosyalarını seçebilirsiniz. MP4 ve MOV gibi videolarda ilk ses parçası işlenir. Biçim ve kodek desteği macOS sürümüne bağlıdır. Özellikle OGG, WebM ve MKV dosyaları açılamayabilir. Böyle bir durumda dosyayı WAV veya M4A olarak dışa aktarıp yeniden deneyin. Kaynak dosya değişmez.

## Dışa aktarma

Canlı toplantıda, ses dosyası ekranında veya **Geçmiş** üzerinden açtığınız bir transkriptte sağ alttaki **Dışa aktar** menüsünü kullanın. Canlı oturum sürerken yalnızca kesinleşmiş satırlar aktarılır.

| Biçim | İçerik |
| --- | --- |
| **PDF** | Yazdırmak veya paylaşmak için sayfa numaralı A4 belge |
| **Zengin metin (RTF)** | TextEdit veya Word ile düzenlenebilen biçimlendirilmiş metin |
| **TXT** | Zaman damgalı düz metin |
| **SRT** | Başlangıç ve bitiş zamanlarını içeren altyazı |

PDF ve RTF belgelerinde metin 11 puntodur. Konuşmalar arasında boşluk bırakılır. Zaman damgaları gri, konuşmacı etiketleri kalın ve her kişi için farklı renktedir.

## Veriler

Ses ve görüntü kaydı oluşturulmaz. Ses kısa süreli olarak bellekte işlenir. Tamamlanan transkriptler varsayılan olarak `~/Library/Application Support/Duyum/` altında düz metin içeren JSON dosyalarında tutulur. **Geçmiş** ekranında kaydı açıp **Sil** ile kaldırabilirsiniz. **Ayarlar** üzerinden otomatik kaydı o oturum için kapatabilirsiniz. Bu durumda yeni iş başlatmadan veya ekranı değiştirmeden önce sonucu dışa aktarın.

Duyum, seçilen modelin dosyalarını Hugging Face önbelleğinden okur. Varsayılan konum `~/.cache/huggingface/hub/` dizinidir. Transkripsiyon için ses herhangi bir sunucuya gönderilmez.

## Geliştirme

Uygulamayı kaynak koddan çalıştırmak için proje kökünde aşağıdaki komutları kullanın. Derleme dosyaları `work` klasöründe tutulur. Paket Python’u, React arayüzünü ve Sortformer modelini içerir. TinyASR çalışma zamanı Rust ile derlenir. Konuşma tanıma modelleri ilk kullanımda veya Ayarlar’dan indirilir.

```bash
mkdir -p work
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
(cd ui && npm ci && npm run build)
bash compile.sh
.venv/bin/python app.py
```

İlk derlemede `build-tinyasr.sh` TinyASR’ın sabitlenmiş kaynak kodunu dil paketlerini almadan indirip derler. SwiftPM, FluidAudio 0.18.8 kaynaklarını getirir. `prepare_model.py`, Sortformer modelinin sabitlenmiş sürümünü `work/models` dizinine indirir. Bunlar Git geçmişinde yer almaz.

### Kalıcı imzayla yeniden derleme

`bash package.sh` mevcut geliştirme ortamını ve Anahtar Zinciri’ndeki Duyum kimliğini kullanır. **Standart kurulum** için `bash install.sh --standard` kullanın.

Kalıcı imzalama ile kurulum yaptıysanız Duyum’u **⌘Q** ile kapatıp proje kökünde çalıştırın.

```bash
bash package.sh
```

Betik sırasıyla şu işlemleri yapar.

1. Uygulama simgesini oluşturur.
2. React, Mantine ve Tailwind CSS arayüzünü derler.
3. `bash compile.sh` ile TinyASR kütüphanesi, ses yakalama ve konuşmacı ayrıştırma için Swift yardımcılarını derler. Sortformer modeli eksikse indirir.
4. PyInstaller ile Python kodunu, bağımlılıkları, arayüzü ve Sortformer modelini geçici bir klasörde paketler.
5. Duyum’u ve iki Swift yardımcısını aynı yerel sertifikayla imzalar ve imzaları doğrular.
6. Doğrulanan paketi tek işlemde Uygulamalar klasörüne yükler. Proje klasöründe ikinci bir `.app` kopyası bırakmaz.

Derleme veya imza doğrulaması başarısız olursa kurulu sürüm korunur. Güncelleme, `~/Library/Application Support/Duyum/` klasöründeki **transkripsiyon geçmişine** dokunmaz ve macOS izinlerini sıfırlamaz.

### GitHub Actions ile sürüm yayımlama

[Release iş akışı](.github/workflows/release.yml), GitHub’a yeni bir `vX.Y.Z` etiketi gönderildiğinde çalışır. Örneğin `v1.5.2` etiketi uygulama sürümünü `1.5.2` olarak ayarlar. Yerel derlemeler varsayılan sürümü `VERSION` dosyasından alır. GitHub Actions bu değeri etiketle değiştirir. Her bölüm başında gereksiz sıfır olmayan bir tam sayı olmalıdır. Normal dal gönderimleri ve `v1.5.2-beta.1` gibi ön sürüm etiketleri yayın başlatmaz.

1. Depoda GitHub Actions’ın etkin olduğundan ve iş akışlarının sürüm yayımlamasına izin verildiğinden emin olun. Etiketleyeceğiniz commit’in iş akışı dosyasını içerdiğini kontrol edin.
2. Yayımlamak istediğiniz commit’i `main` dalına gönderin. Aşağıdaki örnekte `v1.5.2` yerine yeni ve kullanılmamış bir etiket seçin.

   ```bash
   git switch main
   git push origin main
   git tag -a v1.5.2 -m "Duyum v1.5.2"
   git push origin refs/tags/v1.5.2
   ```

3. GitHub’da **Actions → Duyum Release** bölümünden ilerlemeyi izleyin. İşlem başarılı olunca **Releases** altında otomatik sürüm notları, `Duyum-1.5.2.pkg` ve `Duyum-1.5.2.pkg.sha256` yayımlanır.

Derleme işi GitHub’ın Apple Silicon macOS ortamında Python 3.12, Node.js 24 ve Swift kullanır. Kilitli bağımlılıkları ve Sortformer modelini indirir. Standart kurulumla aynı ad-hoc imzalama yolunu kullanarak geçici dizinde bir uygulama oluşturur. Otomatik testlerden sonra paketi açarak sürüm numaralarını, uygulama imzasını, model dosyasını ve lisans bildirimlerini kontrol eder. Dahili derleme numarası, son manuel değer olan 9’a iş akışının çalıştırma numarası eklenerek belirlenir.

Yalnızca yayın işi depoya yazma izni alır. Bu iş SHA-256 değerini ve etiketin hâlâ derlenen commit’i gösterdiğini doğrular. GitHub’ın sağladığı `GITHUB_TOKEN` kullanılır. Kişisel erişim belirteci veya Mac’inizdeki imzalama anahtarı gerekmez. Derleme ya da testler başarısız olursa sürüm yayımlanmaz. Aynı commit için geçici bir hata oluştuysa **Actions** üzerinden çalıştırmayı tekrarlayın. Kod değişikliği gerekiyorsa yeni bir etiket kullanın.

Yerel `bash package.sh` komutu mevcut kalıcı imzayla Uygulamalar klasörünü güncellemeye devam eder. GitHub Actions, yerel uygulamanızı ve Anahtar Zinciri’nizi değiştirmez.

### Ayrı bir .pkg kurulum dosyası oluşturma

```bash
bash build-pkg.sh
```

Bu komut `/Applications/Duyum.app` içindeki sürümü paketler. Kaynak kodu derlemez ve kurulu uygulamayı değiştirmez. Farklı bir uygulama kopyası için `bash build-pkg.sh "/klasör/Duyum.app"` çalıştırabilirsiniz.

Lisans bildirimlerinin güncel pakete girmesi için önce uygulamayı güncel kaynak koddan derleyin. Finder’da **Duyum.app → Paket İçeriğini Göster → Contents → Resources** yolundan `LICENSE`, `THIRD_PARTY_NOTICES.md` ve `licenses/` klasörüne ulaşabilirsiniz. Uygulamayı paylaşırken bu dosyaları koruyun.

Çıktı `work/dist/Duyum-<sürüm>.pkg` dosyasıdır. Uygulamanın imzası korunur. Kurulum paketinin kendi imzası ve Apple noter onayı yoktur.

### İmzalama ve macOS izinleri

Kalıcı kurulumda `install.sh`, ilk imzalama için `setup-signing.sh` betiğini çağırır. Bu betik **Duyum Local Code Signing** adlı on yıllık bir sertifika oluşturur. Özel anahtar dışa aktarılamaz. Güncellemelerde kullanılacağı için bu kimliği Anahtar Zinciri’nden silmeyin. İmzalama kuralı, uygulama kimliğini (`local.duyum.transcript`) ve sertifikayı birlikte doğrular.

Canlı kullanımda Uygulamalar klasöründeki Duyum’u açın. Ekran ve sistem sesi izni açık göründüğü hâlde erişim reddedilirse Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı listesinden eski kaydı kaldırın. Uygulamalar klasöründeki Duyum’u ekleyip yeniden açın.

### Proje yapısı

- `Capture.swift` ScreenCaptureKit ile sistem sesi ve isteğe bağlı mikrofonu alır. Görüntü çıkışı eklenmez. Canlı ses ve dosyalar için ortak `AVAudioConverter` kodu sesi 16 kHz mono Float32 PCM’e dönüştürür.
- `FileAudio.swift` ses dosyalarını `AVAudioFile`, videoların ilk ses parçasını `AVAssetReader` ile okur. Süreyi ve ardından dönüştürülen ses parçalarını bellekte Python’a aktarır.
- `speakers.py` sistem sesini kısa parçalar halinde Swift yardımcısına aktarır ve konuşmacı değişimlerini seçilen motora iletir. Mikrofon bu modelden geçmez.
- `Speakers/` [FluidAudio](https://github.com/FluidInference/FluidAudio/tree/v0.18.8) ve [Sortformer v2.1](https://huggingface.co/FluidInference/diar-streaming-sortformer-coreml) kullanır. Core ML için CPU ve Neural Engine seçilmiştir. Ana programla iletişim bellek içi borulardan yapılır.
- `engine.py` konuşma algılamayı ve seçilen motorun yüklenmesini yönetir.
- `tiny_asr.py` dil paketlerinin bütünlüğünü denetler. Canlı taslaklarda konuşmacı başına ayrı akış tutar ve duraklamada konuşma parçasının tamamını yeniden işler.
- `app.py` PyWebView köprüsünü, geçmişi ve dışa aktarmayı yönetir.
- `ui/src` React, Mantine UI ve Tailwind CSS arayüzünü içerir.
- `vad.onnx` WhisperLiveKit ile sağlanan Silero VAD 16 kHz modelidir. [Silero VAD](https://github.com/snakers4/silero-vad) · [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) · [Whisper Large v3 Turbo](https://huggingface.co/mlx-community/whisper-large-v3-turbo)

## Kontroller

Aşağıdaki testler sistem sesi veya mikrofon izni gerektirmez. Son iki test Samantha ve Daniel seslerini doğrudan belleğe üretir. Dosya testi için önce `bash compile.sh` çalıştırın. Bu test geçici klasörde yapay sesler üretir ve iş bitince klasörü siler.

```bash
export PYTHONPATH=.
.venv/bin/python tests/check.py
.venv/bin/python tests/test_asr.py
.venv/bin/python tests/test_live_modes.py
node --test tests/transcript.test.mjs
.venv/bin/python tests/test_file_audio.py
.venv/bin/python tests/test_speakers.py
# Yalnızca kalıcı imzalama ile kurduysanız çalıştırın
.venv/bin/python tests/test_install_macos.py
swiftc -module-cache-path "$(cd work && pwd -P)/SwiftModules" tests/Voice.swift -o work/Voice
.venv/bin/python tests/test_stream_model.py
.venv/bin/python tests/test_integration.py /Applications/Duyum.app
```

Kurulum ve entegrasyon testleri için önce paketi derleyin. Kurulum testi, uygulamanın ve yardımcıların imzalarını salt okunur olarak doğrular. Entegrasyon testi, uygulama paketinin içindeki Swift yardımcısını ve modeli kullanarak iki canlı modu da sınar. Kaynaktan denemek için son komuttaki uygulama yolunu çıkarın.
