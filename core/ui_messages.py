"""Display text for the UI and exports. Stored transcript rows keep their original labels."""

SOURCES = {'Sen': 'You', 'Sistem': 'System', 'Mikrofon': 'Microphone', 'Dosya': 'File'}

MESSAGES = {
    'SRT için zaman damgaları gerekir.': 'SRT requires timestamps.',
    'Geçersiz ses kaynağı.': 'Invalid audio source.',
    'Toplantı metni “Mikrofon” etiketiyle devam edecek.': 'Transcription will continue with the “Microphone” label.',
    'Mikrofon bulunamadı.': 'No microphone was found.',
    'Mikrofon açılamadı. Ses girişini kontrol edin.': 'Could not open the microphone. Check your audio input.',
    'Mikrofon bağlantısı kesildi.': 'The microphone was disconnected.',
    'Varsayılan ses çıkışı açılamadı.': 'Could not open the default output device.',
    'Mikrofon açılamadı. Windows gizlilik ayarlarını kontrol edin.': 'Could not open the microphone. Check Windows privacy settings.',
    'Sortformer çalıştırılamadı.': 'Could not run Sortformer.',
    'Konuşma dilini seçin.': 'Select the spoken language.',
    'Tanıma motoru değiştirilemedi.': 'Could not switch the recognition engine.',
    'Önce geçerli işlemin bitmesini bekleyin.': 'Wait for the current operation to finish.',
    'Model indirilemedi. İnternet bağlantısını ve boş disk alanını kontrol edip tekrar deneyin.':
        'Model download failed. Check your internet connection and free disk space, then retry.',
    'Geçersiz arayüz dili.': 'Invalid interface language.',
    'Geçersiz çalışma modu.': 'Invalid transcription mode.',
    'Modu değiştirmek için önce oturumu durdurun.': 'Stop the session before changing modes.',
    'Geçersiz tema.': 'Invalid theme.',
    'Geçmiş klasörü açılamadı.': 'Could not open the history folder.',
    'Oturum başlatılamadı.': 'Could not start the session.',
    'Ses dosyasını yeniden seçin.': 'Please select the audio file again.',
    'Ses işlenemedi.': 'Could not process audio.',
    'Geçmişe kaydedilemedi. Metni dışa aktarabilirsiniz.': 'Could not save to history. You can still export the transcript.',
    'Geçersiz kayıt.': 'Invalid history entry.',
    'Geçersiz dosya biçimi.': 'Invalid file format.',
    'Dosya uzantısı .{fmt} olmalı.': 'The file extension must be .{fmt}.',
    'Dosya okunurken ses akışı kesildi.': 'The audio stream stopped while reading the file.',
    'Dosyada okunabilir bir ses parçası bulunamadı.': 'No readable audio track was found in the file.',
    'Ses bağlantısı kesildi.': 'Audio disconnected.',
    'Geçersiz ses paketi.': 'Invalid audio packet.',
    'Ses işleme kuyruğu doldu. Diğer yoğun uygulamaları kapatıp tekrar deneyin.':
        'The audio queue is full. Close other resource-intensive apps and try again.',
    'Sortformer yüklenemedi.': 'Could not load Sortformer.',
    'İptal edildi.': 'Canceled.',
    'Sortformer yanıt vermedi.': 'Sortformer did not respond.',
    'Sortformer kapandı.': 'Sortformer stopped.',
    'Sortformer bağlantısı kesildi.': 'Lost connection to Sortformer.',
    'Geçersiz Sortformer yanıtı.': 'Invalid response from Sortformer.',
    'Konuşmacı analizi gecikti.': 'Speaker analysis fell behind.',
    'Mikrofon sesi dönüştürülemedi. Mac’in ses girişini kontrol edin.':
        'Could not convert microphone audio. Check your Mac’s audio input.',
    'Ses biçimi dönüştürülemedi. Mac’in ses çıkışını kontrol edin.':
        'Could not convert the audio. Check your Mac’s audio output.',
    'Dosya yolu eksik.': 'Missing file path.',
    'Mikrofon erişimi kapalı. Sistem Ayarları → Gizlilik ve Güvenlik → Mikrofon bölümünden izin verin veya mikrofonu kapatın.':
        'Allow microphone access in System Settings → Privacy & Security → Microphone or turn off the microphone.',
    'Bağlı ekran bulunamadı.': 'No connected display found.',
    'Sistem sesi erişimi kapalı. Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünde Duyum’a izin verip uygulamayı yeniden açın. İzin zaten açıksa eski kaydı kaldırıp Uygulamalar klasöründeki Duyum’u ekleyin.':
        'Allow Duyum in System Settings → Privacy & Security → Screen & System Audio Recording, then reopen Duyum. If already enabled, remove the old entry and add Duyum from Applications.',
    'Dosya açılamadı. Ses biçimi bu Mac’te desteklenmiyor veya dosya bozuk.':
        'Could not open the file. This Mac may not support its audio format, or the file may be damaged.',
    'Ses dönüşümü tamamlanamadı.': 'Could not finish converting the audio.',
    'Ses 16 kHz mono biçimine dönüştürülemedi.': 'Could not convert audio to 16 kHz mono.',
    'Dosyanın kalan kısmı kişi ayrımı olmadan işlenecek.': 'The rest of the file will be transcribed without speaker labels.',
    'Toplantı metni “Sistem” etiketiyle devam edecek.': 'Transcription will continue with the “System” label.',
}


def source(label, language):
    if language != 'en':
        return label
    if label.startswith('Kişi ') and label[5:].isdigit():
        return 'Speaker ' + label[5:]
    return SOURCES.get(label, label)


def message(text, language):
    if language != 'en' or not text:
        return text
    # Preserve additional error details returned by macOS.
    for prefix, translated in (('Ses akışı kesildi.', 'Audio stream interrupted.'),
                               ('Sistem sesi alınamadı.', 'Could not capture system audio.')):
        if text.startswith(prefix):
            return translated + text[len(prefix):]
    return MESSAGES.get(text.strip(), text)
