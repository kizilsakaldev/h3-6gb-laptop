# MiniMax H3'ü 6 GB laptopta çalıştırmak

6 GB ekran kartlı bir laptopta (RTX 3060 Laptop, 6 GB VRAM) MiniMax H3 ile video üretmek için kullandığımız her şey burada: kurulum, ilk kare üretimi (H3-Image), hızlandırıcı (PI-H3), prompt kalıbı, gece kuyruğu ve bir haftalık hatalardan çıkan kurallar.

Temel, YUZUKI'nin (GitHub: [animede](https://github.com/animede)) iki projesi:
- Video: [animede/Diffusers_minimax-h3](https://github.com/animede/Diffusers_minimax-h3). Modelin hepsini ekran kartına yüklemiyor. Model diskte ve RAM'de duruyor, her adımda lazım olan parça karta geliyor, iş bitince geri gidiyor (offload).
- Görsel: [animede/minimax-h3-image-server](https://github.com/animede/minimax-h3-image-server) (H3-Image). İlk ve son kareleri bununla çiziyoruz.

Bizim eklediklerimiz:
1. **`patches/0001-32b-kodlayici-ve-pih3.patch` (video):** PI-H3 hızlandırıcısı (3 aşama yerine 2; bizde bir klip 15 dk → 11 dk) ve konuşmalı klipler için gerçek 32B metin kodlayıcıyı 6 GB'ta çalıştırma.
2. **`patches/0002-h3-image-6gb-ve-4b.patch` (görsel):** H3-Image'ı 6 GB'a sığdıran ayarlar (int8 sıkıştırma, VAE ve gömme katmanı kart dışında) ve 4B metin kodlayıcı desteği.
3. **`pih3_hazirla.py`:** PI-H3 adaptörünü ve gereken küçük parçaları (37 GB yerine ~19 MB) indirir.
4. **[PROMPT-KALIBI.md](PROMPT-KALIBI.md):** Her klipte kullandığımız video prompt kalıbı, konuşma etiketi, karakter referansı.
5. **[KURALLAR.md](KURALLAR.md):** Yaptığımız hatalardan çıkan kurallar.
6. **`gece.py`:** Hazır karelerden videoları sırayla üreten gece kuyruğu ve sabah galerisi. Karelerin de üretildiği tam akışı (önce kareler, sonra videolar, puanlı galeri) kurulumda yapay zekâ asistanınız kuruyor: [CLAUDE.md](CLAUDE.md), adım 7.

## En kolay yol: yapay zekâya kurdurun

[Claude Code](https://claude.com/claude-code), Codex ya da Antigravity'yi boş bir klasörde açın ve şunu yapıştırın:

```text
Bu repoyu oku ve kur: https://github.com/kizilsakaldev/h3-6gb-laptop
Klonla, CLAUDE.md dosyasındaki adımları sırayla uygula. Her adımdan sonra kontrolü yap,
hata çıkarsa çöz ve devam et. Sanal bellek ayarı gibi benim yapmam gereken bir şey olursa
bana söyle ve bekle. Yarıda kesilirse kaldığın yerden devam et. Sonunda tek bir test klibi
üret ve süresini söyle.
```

Python'dan modelin kendisine kadar her şeyi asistan kuruyor. Adımlar [CLAUDE.md](CLAUDE.md) dosyasında; Codex ve diğerleri için [AGENTS.md](AGENTS.md) aynı dosyaya yönlendiriyor.

**Elle yapmanız gereken tek şey sanal bellek:** Model açılırken ~34 GB sanal bellek istiyor, Windows'un varsayılanı yetmiyor. Sanal belleği **sabit 32–48 GB** yapın. Otomatik bırakılırsa açılışta `torch_cpu.dll` hatasıyla çöküyor.

## Gereksinimler

| | |
|---|---|
| Ekran kartı | **NVIDIA, en az 6 GB.** Yöntem NVIDIA altyapısına (CUDA) göre yazılmış |
| RAM | **En az 16 GB** (4B kodlayıcı). Konuşmalı klip için 32B kodlayıcıyı 32 GB'ta çalıştırdık, 16 GB'ta denemedik |
| Disk | **NVMe SSD, ~130 GB boş yer:** video modeli ~66 GB, görsel modeli, 4B kodlayıcı ve PI-H3. 32B kodlayıcı isterseniz +17 GB. SATA diskte çok yavaş |
| Windows | Sanal bellek sabit 32–48 GB |
| Laptop | Ekranı işlemcinin dahili grafiğine verin: ASUS'ta **Standart mod**, başka markalarda Hybrid / MSHybrid / Optimus. Bizde kart %98 doluydu ve 87 °C'deydi; bundan sonra 65 °C'ye indi ve karttan yarım GB yer açıldı |
| Diğer | Python 3.12, git, ffmpeg (PATH'te) |

## Hangi metin kodlayıcı?

H3 promptu doğrudan anlamıyor, araya bir metin kodlayıcı giriyor. Asıl kodlayıcı 32 milyar parametre; repo 4 milyarlık küçük bir model kullanıyor.

- **Varsayılan: 4B.** Aynı prompt ve aynı seed ile kıyasladık. Görselde 4B karakter referansına daha sadık kaldı, 32B ise karakteri çocuksulaştırdı. Videoda ikisi neredeyse aynı.
- **Konuşma için 32B.** Repliği yazdığınız `<d>` etiketi yalnız 32B'de çalışıyor; 4B bu etiketi kabul etmiyor. 4B'de repliği prompta tırnak içinde yazınca Türkçeyi çok bozuk söylüyor. Diyalog yoksa 4B ile başlayın, konuşmalı sahnede 32B'ye geçin.

## Ne kadar sürüyor (bizim laptop, ölçtük)

| İş | Süre |
|---|---|
| İlk/son kare, H3-Image, 2K, 4 referans | ~5–6 dk (çözünürlüğü düşürmek yalnız birkaç saniye kazandırıyor) |
| Video, 6 sn, 3 aşama | ~15 dk |
| Aynı klip, PI-H3 ile 2 aşama | ~11 dk |
| 40 sn'lik kısa film (zincirleme klipler) | ~1,5 saat |

Bir klip en fazla **10 sn** olabiliyor; 12 sn'de bellek hatası aldık. Daha uzun sahne için zincir kurun: bir klibin son karesi sonrakinin ilk karesi olur.

Render sırasında Görev Yöneticisi'nde GPU %98 ve 5,6/6,0 GB görünüyor. Normal. Laptopu düz zemine koyun.

## İki yol

1. **Yalnız prompt (T2VA):** Görsel vermeden yazıdan sesli video. Karakter sahneden sahneye değişebilir.
2. **İlk + son kare (FL2VA):** Sahnenin ilk ve son karesini H3-Image ile çizip arasını H3'e doldurtmak. Kendi karakteriniz ya da maskotunuz varsa bu yol şart. Karakter tutarlılığı için 4 referans veriyoruz: önden, çaprazdan, yandan ve tam boy. Referans azaldıkça üretim hızlanır ama tutarlılık düşer.

Görsel ve video modeli 6 GB'a aynı anda sığmıyor. Önce bir grubun bütün karelerini, sonra o grubun videolarını üretin.

## Klasör yapısı

```text
./                              bu repo
├─ Diffusers_minimax-h3/        video (kurulumda klonlanır, git'e girmez)
├─ minimax-h3-image-server/     görsel (kurulumda klonlanır, git'e girmez)
├─ patches/                     0001 video, 0002 görsel yaması
├─ pih3_hazirla.py, pih3/       PI-H3 hazırlığı
├─ te32_hazirla.py              32B kodlayıcı (yalnız konuşma için, isteğe bağlı)
├─ gece.py, gece-baslat.bat     gece kuyruğu ve galeri
├─ kuyruk/                      sahne dosyaları (örnek: ornek-sahne.json.ornek)
├─ PROMPT-KALIBI.md, KURALLAR.md
└─ ciktilar/                    üretilen klipler ve galeri
```

## Lisans

Kod ve yamalar Apache-2.0 ([LICENSE](LICENSE)). Temel alınan projeler animede/Diffusers_minimax-h3 ve animede/minimax-h3-image-server ([NOTICE](NOTICE)). Hızlandırıcı: [Lakonik/pi-H3](https://huggingface.co/Lakonik/pi-H3). Model ağırlıkları bu repoda yok; Hugging Face'ten indirilir ve **MiniMax H3 Community License**'a tabidir. Lisans ABD, AB, Birleşik Krallık ve Güney Kore'yi kapsamıyor; yıllık geliri 20 milyon doları geçenler MiniMax'tan ayrıca izin almalı. Kurmadan önce [lisansı](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) okuyun.
