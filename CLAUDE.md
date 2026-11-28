# Kurulum talimatı (Claude için)

Kullanıcı Türkçe konuşuyor; açıklamaları sade ve kısa yap. Adımları sırayla uygula, her adımın kontrolünü geç, sonra ilerle. Windows'ta çalışıyorsun.

## 0. Ön kontrol
- `nvidia-smi`: NVIDIA kart ve VRAM. 6 GB altıysa kullanıcıya söyle.
- Toplam RAM. 32 GB altıysa 4B yoluna geç (adım 4'ü atla, adım 5'te 32B ayarlarını verme) ve bunu kullanıcıya söyle.
- Kurulum diskinin NVMe olduğunu ve en az ~80 GB boş yer olduğunu kontrol et.
- `python --version` (3.12), `git`, `ffmpeg -version`. Eksikleri kullanıcıya söyle, kurulumu birlikte yapın.

## 1. Sanal bellek (kullanıcı yapar)
Kullanıcıdan şunu yapmasını iste ve bekle: `sysdm.cpl` → Gelişmiş → Performans Ayarları → Gelişmiş → Sanal bellek → Değiştir → otomatik yönetimi kapat → kurulum diskinde **Özel boyut: 32768 / 49152 MB** → Ayarla → yeniden başlat. Sebep: sunucu açılırken ~34 GB sanal bellek istiyor; otomatik ayar küçülünce `torch_cpu.dll` erişim hatasıyla çöküyor.

## 2. Temel repo
```
git clone https://github.com/animede/Diffusers_minimax-h3.git
git -C Diffusers_minimax-h3 checkout 531260a586532f39d9e6c7bc878f8785e2f8cec7
```
Sonra `Diffusers_minimax-h3\scripts\install.bat` (venv + torch). pip torch indirmesi bozuk gelirse `--no-cache-dir` ile yeniden indir.

## 3. Model hazırlığı
`Diffusers_minimax-h3\venv\Scripts\python.exe Diffusers_minimax-h3\scripts\prepare_lowvram.py`
66 GB'ı parça parça indirip sıkıştırıyor, saatler sürebilir; yarıda kalırsa yeniden çalıştır, kaldığı yerden devam eder. Kullanıcıya süreyi söyle.

## 4. 32B metin kodlayıcı (32 GB RAM varsa)
```
git -C Diffusers_minimax-h3 apply ..\patches\0001-32b-metin-kodlayici-akitma.patch
Diffusers_minimax-h3\venv\Scripts\python.exe te32_hazirla.py
```
Yamanın yolu bu repo köküne göredir; `apply --check` ile önce dene. `te32_hazirla.py` bitince `Diffusers_minimax-h3\models\prequant\te_bnb-4bit_prune1` (~16 GB) oluşur, log `BITTI` der.

## 5. Sunucuyu aç ve test et
Ortam değişkenleri (32B yolu): `H3_PROFILE=8gb`, `H3_TE_FILE32=1`, `H3_TE_PRUNE=1`. Bunlar verilmezse sunucu hata vermeden 4B'ye düşer. 4B yolunda yalnız `run.bat` yeterli.
`run.bat` ile aç, `http://127.0.0.1:8611` hazır olunca tek bir FL2VA test klibi üret (448x800, 5 sn). Sunucu günlüğünde 32B yolu için `'te_prune': True` görünmeli. Süreyi kullanıcıya söyle.

## 6. Gece kuyruğu
`kuyruk\ornek-sahne.json.ornek` dosyasını kopyalayıp `.json` yap, kareleri kullanıcının görselleriyle değiştir. `python gece.py --kuru` ne üretileceğini listeler; `gece-baslat.bat` üretimi başlatır. `gece.py` sunucuyu kendi açar ve her parçadan sonra yeniden başlatır (sunucu RAM'i tam bırakmıyor). Sabah `ciktilar\index.html`.

## Bilinen sorunlar
- Bir modeli kapatıp hemen ötekini açma; RAM'in boşalması için 20–30 sn bekle.
- CUDA out of memory: başka GPU kullanan uygulamaları kapat; laptopta ekran dahili GPU'daysa `H3_VRAM_AUTO_CAP_MARGIN_GB=0.6` denenebilir.
- Prompt yazarken [KURALLAR.md](KURALLAR.md)'yi uygula.
