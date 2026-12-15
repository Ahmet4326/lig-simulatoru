# =============================================================================
# oyun/hoca.py
# Teknik direktörlerle ilgili işler:
#   1) veri/teknik_direktorler.csv dosyasından Süper Lig hocalarını okumak
#   2) Diğer kulüplere ve boştaki hocalar listesine hoca üretmek
#   3) Hocanın takımdaki galibiyet / beraberlik / mağlubiyet sayıları
#   4) Kötü giden takımda hocanın görevden alınması ve yerine yenisinin gelmesi
# (Hocanın maça etkisi mac_motoru.py içindeki hoca_etkisi() fonksiyonunda.)
#
# Hocalar durum sözlüğünde iki yerde durur:
#   durum["hocalar"]         -> {takım: hoca sözlüğü}   (görevdeki hocalar)
#   durum["serbest_hocalar"] -> [hoca sözlüğü, ...]     (boştaki hocalar)
# Kariyer modunda menajerin kendisi de bir "hoca"dır; onun sözlüğünde
# "kullanici": True yazar ve yapay zekâ onu görevden almaz (bunu yönetim yapar).
# =============================================================================

import csv
import random

from oyun.isimler import isim_uret
from oyun.lig import lig_siralamasi
from oyun.oyuncu import satirdan_oku
from oyun.veriler import DIZILIS_YAZILARI

KOVMA_ICIN_EN_AZ_MAC = 6        # yeni gelen hocaya en az bu kadar maç süre verilir
KAZANAMAMA_SINIRI = 5           # üst üste bu kadar maç kazanamayan hocanın koltuğu sallanır


def hoca_olustur(ad, uyruk, yas, reyting, dizilis):
    """Bir hoca sözlüğü hazırlar. Maç sayıları hoca takıma gelince sıfırlanır."""
    return {"ad": ad, "uyruk": uyruk, "yas": yas, "reyting": reyting, "dizilis": dizilis,
            "mac": 0, "g": 0, "b": 0, "m": 0, "baslangic": ""}


def hoca_uret(kullanilan_isimler, havuz, ulke, takim_gucu):
    """Kulübün seviyesine uygun rastgele bir hoca üretir."""
    reyting = max(55, min(90, takim_gucu - 6 + random.randint(-4, 4)))
    return hoca_olustur(isim_uret(kullanilan_isimler, havuz), ulke, random.randint(36, 66), reyting,
                        random.choice(list(DIZILIS_YAZILARI)))


def hocalari_yukle(dosya):
    """teknik_direktorler.csv dosyasını okur. Takımı yazılı olanlar o takımın hocasıdır,
    takımı boş olanlar boştaki hocalardır (hoca kovulunca bunların arasından seçilir).
    Döndürür: (takim_hocalari sözlüğü, serbest hocalar listesi, uyarılar listesi)"""
    takim_hocalari = {}
    serbestler = []
    uyarilar = []
    try:
        with open(dosya, encoding="utf-8-sig", newline="") as f:
            for satir_no, satir in enumerate(csv.DictReader(f), start=2):
                ad = satirdan_oku(satir, "ad")
                if ad == "":
                    uyarilar.append(f"teknik_direktorler.csv {satir_no}. satır: hoca adı boş, atlandı.")
                    continue
                try:
                    yas = int(satirdan_oku(satir, "yas"))
                    reyting = int(satirdan_oku(satir, "reyting"))
                except ValueError:
                    uyarilar.append(f"teknik_direktorler.csv {satir_no}. satır: yaş/reyting sayı değil, atlandı.")
                    continue
                dizilis = satirdan_oku(satir, "dizilis")
                if dizilis not in DIZILIS_YAZILARI:
                    dizilis = "4-4-2"       # bilinmeyen diziliş yazılmışsa en yaygın olanı
                hoca = hoca_olustur(ad, satirdan_oku(satir, "uyruk"), yas, reyting, dizilis)
                takim = satirdan_oku(satir, "takim")
                if takim == "":
                    serbestler.append(hoca)
                else:
                    takim_hocalari[takim] = hoca
    except (OSError, UnicodeDecodeError, csv.Error):
        uyarilar.append(f"'{dosya}' okunamadı, takımlara rastgele hoca verilecek.")
    return takim_hocalari, serbestler, uyarilar


def hoca_dizilisi(hoca):
    """Hocanın sevdiği diziliş: "4-3-3" -> (4, 3, 3)"""
    return DIZILIS_YAZILARI.get(hoca["dizilis"], (4, 4, 2))


def hoca_maclarini_isle(durum, sonuclar):
    """Oynanan maçları iki takımın hocasının sayılarına ekler."""
    for mac in sonuclar:
        for takim, attigi, yedigi in ((mac["ev"], mac["ev_gol"], mac["dep_gol"]),
                                      (mac["dep"], mac["dep_gol"], mac["ev_gol"])):
            hoca = durum["hocalar"].get(takim)
            if hoca is None:
                continue
            hoca["mac"] += 1
            if attigi > yedigi:
                hoca["g"] += 1
            elif attigi == yedigi:
                hoca["b"] += 1
            else:
                hoca["m"] += 1


def kazanamama_serisi(form):
    """Son maçlardan geriye doğru kaç maçtır kazanılamadığını sayar. form: ["G", "B", "M", ...]"""
    seri = 0
    for sonuc in reversed(form):
        if sonuc == "G":
            break
        seri += 1
    return seri


def beklenen_siralar(durum, takimlar):
    """Takımların güçlerine göre beklenen sıraları: en güçlü takım 1."""
    sirali = sorted(takimlar, key=lambda takim: (-durum["takimlar"][takim]["guc"], takim))
    return {takim: sira for sira, takim in enumerate(sirali, start=1)}


def kovulma_olasiligi(hoca, satir, sira, beklenen_sira):
    """Bu hafta hocanın görevden alınma olasılığı ve sebebi.
    Döndürür: (olasılık, sebep yazısı)"""
    # Yeni gelen hocaya ve sezonun ilk haftalarına sabır gösterilir
    if hoca["mac"] < KOVMA_ICIN_EN_AZ_MAC or satir["O"] < KOVMA_ICIN_EN_AZ_MAC:
        return 0, ""
    seri = kazanamama_serisi(satir["form"])
    fark = sira - beklenen_sira
    # Bu kontrol her hafta yapıldığı için olasılıklar küçük tutuldu
    if seri >= KAZANAMAMA_SINIRI and fark >= 3:
        return 0.30, f"{seri} maçtır kazanamadı ({sira}. sırada)"
    if satir["O"] < 8:
        return 0, ""
    if fark >= 9:
        return 0.12, f"beklentinin çok altında ({sira}. sırada)"
    if beklenen_sira <= 3 and fark >= 4 and satir["O"] >= 10:
        # Büyük kulüplerde sabır az: şampiyonluk yarışından kopan hoca gider
        return 0.08, f"şampiyonluk yarışından koptu ({sira}. sırada)"
    if fark >= 6:
        return 0.04, f"beklentinin altında ({sira}. sırada)"
    return 0, ""


def yeni_hoca_sec(durum, takim):
    """Boştaki hocalar arasından takıma uygun birini seçer.
    Güçlü kulüp en iyi hocalardan birini, küçük kulüp daha mütevazı birini alır."""
    guc = durum["takimlar"][takim]["guc"]
    adaylar = [hoca for hoca in durum["serbest_hocalar"] if abs(hoca["reyting"] - (guc - 4)) <= 6]
    if not adaylar:
        adaylar = sorted(durum["serbest_hocalar"], key=lambda hoca: abs(hoca["reyting"] - (guc - 4)))[:5]
    return random.choice(adaylar)


def hoca_degistir(durum, takim, sebep, zaman):
    """Takımın hocasını görevden alır, yerine boştaki hocalardan birini getirir.
    Takım yeni hocanın sevdiği dizilişle oynamaya başlar.
    Döndürür: değişikliğin kaydı (ekranda gösterilir)"""
    eski = durum["hocalar"][takim]
    yeni = yeni_hoca_sec(durum, takim)
    durum["serbest_hocalar"].remove(yeni)
    if not eski.get("kullanici"):
        durum["serbest_hocalar"].append(eski)

    yeni.update({"mac": 0, "g": 0, "b": 0, "m": 0, "baslangic": zaman})
    durum["hocalar"][takim] = yeni
    durum["dizilisler"][takim] = hoca_dizilisi(yeni)

    kayit = {"Zaman": zaman, "Takım": takim, "Ayrılan": eski["ad"],
             "Ayrılanın karnesi": f"{eski['g']}G {eski['b']}B {eski['m']}M", "Sebep": sebep,
             "Yerine gelen": yeni["ad"], "sezon": durum["sezon"]}
    durum["hoca_degisiklikleri"].append(kayit)
    return kayit


def kovma_kontrolu(durum, kod, zaman):
    """Bir lig haftası oynandıktan sonra kulüp başkanları hocalarına bakar:
    kötü gidiyorsa olasılığa göre hoca görevden alınır.
    Sezonun son 3 haftasında hoca değiştirilmez. Menajerin (oyuncunun) kulübü atlanır.
    Döndürür: bu hafta yapılan değişikliklerin listesi"""
    lig = durum["ligler"][kod]
    degisiklikler = []
    if len(lig["fikstur"]) - lig["hafta"] < 3:
        return degisiklikler

    beklenen = beklenen_siralar(durum, lig["takimlar"])
    for sira, takim in enumerate(lig_siralamasi(lig), start=1):
        hoca = durum["hocalar"].get(takim)
        if hoca is None or hoca.get("kullanici") or len(durum["serbest_hocalar"]) == 0:
            continue
        olasilik, sebep = kovulma_olasiligi(hoca, lig["tablo"][takim], sira, beklenen[takim])
        if random.random() < olasilik:
            degisiklikler.append(hoca_degistir(durum, takim, sebep, zaman))
    return degisiklikler


def hoca_karnesi(hoca):
    """'12 maç · 7G 3B 2M · %58 galibiyet' gibi bir yazı."""
    if hoca["mac"] == 0:
        return "Henüz maça çıkmadı"
    oran = round(100 * hoca["g"] / hoca["mac"])
    return f"{hoca['mac']} maç · {hoca['g']}G {hoca['b']}B {hoca['m']}M · %{oran} galibiyet"
