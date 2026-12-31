<p align="center">
  <img src="docs/duyum.png" width="88" height="88" alt="Duyum logosu">
</p>

# Duyum – macOS ve Windows için çevrimdışı transkripsiyon

**Duyum**, Zoom ve Google Meet toplantılarını canlı olarak yazıya çeviren açık kaynaklı bir masaüstü uygulamasıdır. Mikrofonla Türkçe dikte yapabilir, ses ve video dosyalarını yazıya çevirebilir veya videolarınız için SRT altyazı oluşturabilirsiniz.

Ses bilgisayarınızda işlenir. Duyum canlı sesi diske kaydetmez ve transkripsiyon için bir sunucuya göndermez. Kullanacağınız modelleri bir kez indirdikten sonra **internet bağlantısı olmadan** da çalışır.

**[Son sürümü indir](https://github.com/EmirhanDoke/Duyum/releases/latest)** · [Kurulum](#kurulum) · [Canlı toplantı](#zoom-ve-google-meet-için-canlı-transkripsiyon) · [Ses dosyası](#ses-ve-video-dosyalarını-yazıya-çevirme) · [Modeller](#modeller) · [Gizlilik](#gizlilik) · [English](README.en.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/live-tr-dark.png">
    <img src="docs/screenshots/live-tr.png" width="100%" alt="Duyum’da Türkçe canlı toplantı transkripti. Kişi 1 ve Sen etiketleri her konuşmanın başlama saatiyle birlikte görünüyor.">
  </picture>
</p>

## Kurulum

[GitHub Releases](https://github.com/EmirhanDoke/Duyum/releases/latest) sayfasında **Assets** bölümünü açın. İşletim sisteminize uygun dosyayı indirin. Hazır paketler için Python, Rust veya FFmpeg kurmanız gerekmez.

| Sistem | Kurulum dosyası | İlk açılış |
| --- | --- | --- |
| **macOS 15 ve üzeri** · Apple Silicon | `Duyum-<sürüm>-macOS-arm64.pkg` | Paketi kurup **Uygulamalar → Duyum**’u açın. |
| **Windows 10 ve 11** · x64 önizleme | `Duyum-<sürüm>-Windows-x64-Setup.exe` | Yükleyiciyi normal kullanıcı olarak çalıştırın. **Başlat → Duyum**’u açın. |

Windows’ta Edge WebView2 Runtime ve Media Foundation gerekir. Windows N sürümlerinde Media Feature Pack gerekebilir. [Windows’ta güncelleme, ZIP sürümünden geçiş ve kaldırma](docs/windows.md#güncelleme-ve-kaldırma)

> [!IMPORTANT]
> İki kurulum dosyası da imzasızdır. Mac uygulaması ad-hoc imzalıdır ve Apple noter onayı yoktur. macOS veya Windows SmartScreen uyarı gösterebilir. Yalnızca kaynağına güvendiğiniz dosyaları çalıştırın. [Apple’ın uygulama güvenliği rehberi](https://support.apple.com/tr-tr/102445)

<details>
<summary><strong>İndirdiğim dosyanın SHA-256 değerini nasıl doğrularım?</strong></summary>

Aynı sürümdeki ilgili `.sha256` dosyasını kurulum dosyasının yanına indirin. Komutu indirme klasöründe çalıştırın. Örneklerdeki `1.8.0` yerine indirdiğiniz sürümü yazın.

**macOS · Terminal**

```bash
shasum -a 256 -c Duyum-1.8.0-macOS-arm64.pkg.sha256
```

**Windows · PowerShell**

```powershell
Get-FileHash .\Duyum-1.8.0-Windows-x64-Setup.exe -Algorithm SHA256
```

Mac’te sonuç `OK` olmalıdır. Windows’ta `Hash` değerini `.exe.sha256` dosyasındaki değerle karşılaştırın. Değerler eşleşmezse kurulumu durdurun.

</details>

### İlk kullanımdan önce

1. **Ayarlar → Konuşma tanıma motoru** bölümünde [bir model seçin](#modeller). Türkçe için küçük bir indirmeyle başlamak istiyorsanız **TinyASR**’ı ve konuşma dili olarak **Türkçe**’yi seçin.
2. **İndir**’e basın. Bu adımı atlarsanız **Başlat** veya **Metne çevir** eksik modeli indirir. İndirme sırasında canlı ses alınmaz.
3. Windows’ta **Kişileri ayır** seçeneğini çevrimdışı kullanacaksanız internet bağlantınız varken bir deneme yapın. İlk kullanımda konuşmacı modeli de indirilir.

## Zoom ve Google Meet için canlı transkripsiyon

Toplantı katılımcılarından izin alın. **Canlı toplantı** ekranında konuşma dilini seçin, ardından yazıya çevirmek istediğiniz sese göre kaynağı belirleyin.

| Yazıya çevrilecek ses | Ses kaynağı | Nasıl çalışır? |
| --- | --- | --- |
| Çevrim içi toplantıdaki diğer katılımcılar | **Sistem sesi** | Bilgisayarda çalan sesi alır. Diğer uygulamaların sesleri de duyulabilir. |
| Karşı taraf ve kendi sesiniz | **Sistem + mikrofon** | İki kaynağı ayrı işler. Kişi ayrımı açıksa mikrofonunuzu **Sen** olarak etiketler. |
| Yüz yüze görüşme, ders veya dikte | **Yalnızca mikrofon** | Sistem sesini açmaz. Odadaki konuşmacıları ayrı ayrı etiketleyebilirsiniz. |

**Başlat**’a basın ve istenen ses izinlerini verin. Konuşurken taslak satırlar güncellenir, duraklamalarda metin kesinleşir. Toplantı sonunda **Durdur**’a basıp son satırı bekleyin. **Kopyala** ve **Dışa aktar** yalnızca kesinleşen satırları kullanır.

> [!NOTE]
> Zoom veya Meet’te mikrofonunuzu sessize almak Duyum’un mikrofon girişini kapatmaz. Mikrofonu devre dışı bırakmak için **Sistem sesi** seçin.

### Konuşmacı ayrımı nasıl çalışır?

**Kişileri ayır** seçeneği, canlı toplantılarda ve dosyalarda en fazla dört konuşmacıyı **Kişi 1**, **Kişi 2** gibi etiketlerle gösterir. Seçtiğiniz motor konuşmayı yazıya çevirirken Sortformer kimin ne zaman konuştuğunu tahmin eder.

Numaralar yalnızca o oturum için geçerlidir. Duyum konuşmacıların gerçek adlarını belirlemez. Yankı, kısa yanıtlar ve üst üste konuşmalar etiketleri etkileyebilir. Çevrim içi toplantılarda kulaklık kullanmak yankıyı azaltır.

<details>
<summary><strong>Sistem sesi veya mikrofon alınamıyorsa ne yapabilirim?</strong></summary>

**macOS** — **Sistem Ayarları → Gizlilik ve Güvenlik** altında kullandığınız kaynağa göre **Ekran ve Sistem Sesi Kaydı** veya **Mikrofon** iznini kontrol edin. Duyum ekran görüntüsü kaydetmez. Yalnızca mikrofon kullanıyorsanız ekran izni gerekmez. Uygulamayı yeniden açın. Sorun güncellemeden sonra başladıysa izin listesindeki eski kaydı kaldırıp `/Applications/Duyum.app` kopyasını yeniden ekleyin.

**Windows** — Zoom veya Meet’te ses çıkışı olarak Windows’un varsayılan aygıtını seçin. Mikrofon için **Ayarlar → Gizlilik ve güvenlik → Mikrofon** altında masaüstü uygulamalarına izin verin. Aygıt değiştirdiyseniz transkripsiyonu yeniden başlatın.

</details>

<details>
<summary><strong>“Kişi ayrımı hazırlanıyor” neden uzun sürebilir?</strong></summary>

Mac’te Sortformer v2.1 uygulamayla gelir. FluidAudio ve Core ML modeli ilk kez hazırlarken daha uzun sürebilir. Windows’ta kişi ayrımı başlangıçta kapalıdır. İlk kullanımda ONNX Runtime için yaklaşık 492 MB model indirilir. Model yüklenemezse Duyum uyarı verir ve kişi ayrımı olmadan devam eder.

</details>

## Ses ve video dosyalarını yazıya çevirme

1. **Ses dosyası → Dosya seç** ile bir WAV, MP3, M4A veya MP4 dosyası açın. Duyum videonun sesini işler ve kaynak dosyayı değiştirmez.
2. Röportaj veya toplantı kaydındaki konuşmacıları ayırmak için **Kişileri ayır** seçeneğini açın. Dosyalarda bu seçenek varsayılan olarak kapalıdır ve canlı toplantı ayarından bağımsızdır.
3. **Metne çevir**’e basın. Yazıya çevirme tamamlandığında metni kopyalayın veya **Dışa aktar** menüsünü açın.

macOS’ta FLAC ve MOV dosyalarını da açabilirsiniz. Biçim desteği işletim sistemine ve yüklü kodeklere bağlıdır. OGG, WebM veya MKV dosyanız açılmazsa sesi WAV ya da M4A olarak dışa aktarıp yeniden deneyin.

| Canlı toplantı · İngilizce arayüz | Ses dosyası · Dışa aktarma |
| :---: | :---: |
| [![İngilizce canlı transkriptte iki konuşmacı ve ayrı mikrofon etiketi](docs/screenshots/live-en.png)](docs/screenshots/live-en.png) | [![Ses dosyasından çıkarılan konuşmacı etiketli metin ve dışa aktarma menüsü](docs/screenshots/audio-file.png)](docs/screenshots/audio-file.png) |

*Ekran görüntüleri Duyum’dan alınmıştır. Örnek konuşmalarda yapay sesler kullanılmıştır.*

### Transkripti PDF, RTF, TXT veya SRT olarak dışa aktarma

| Biçim | Kullanım |
| --- | --- |
| **PDF** | Toplantı metnini A4 boyutunda paylaşmak veya yazdırmak |
| **RTF** | Biçimlendirilmiş metni Word veya TextEdit’te düzenlemek |
| **TXT** | Düz metin olarak saklamak |
| **SRT** | Başlangıç ve bitiş zamanlarıyla video altyazısı oluşturmak |

PDF ve RTF’de metin 11 puntodur. Konuşmacı etiketleri renkli ve kalındır. Konuşmalar arasında boşluk bırakılır.

Saatleri kaldırmak için **Dışa aktar → Zaman damgalarını ekleme** seçeneğini işaretleyin. Bu tercih uygulamayı kapatana kadar canlı metin, dosya ve geçmiş ekranlarında geçerlidir. SRT altyazısı zaman bilgisi gerektirdiğinden bu seçenek işaretliyken SRT kullanılamaz. Geçmişteki zaman damgaları korunur.

## Modeller

### Türkçe konuşma tanıma için TinyASR mı, Whisper mı?

Türkçe bir kayıt için daha az bellek kullanmak istiyorsanız **TinyASR** ile başlayın. Konuşma dilini otomatik algılamak istiyorsanız Mac’te **MLX Whisper**, Windows’ta **whisper.cpp** seçin. Seçtiğiniz motor hem canlı toplantılarda hem dosyalarda kullanılır.

| Motor | Platform | İlk indirme | Dil seçimi |
| --- | --- | ---: | --- |
| TinyASR · Türkçe TR-AZ paketi ve yardımcı model | macOS ve Windows (Windows’ta varsayılan) | 33,3 MB | Elle |
| MLX Whisper · Large v3 Turbo | macOS (varsayılan) | 1,61 GB | Otomatik veya elle |
| whisper.cpp · Large v3 Turbo Q5_0 | Windows | 574 MB | Otomatik veya elle |

#### Türkçe ses dosyasında hız, bellek ve doğruluk karşılaştırması

İki motor aynı 5 dakika 33 saniyelik Türkçe WAV kaydını Apple M5 işlemcili, 16 GB belleğe sahip bir Mac’te işledi.

| Motor | İşlem süresi | En yüksek bellek kullanımı | Kelime hata oranı (WER) |
| --- | ---: | ---: | ---: |
| TinyASR | **3,00 sn** | **340 MB** | %12,73 |
| MLX Whisper | 13,33 sn | 2.526 MB | **%11,59** |

Bu kayıtta TinyASR daha hızlı çalıştı, MLX Whisper daha az kelime hatası yaptı. Test, canlı toplantı gecikmesini veya konuşmacı ayrımının doğruluğunu ölçmez. [Test yöntemi ve sonuçlar](docs/turkce-model-karsilastirmasi.md)

<details>
<summary><strong>Hangi dilleri seçebilirim?</strong></summary>

Konuşma dili olarak Türkçe, İngilizce, Almanca, Fransızca, İspanyolca, İtalyanca, Rusça, Arapça, Felemenkçe, Japonca ve Çince seçebilirsiniz. TinyASR’da aynı paketi kullanan diller için tek indirme yeterlidir. **Otomatik** seçiliyken TinyASR’a geçerseniz Duyum Türkçeyi seçer.

<p align="center"><img src="docs/screenshots/model-tr.png" width="410" alt="Duyum ayarlarında TinyASR modeli, Türkçe konuşma dili ve Optimize modu"></p>

**Ayarlar → Arayüz dili** bölümünden Türkçe veya İngilizce seçebilirsiniz. Bu ayar konuşmacı etiketlerinin dilini değiştirir. Transkript özgün dilinde kalır.

**Ayarlar → Görünüm** altında Açık, Hafif karanlık ve Karanlık temaları bulunur. Sol menü başlangıçta açıktır. Altta kurulu sürümü görebilir, sol üstteki düğmeyle menüyü açıp kapatabilirsiniz.

</details>

<details>
<summary><strong>Optimize ve Standart mod arasındaki fark nedir?</strong></summary>

**Ayarlar → Canlı transkripsiyon modu** yalnızca canlı toplantıları etkiler.

- **Optimize** varsayılan moddur. Ses analizi ile metne çevirme paralel çalışır. Yaklaşık saniyede bir taslak istenir. Güç tüketimi artabilir.
- **Standart** modda ses analizi ve metne çevirme sırayla çalışır. Yaklaşık 2,1 saniyede bir taslak istenir.

Metnin ekrana gelme süresi bilgisayarın yüküne, tanıma motoruna ve kişi ayrımına bağlıdır. [Canlı ses akışı ve bellek yönetimi](docs/gelistirme.md#canlı-ses-akışı)

</details>

## Gizlilik

### Duyum ses kaydını saklıyor mu?

Hayır. Canlı ses ve dosyadan çözülen ses bellekte işlenir. Duyum ses dosyası, ekran görüntüsü veya kişisel ses profili oluşturmaz.

### Transkriptler ve indirilen modeller nerede saklanır?

**Geçmişe otomatik kaydet** varsayılan olarak açıktır. Tamamlanan metin, zamanlar, konuşmacı etiketleri ve oturum bilgileri bilgisayarınızda okunabilir JSON dosyaları olarak saklanır.

| Veri | macOS | Windows |
| --- | --- | --- |
| Geçmiş ve tercihler | `~/Library/Application Support/Duyum/` | `%LOCALAPPDATA%\Duyum` |
| İndirilen modellerin varsayılan önbelleği | `~/.cache/huggingface/hub/` | `%USERPROFILE%\.cache\huggingface\hub` |

**Geçmiş → Klasörü aç** ile kayıtları Finder veya Dosya Gezgini’nde görüntüleyebilirsiniz. Bir transkripti silmek için **Geçmiş**’te açıp **Sil**’e basın.

Metnin kaydedilmesini istemiyorsanız oturuma başlamadan önce **Ayarlar → Geçmişe otomatik kaydet** seçeneğini kapatın. Bu tercih uygulamayı yeniden açtığınızda sıfırlanır.

## Geliştirme

Duyum’un ortak transkripsiyon kodu [Python](core/), masaüstü arayüzü [React ve Mantine](ui/src/) ile yazılmıştır. PyWebView arayüzü Python’a bağlar. Ses yakalama ve model çalıştırma kodları [macOS](platforms/macos/) ve [Windows](platforms/windows/) için ayrıdır.

| Komut | İşlev |
| --- | --- |
| `bash install.sh` | macOS bağımlılıklarını kurar, imzalama seçeneğini sorar ve uygulamayı yükler veya günceller. |
| `bash package.sh` | Hazır ortamda uygulamayı derler, mevcut yerel sertifikayla imzalar ve `/Applications/Duyum.app` kopyasını günceller. |
| `bash build-pkg.sh` | Kurulu Mac uygulamasından `work/dist/` altında bir `.pkg` üretir. |
| `.\install.ps1` | Windows geliştirme ortamını hazırlar ve uygulamayı açar. |
| `.\package.ps1` | Windows için taşınabilir uygulamayı derler. |
| `.\build-setup.ps1` | Inno Setup ile Windows kurulum dosyasını ve SHA-256 özetini üretir. |

<details>
<summary><strong>macOS’ta kaynak koddan kurulum ve imzalama seçenekleri</strong></summary>

İlk derleme için internet bağlantısı, Xcode Command Line Tools, Swift 6.2 veya üzeri, Rust ve Cargo, `uv`, Node.js ve npm gerekir. Node.js 24 önerilir. Xcode araçları eksikse önce `xcode-select --install` çalıştırın. Kurulum betiği eksik araçları denetler ve Homebrew varsa desteklediği araçları yüklemeden önce onay ister.

Duyum açıksa <kbd>⌘</kbd> + <kbd>Q</kbd> ile kapatın. `/Applications` klasörüne yazabilen bir hesapla, `sudo` kullanmadan çalıştırın.

```bash
git clone https://github.com/EmirhanDoke/Duyum.git
cd Duyum
bash install.sh
```

| Seçenek | İmzalama ve güncellemeler |
| --- | --- |
| **1 · Standart** (varsayılan) | Ad-hoc imza kullanır. İmzalama için Anahtar Zinciri’ne erişmez. Güncellemeden sonra macOS izinleri yeniden isteyebilir. |
| **2 · Kalıcı imzalama** | Giriş Anahtar Zinciri’nde yerel sertifika ve özel anahtar oluşturur. macOS onay isteyebilir. Sonraki derlemelerde aynı kimliği kullanmak önceki izinlerin tanınmasına yardımcı olur. |

Her iki seçenek de `/Applications/Duyum.app` konumuna kurar. Güncellerken aynı imzalama seçeneğini kullanın.

**Kalıcı imzayla güncelleme** için Duyum’u kapatın. GitHub’daki hazır paket farklı bir imza kullanır. Yerel imzanızı korumak için klonladığınız proje klasöründe şu komutları çalıştırın.

```bash
git pull --ff-only
bash install.sh --persistent
```

Diğer seçenekler için [kaynak koddan güncelleme](docs/gelistirme.md#kurulum-ve-güncelleme) bölümüne bakın.

</details>

[Geliştirici rehberi](docs/gelistirme.md) · [Testler](docs/gelistirme.md#testler) · [GitHub Actions ile sürüm yayımlama](docs/gelistirme.md#sürüm-yayımlama)

## Lisans

Duyum’un kaynak kodu ve arayüzü [MIT lisansı](LICENSE) ile yayımlanır. Modellerin ve bağımlılıkların lisansları [üçüncü taraf bildirimlerinde](THIRD_PARTY_NOTICES.md) yer alır.
