# =============================================================================
# oyun/ulusal_kupa.py
# Ulusal kupalar: Türkiye Kupası, FA Cup, Copa del Rey, Coppa Italia, DFB-Pokal,
# Coupe de France, Taça de Portugal, KNVB Beker.
#
# Biçim: ligin bütün takımları katılır. Takım sayısı 16'dan fazlaysa en zayıf
# takımlar 1. turda eleme maçı oynar, diğerleri doğrudan son 16'dan başlar.
# Her tur tek maçtır ve kura her tur yeniden çekilir. Beraberlikte uzatma, o da
# berabereyse penaltılar. Final tarafsız sahada oynanır.
# =============================================================================

import random

from oyun.finans import para_ekle
from oyun.lig import sakatliklari_isle
from oyun.mac_motoru import mac_oyna, uzatmayi_oyna, penaltilari_at, kazanan_taraf

ULUSAL_KUPALAR = {"TR": "Türkiye Kupası", "ENG": "FA Cup", "ESP": "Copa del Rey", "ITA": "Coppa Italia",
                  "GER": "DFB-Pokal", "FRA": "Coupe de France", "POR": "Taça de Portugal", "NED": "KNVB Beker"}
TURLAR = ("on_eleme", "son16", "ceyrek", "yari", "final")
TUR_ADLARI = {"on_eleme": "1. tur", "son16": "Son 16", "ceyrek": "Çeyrek final", "yari": "Yarı final",
              "final": "Final"}
ELENME_YAZILARI = {"on_eleme": "1. turda elendi", "son16": "Son 16'da elendi", "ceyrek": "Çeyrek finalde elendi",
                   "yari": "Yarı finalde elendi", "final": "Finalist"}
# Tur ödülleri (milyon €): tura yükselen takım alır
ODULLER = {"son16": 0.3, "ceyrek": 0.6, "yari": 1.0, "final": 1.5, "sampiyon": 3.0}


def eslesme(ev, dep):
    return {"ev": ev, "dep": dep, "mac": None, "kazanan": None}


def kupa_kur(durum, kod):
    """Ligin kupasını yeni sezon için hazırlar: zayıf takımlar 1. turu oynar, güçlüler bay geçer."""
    takimlar = list(durum["ligler"][kod]["takimlar"])
    sirali = sorted(takimlar, key=lambda t: -durum["takimlar"][t]["guc"])
    eleme_sayisi = max(0, len(takimlar) - 16)
    bay = sirali[:len(takimlar) - 2 * eleme_sayisi]
    elemeciler = sirali[len(bay):]
    random.shuffle(elemeciler)
    kupa = {"kod": kod, "ad": ULUSAL_KUPALAR[kod], "takimlar": takimlar, "bay": bay, "turlar": {},
            "sampiyon": None, "finalist": None, "ilerleme": {t: "1. tur" for t in takimlar}}
    if eleme_sayisi:
        kupa["turlar"]["on_eleme"] = [eslesme(elemeciler[2 * i], elemeciler[2 * i + 1]) for i in range(eleme_sayisi)]
    else:
        kupa_kurasi(kupa, "son16", bay)
    for takim in bay:
        kupa["ilerleme"][takim] = "Son 16"
    return kupa


def kupa_kurasi(kupa, tur, takimlar):
    """Bir turun kurasını çeker (tek maç, ilk çekilen ev sahibi)."""
    takimlar = list(takimlar)
    random.shuffle(takimlar)
    kupa["turlar"][tur] = [eslesme(takimlar[2 * i], takimlar[2 * i + 1]) for i in range(len(takimlar) // 2)]


def kupalari_kur(durum):
    durum["ulusal"] = {kod: kupa_kur(durum, kod) for kod in durum["ligler"] if kod in ULUSAL_KUPALAR}


def maci_isaretle(sonuc, kupa, tur, tarih):
    sonuc.update({"tur": "ulusal", "ukupa": kupa["kod"], "asama": tur, "tarih": tarih,
                  "etiket": f"{kupa['ad']} · {TUR_ADLARI[tur]}"})


def tur_oyna(durum, kod, tur, tarih):
    """Bir kupanın bir turunu oynatır, kazananları bir sonraki tura çıkarır."""
    kupa = durum.get("ulusal", {}).get(kod)
    if kupa is None or tur not in kupa["turlar"]:
        return []
    sonuclar = []
    for e in kupa["turlar"][tur]:
        if e["mac"] is not None:
            continue
        sonuc = mac_oyna(durum, e["ev"], e["dep"], tarafsiz=(tur == "final"), ceza_anahtari="uceza")
        maci_isaretle(sonuc, kupa, tur, tarih)
        if sonuc["ev_gol"] == sonuc["dep_gol"]:
            if not sonuc.get("uzatma"):
                uzatmayi_oyna(durum, sonuc)
            if sonuc["ev_gol"] == sonuc["dep_gol"] and not sonuc.get("penaltilar"):
                penaltilari_at(sonuc)
        e["mac"] = sonuc
        e["kazanan"] = sonuc[kazanan_taraf(sonuc)]
        kaybeden = e["dep"] if e["kazanan"] == e["ev"] else e["ev"]
        kupa["ilerleme"][kaybeden] = ELENME_YAZILARI[tur]
        sakatliklari_isle(durum, sonuc)
        sonuclar.append(sonuc)

    kazananlar = [e["kazanan"] for e in kupa["turlar"][tur]]
    if tur == "final":
        kupa["sampiyon"] = kazananlar[0]
        kupa["finalist"] = next(t for t in (kupa["turlar"]["final"][0]["ev"], kupa["turlar"]["final"][0]["dep"])
                                if t != kupa["sampiyon"])
        kupa["ilerleme"][kupa["sampiyon"]] = "Şampiyon"
        para_ekle(durum, kupa["sampiyon"], ODULLER["sampiyon"], f"{kupa['ad']} şampiyonluk ödülü", tarih)
    else:
        sonraki = TURLAR[TURLAR.index(tur) + 1]
        katilanlar = kazananlar + (kupa["bay"] if tur == "on_eleme" else [])
        kupa_kurasi(kupa, sonraki, katilanlar)
        for takim in katilanlar:
            kupa["ilerleme"][takim] = TUR_ADLARI[sonraki]
            if tur != "on_eleme" or takim not in kupa["bay"]:
                para_ekle(durum, takim, ODULLER[sonraki], f"{kupa['ad']} {TUR_ADLARI[sonraki].lower()} ödülü", tarih)
    return sonuclar


def kupa_maclari(kupa):
    return [e["mac"] for tur in TURLAR for e in kupa["turlar"].get(tur, []) if e["mac"] is not None]


def takimin_eslesmesi(durum, kod, tur, takim):
    """Takımın o turdaki maçı (ev, dep) ya da None."""
    kupa = durum.get("ulusal", {}).get(kod)
    if kupa is None:
        return None
    for e in kupa["turlar"].get(tur, []):
        if takim in (e["ev"], e["dep"]) and e["mac"] is None:
            return e["ev"], e["dep"]
    return None
