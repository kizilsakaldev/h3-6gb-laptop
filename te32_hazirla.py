# 32B metin kodlayıcıyı (MiniMax-H3 text_encoder, Qwen3-VL-32B) parça parça indir → NF4'e sıkıştır → parçayı sil.
# Çıktı: Diffusers_minimax-h3/models/prequant/te_bnb-4bit_prune1 (runner'ın H3_TE_PRUNE=1 + bnb-4bit önbellek formatı).
# Disk: aynı anda en çok ~3 ham parça (~15 GB) + çıktı (~17 GB). Kullanım: venv python te32_hazirla.py
import os, sys, json, time, shutil, threading, queue, glob
from pathlib import Path
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
import torch, bitsandbytes as bnb
from safetensors import safe_open
from safetensors.torch import save_file
from huggingface_hub import hf_hub_download

REPO, SUB, KATMAN = "MiniMaxAI/MiniMax-H3", "text_encoder", 51
KOK = Path(__file__).resolve().parent
HAM = KOK / "te32-ham"; HAM.mkdir(exist_ok=True)
CIK = KOK / "Diffusers_minimax-h3" / "models" / "prequant" / "te_bnb-4bit_prune1.tmp"; CIK.mkdir(parents=True, exist_ok=True)
SON = CIK.with_name("te_bnb-4bit_prune1")
PARALEL = int(os.environ.get("PARALEL", "3"))

def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)

idx = json.load(open(hf_hub_download(REPO, f"{SUB}/model.safetensors.index.json")))
cfg = json.load(open(hf_hub_download(REPO, f"{SUB}/config.json")))
parcalar = sorted(set(idx["weight_map"].values()))

# Hangi ağırlıklar nn.Linear? Boş (meta) iskeletten çıkar.
from accelerate import init_empty_weights
from transformers import AutoConfig, AutoModelForImageTextToText
conf = AutoConfig.from_pretrained(REPO, subfolder=SUB); conf.text_config.num_hidden_layers = KATMAN
with init_empty_weights():
    iskelet = AutoModelForImageTextToText.from_config(conf)
lineer = {n + ".weight" for n, m in iskelet.named_modules() if isinstance(m, torch.nn.Linear) and not n.endswith("lm_head")}
beklenen = {k for k in iskelet.state_dict().keys() if not k.startswith("lm_head")}
del iskelet
log(f"{len(parcalar)} parça, {len(lineer)} lineer ağırlık NF4'e, {len(beklenen)} anahtar beklenir")

def gerekli(k):
    if k.startswith("lm_head"): return False
    if ".language_model.layers." in k and int(k.split(".language_model.layers.")[1].split(".")[0]) >= KATMAN: return False
    return True

hazir = queue.Queue()
def indir(ad):
    hedef = CIK / ad
    if hedef.exists(): hazir.put((ad, None)); return
    for deneme in range(5):
        try:
            t0 = time.time(); p = hf_hub_download(REPO, f"{SUB}/{ad}", local_dir=str(HAM))
            log(f"indi {ad} {os.path.getsize(p) / 1e9:.1f} GB {time.time() - t0:.0f} sn"); hazir.put((ad, p)); return
        except Exception as e:
            log(f"indirme hatası {ad} ({deneme + 1}/5): {e}"); time.sleep(10)
    hazir.put((ad, "HATA"))

sira = list(parcalar); kilit = threading.Lock(); bekleyen = threading.Semaphore(PARALEL)
def isci():
    while True:
        with kilit:
            if not sira: return
            ad = sira.pop(0)
        bekleyen.acquire(); indir(ad)
for _ in range(PARALEL): threading.Thread(target=isci, daemon=True).start()

agirlik_haritasi, toplam = {}, 0
for _ in parcalar:
    ad, p = hazir.get()
    if p == "HATA": log(f"DURDU: {ad} indirilemedi"); sys.exit(1)
    if p is None:
        with safe_open(str(CIK / ad), "pt") as f:
            for k in f.keys(): agirlik_haritasi[k] = ad
        bekleyen.release(); log(f"zaten hazır {ad}"); continue
    t0, cikti = time.time(), {}
    with safe_open(p, "pt") as f:
        for k in f.keys():
            if not gerekli(k): continue
            t = f.get_tensor(k)
            if k in lineer:
                q, qs = bnb.functional.quantize_4bit(t.to("cuda", torch.bfloat16), blocksize=64, compress_statistics=False, quant_type="nf4", quant_storage=torch.uint8)
                cikti[k] = q.cpu()
                for kk, v in qs.as_dict(packed=True).items(): cikti[f"{k}.{kk}"] = v.cpu()
            else:
                cikti[k] = t.to(torch.bfloat16) if t.is_floating_point() else t
    gecici = CIK / (ad + ".yaziliyor")
    save_file(cikti, str(gecici), metadata={"format": "pt"}); gecici.rename(CIK / ad)
    for k in cikti: agirlik_haritasi[k] = ad
    toplam += 1; os.remove(p); bekleyen.release(); torch.cuda.empty_cache()
    log(f"sıkıştı {ad} ({len(cikti)} tensör, {time.time() - t0:.0f} sn) — {toplam}/{len(parcalar)}")

eksik = [k for k in beklenen if k not in agirlik_haritasi]
log(f"eksik anahtar: {len(eksik)} {eksik[:5]}")
cfg["text_config"]["num_hidden_layers"] = KATMAN
cfg["quantization_config"] = {"_load_in_4bit": True, "_load_in_8bit": False, "bnb_4bit_compute_dtype": "bfloat16", "bnb_4bit_quant_storage": "uint8",
    "bnb_4bit_quant_type": "nf4", "bnb_4bit_use_double_quant": False, "llm_int8_enable_fp32_cpu_offload": False, "llm_int8_has_fp16_weight": False,
    "llm_int8_skip_modules": None, "llm_int8_threshold": 6.0, "load_in_4bit": True, "load_in_8bit": False, "quant_method": "bitsandbytes"}
json.dump(cfg, open(CIK / "config.json", "w"), indent=2)
boyut = sum(f.stat().st_size for f in CIK.glob("*.safetensors"))
json.dump({"metadata": {"total_size": boyut}, "weight_map": agirlik_haritasi}, open(CIK / "model.safetensors.index.json", "w"), indent=2)
if not eksik:
    if SON.exists(): shutil.rmtree(SON)
    CIK.rename(SON); shutil.rmtree(HAM, ignore_errors=True)
    log(f"BITTI {SON} {boyut / 1e9:.1f} GB")
else:
    log("BITTI ama eksik anahtar var, klasör .tmp olarak bırakıldı")
