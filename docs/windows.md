# Windows x64 önizlemesi

Duyum, Windows 10 ve 11 x64 için kullanıcı hesabına kurulur. Edge WebView2 Runtime ve Media Foundation gerekir. Windows N sürümlerinde Media Feature Pack gerekebilir. Otomatik testler Windows Server 2025 üzerinde çalışır. Windows 10 ve 11’de gerçek ses aygıtlarıyla doğrulama henüz tamamlanmadı.

## Kurulum

1. [Windows x64 iş akışında](https://github.com/EmirhanDoke/Duyum/actions/workflows/windows.yml?query=branch%3Afeature%2Fwindows) başarılı bir çalışmayı açın. **Artifacts** bölümünden `Duyum-<sürüm>-Windows-x64-Setup.exe` dosyasını indirin. Önizleme dosyaları yedi gün saklanır ve indirmek için GitHub oturumu gerekir. Windows paketinin bulunduğu bir sürüm yayımlandığında aynı dosyayı [Releases](https://github.com/EmirhanDoke/Duyum/releases) altında da bulabilirsiniz.
2. Açık bir toplantı varsa transkripsiyonu durdurup metni kaydedin. Duyum’u kapatın. Kurulum dosyasını normal kullanıcı olarak çalıştırın. İsterseniz masaüstü kısayolunu seçin.
3. Başlat menüsünden **Duyum**’u açın. Uygulama `%LOCALAPPDATA%\Programs\Duyum` klasörüne kurulur. Python, Rust veya Inno Setup’ı ayrıca yüklemeniz gerekmez.

> [!IMPORTANT]
> Kurulum dosyası imzasızdır. Windows SmartScreen uyarı gösterebilir. Dosyanın kaynağını doğrulayın. PowerShell’de indirme klasöründe `Get-FileHash .\Duyum-<sürüm>-Windows-x64-Setup.exe -Algorithm SHA256` çalıştırırken gerçek dosya adını kullanın. Sonucu Actions’taki SHA-256 değeri veya sürümdeki `.exe.sha256` dosyasıyla karşılaştırın. Değerler farklıysa dosyayı çalıştırmayın.

## Güncelleme ve kaldırma

Güncellemek için Duyum’u kapatıp yeni kurulum dosyasını çalıştırın. Aynı kullanıcı hesabındaki kurulum güncellenir. Kaldırmak için **Ayarlar → Uygulamalar** altında **Duyum**’u seçin. Kaldırma işlemi geçmişinizi, tercihlerinizi ve model önbelleğinizi korur.

**Önceki ZIP sürümünden geçiş** için eski uygulamayı kapatın, kurulumu tamamlayın ve Başlat menüsündeki kısayoldan açın. Eski taşınabilir klasör otomatik silinmez. Yeni kurulum mevcut kullanıcı ayarlarınızı kullanır. `Python.Runtime.Loader.Initialize` hatasını veren ZIP’ten DLL kopyalamanız gerekmez. Kurulum programı bağımlılıkları kendi paketinden yükler.

## Toplantı ve dosya

- Zoom veya Meet’in çıkışını Windows’un varsayılan aygıtıyla eşleştirin. **Sistem sesi** bu çıkıştaki tüm uygulamaları kapsar. Katılımcılardan izin alın.
- Yalnızca varsayılan mikrofondan ses almak için **Yalnızca mikrofon** seçin. Sistem sesini de almak için **Sistem + mikrofon** seçin. Gerekiyorsa Windows Ayarları → Gizlilik ve güvenlik → Mikrofon altında masaüstü uygulamalarına erişim verin. Aygıt değiştirirken oturumu durdurup yeniden başlatın.
- **Dosya** sekmesinde WAV, MP3, M4A veya MP4 seçebilirsiniz. Biçim desteği Windows’ta kurulu kodeklere bağlıdır.
- **Ayarlar** bölümünde varsayılan **TinyASR** ile **whisper.cpp** (Large v3 Turbo Q5_0, 574 MB) arasında geçiş yapabilirsiniz. Seçim hem canlı konuşma hem dosyalar için geçerlidir. TinyASR için konuşma dilini seçin. Otomatik dil algılama whisper.cpp ile çalışır.
- **Kişileri ayır** başlangıçta kapalıdır. Açarsanız ilk kullanımda yaklaşık 492 MB Sortformer v2.1 indirilir. Model en fazla dört kişiyi etiketler. Etiketler tahmindir.

Modelleri Ayarlar’dan veya ilk kullanımda indirin. İndirme tamamlanınca çevrimdışı çalışabilirsiniz. Varsayılan model önbelleği `%USERPROFILE%\.cache\huggingface\hub`, tercihler ve isteğe bağlı metin geçmişi `%LOCALAPPDATA%\Duyum` dizinindedir. Canlı ses ve dosyadan çözülen ses bellekte işlenir.

## Kaynaktan derleme

PowerShell 7.4+, Git, Node.js 24, uv, Rust (x86_64-pc-windows-msvc), Visual Studio C++ Build Tools ve Windows SDK gerekir. Kurulum dosyası üretmek için Türkçe dil dosyasını da içeren [Inno Setup](https://jrsoftware.org/inno-setup/downloads) 6.5 veya üzerini kurun. Derleyici standart bir konumda değilse `ISCC.exe` dizinini PATH’e ekleyin. Proje kökünde PowerShell ile çalıştırın.

```powershell
git switch feature/windows
.\install.ps1
```

Betik Python 3.12 ortamını kurar, arayüzü ve yerel yardımcıları derler, uygulamayı açar. Yalnızca geliştirme ortamını hazırlamak için `.\install.ps1 -NoLaunch` kullanın. Taşınabilir uygulama için `.\package.ps1` çalıştırın. Çıktı `work\dist\Duyum\` klasöründe oluşur. Kurulum sırasında tanıma modeli indirilmez.

[build-setup.ps1](../build-setup.ps1) uygulamayı derleyip [Inno Setup betiği](../platforms/windows/Duyum.iss) ile kurulum dosyasını oluşturur.

~~~powershell
.\build-setup.ps1
~~~

`.\package.ps1` ile üretilmiş güncel bir uygulamanız varsa `.\build-setup.ps1 -Prepared` ile yalnızca paketleyebilirsiniz. Çıktılar `work\dist\` altında `Duyum-<sürüm>-Windows-x64-Setup.exe` ve `.exe.sha256` dosyalarıdır. Yerelde `VERSION`, etiketli derlemede `vX.Y.Z` etiketi kullanılır. Paketleme sırasında kaynak ağacındaki `VERSION` değişmez.

Ortak Python bileşenleri `core/`, platforma özel kod ve paket tanımları `platforms/windows/` ve `platforms/macos/`, ortak arayüz `ui/` altındadır.

## Doğrulama

Windows CI, Windows Server 2025 x64 üzerinde çalışır. Kurulum testi, geçici bir önceki sürümü kurup günceller. Kısayolları ve kayıtlı uygulama sürümünü doğrular. Sonra kurulu uygulamanın WebView2 penceresini, React ile Python arasındaki bağlantıyı ve her iki motorun aynı ses dosyasını çevrimdışı işleyebildiğini sınar. Konuşmacı testi tek konuşmacılı bir örnek kullanır. Son adımda uygulama kaldırılır ve kullanıcı dosyalarının korunduğu kontrol edilir.

Geliştirme ortamında donanım gerektirmeyen testleri proje kökünde çalıştırabilirsiniz.

~~~powershell
$env:PYTHONPATH = '.'
$env:PYTHONUTF8 = '1'
node --test tests/transcript.test.mjs
foreach ($test in 'test_asr', 'test_live_modes', 'test_speakers', 'test_windows') {
    & .\.venv\Scripts\python.exe "tests\$test.py"
    if ($LASTEXITCODE) { throw "$test failed" }
}
~~~

Gerçek toplantı sesi ve mikrofon için Windows 11 üzerinde şu kontrolleri yapın.

1. Varsayılan çıkışta konuşma içeren bir kayıt oynatın. **Sistem sesi** modunda yalnızca kaydın metnini görmelisiniz.
2. **Sistem + mikrofon** ile kulaklık kullanarak konuşun. Kişi ayrımını açtığınızda kendi sesiniz **Sen** olarak görünmelidir.
3. Konuşurken **Durdur**’a basın. Son cümleyi ve geçmişe kaydedilen metni karşılaştırın.
4. Her iki motoru ve konuşmacı modelini indirdikten sonra bağlantıyı kesin. Aynı kaydı **Dosya** sekmesinden her iki motorla da işleyin.
