# MiniMax H3'ü 6 GB laptopta çalıştırmak

RTX 3060 Laptop (6 GB VRAM) + 32 GB RAM + NVMe SSD üzerinde MiniMax H3 ile ilk ve son kareden video (FL2VA) üretmek için kullandığımız her şey burada.

Temel [animede/Diffusers_minimax-h3](https://github.com/animede/Diffusers_minimax-h3) (uzuki425). Modeli ekran kartına komple yüklemek yerine her adımda diskten parça parça okuyor. Biz üstüne üç şey ekledik:

1. **Gerçek 32B metin kodlayıcı.** Repo, H3'ün asıl 32 milyarlık metin kodlayıcısı yerine 4 milyarlık bir projeksiyon kullanıyor. Biz asıl kodlayıcıyı parça parça indirip 4 bite (NF4) sıkıştırıyoruz (~16 GB) ve diskten offload ediyoruz. Ekran kartında ~2 GB tutuyor. Yama: `patches/`, hazırlık: `te32_hazirla.py`.
2. **Gece kuyruğu.** `kuyruk/*.json` sahnelerini sırayla üretir, kareleri video oranına kırpar, parçaları birleştirir, sabah `ciktilar/index.html` galerisini hazırlar: `gece.py`.
3. **Kurallar.** Bir haftada yaptığımız hatalardan çıkan kurallar: [KURALLAR.md](KURALLAR.md).

## En kolay yol: Claude'a kurdurun

[Claude Code](https://claude.com/claude-code)'u boş bir klasörde açın ve şunu yapıştırın:

```text
Bu repoyu oku ve kur: https://github.com/kizilsakaldev/h3-6gb-laptop
Klonla, CLAUDE.md dosyasındaki adımları sırayla uygula. Her adımdan sonra kontrolü yap,
hata çıkarsa çöz ve devam et. Sanal bellek ayarı gibi benim yapmam gereken bir şey olursa
bana söyle ve bekle. Sonunda tek bir test klibi üret ve süresini söyle.
```

Claude adımları [CLAUDE.md](CLAUDE.md) dosyasından okuyor. Arada çıkan ufak pürüzleri kendisi hallediyor.

## Gereksinimler

| | |
|---|---|
| Ekran kartı | NVIDIA, 6 GB ve üstü (CUDA 12.8 sürücüsü) |
| Disk | **NVMe SSD şart.** Her adımda ~30 GB okuyor, SATA diskte çok yavaş. ~60 GB boş yer + 32B kodlayıcı için ~17 GB |
| RAM | 16 GB ile çalışıyor (repoda ölçüm var, 4B kodlayıcıyla). Biz 32 GB'ta 32B kodlayıcıyla çalıştırıyoruz; 32B'yi 16 GB'ta denemedik |
| Windows | Sanal bellek **sabit 32–48 GB** (otomatik bırakılırsa açılışta `torch_cpu.dll` hatasıyla çöküyor) |
| Diğer | Python 3.12, git, ffmpeg (PATH'te) |

## Ne kadar sürüyor (bizim laptop, ölçtük)

| Klip | Süre |
|---|---|
| 448x800, 5 sn, 4B | ~3–4 dk |
| 640x1152, 6 sn, 32B | ~13–15 dk |
| Aynı sahne, aynı seed: 4B / 32B | 723 sn / 792 sn |

Render sırasında Görev Yöneticisi'nde GPU %98, 5,6/6,0 GB, ~86 °C görünüyor. Normal. Laptopu düz zemine koyun.

## Klasör yapısı

```text
./                         bu repo
├─ Diffusers_minimax-h3/   animede reposu (kurulumda klonlanır, git'e girmez)
├─ patches/                32B kodlayıcı yaması
├─ te32_hazirla.py         32B kodlayıcıyı indirip sıkıştırır
├─ gece.py, gece-baslat.bat  gece kuyruğu
├─ kuyruk/                 sahne dosyaları (örnek: ornek-sahne.json.ornek)
└─ ciktilar/               üretilen klipler ve galeri
```

## Lisans

Kod ve yama Apache-2.0 ([LICENSE](LICENSE)); temel alınan proje animede/Diffusers_minimax-h3, Apache-2.0 ([NOTICE](NOTICE)). Model ağırlıkları bu repoda yok, Hugging Face'ten indirilir ve **MiniMax H3 Community License**'a tabidir: lisans ABD, AB, Birleşik Krallık ve Güney Kore'yi kapsamıyor; yıllık geliri 20 milyon doları geçenler MiniMax'tan ayrıca izin almalı. Kurmadan önce [lisansı](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE) okuyun.
