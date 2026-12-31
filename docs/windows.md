# Windows 11 x64 önizlemesi

Windows sürümü aynı React arayüzünü ve transkripsiyon akışını kullanır. Kaynaklar `feature/windows` dalındadır. macOS kurulum paketleri Windows bileşenlerini içermez.

## Çalıştırma

[Windows x64 iş akışında](https://github.com/EmirhanDoke/Duyum/actions/workflows/windows.yml?query=branch%3Afeature%2Fwindows) başarılı bir çalışmanın **Artifacts** bölümünden `Duyum-windows-x64` arşivini indirin. GitHub oturumu gerekir. Arşivin tamamını açıp `Duyum.exe` dosyasını çalıştırın. Yanındaki `_internal` klasörünü koruyun. Bu önizleme imzasızdır.

Windows 11 x64, Edge WebView2 Runtime ve Media Foundation gerekir. Windows N sürümlerinde Media Feature Pack gerekebilir.

## Toplantı ve dosya

- Zoom veya Meet’in çıkışını Windows’un varsayılan aygıtıyla eşleştirin. **Sistem sesi** bu çıkıştaki tüm uygulamaları kapsar. Katılımcılardan izin alın.
- Kendi sesiniz için **Sistem + mikrofon** seçin. Gerekiyorsa Windows Ayarları → Gizlilik ve güvenlik → Mikrofon altında masaüstü uygulamalarına erişim verin. Aygıt değiştirirken oturumu durdurup yeniden başlatın.
- **Dosya** sekmesinde WAV, MP3, M4A veya MP4 seçebilirsiniz. Biçim desteği Windows’ta kurulu kodeklere bağlıdır.
- **Ayarlar** bölümünde varsayılan **TinyASR** ile **whisper.cpp** (Large v3 Turbo Q5_0, 574 MB) arasında geçiş yapabilirsiniz. Seçim hem canlı konuşma hem dosyalar için geçerlidir. TinyASR için konuşma dilini seçin. Otomatik dil algılama whisper.cpp ile çalışır.
- **Kişileri ayır** başlangıçta kapalıdır. Açarsanız ilk kullanımda yaklaşık 492 MB Sortformer v2.1 indirilir. Model en fazla dört kişiyi etiketler. Etiketler tahmindir.

Modelleri Ayarlar’dan veya ilk kullanımda indirin. İndirme tamamlanınca çevrimdışı çalışabilirsiniz. Varsayılan model önbelleği `%USERPROFILE%\.cache\huggingface\hub`, tercihler ve isteğe bağlı metin geçmişi `%LOCALAPPDATA%\Duyum` dizinindedir. Canlı ses ve dosyadan çözülen ses bellekte işlenir.

## Kaynaktan derleme

PowerShell 7.4+, Git, Node.js 24, uv, Rust (x86_64-pc-windows-msvc), Visual Studio C++ Build Tools ve Windows SDK gerekir. Proje kökünde PowerShell ile çalıştırın.

```powershell
git switch feature/windows
.\install.ps1
```

Betik Python 3.12 ortamını kurar, arayüzü ve yerel yardımcıları derler, uygulamayı açar. Yalnızca geliştirme ortamını hazırlamak için `.\install.ps1 -NoLaunch` kullanın. Taşınabilir uygulama için `.\package.ps1` çalıştırın. Çıktı `work\dist\Duyum\` klasöründe oluşur. Kurulum sırasında tanıma modeli indirilmez.

Ortak Python bileşenleri `core/`, platforma özel kod ve paket tanımları `platforms/windows/` ve `platforms/macos/`, ortak arayüz `ui/` altındadır.

## Doğrulama

Windows CI, Windows Server 2025 x64 üzerinde çalışır. Birim testlerinin yanında paketlenmiş WebView2 penceresini, React ile Python arasındaki bağlantıyı ve her iki motorun aynı ses dosyasını çevrimdışı işleyebildiğini sınar. Konuşmacı testi tek konuşmacılı bir örnek kullanır.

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
