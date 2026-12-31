import {createContext, useContext} from 'react'

const strings = {
  interfaceLanguage: ['Arayüz dili', 'Interface language'],
  memory: ['Bellek', 'Memory'],
  memoryHint: ['Duyum ve doğrudan başlattığı yardımcı süreçlerin bellek kullanımı', 'Memory used by Duyum and its helper processes'],
  memoryLabel: ['Bellek kullanımı', 'Memory usage'],
  themePicker: ['Tema seç, etkin tema', 'Choose theme, current theme'],
  theme: ['Tema', 'Theme'],
  appearance: ['Görünüm', 'Appearance'],
  light: ['Açık', 'Light'],
  dim: ['Hafif karanlık', 'Dim'],
  dark: ['Karanlık', 'Dark'],
  fileEmpty: ['Transkript burada görünecek', 'Your transcript will appear here'],
  ready: ['Transkripsiyona hazır', 'Ready to transcribe'],
  noSpeech: ['Konuşma algılanmadı', 'No speech detected'],
  listening: ['Konuşma bekleniyor…', 'Waiting for speech…'],
  allowAudio: ['Mac’inizde sistem sesi iznini onaylayın.', 'Allow system audio recording on your Mac.'],
  transcript: ['Transkript', 'Transcript'],
  transcriptText: ['Transkript metni', 'Transcript text'],
  draft: ['Taslak', 'Draft'],
  startHint: ['Başlat’a bastığınızda konuşmalar burada görünecek.', 'Press Start to see the conversation here.'],
  actions: ['Transkript işlemleri', 'Transcript actions'],
  copy: ['Kopyala', 'Copy'],
  export: ['Dışa aktar', 'Export'],
  omitTime: ['Zaman damgalarını ekleme', 'Omit timestamps'],
  srtTiming: ['SRT için zaman damgaları gerekir.', 'SRT requires timestamps.'],
  version: ['Sürüm', 'Version'],
  pdf: ['PDF belgesi (.pdf)', 'PDF document (.pdf)'],
  rtf: ['Zengin metin (.rtf)', 'Rich text (.rtf)'],
  txt: ['Metin (.txt)', 'Text (.txt)'],
  srt: ['Altyazı (.srt)', 'Subtitles (.srt)'],
  mainMenu: ['Ana menü', 'Main menu'],
  live: ['Canlı toplantı', 'Live meeting'],
  file: ['Ses dosyası', 'Audio file'],
  history: ['Geçmiş', 'History'],
  help: ['Nasıl kullanılır?', 'How to use Duyum'],
  settings: ['Ayarlar', 'Settings'],
  historyError: ['Geçmiş yüklenemedi.', 'Could not load history.'],
  connectionError: ['Uygulama bağlantısı kesildi.', 'Lost connection to the app.'],
  actionError: ['İşlem tamamlanamadı.', 'Could not complete the action.'],
  modeError: ['Çalışma modu kaydedilemedi. Lütfen tekrar deneyin.', 'Could not save the transcription mode. Please try again.'],
  localeError: ['Arayüz dili kaydedilemedi.', 'Could not save the interface language.'],
  themeError: ['Tema değişti ancak tercih kaydedilemedi.', 'Theme changed, but the preference could not be saved.'],
  readError: ['Kayıt açılamadı.', 'Could not open this transcript.'],
  speechLanguage: ['Konuşma dili', 'Spoken language'],
  stop: ['Durdur', 'Stop'],
  cancel: ['İptal et', 'Cancel'],
  choose: ['Dosya seç', 'Choose file'],
  start: ['Başlat', 'Start'],
  transcribe: ['Metne çevir', 'Transcribe'],
  hideMenu: ['Menüyü kapat', 'Close menu'],
  showMenu: ['Menüyü aç', 'Open menu'],
  navigation: ['Gezinme', 'Navigation'],
  transcription: ['Canlı transkripsiyon', 'Live transcription'],
  elapsed: ['Geçen süre', 'Elapsed time'],
  diarize: ['Kişileri ayır', 'Label speakers'],
  audioSource: ['Ses kaynağı', 'Audio source'],
  system: ['Sistem sesi', 'System audio'],
  micOnly: ['Yalnızca mikrofon', 'Microphone only'],
  allowMic: ['Mikrofon erişimine izin verin.', 'Allow microphone access.'],
  both: ['Sistem + mikrofon', 'System + mic'],
  back: ['Geçmişe dön', 'Back to history'],
  openFolder: ['Klasörü aç', 'Open folder'],
  delete: ['Sil', 'Delete'],
  pickFile: ['Bir ses dosyası seçin', 'Choose an audio file'],
  changeFile: ['Dosyayı değiştir', 'Change file'],
  searchTitle: ['Başlığa göre ara', 'Search by title'],
  searchHistory: ['Geçmişte ara', 'Search history'],
  noMatch: ['Eşleşen kayıt yok', 'No matching transcripts'],
  noHistory: ['Henüz transkript yok', 'No transcripts yet'],
  copied: ['Metin kopyalandı', 'Transcript copied'],
  clipboardError: ['Panoya erişilemedi', 'Clipboard unavailable'],
  saved: ['Dosya kaydedildi', 'File saved'],
  confirmDelete: ['Transkript silinsin mi?', 'Delete transcript?'],
  helpTitle: ['Duyum nasıl kullanılır?', 'How to use Duyum'],
  close: ['Kapat', 'Close'],
  recognition: ['Konuşma tanıma motoru', 'Speech recognition engine'],
  download: ['İndir', 'Download'],
  installed: ['Yüklü', 'Installed'],
  notInstalled: ['Yüklü değil', 'Not installed'],
  autoDownload: ['Başlattığınızda eksik model otomatik indirilir.', 'If missing, the model downloads when you start.'],
  smallHint: ['TinyASR seçtiğiniz dil paketini kullanır. Otomatik dil algılama için MLX Whisper’ı seçin.', 'TinyASR uses the selected language pack. For automatic language detection, select MLX Whisper.'],
  engineError: ['Motor seçimi kaydedilemedi.', 'Could not save the engine selection.'],
  modelError: ['Model durumu okunamadı.', 'Could not check the model status.'],
  downloadError: ['Model indirilemedi. Bağlantınızı ve boş disk alanını kontrol edip tekrar deneyin.', 'Download failed. Check your connection and disk space, then retry.'],
  liveMode: ['Canlı transkripsiyon modu', 'Live transcription mode'],
  standard: ['Standart', 'Standard'],
  optimized: ['Optimize', 'Optimized'],
  optimizedHint: ['Ses analizi ve metne çevirme paralel çalışır. Taslaklar daha sık güncellenir ve güç tüketimi artabilir.', 'Audio analysis and transcription run in parallel. Drafts update more often and may use more power.'],
  standardHint: ['Ses analizi ve metne çevirme sırayla çalışır. Taslaklar yaklaşık 2 saniyede bir güncellenir.', 'Audio analysis and transcription run in sequence. Drafts update about every 2 seconds.'],
  stopFirst: ['Modu değiştirmek için oturumu durdurun.', 'Stop the session to change modes.'],
  autoSave: ['Geçmişe otomatik kaydet', 'Automatically save to history'],
  saveHint: ['Tamamlanan metinleri yalnızca bu Mac’te tutar.', 'Keeps completed transcripts on this Mac only.'],
  preferencesHint: ['Arayüz dili, motor, mod ve tema kaydedilir. Konuşma dili ve otomatik kayıt yalnızca bu oturum için geçerlidir.', 'Duyum remembers your interface language, engine, mode and theme. Spoken language and auto-save apply to this session only.'],
  modelHint: ['Model Mac’inizde çalışır. İlk indirmeden sonra konuşmalar internet bağlantısı olmadan da işlenebilir.', 'The model runs on your Mac. After the first download, you can transcribe offline.'],
  speakersHint: ['“Kişileri ayır” canlı toplantılarda ve dosyalarda en fazla dört konuşmacıyı etiketler. Metni seçtiğiniz motor üretir.', '“Label speakers” distinguishes up to four speakers in meetings and files. Your selected engine transcribes the speech.'],
  deleteHint: ['Bu metin Mac’inizdeki Duyum geçmişinden kalıcı olarak silinecek.', 'This will permanently remove the transcript from Duyum’s history on this Mac.'],
  dismiss: ['Vazgeç', 'Cancel'],
  meetingAudio: ['Toplantı sesi', 'Meeting audio'],
  meetingHelp: ['Katılımcıların iznini alın. Zoom veya Meet’te toplantıyı açın ve Başlat’a basın. Diğer uygulamaların sesleri de dahil olur.', 'Get the participants’ consent. Open the meeting in Zoom or Meet and press Start. Audio from other apps is also included.'],
  permissions: ['macOS izinleri', 'macOS permissions'],
  permissionsHelp: ['Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünden Duyum’a izin verin. Gerekirse uygulamayı yeniden açın. Görüntü kaydedilmez.', 'Allow Duyum in System Settings → Privacy & Security → Screen & System Audio Recording. Reopen the app if needed. Duyum does not record video.'],
  labelsHelp: ['“Kişileri ayır” seçeneğini toplantı veya dosya için ayrı ayrı açabilirsiniz. Sortformer her oturumda en fazla dört kişiye numara verir. Üst üste konuşmalar veya çok kısa yanıtlar yanlış etiketlenebilir. Ses dosyası oluşturulmaz.', 'Turn on “Label speakers” separately for meetings and files. Sortformer numbers up to four speakers per session. Overlapping speech or short replies may be labeled incorrectly. Duyum does not save audio.'],
  yourVoice: ['Kendi sesiniz', 'Your voice'],
  micHelp: ['“Yalnızca mikrofon” sistem sesini almaz. Kişi ayrımı açıksa mikrofonun duyduğu konuşmacılar numaralanır. “Sistem + mikrofon” modunda mikrofon “Sen” olarak etiketlenir. Toplantıda kendinizi sessize alsanız bile Duyum mikrofonu dinlemeye devam eder.', '“Microphone only” skips system audio. Speaker labeling numbers the people heard through the microphone. With “System + mic”, the microphone is labeled “You” when speaker labeling is on. Muting yourself in the meeting app does not mute your microphone in Duyum.'],
  saveText: ['Metni kaydetme', 'Saving transcripts'],
  saveHelp: ['Durdur’a basıp son satırın tamamlanmasını bekleyin. Dışa aktar menüsünden PDF, zengin metin (RTF), TXT veya SRT seçin.', 'Press Stop and wait for the last line to finish. Choose PDF, rich text (RTF), TXT or SRT from the Export menu.'],
}

const status = {
  speakers: ['Kişi ayrımı hazırlanıyor', 'Preparing speaker labels'],
  idle: ['Hazır', 'Ready'],
  loading: ['Model yükleniyor', 'Loading model'],
  downloading: ['Model indiriliyor', 'Downloading model'],
  permission: ['İzin bekleniyor', 'Waiting for permission'],
  live: ['Dinleniyor', 'Listening'],
  file: ['İşleniyor', 'Transcribing'],
  finishing: ['Tamamlanıyor', 'Finishing'],
  done: ['Tamamlandı', 'Done'],
  cancelled: ['İptal edildi', 'Canceled'],
  error: ['Durduruldu', 'Stopped'],
}

const speech = {
  tr: ['Türkçe', 'Turkish'], auto: ['Otomatik', 'Auto'], en: ['İngilizce', 'English'],
  de: ['Almanca', 'German'], fr: ['Fransızca', 'French'], es: ['İspanyolca', 'Spanish'],
  it: ['İtalyanca', 'Italian'], ru: ['Rusça', 'Russian'], ar: ['Arapça', 'Arabic'],
  nl: ['Felemenkçe', 'Dutch'], ja: ['Japonca', 'Japanese'], zh: ['Çince', 'Chinese'],
}

if (document.documentElement.dataset.platform === 'windows') {
  Object.assign(strings, {
    allowAudio: ['Varsayılan ses aygıtı açılıyor.', 'Opening the default audio device.'],
    smallHint: ['TinyASR seçtiğiniz dil paketini kullanır. Otomatik dil algılama için whisper.cpp’yi seçin.', 'TinyASR uses the selected language pack. For automatic language detection, select whisper.cpp.'],
    saveHint: ['Tamamlanan metinleri yalnızca bu bilgisayarda tutar.', 'Keeps completed transcripts on this PC only.'],
    modelHint: ['Model bilgisayarınızda çalışır. İlk indirmeden sonra çevrimdışı kullanabilirsiniz.', 'Models run on your PC. You can transcribe offline after the first download.'],
    deleteHint: ['Bu metin Duyum geçmişinden kalıcı olarak silinecek.', 'This will permanently remove the transcript from Duyum’s history.'],
    permissions: ['Windows ses ayarları', 'Windows audio settings'],
    permissionsHelp: ['Toplantı uygulamasında Windows’un varsayılan çıkışını seçin. Mikrofon için Ayarlar → Gizlilik ve güvenlik → Mikrofon bölümünden masaüstü uygulamalarına izin verin.', 'Use the Windows default output in your meeting app. For the microphone, allow desktop apps under Settings → Privacy & security → Microphone.'],
  })
  strings.speakersHint = strings.speakersHint.map((text, i) => text + (i
    ? ' First use downloads about 492 MB.'
    : ' İlk kullanımda yaklaşık 492 MB indirilir.'))
  status.permission = ['Ses aygıtı açılıyor', 'Opening audio device']
  status.speakers = ['Kişi ayrımı hazırlanıyor · İlk kullanımda 492 MB indirilir', 'Preparing speaker labels · 492 MB on first use']
}

function dictionary(language) {
  const en = language === 'en'
  const pick = pairs => Object.fromEntries(Object.entries(pairs).map(([key, values]) => [key, values[en ? 1 : 0]]))
  return {
    ...pick(strings),
    language,
    locale: en ? 'en-GB' : 'tr-TR',
    status: pick(status),
    languages: Object.entries(pick(speech)).map(([value, label]) => ({value, label})),
    count: n => en ? n + (n === 1 ? ' transcript' : ' transcripts') : n + ' kayıt',
    // Keep stored titles, file names and transcripts in their original form.
    title: item => en && item.kind === 'live'
      ? item.title.replace(/^Toplantı · /, 'Meeting · ') : item.title,
    source: src => en ? ({Sen: 'You', Sistem: 'System', Mikrofon: 'Microphone', Dosya: 'File'}[src]
      ?? src.replace(/^Kişi (\d+)$/, 'Speaker $1')) : src,
  }
}

export const translations = {tr: dictionary('tr'), en: dictionary('en')}
export const Interface = createContext(translations.tr)
export const useText = () => useContext(Interface)
