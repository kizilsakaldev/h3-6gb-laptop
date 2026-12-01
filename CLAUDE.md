# Kurulum talimatı (yapay zekâ asistanı için)

Kullanıcı Türkçe konuşuyor; açıklamaları sade ve kısa yap. Adımları sırayla uygula, her adımın kontrolünü geç, sonra ilerle. Windows'ta çalışıyorsun. Bir adım yarıda kesilirse aynı adımı yeniden çalıştır; indirmeler kaldığı yerden devam eder.

## 0. Ön kontrol
- `nvidia-smi`: NVIDIA kart ve en az 6 GB VRAM. Değilse kullanıcıya söyle: yöntem NVIDIA (CUDA) altyapısına göre yazılmış.
- Toplam RAM en az 16 GB. 32 GB altındaysa 32B kodlayıcıyı (adım 5) kurma, bunu kullanıcıya söyle.
- Kurulum diski NVMe olmalı, ~130 GB boş yer (32B için +17 GB).
- `python --version` (3.12), `git`, `ffmpeg -version`. Eksikleri kullanıcıyla birlikte kur.
- Laptopsa kullanıcıya öner: ekranı işlemcinin dahili grafiğine versin (ASUS'ta Standart mod; başka markalarda Hybrid / MSHybrid / Optimus). Kartta ~yarım GB yer açar, sıcaklığı düşürür.

## 1. Sanal bellek (kullanıcı yapar)
Kullanıcıdan şunu yapmasını iste ve bekle: `sysdm.cpl` → Gelişmiş → Performans Ayarları → Gelişmiş → Sanal bellek → Değiştir → otomatik yönetimi kapat → kurulum diskinde **Özel boyut: 32768 / 49152 MB** → Ayarla → yeniden başlat. Sebep: sunucu açılırken ~34 GB sanal bellek istiyor; otomatik ayarda `torch_cpu.dll` erişim hatasıyla çöküyor.

## 2. Video modeli
```
git clone https://github.com/animede/Diffusers_minimax-h3.git
git -C Diffusers_minimax-h3 checkout 531260a586532f39d9e6c7bc878f8785e2f8cec7
git -C Diffusers_minimax-h3 apply --check ..\patches\0001-32b-kodlayici-ve-pih3.patch
git -C Diffusers_minimax-h3 apply ..\patches\0001-32b-kodlayici-ve-pih3.patch
Diffusers_minimax-h3\scripts\install.bat
Diffusers_minimax-h3\venv\Scripts\python.exe Diffusers_minimax-h3\scripts\prepare_lowvram.py
```
Yama yolu bu repo köküne göredir. pip torch indirmesi bozuk gelirse `--no-cache-dir` ile yeniden indir. `prepare_lowvram.py` ~66 GB'ı parça parça indirip sıkıştırır, saatler sürebilir; kullanıcıya süreyi söyle.

## 3. PI-H3 hızlandırıcı
```
Diffusers_minimax-h3\venv\Scripts\python.exe pih3_hazirla.py
```
2 adımlık adaptörü ve `pih3\pruned_adaln_parcalari.safetensors` dosyasını (~19 MB) indirir; log `BITTI` der. Açmak için video sunucusuna `H3_PIH3=1`, `H3_TURBO_LORA=0`, `H3_CACHE=none` ver. Model videoyu 3 aşama yerine 2 aşamada bitirir; kalitede çok az kayıp, bizim laptopta 6 sn'lik klip ~15 dk → ~11 dk.

## 4. Görsel modeli (H3-Image, ilk ve son kareler)
```
git clone https://github.com/animede/minimax-h3-image-server.git
git -C minimax-h3-image-server checkout 982024b
git -C minimax-h3-image-server apply ..\patches\0002-h3-image-6gb-ve-4b.patch
cd minimax-h3-image-server
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-windows.txt
.venv\Scripts\python.exe scripts\prepare_models.py
```
Sunucu `run.bat` ile `http://127.0.0.1:8633` adresinde açılır. 6 GB için bu ortam değişkenleriyle aç:
`H3IMG_TRANSFORMER_QUANT=int8pc`, `H3IMG_STEPS=6`, `H3IMG_VAE_ON_GPU=0`, `H3IMG_EMBED_ON_GPU=0`, `H3IMG_VRAM_RESERVE_GB=0.0`, `H3IMG_PAGE_CACHE_MAX_GB=12`, `H3IMG_REFERENCE_MAX_MEGAPIXELS=50`, `H3IMG_VISION_PER_IMAGE=1`, `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.
4B kodlayıcı (varsayılan, karakter referansına daha sadık): `Qwen/Qwen3-VL-4B-Instruct` ve `NicoLab28/ClipProj-MiniMax-H3` (`mmh3-4b-ClipProj.safetensors`) indir; `H3IMG_TE_PROJ=<ClipProj .safetensors yolu>`, `H3IMG_TE_PROJ_MODEL=<Qwen3-VL-4B klasörü>` ver.
**Görsel ve video sunucusu 6 GB'a aynı anda sığmaz.** Birini kapat, 20–30 sn bekle, ötekini aç.

## 5. 32B metin kodlayıcı (isteğe bağlı, yalnız konuşma için, 32 GB RAM)
```
Diffusers_minimax-h3\venv\Scripts\python.exe te32_hazirla.py
```
Bitince `Diffusers_minimax-h3\models\prequant\te_bnb-4bit_prune1` (~16 GB) oluşur, log `BITTI` der. Kullanmak için video sunucusuna `H3_PROFILE=8gb`, `H3_TE_FILE32=1`, `H3_TE_PRUNE=1` ver; günlükte `'te_prune': True` görünmeli. Bu değişkenler yoksa sunucu 4B ile çalışır. Konuşma etiketi `<d>[Turkish] …</d>` yalnız 32B'de çalışır; 4B bu etiketi reddeder.

## 6. Test
Video sunucusunu `Diffusers_minimax-h3\run.bat` ile aç (PI-H3 değişkenleriyle), `http://127.0.0.1:8611` hazır olunca tek bir FL2VA test klibi üret (448x800, 5 sn). Süreyi kullanıcıya söyle. Kare yoksa önce H3-Image ile iki kare çiz.

## 7. Gece kuyruğu (kareler + videolar + puanlı galeri)
Kullanıcı sahne fikirlerini verir, gerisini sen kurarsın:
1. Her fikir için ilk ve son kare promptu ile video promptunu [PROMPT-KALIBI.md](PROMPT-KALIBI.md) ve [KURALLAR.md](KURALLAR.md)'ye göre yaz. Karakter varsa kullanıcının 4 referansını (önden, çaprazdan, yandan, tam boy) kullan.
2. Önce grubun bütün karelerini görsel sunucusuyla üret (2K, kare başına ~5–6 dk), sunucuyu kapat.
3. Sonra `kuyruk\<sahne>.json` dosyalarını yaz (örnek: `kuyruk\ornek-sahne.json.ornek`) ve `gece-baslat.bat` ile videoları üret. `python gece.py --kuru` ne üretileceğini listeler. `gece.py` video sunucusunu kendi açar ve her parçadan sonra yeniden başlatır (sunucu RAM'i tam bırakmıyor). PI-H3 için `gece.py` içindeki `SUNUCU_ENV`'ye `H3_PIH3=1`, `H3_TURBO_LORA=0`, `H3_CACHE=none` ekle; 32B gerekmiyorsa `H3_TE_FILE32` ve `H3_TE_PRUNE` satırlarını sil.
4. Sabah `ciktilar\index.html` galerisi açılır. Galeriye her klip için 1–7 puan ve not alanı ekle; kayıtları bir JSON dosyasında tut. Düşük puanlı ve notlu klipleri notu uygulayarak yeniden kuyruğa al; yüksek puanlıların prompt ve ayarlarını sonraki üretimlerde örnek olarak kullan.
5. Her klibi etiketleyip indeksle (sahne, karakter, eylem, ör. `#ayıkovalama #kızılsakal`), sonra kütüphanede aranabilsin.

## Bilinen sorunlar
- Bir modeli kapatıp hemen ötekini açma; RAM'in boşalması için 20–30 sn bekle.
- Klip en fazla 10 sn; 12 sn'de bellek hatası. Uzun sahne için zincir: son kare = sonraki klibin ilk karesi.
- CUDA out of memory: GPU kullanan diğer uygulamaları kapat; laptopta ekranı dahili GPU'ya ver, olmazsa `H3_VRAM_AUTO_CAP_MARGIN_GB=0.6` dene.
- Prompt yazarken [KURALLAR.md](KURALLAR.md) ve [PROMPT-KALIBI.md](PROMPT-KALIBI.md)'yi uygula.
