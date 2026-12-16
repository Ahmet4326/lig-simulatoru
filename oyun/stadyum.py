# =============================================================================
# oyun/stadyum.py
# Kulüplerin stadyumları (veri/stadyumlar.csv, Wikipedia'dan) ve maç seyircisi.
# =============================================================================

import csv
import hashlib
import os

_STADYUMLAR = {}


def yukle(veri_klasoru):
    """veri/stadyumlar.csv dosyasını okur (bir kez)."""
    if _STADYUMLAR:
        return _STADYUMLAR
    yol = os.path.join(veri_klasoru, "stadyumlar.csv")
    try:
        with open(yol, encoding="utf-8-sig", newline="") as f:
            for satir in csv.DictReader(f):
                kapasite = int(satir["kapasite"]) if (satir.get("kapasite") or "").isdigit() else None
                _STADYUMLAR[satir["takim"]] = (satir["stadyum"], kapasite)
    except OSError:
        pass
    return _STADYUMLAR


def stadyum(takim):
    """(stadyum adı, kapasite). Bilinmiyorsa (takım adı + ' Stadyumu', None)."""
    return _STADYUMLAR.get(takim, (f"{takim} Stadyumu", None))


def seyirci(durum, sonuc_ya_da_mac):
    """Maçın seyirci sayısı: kapasitenin %55-100'ü; büyük maçlarda ve iyi giden takımda stat dolar.
    Aynı maç için hep aynı sayı çıkar."""
    ev, dep = sonuc_ya_da_mac["ev"], sonuc_ya_da_mac["dep"]
    ad, kapasite = stadyum(ev)
    if not kapasite:
        kapasite = int(8000 + durum["takimlar"][ev]["guc"] ** 2 * 4)
    tohum = int(hashlib.md5(f"{ev}|{dep}|{sonuc_ya_da_mac.get('tarih', '')}".encode()).hexdigest()[:6], 16)
    doluluk = 0.55 + (tohum % 1000) / 1000 * 0.25
    doluluk += (durum["takimlar"][dep]["guc"] - 70) * 0.006 + (durum["takimlar"][ev].get("moral", 60) - 60) * 0.002
    if sonuc_ya_da_mac.get("tur") in ("avrupa", "ulusal") or sonuc_ya_da_mac.get("tarafsiz"):
        doluluk += 0.12
    return int(kapasite * max(0.4, min(1.0, doluluk)))
