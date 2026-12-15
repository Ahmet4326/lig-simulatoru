# =============================================================================
# oyun/kupa.py
# Avrupa kupaları: Şampiyonlar Ligi, Avrupa Ligi, Konferans Ligi.
#
# Biçim (UEFA'nın 2024'ten beri kullandığı yeni biçime benzer):
#   1) Lig aşaması: 36 takım tek bir tabloda; her takım 8 farklı rakiple oynar
#      (Konferans Ligi'nde 6). Aynı ülkeden takımlar mümkünse eşleşmez.
#   2) 1-8. sıradakiler doğrudan son 16'ya, 9-24. sıradakiler play-off'a kalır,
#      25-36. sıradakiler elenir.
#   3) Play-off, son 16, çeyrek final ve yarı final rövanşlıdır. Toplam skor
#      eşitse rövanşta uzatma, o da eşitse penaltılar oynanır.
#   4) Final tarafsız sahada tek maçtır.
# Eşleşmeler sabit bir ağaca göre yapılır: lig aşamasını üst sırada bitiren
# takım rövanşı evinde oynar.
# =============================================================================

import random

from oyun.finans import para_ekle
from oyun.lig import fikstur_olustur, bos_tablo, tabloyu_guncelle, tabloyu_sirala, avrupa_istatistiklerini_isle
from oyun.ligler_veri import KUPALAR, KUPA_SIRASI, KUPA_TAKIM_SAYISI, LIGLER
from oyun.mac_motoru import mac_oyna, uzatmayi_oyna, penaltilari_at, kazanan_taraf
from oyun.takvim import ASAMA_ADLARI

ELEME_TURLARI = ("playoff", "son16", "ceyrek", "yari", "final")
SONRAKI_TUR = {"playoff": "son16", "son16": "ceyrek", "ceyrek": "yari", "yari": "final"}
ELENME_YAZILARI = {"playoff": "Play-off'ta elendi", "son16": "Son 16'da elendi",
                   "ceyrek": "Çeyrek finalde elendi", "yari": "Yarı finalde elendi"}


# ------------------------------------------------------------ katılımcılar

def katilimcilari_belirle(durum, siralamalar):
    """Hangi takımların hangi kupaya katılacağını belirler.

    Parametreler:
        siralamalar : {lig kodu: [takımlar, birinciden sonuncuya]} (geçen sezonun sonu)
    Döndürür: {"SL": [36 takım], "AL": [...], "KL": [...]}
    Ligler kontenjanlarını doldurur; kalan yerler diğer Avrupa kulüpleri
    arasından güce (ve biraz şansa) göre dağıtılır.
    """
    katilimcilar = {kod: [] for kod in KUPA_SIRASI}
    yerlesenler = set()
    for lig_kodu, sirali in siralamalar.items():
        for kupa, (ilk, son) in LIGLER[lig_kodu]["avrupa"].items():
            for takim in sirali[ilk - 1:son]:
                katilimcilar[kupa].append(takim)
                yerlesenler.add(takim)

    # Diğer kulüpler: güçlüler çoğunlukla Şampiyonlar Ligi'ne, zayıflar Konferans Ligi'ne
    adaylar = [takim for takim, bilgi in durum["takimlar"].items()
               if bilgi.get("diger") and takim not in yerlesenler]
    adaylar.sort(key=lambda takim: -(durum["takimlar"][takim]["guc"] + random.uniform(-2.5, 2.5)))
    # Diğer kulüpler yetmezse liglerde Avrupa'ya kalamamış en güçlü takımlar alınır
    yedekler = sorted((takim for takim, bilgi in durum["takimlar"].items()
                       if bilgi.get("lig") and takim not in yerlesenler),
                      key=lambda takim: -durum["takimlar"][takim]["guc"])
    for kupa in KUPA_SIRASI:
        while len(katilimcilar[kupa]) < KUPA_TAKIM_SAYISI and (adaylar or yedekler):
            katilimcilar[kupa].append(adaylar.pop(0) if adaylar else yedekler.pop(0))
        katilimcilar[kupa] = katilimcilar[kupa][:KUPA_TAKIM_SAYISI]
    return katilimcilar


def ayni_ulke_sayisi(durum, fikstur):
    """Fikstürde aynı ülkeden iki takımın karşılaştığı maç sayısı."""
    return sum(1 for hafta in fikstur for ev, dep in hafta
               if durum["takimlar"][ev]["ulke"] == durum["takimlar"][dep]["ulke"])


def lig_asamasi_fiksturu(durum, takimlar, mac_sayisi, deneme=40):
    """Lig aşamasının fikstürü: çember yönteminin ilk 'mac_sayisi' haftası.
    Böylece her takım farklı rakiplerle oynar. Aynı ülke eşleşmesi en az olan
    fikstür seçilir (kura gibi)."""
    en_iyi = None
    for i in range(deneme):
        fikstur = fikstur_olustur(takimlar, rovans=False)[:mac_sayisi]
        sayi = ayni_ulke_sayisi(durum, fikstur)
        if en_iyi is None or sayi < en_iyi[0]:
            en_iyi = (sayi, fikstur)
        if sayi == 0:
            break
    return en_iyi[1]


def kupa_kur(durum, kod, takimlar):
    """Bir kupanın yeni sezonunu hazırlar ve katılım ödüllerini dağıtır."""
    bilgi = KUPALAR[kod]
    kupa = {
        "kod": kod, "ad": bilgi["ad"], "takimlar": list(takimlar),
        "fikstur": lig_asamasi_fiksturu(durum, takimlar, bilgi["lig_mac"]),
        "tablo": bos_tablo(takimlar), "sonuclar": [], "mac_gunu": 0,
        "turlar": {}, "seribasi": [], "sampiyon": None, "finalist": None,
        "ilerleme": {takim: ASAMA_ADLARI["lig"] for takim in takimlar},
    }
    for takim in takimlar:
        para_ekle(durum, takim, bilgi["odul"]["katilim"], f"{bilgi['ad']} katılım ödülü")
    return kupa


def takimin_kupasi(durum, takim):
    """Takımın bu sezon oynadığı Avrupa kupasının kodu (yoksa None)."""
    for kod, kupa in durum.get("kupalar", {}).items():
        if takim in kupa["takimlar"]:
            return kod
    return None


# ------------------------------------------------------------ maçlar

def sonucu_isaretle(sonuc, kupa, asama, indeks, tarih):
    """Maç kaydına hangi kupanın hangi aşaması olduğunu yazar."""
    if asama == "lig":
        etiket = f"{kupa['ad']} · Lig aşaması {indeks + 1}. maç"
    elif asama == "final":
        etiket = f"{kupa['ad']} · Final"
    else:
        etiket = f"{kupa['ad']} · {ASAMA_ADLARI[asama]}, {'1. maç' if indeks == 0 else 'rövanş'}"
    sonuc.update({"tur": "avrupa", "kupa": kupa["kod"], "asama": asama, "bacak": indeks, "tarih": tarih,
                  "etiket": etiket})


def lig_mac_gunu_oyna(durum, kupa, indeks, tarih):
    """Lig aşamasının bir maç gününü oynatır. Son maç gününden sonra play-off kurulur."""
    odul = KUPALAR[kupa["kod"]]["odul"]
    sonuclar = []
    for ev, dep in kupa["fikstur"][indeks]:
        if ev == "BAY" or dep == "BAY":
            continue
        sonuc = mac_oyna(durum, ev, dep, ceza_anahtari="aceza")
        sonucu_isaretle(sonuc, kupa, "lig", indeks, tarih)
        tabloyu_guncelle(kupa["tablo"], sonuc)
        avrupa_istatistiklerini_isle(durum, sonuc)
        # Ödül: galibiyet ve beraberlik primi
        taraf = kazanan_taraf(sonuc)
        if taraf is None:
            para_ekle(durum, ev, odul["beraberlik"], f"{kupa['ad']} beraberlik primi", tarih)
            para_ekle(durum, dep, odul["beraberlik"], f"{kupa['ad']} beraberlik primi", tarih)
        else:
            para_ekle(durum, sonuc[taraf], odul["galibiyet"], f"{kupa['ad']} galibiyet primi", tarih)
        sonuclar.append(sonuc)
    kupa["sonuclar"].append(sonuclar)
    kupa["mac_gunu"] = indeks + 1
    if kupa["mac_gunu"] == len(kupa["fikstur"]):
        playoff_kur(durum, kupa)
    return sonuclar


def eslesme(ilk_ev, ilk_dep):
    """Rövanşlı bir eşleşme: ilk maçta 'ilk_ev' ev sahibi, rövanşta 'ilk_dep'."""
    return {"ev1": ilk_ev, "dep1": ilk_dep, "maclar": [], "kazanan": None, "toplam": [0, 0]}


def tura_yukselt(durum, kupa, takimlar, asama):
    """Takımların bir sonraki tura çıktığını kaydeder ve tur ödülünü verir."""
    odul = KUPALAR[kupa["kod"]]["odul"][asama]
    for takim in takimlar:
        kupa["ilerleme"][takim] = ASAMA_ADLARI[asama]
        para_ekle(durum, takim, odul, f"{kupa['ad']} {ASAMA_ADLARI[asama].lower()} ödülü")


def playoff_kur(durum, kupa):
    """Lig aşaması bitince: 1-8 son 16'ya, 9-24 play-off'a.
    Play-off eşleşmeleri 9-24, 10-23, ..., 16-17 (üst sıradaki rövanşı evinde oynar)."""
    sirali = [takim for takim, satir in tabloyu_sirala(kupa["tablo"])]
    kupa["seribasi"] = sirali[:8]
    kupa["turlar"]["playoff"] = [eslesme(sirali[23 - i], sirali[8 + i]) for i in range(8)]
    tura_yukselt(durum, kupa, sirali[8:24], "playoff")
    for takim in sirali[24:]:
        kupa["ilerleme"][takim] = "Lig aşamasında elendi"


def sonraki_turu_kur(durum, kupa, biten_tur):
    """Bir eleme turu bitince bir sonrakinin eşleşmelerini sabit ağaca göre kurar."""
    kazananlar = [e["kazanan"] for e in kupa["turlar"][biten_tur]]
    yeni = SONRAKI_TUR[biten_tur]
    if biten_tur == "playoff":
        # Seri başı i, play-off'un (7 - i). eşleşmesinin galibiyle oynar; seri başı rövanşı evinde oynar
        eslesmeler = [eslesme(kazananlar[7 - i], kupa["seribasi"][i]) for i in range(8)]
        katilanlar = kupa["seribasi"] + kazananlar
    else:
        n = len(kazananlar)
        # Ağaç: 1. ile son, 2. ile sondan bir önceki... Üst daldan gelen rövanşı evinde oynar
        eslesmeler = [eslesme(kazananlar[n - 1 - i], kazananlar[i]) for i in range(n // 2)]
        katilanlar = kazananlar
    kupa["turlar"][yeni] = eslesmeler
    tura_yukselt(durum, kupa, katilanlar if biten_tur == "playoff" else kazananlar, yeni)


def eleme_maci_oyna(durum, kupa, asama, bacak, tarih):
    """Bir eleme turunun bir ayağını (ya da finali) oynatır."""
    sonuclar = []
    tek_mac = asama == "final"
    for e in kupa["turlar"].get(asama, []):
        if bacak == 0:
            ev, dep = e["ev1"], e["dep1"]
        else:
            ev, dep = e["dep1"], e["ev1"]
        sonuc = mac_oyna(durum, ev, dep, tarafsiz=tek_mac, ceza_anahtari="aceza")
        sonucu_isaretle(sonuc, kupa, asama, bacak, tarih)

        if tek_mac:
            # Final: berabereyse uzatma, o da berabereyse penaltılar
            # Canlı oynanan maçta uzatma ve penaltılar zaten oynanmış olabilir
            if sonuc["ev_gol"] == sonuc["dep_gol"]:
                if not sonuc.get("uzatma"):
                    uzatmayi_oyna(durum, sonuc)
                if sonuc["ev_gol"] == sonuc["dep_gol"] and not sonuc.get("penaltilar"):
                    penaltilari_at(sonuc)
            e["kazanan"] = sonuc[kazanan_taraf(sonuc)]
            e["toplam"] = [sonuc["ev_gol"], sonuc["dep_gol"]]
        elif bacak == 1:
            ilk = e["maclar"][0]
            # İlk maçın ev sahibi (ev1) bu maçta deplasmanda
            ev1_toplam = ilk["ev_gol"] + sonuc["dep_gol"]
            dep1_toplam = ilk["dep_gol"] + sonuc["ev_gol"]
            if ev1_toplam == dep1_toplam:
                if not sonuc.get("uzatma"):
                    uzatmayi_oyna(durum, sonuc)
                ev1_toplam = ilk["ev_gol"] + sonuc["dep_gol"]
                dep1_toplam = ilk["dep_gol"] + sonuc["ev_gol"]
                if ev1_toplam == dep1_toplam and not sonuc.get("penaltilar"):
                    penaltilari_at(sonuc)
            if ev1_toplam != dep1_toplam:
                e["kazanan"] = e["ev1"] if ev1_toplam > dep1_toplam else e["dep1"]
            else:
                e["kazanan"] = sonuc[kazanan_taraf(sonuc)]
            e["toplam"] = [ev1_toplam, dep1_toplam]
            # Rövanşın ev sahibi dep1: ekranda "toplam 3-2" yazmak için
            sonuc["toplam"] = {"ev": dep1_toplam, "dep": ev1_toplam}
        else:
            e["toplam"] = [sonuc["ev_gol"], sonuc["dep_gol"]]

        avrupa_istatistiklerini_isle(durum, sonuc)
        e["maclar"].append(sonuc)
        sonuclar.append(sonuc)

    # Tur bittiyse
    if tek_mac:
        for e in kupa["turlar"].get("final", []):
            kupa["sampiyon"] = e["kazanan"]
            kupa["finalist"] = e["ev1"] if e["kazanan"] == e["dep1"] else e["dep1"]
            kupa["ilerleme"][kupa["sampiyon"]] = "Şampiyon"
            kupa["ilerleme"][kupa["finalist"]] = "Finalist"
            para_ekle(durum, kupa["sampiyon"], KUPALAR[kupa["kod"]]["odul"]["sampiyon"],
                      f"{kupa['ad']} şampiyonluk ödülü", tarih)
    elif bacak == 1 and asama in SONRAKI_TUR:
        for e in kupa["turlar"][asama]:
            kaybeden = e["dep1"] if e["kazanan"] == e["ev1"] else e["ev1"]
            kupa["ilerleme"][kaybeden] = ELENME_YAZILARI[asama]
        sonraki_turu_kur(durum, kupa, asama)
    return sonuclar


def kupa_gunu_oyna(durum, kod, asama, indeks, tarih):
    """Takvimdeki bir Avrupa etkinliğini oynatır. Döndürür: maç sonuçlarının listesi"""
    kupa = durum["kupalar"].get(kod)
    if kupa is None:
        return []
    if asama == "lig":
        if indeks >= len(kupa["fikstur"]) or indeks < kupa["mac_gunu"]:
            return []
        return lig_mac_gunu_oyna(durum, kupa, indeks, tarih)
    return eleme_maci_oyna(durum, kupa, asama, indeks, tarih)


def kupa_maclari(kupa):
    """Kupada bu sezon oynanan bütün maçlar (oynanma sırasıyla)."""
    maclar = [mac for gun in kupa["sonuclar"] for mac in gun]
    for asama in ELEME_TURLARI:
        for bacak in (0, 1):
            for e in kupa["turlar"].get(asama, []):
                if bacak < len(e["maclar"]):
                    maclar.append(e["maclar"][bacak])
    return maclar


def tur_durumu_yazisi(kupa, e):
    """Bir eşleşmenin ekranda gösterilecek özeti: 'Ajax 3-2 Celtic' ya da '1. maç: 1-0'."""
    if not e["maclar"]:
        return "oynanmadı"
    if e["kazanan"] is None:
        ilk = e["maclar"][0]
        return f"1. maç {ilk['ev_gol']}-{ilk['dep_gol']}"
    ek = ""
    son = e["maclar"][-1]
    if son.get("penaltilar"):
        ek = f" (pen. {son['penaltilar'][0]}-{son['penaltilar'][1]})"
    elif son.get("uzatma"):
        ek = " (uz.)"
    return f"{e['toplam'][0]}-{e['toplam'][1]}{ek}"
