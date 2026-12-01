"""PI-H3 hazırlığı: 2 adımlık adaptörü indirir, AdaLN-pruned tabandan gereken 54 küçük tensörü (~18,6 MB) çeker.

37 GB'lık pruned modelin tamamı gerekmez; safetensors başlığı okunup yalnız lazım olan baytlar HTTP Range ile alınır.
Çıktı: pih3/pruned_adaln_parcalari.safetensors (core/pih3.py varsayılan olarak burada arar).
Kullanım: Diffusers_minimax-h3\venv\Scripts\python.exe pih3_hazirla.py
"""
import json, os, re, struct, urllib.request

import torch
from huggingface_hub import snapshot_download
from safetensors.torch import save_file

KOK = os.path.dirname(os.path.abspath(__file__))
TABAN = "multimodalart/MiniMax-H3-Pruned"
URL = f"https://huggingface.co/{TABAN}/resolve/main/"
CIKTI = os.path.join(KOK, "pih3", "pruned_adaln_parcalari.safetensors")
ISTENEN = re.compile(r"^(adaln_basis|adaln_mean|norm_out\.folded_bias|time_embedder\.table|transformer_blocks\.\d+\.adaln_proj\.folded_bias)$")
DT = {"F32": torch.float32, "BF16": torch.bfloat16, "F16": torch.float16}


def al(url, bas=None, son=None):
    r = urllib.request.Request(url, headers={"User-Agent": "h3-6gb-laptop"})
    if bas is not None:
        r.add_header("Range", f"bytes={bas}-{son}")
    with urllib.request.urlopen(r, timeout=120) as y:
        return y.read()


def main():
    print("adaptör (2 adım) indiriliyor...")
    snapshot_download("Lakonik/pi-H3", allow_patterns=["*2step*", "*.json", "*.md"])
    if os.path.exists(CIKTI):
        print("parçalar zaten var:", CIKTI)
        return
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    harita = json.loads(al(URL + "transformer/diffusion_pytorch_model.safetensors.index.json"))["weight_map"]
    dosyalar = {}
    for ad, dosya in harita.items():
        if ISTENEN.match(ad):
            dosyalar.setdefault(dosya, []).append(ad)
    out = {}
    for dosya, adlar in dosyalar.items():
        u = URL + "transformer/" + dosya
        n = struct.unpack("<Q", al(u, 0, 7))[0]
        bas = json.loads(al(u, 8, 8 + n - 1))
        for ad in adlar:
            m = bas[ad]; a, b = m["data_offsets"]
            ham = al(u, 8 + n + a, 8 + n + b - 1)
            out[ad] = torch.frombuffer(bytearray(ham), dtype=DT[m["dtype"]]).reshape(m["shape"]).clone()
        print(f"{dosya}: {len(adlar)} tensör")
    assert len(out) == 54, f"54 tensör bekleniyordu, {len(out)} bulundu"
    save_file(out, CIKTI)
    print("BITTI", CIKTI, round(os.path.getsize(CIKTI) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
