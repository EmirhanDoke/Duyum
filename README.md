<p align="center">
  <img src="docs/duyum.png" width="96" height="96" alt="">
</p>

<h1 align="center">Duyum</h1>

<p align="center">
  <strong>Toplantıları canlı olarak yazıya çevirin, ses dosyalarından altyazı oluşturun.</strong><br>
  Ses bilgisayarınızda işlenir. Modeli bir kez indirdikten sonra çevrimdışı çalışabilirsiniz.
</p>

<p align="center">
  <a href="https://github.com/EmirhanDoke/Duyum/releases/latest"><strong>macOS için indir</strong></a>
  &nbsp; · &nbsp; <a href="#kurulum">Kurulum</a>
  &nbsp; · &nbsp; <a href="#modeller">Modeller</a>
  &nbsp; · &nbsp; <a href="#gizlilik">Gizlilik</a>
  &nbsp; · &nbsp; <a href="docs/gelistirme.md">Geliştirici rehberi</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/live-tr-dark.png">
    <img src="docs/screenshots/live-tr.png" width="100%" alt="Türkçe bir toplantıda Kişi 1 ve Sen etiketleriyle sırayla görünen zaman damgalı konuşmalar">
  </picture>
</p>

**Apple Silicon · macOS 15 ve üzeri** &nbsp; · &nbsp; [Windows x64 önizlemesi](docs/windows.md) &nbsp; · &nbsp; Türkçe ve İngilizce arayüz &nbsp; · &nbsp; [MIT lisansı](LICENSE)

Duyum, Zoom ve Google Meet görüşmelerinde diğer katılımcıların sesini mikrofonunuzdan ayrı işler. Kimin ne zaman konuştuğunu toplantı sırasında görebilir, daha sonra **Geçmiş**’ten konuşmayı açıp PDF olarak paylaşabilirsiniz.

## Kurulum

### Windows 10 ve 11 x64 · Önizleme

1. [Windows derlemelerinden](https://github.com/EmirhanDoke/Duyum/actions/workflows/windows.yml?query=branch%3Afeature%2Fwindows) başarılı bir çalışmayı açın. **Artifacts** bölümündeki `Duyum-<sürüm>-Windows-x64-Setup.exe` dosyasını indirin. Etiketli sürümlerde Windows paketi [Releases](https://github.com/EmirhanDoke/Duyum/releases) altında da sunulur.
2. Duyum’u kapatıp kurulum dosyasını çalıştırın. Yönetici izni gerekmez. Masaüstü kısayolu isteğe bağlıdır.
3. Başlat menüsünden **Duyum**’u açın. Varsayılan motor TinyASR’dır. Otomatik dil algılama için Ayarlar’dan whisper.cpp’yi seçebilirsiniz.

Windows paketi imzasızdır. İndirdiğiniz dosyanın kaynağını kontrol edin. [Windows rehberi](docs/windows.md) dosya doğrulama, ZIP sürümünden geçiş, güncelleme ve kaldırma adımlarını açıklar.

### macOS 15 ve üzeri

1. [Son sürümün](https://github.com/EmirhanDoke/Duyum/releases/latest) **Assets** bölümünden `Duyum-<sürüm>-macOS-arm64.pkg` (eski sürümlerde `Duyum-<sürüm>.pkg`) dosyasını indirin.
2. Paketi çift tıklayıp yükleyicinin adımlarını izleyin. **Uygulamalar → Duyum**’u açın. Python, Rust veya FFmpeg kurmanız gerekmez.
3. Sol menü başlangıçta açıktır. Sol üstteki düğmeyle açıp kapatabilirsiniz. **Ayarlar → Konuşma tanıma motoru** bölümünde bir [model seçin](#modeller) ve **İndir**’e basın.

> [!IMPORTANT]
> GitHub’daki kurulum paketi imzasızdır. İçindeki uygulama ad-hoc imzalıdır ve Apple noter onayı yoktur. macOS paketi engellerse [Apple’ın güvenli açma rehberindeki](https://support.apple.com/tr-tr/102445) uyarıları inceleyin. Kaynağına güvenmediğiniz bir paketi kurmayın.

<details>
<summary><strong>İndirdiğim paketi nasıl doğrularım?</strong></summary>

Aynı sürümün `.pkg.sha256` dosyasını paketin yanına indirin. Terminal’de iki dosyanın bulunduğu klasörde aşağıdaki komutu çalıştırın. Örnekteki sürüm numarasını indirdiğiniz sürümle değiştirin.

```bash
shasum -a 256 -c Duyum-1.7.0.pkg.sha256
```

Sonuç `OK` olmalıdır. Eşleşme sağlanmazsa paketi kurmayın.

</details>

<details>
<summary><strong>Kaynak koddan kurulum ve imzalama seçenekleri</strong></summary>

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

## Modeller

**TinyASR** daha az bellek kullanır ve Türkçe için küçük bir dil paketi indirir. Otomatik dil algılama için macOS’ta **MLX Whisper**, Windows’ta **whisper.cpp** kullanabilirsiniz. Aşağıdaki ölçümler macOS’a aittir.

| Özellik | MLX Whisper | TinyASR |
| --- | --- | --- |
| Türkçe için ilk indirme | 1,61 GB · Large v3 Turbo | 33,3 MB · TR-AZ ve yardımcı ses modeli |
| Konuşma dili | Otomatik veya elle | Elle |
| 5 dk 33 sn’lik dosyanın işlem süresi | 13,33 sn | **3,00 sn** |
| En yüksek bellek kullanımı | 2.526 MB | **340 MB** |
| Kelime hata oranı | **%11,59** | %12,73 |

Süre, bellek ve hata oranı aynı Türkçe kayıtta, 16 GB belleğe sahip Apple M5 üzerinde ölçüldü. Düşük hata oranı daha iyidir. Dosya testi canlı toplantı gecikmesini ölçmez. [Test yöntemi ve tüm ölçümler →](docs/turkce-model-karsilastirmasi.md)

<details>
<summary><strong>Model indirme ve dil seçimi</strong></summary>

Seçtiğiniz motor hem toplantılarda hem dosyalarda kullanılır. Motoru değiştirmek için devam eden oturumun veya indirmenin bitmesini bekleyin. TinyASR’da aynı paketi paylaşan diller için tek indirme yeterlidir. **Otomatik** seçiliyken TinyASR’a geçerseniz Duyum Türkçeyi seçer.

<p align="center"><img src="docs/screenshots/model-tr.png" width="410" alt="Ayarlar ekranında TinyASR, Türkçe konuşma dili ve Optimize modu"></p>

**Ayarlar → Arayüz dili** ile Türkçe ve İngilizce arasında geçiş yapabilirsiniz. Arayüz dili, dışa aktarılan konuşmacı etiketlerini de belirler. Konuşma dili ve transkript metni değişmez.

**Ayarlar → Görünüm** veya sol alttaki tema simgesinden Açık, Hafif karanlık ve Karanlık temaları arasında geçiş yapın. Pencere 435 × 315 piksele kadar küçülür. Kurulu sürüm numarasını sol menünün altında bulabilirsiniz.

</details>

## Canlı toplantı

**Toplantıdan önce** katılımcıların iznini alın. Seçtiğiniz model eksikse **Başlat** veya **Metne çevir** indirmeyi otomatik başlatır. İndirme bitene kadar canlı ses alınmaz.

1. **Canlı toplantı** ekranında konuşma dilini ve ses kaynağını seçin. **Sistem sesi** varsayılan çıkıştan gelen sesleri kapsar. Kendi sesinizi de eklemek için **Sistem + mikrofon** seçin. Yüz yüze toplantı veya dikte için **Yalnızca mikrofon** seçin. Bu modda sistem sesi alınmaz.
2. **Kişileri ayır** açıkken Duyum sistem sesinde en fazla dört konuşmacıyı **Kişi 1**, **Kişi 2** gibi etiketlerle gösterir. **Sistem + mikrofon** modunda mikrofon **Sen** etiketiyle görünür. **Yalnızca mikrofon** modunda ise kişi ayrımı doğrudan mikrofon sesine uygulanır.
3. **Başlat**’a basın, macOS’un istediği izinleri verin ve sayacın ilerlemesini bekleyin. Konuşma sürerken taslaklar güncellenir, duraklamalarda satırlar kesinleşir.
4. **Durdur**’a basın ve son satırın tamamlanmasını bekleyin. **Kopyala** ve **Dışa aktar** yalnızca kesinleşen satırları kullanır.

> [!NOTE]
> Toplantı uygulamasında mikrofonunuzu sessize alsanız bile Duyum mikrofonu dinlemeye devam eder. Yalnızca karşı tarafı yazıya çevirmek istiyorsanız **Sistem sesi** seçin. Bildirim seslerini kapatın ve yankıyı azaltmak için kulaklık kullanın.

<details>
<summary><strong>Sistem sesi alınamıyor veya kişi ayrımı hazırlanıyor</strong></summary>

**Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı** bölümünde Duyum’a izin verin. Kendi sesinizi de kullanıyorsanız **Mikrofon** iznini kontrol edin. Uygulamayı kapatıp yeniden açın. İzin açık göründüğü hâlde sorun sürerse eski Duyum kaydını listeden kaldırıp `/Applications/Duyum.app` kopyasını yeniden ekleyin.

**Kişi ayrımı hazırlanıyor** mesajı sırasında macOS’ta Core ML, uygulamayla gelen Sortformer modelini hazırlar. İlk açılış daha uzun sürebilir. Model yüklenemezse Duyum uyarı verir ve **Sistem** etiketiyle devam eder.

Kişi numaraları yalnızca o toplantı için geçerlidir. Duyum gerçek adları belirlemez. Üst üste konuşmalarda baskın ses öne çıkar. Çok kısa yanıtlar veya yankı yanlış etiketlere yol açabilir.

</details>

<details>
<summary><strong>Standart ve Optimize modları arasındaki fark</strong></summary>

**Ayarlar → Canlı transkripsiyon modu** seçimi yalnızca canlı toplantıları etkiler.

| Mod | Konuşma sırasında |
| --- | --- |
| **Standart** | Ses analizi ve metne çevirme sırayla çalışır. Yaklaşık 2,1 saniyede bir taslak istenir. |
| **Optimize** (varsayılan) | Ses analizi metne çevirme sırasında devam eder. Yaklaşık saniyede bir taslak istenir. 160 ms sessizlikten sonra istekler durur. Daha sık güncelleme güç tüketimini artırabilir. |

Bu aralıklar taslak istekleri arasındaki süredir. Metnin görünme süresi bilgisayarın yüküne, seçilen motora ve kişi ayrımına bağlıdır. [Önizleme ve bellek yönetimi](docs/gelistirme.md#canlı-ses-akışı)

</details>

## Dosyalar ve dışa aktarma

1. **Ses dosyası → Dosya seç** ile bir kayıt açın. Duyum WAV, M4A, MP3 ve FLAC dosyalarını ya da MP4 ve MOV videolarındaki ilk ses parçasını işler.
2. Birden fazla konuşmacı varsa **Kişileri ayır** seçeneğini açın. Dosyalarda varsayılan olarak kapalıdır ve canlı toplantı ayarından bağımsızdır.
3. **Metne çevir**’e basın. **Ayarlar**’da seçtiğiniz motor metni üretir. Sortformer en fazla dört konuşmacıyı **Kişi 1**, **Kişi 2** gibi etiketlerle gösterir. Kaynak dosya değişmez.

Kişi etiketleri ve zaman damgaları geçmişte korunur. Kişi ayrımı ek işlem süresi gerektirir. Ayrıştırıcı yüklenemezse Duyum uyarı verir ve metni kişi etiketleri olmadan üretir.

| Canlı toplantı · Karanlık tema | Ses dosyası · Hafif karanlık tema |
| :---: | :---: |
| [![İngilizce arayüzde iki konuşmacı ve mikrofon için ayrı etiketler](docs/screenshots/live-en.png)](docs/screenshots/live-en.png) | [![Kişi 1 ve Kişi 2 etiketli dosya transkripti ve dışa aktarma menüsü](docs/screenshots/audio-file.png)](docs/screenshots/audio-file.png) |

*Görüntüler Duyum’dan alındı. Örnek konuşmalar yapay seslerle oluşturuldu.*

Dosya ve kodek desteği macOS sürümüne bağlıdır. OGG, WebM veya MKV dosyanız açılmıyorsa sesi WAV ya da M4A olarak dışa aktarıp yeniden deneyin.

**Dışa aktar → Zaman damgalarını ekleme** seçeneğini işaretlediğinizde PDF, RTF ve TXT dosyalarına zaman damgaları yazılmaz. Seçim canlı metin, dosya ve geçmiş ekranlarında uygulama kapanana kadar geçerlidir. Zaman bilgisi gerektiren SRT için bu seçeneği kapatın.

| Amaç | **Dışa aktar** menüsü |
| --- | --- |
| Yazdırmak veya paylaşmak | **PDF** · Sayfa numaralı A4 belge |
| Word veya TextEdit’te düzenlemek | **RTF** · Biçimlendirilmiş metin |
| Düz metin olarak saklamak | **TXT** · Zaman damgaları isteğe bağlı |
| Videoya altyazı eklemek | **SRT** · Başlangıç ve bitiş zamanları |

PDF ve RTF’de konuşmacı etiketleri renkli ve kalındır. Konuşmalar arasında boşluk bırakılır. Metin 11 punto, zaman damgaları gridir.

## Gizlilik

Duyum transkripsiyon için sesi bir sunucuya göndermez. Canlı sesi kısa süreliğine bellekte işler. Ses, ekran görüntüsü veya kişisel ses profili kaydetmez.

Windows’ta transkriptler ve tercihler `%LOCALAPPDATA%\Duyum`, modeller varsayılan olarak `%USERPROFILE%\.cache\huggingface\hub` altındadır.

| Veri | Mac’inizdeki konumu |
| --- | --- |
| Transkriptler ve tercihler | `~/Library/Application Support/Duyum/` |
| İndirilen tanıma modelleri | `~/.cache/huggingface/hub/` (varsayılan) |

**Geçmişe otomatik kaydet** varsayılan olarak açıktır. Duyum tamamlanmış metni, zamanları, konuşmacı etiketlerini ve oturum bilgilerini okunabilir JSON dosyalarında saklar. **Geçmiş → Klasörü aç** ile kayıtları Finder veya Dosya Gezgini’nde görebilirsiniz. Bir kaydı kaldırmak için **Geçmiş**’te açıp **Sil**’e basın.

Geçmişe eklemeden çalışmak için oturuma başlamadan önce **Ayarlar → Geçmişe otomatik kaydet** seçeneğini kapatın. Metni saklamak isterseniz ekranı değiştirmeden önce dışa aktarın.

## Geliştirme

| Komut | İşlev |
| --- | --- |
| `.\install.ps1` | Windows geliştirme ortamını hazırlar ve uygulamayı açar. |
| `.\package.ps1` | Windows için taşınabilir uygulamayı derler. |
| `.\build-setup.ps1` | Windows uygulamasını derler ve Inno Setup ile kurulum dosyasını ve SHA-256 özetini oluşturur. |
| `bash install.sh` | Bağımlılıkları kurar, imzalama seçeneğini sorar ve Duyum’u yükler veya günceller. |
| `bash package.sh` | Hazır geliştirme ortamında uygulamayı yeniden derler, mevcut yerel sertifikayla imzalar ve `/Applications/Duyum.app` kopyasını günceller. |
| `bash build-pkg.sh` | Kurulu uygulamadan `work/dist/` altında ayrı bir `.pkg` üretir. |

[Geliştirici rehberi](docs/gelistirme.md) · [Testler](docs/gelistirme.md#testler) · [GitHub Actions ile sürüm yayımlama](docs/gelistirme.md#sürüm-yayımlama)

## Lisans

Duyum’un kaynak kodu ve arayüzü [MIT lisansı](LICENSE) ile yayımlanır. Modellerin ve bağımlılıkların lisansları [üçüncü taraf bildirimlerinde](THIRD_PARTY_NOTICES.md) yer alır.
