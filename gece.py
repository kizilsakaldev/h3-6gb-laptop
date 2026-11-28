"""Gece kuyrugu: kuyruk/*.json sahnelerini H3 (FL2VA) ile sirayla uretir, sabaha galeri sayfasi hazirlar.

Kullanim:
    python gece.py            # kuyrugu calistir (yarim kalan yerden devam eder)
    python gece.py --kuru     # ne uretilecegini listeler, hicbir sey uretmez
    python gece.py --galeri   # yalniz galeri sayfasini yeniden olusturur

Sahne dosyasi (kuyruk/<ad>.json):
{
  "sahne": "mona-kova",                 # klasor adi
  "aciklama": "Kisa aciklama",
  "kareler": ["C:/.../a.png", "C:/.../orta.png", "C:/.../b.png"],   # 2+ kare; ardisik ciftler birer parca olur
  "boyut": [640, 1152],                 # genislik, yukseklik (varsayilan 640x1152 dikey)
  "saniye": 6,                          # parca basina sure (sayi ya da parca sayisi kadar liste)
  "promptlar": ["1. parca", "2. parca"],# parca basina bir prompt
  "alternatifler": [                    # her alternatif tum parcalari uretir, sonra birlestirilir
     {"ad": "a", "seed": 11},
     {"ad": "sakin", "seed": 23, "ek": " Calmer, subtler reactions."}
  ],
  "oncelik": 1                          # kucuk olan once (istege bagli)
}
"""
import ctypes, datetime, glob, html, json, os, re, subprocess, sys, time, urllib.request

KOK = os.path.dirname(os.path.abspath(__file__))
KUYRUK = os.path.join(KOK, "kuyruk")
CIKTI = os.path.join(KOK, "ciktilar")
REPO = os.path.join(KOK, "Diffusers_minimax-h3")
SUNUCU = "http://127.0.0.1:8611"
LOG = os.path.join(KOK, "gece.log")
SOGUMA_SN = 45  # klipler arasi ekran karti dinlenmesi

# Metin kodlayici her zaman gercek 32B: 8gb profili +
# diskten akitilan 32B (H3_TE_FILE32) + ilk 51 katman (H3_TE_PRUNE, models/prequant/te_bnb-4bit_prune1).
# Bunlar verilmezse sunucu sessizce 4B'ye duser. 16 GB RAM'de 4B istiyorsan H3_TE_FILE32 ve H3_TE_PRUNE satirlarini sil.
# Sunucu acilisi 32 GB sabit sayfa dosyasi ister (8 GB'ta torch_cpu.dll ile coker).
SUNUCU_ENV = {
    "HF_HUB_DISABLE_SYMLINKS": "1",
    "PYTHONUNBUFFERED": "1",
    "H3_PROFILE": "8gb",
    "H3_TE_FILE32": "1",
    "H3_TE_PRUNE": "1",
    # Istege bagli: Windows'a birakilan VRAM payi (varsayilan 1,2 GB). Ekran laptopun dahili GPU'sundaysa 0.6 denenebilir.
    # "H3_VRAM_AUTO_CAP_MARGIN_GB": "0.6",
}


def log(m):
    satir = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {m}"
    print(satir, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(satir + "\n")


def uyanik_tut(acik):
    # Windows: calisirken bilgisayarin uykuya gecmesini engeller (ayar degistirmez)
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if acik else 0))
    except Exception:
        pass


def sunucu_hazir():
    try:
        with urllib.request.urlopen(SUNUCU + "/api/progress", timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def sunucu_baslat():
    if sunucu_hazir():
        return
    env = dict(os.environ, **SUNUCU_ENV)
    # Not: Windows'ta model parcalari yuklenirken torch_cpu.dll ara sira coker; birkac kez dene.
    for deneme in range(1, 4):
        log(f"sunucu kapali, baslatiliyor ({deneme}. deneme)")
        with open(os.path.join(KOK, "sunucu-gece.log"), "ab") as f:
            surec = subprocess.Popen(["cmd", "/c", os.path.join(REPO, "run.bat")], cwd=REPO, env=env, stdout=f,
                                     stderr=subprocess.STDOUT, creationflags=0x08000000)
        for _ in range(240):
            if sunucu_hazir():
                log("sunucu hazir")
                return
            if surec.poll() is not None:
                log("sunucu acilirken kapandi")
                break
            time.sleep(5)
        time.sleep(15)
    raise RuntimeError("sunucu 3 denemede acilmadi")


def sunucu_yeniden():
    log("sunucu yeniden baslatiliyor")
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "(Get-NetTCPConnection -LocalPort 8611 -State Listen -ErrorAction SilentlyContinue).OwningProcess"
                    " | Sort-Object -Unique | ForEach-Object { Stop-Process -Id $_ -Force }"], capture_output=True)
    time.sleep(15)
    sunucu_baslat()


def sahneleri_oku():
    sahneler = []
    for yol in sorted(glob.glob(os.path.join(KUYRUK, "*.json"))):
        with open(yol, encoding="utf-8-sig") as f:
            s = json.load(f)
        s["_dosya"] = yol
        kareler = s["kareler"]
        if len(kareler) < 2:
            raise ValueError(f"{yol}: en az 2 kare gerekli")
        parca = len(kareler) - 1
        if len(s["promptlar"]) != parca:
            raise ValueError(f"{yol}: {parca} parca icin {parca} prompt gerekli, {len(s['promptlar'])} var")
        sn = s.get("saniye", 6)
        s["_saniye"] = sn if isinstance(sn, list) else [sn] * parca
        for k in kareler:
            if not os.path.exists(k):
                raise FileNotFoundError(f"{yol}: kare yok: {k}")
        s.setdefault("boyut", [640, 1152])
        s.setdefault("alternatifler", [{"ad": "a", "seed": 11}])
        sahneler.append(s)
    sahneler.sort(key=lambda s: s.get("oncelik", 99))
    return sahneler


def is_listesi(sahneler):
    isler = []
    for s in sahneler:
        klasor = os.path.join(CIKTI, s["sahne"])
        for alt in s["alternatifler"]:
            parcalar = []
            for i in range(len(s["kareler"]) - 1):
                parcalar.append({
                    "ilk": s["kareler"][i], "son": s["kareler"][i + 1],
                    "prompt": s["promptlar"][i] + alt.get("ek", ""),
                    "saniye": s["_saniye"][i], "seed": alt.get("seed", 11) + i,
                    "cikti": os.path.join(klasor, f"{alt['ad']}-p{i + 1}.mp4"),
                })
            isler.append({"sahne": s, "alt": alt, "parcalar": parcalar,
                          "birlesik": os.path.join(klasor, f"{alt['ad']}.mp4")})
    return isler


def oran_kirp(yol, w, h):
    """2026-11-24: H3 ilk kareyi tuvale ESNETIR, son kareyi kirpar. Oran tutmazsa (2:3 kare -> 9:16 video) ilk kare
    sikisik baslar, video ilerledikce karakter/zemin genisler. Kareyi onceden ortadan hedef orana kirp."""
    import hashlib
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", yol],
                         capture_output=True, text=True).stdout.strip().split(",")
    kw, kh = int(out[0]), int(out[1])
    if abs(kw / kh - w / h) < 0.01:
        return yol
    if kw / kh > w / h:
        cw, ch = round(kh * w / h) // 2 * 2, kh
    else:
        cw, ch = kw, round(kw * h / w) // 2 * 2
    iz = hashlib.md5(os.path.abspath(yol).encode()).hexdigest()[:8]
    hedef = os.path.join(KOK, "kirpik", f"{os.path.splitext(os.path.basename(yol))[0]}-{iz}-{w}x{h}.png")
    if not os.path.exists(hedef):
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", yol, "-vf", f"crop={cw}:{ch}", hedef], check=True)
        log(f"oran kirpildi {os.path.basename(yol)} {kw}x{kh} -> {cw}x{ch}")
    return hedef


def uret(p, w, h):
    os.makedirs(os.path.dirname(p["cikti"]), exist_ok=True)
    p = dict(p, ilk=oran_kirp(p["ilk"], w, h), son=oran_kirp(p["son"], w, h))
    t = time.time()
    komut = ["curl.exe", "-s", "-X", "POST", SUNUCU + "/api/fl2va",
             "--form-string", f"prompt={p['prompt']}",
             "-F", f"image=@{p['ilk']}", "-F", f"last_image=@{p['son']}",
             "-F", f"width={w}", "-F", f"height={h}",
             "-F", f"seconds={p['saniye']}", "-F", f"seed={p['seed']}"]
    cikti = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8").stdout
    yanit = json.loads(cikti)
    url = yanit.get("video_url")
    if not url:
        raise RuntimeError(f"sunucu yaniti video icermiyor: {cikti[:300]}")
    subprocess.run(["curl.exe", "-s", "-o", p["cikti"], SUNUCU + url], check=True)
    yanit["_sure_sn"] = round(time.time() - t)
    with open(p["cikti"] + ".json", "w", encoding="utf-8") as f:
        json.dump(yanit, f, ensure_ascii=False, indent=1)
    return yanit["_sure_sn"]


def birlestir(parca_yollari, hedef):
    if len(parca_yollari) == 1:
        if not os.path.exists(hedef):
            os.replace(parca_yollari[0], hedef)
            for uzanti in (".json",):
                if os.path.exists(parca_yollari[0] + uzanti):
                    os.replace(parca_yollari[0] + uzanti, hedef + uzanti)
        return
    liste = hedef + ".liste.txt"
    with open(liste, "w", encoding="utf-8") as f:
        for y in parca_yollari:
            f.write(f"file '{y.replace(os.sep, '/')}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", liste,
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", hedef], check=True)
    os.remove(liste)
    ozet = {"parcalar": [], "seed": [], "_sure_sn": 0}
    for y in parca_yollari:
        try:
            j = json.load(open(y + ".json", encoding="utf-8-sig"))
            ozet["parcalar"].append(os.path.basename(y))
            ozet["seed"].append(j.get("seed"))
            ozet["_sure_sn"] += j.get("_sure_sn", 0)
        except Exception:
            pass
    with open(hedef + ".json", "w", encoding="utf-8") as f:
        json.dump(ozet, f, ensure_ascii=False)


def galeri():
    satirlar = []
    for klasor in sorted(glob.glob(os.path.join(CIKTI, "*"))):
        if not os.path.isdir(klasor):
            continue
        videolar = sorted(v for v in glob.glob(os.path.join(klasor, "*.mp4")) if not re.search(r"-p\d+\.mp4$", v))
        if not videolar:
            continue
        kartlar = []
        for v in videolar:
            bilgi = ""
            if os.path.exists(v + ".json"):
                try:
                    j = json.load(open(v + ".json", encoding="utf-8-sig"))
                    bilgi = f"seed {j.get('seed', '?')} · {j.get('_sure_sn', '?')} sn"
                except Exception:
                    pass
            ad = html.escape(os.path.splitext(os.path.basename(v))[0])
            yol = os.path.relpath(v, CIKTI).replace(os.sep, "/")
            kartlar.append(f'<figure><video src="{html.escape(yol)}" controls loop muted preload="metadata"></video>'
                           f'<figcaption><b>{ad}</b> <span>{html.escape(bilgi)}</span></figcaption></figure>')
        satirlar.append(f'<section><h2>{html.escape(os.path.basename(klasor))}</h2><div class="izgara">{"".join(kartlar)}</div></section>')
    sayfa = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gece Ciktilari</title><style>
:root{{--bg:#1a1714;--kart:#26211c;--yazi:#efe6da;--soluk:#a89a8a;--vurgu:#f0a584}}
body{{margin:0;padding:24px 16px;background:var(--bg);color:var(--yazi);font:15px/1.5 system-ui,sans-serif}}
h1{{margin:0 0 4px}} p.alt{{color:var(--soluk);margin:0 0 24px}}
h2{{color:var(--vurgu);font-size:18px;margin:28px 0 12px}}
.izgara{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}}
figure{{margin:0;background:var(--kart);border-radius:10px;overflow:hidden}}
video{{width:100%;display:block;background:#000}}
figcaption{{padding:8px 10px}} figcaption span{{color:var(--soluk);font-size:13px;margin-left:6px}}
</style></head><body><h1>Gece çıktıları</h1><p class="alt">Son güncelleme {datetime.datetime.now():%d.%m.%Y %H:%M}. Her sahnenin alternatifleri yan yana.</p>
{''.join(satirlar) or '<p>Henüz çıktı yok.</p>'}</body></html>"""
    hedef = os.path.join(CIKTI, "index.html")
    with open(hedef, "w", encoding="utf-8") as f:
        f.write(sayfa)
    return hedef


def main():
    os.makedirs(KUYRUK, exist_ok=True)
    os.makedirs(CIKTI, exist_ok=True)
    if "--galeri" in sys.argv:
        print(galeri())
        return
    isler = is_listesi(sahneleri_oku())
    bekleyen = [i for i in isler if not os.path.exists(i["birlesik"])]
    toplam_parca = sum(1 for i in bekleyen for p in i["parcalar"] if not os.path.exists(p["cikti"]))
    log(f"kuyruk: {len(isler)} video, {len(bekleyen)} bekliyor, {toplam_parca} parca uretilecek")
    if "--kuru" in sys.argv:
        for i in bekleyen:
            s = i["sahne"]
            print(f"- {s['sahne']}/{i['alt']['ad']}: {len(i['parcalar'])} parca, {s['boyut'][0]}x{s['boyut'][1]}, "
                  f"{'+'.join(str(p['saniye']) for p in i['parcalar'])} sn, seed {[p['seed'] for p in i['parcalar']]}")
        print("galeri:", galeri())
        return
    if not bekleyen:
        log("yapilacak is yok")
        galeri()
        return
    uyanik_tut(True)
    try:
        sunucu_baslat()
        for i in bekleyen:
            w, h = i["sahne"]["boyut"]
            for p in i["parcalar"]:
                if os.path.exists(p["cikti"]):
                    continue
                for deneme in (1, 2, 3):
                    try:
                        sure = uret(p, w, h)
                        log(f"OK {os.path.relpath(p['cikti'], CIKTI)} {sure} sn")
                        break
                    except Exception as e:
                        log(f"HATA ({deneme}. deneme) {os.path.relpath(p['cikti'], CIKTI)}: {str(e)[:300]}")
                        # Bellek hatasi (parcalanmis VRAM havuzu) ya da cokme: sunucuyu temiz baslat
                        sunucu_yeniden()
                # 2026-11-22: sunucu her klipten sonra RAM'i tam birakmiyor; bos RAM azalinca agirliklar diskten
                # okunuyor ve klip 13 dk'dan 56 dk'ya cikiyor. Her parcadan sonra temiz baslat (~40 sn).
                sunucu_yeniden()
            parcalar = [p["cikti"] for p in i["parcalar"]]
            if all(os.path.exists(x) for x in parcalar):
                birlestir(parcalar, i["birlesik"])
            galeri()
        log("kuyruk bitti")
    finally:
        uyanik_tut(False)
        galeri()


if __name__ == "__main__":
    main()
