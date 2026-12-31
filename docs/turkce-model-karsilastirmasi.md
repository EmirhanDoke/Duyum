# Türkçe dosya transkripsiyonu karşılaştırması

Apple M5 ve 16 GB birleşik belleğe sahip bir Mac’te, Duyum’un dosya transkripsiyonu ile ölçüldü. Her iki motor aynı 333,06 saniyelik Türkçe WAV dosyasını işledi.

| Motor | Süre, ortanca | Tepe bellek, ortanca | Kelime hatası | Kelime hata oranı |
| --- | ---: | ---: | ---: | ---: |
| MLX Whisper Large v3 Turbo | 13,327 sn | 2.526 MB | 51 | %11,59 |
| TinyASR TR-AZ | 3,001 sn | 340 MB | 56 | %12,73 |

Bu kayıtta TinyASR yaklaşık 4,4 kat hızlıydı ve tepe bellek kullanımı yaklaşık %87 daha düşüktü. Whisper’ın kelime hata oranı 1,14 yüzde puan daha düşüktü. Okunmuş, tek konuşmacılı kısa parçalarla yapılan bu test, canlı toplantı gecikmesini, üst üste konuşmayı veya konuşmacı ayrımının doğruluğunu ölçmez.

## Ölçüm yöntemi

- **Veri** — [Google FLEURS](https://huggingface.co/datasets/google/fleurs) Türkçe test kümesindeki [ses arşivi](https://huggingface.co/datasets/google/fleurs/tree/main/data/tr_tr/audio) sırasına göre [test.tsv](https://huggingface.co/datasets/google/fleurs/blob/main/data/tr_tr/test.tsv) içinde karşılığı olan ilk 24 farklı cümle kimliği alındı. Her cümlenin ilk kaydı kullanıldı. Sesler 16 kHz mono PCM16 biçimine dönüştürüldü, her birinin sonuna 1,2 saniye sessizlik eklendi. Kayıtlar ve referans metni repoya eklenmedi. Verinin lisansı [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Koşullar** — Her çalıştırmada ayrı bir Python süreci açıldı. Her iki motorun ağırlıkları diskte hazırdı. Ölçüm oturum başlatma, modelin belleğe alınması, dosya çözme, konuşma algılama ve metne çevirme sürelerini içerir. İndirme, grafik arayüz, Python sürecinin açılışı ve geçmişe kaydetme hariçtir. Duyum her iki motor için aynı 26 ses parçasını işledi.
- **Bellek** — Duyum’un bellek göstergesiyle aynı yöntem kullanıldı. Ana sürecin ve doğrudan başlattığı yardımcı süreçlerin macOS bellek kullanımı (`phys_footprint`) yaklaşık 25 ms aralıklarla örneklendi. Değerler her çalıştırmadaki en yüksek örneği gösterir. 1 MB = 1.000.000 bayt.
- **Doğruluk** — Türkçe büyük ve küçük harfler eşitlendi. Noktalama ve kesme işaretleri yok sayıldı. Sayıların yazılı ve rakam biçimleri eşitlenmedi. Kelime hata oranı (WER), ekleme, silme ve değiştirme sayıları toplamının 440 referans kelimesine bölünmesiyle hesaplandı. Düşük değer daha iyidir.

| Motor | Üç çalıştırmanın süreleri (sn) | Tepe bellek (MB) |
| --- | --- | --- |
| MLX Whisper | 13,586 · 13,327 · 13,249 | 2.526 · 2.526 · 2.526 |
| TinyASR | 3,392 · 2,894 · 3,001 | 340 · 340 · 340 |

Birleşik WAV dosyasının SHA-256 değeri `4de5d0270f8d53162a9928e3b7b9fa81b3f6e62cc0f781272d21cfd1ce2117cc` idi.

## Kendi Türkçe kaydınızla ölçme

Kaynak kod için derleme adımlarını tamamlayın. Ayarlar’dan iki motorun da Türkçe için yüklü olduğunu kontrol edin. Aynı PCM WAV dosyasını ve doğru metni içeren UTF-8 dosyasını iki komuta da verin. Ölçüm betiği dosyayı ya da sonucu geçmişe yazmaz.

```bash
export PYTHONPATH=. HF_HUB_OFFLINE=1
.venv/bin/python tests/benchmark_asr.py whisper work/kayit.wav work/referans.txt
.venv/bin/python tests/benchmark_asr.py tinyasr work/kayit.wav work/referans.txt
```
