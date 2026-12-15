# =============================================================================
# oyun/lig.py
# Lig işleri: fikstür çıkarma, puan tablosu, sıralama, bir haftayı oynatma ve
# maçtan sonra oyuncu/takım istatistiklerini güncelleme.
# Aynı fonksiyonlar bütün liglerde (ve Avrupa kupalarının lig aşamasında) kullanılır.
# =============================================================================

import random

from oyun.mac_motoru import mac_oyna
from oyun.oyuncu import bos_oyuncu_istat, bos_avrupa_istat      # noqa: F401 (diğer dosyalar buradan da alır)
from oyun.veriler import PUAN_GALIBIYET, PUAN_BERABERLIK


def fikstur_olustur(takimlar, rovans=True):
    """Herkesin herkesle bir kez karşılaştığı fikstürü hazırlar.

    Yöntem (çember yöntemi): takımları iki sıraya diziyorum, karşılıklı
    olanlar maç yapıyor. Her hafta ilk takım yerinde kalıyor, diğerleri bir
    adım dönüyor. Böylece n takım için n-1 haftada herkes birbiriyle oynuyor.

    Parametreler:
        takimlar : takım adlarının listesi
        rovans   : True ise ikinci yarı (ev-deplasman yer değiştirmiş hali) eklenir
    Döndürür: haftaların listesi; her hafta (ev, deplasman) demetlerinden oluşur
    """
    liste = list(takimlar)
    random.shuffle(liste)          # her sezon farklı fikstür olsun
    if len(liste) % 2 == 1:
        liste.append("BAY")        # tek sayıda takım varsa biri her hafta bay geçer

    n = len(liste)
    ilk_yari = []
    for hafta_no in range(n - 1):
        hafta = []
        for i in range(n // 2):
            ev, dep = liste[i], liste[n - 1 - i]
            # Ev/deplasmanı dengelemek için tek numaralı haftalarda yer değiştiriyorum.
            # Böylece takımlar bir hafta evinde, bir hafta deplasmanda oynar.
            if hafta_no % 2 == 1:
                ev, dep = dep, ev
            hafta.append((ev, dep))
        ilk_yari.append(hafta)
        # Döndürme: ilk takım sabit, son takım 2. sıraya geçer
        liste = [liste[0], liste[-1]] + liste[1:-1]

    if not rovans:
        return ilk_yari
    ikinci_yari = [[(dep, ev) for ev, dep in hafta] for hafta in ilk_yari]
    return ilk_yari + ikinci_yari


def bos_tablo(takimlar):
    """Bütün değerleri sıfır olan puan tablosu oluşturur.
    O: oynanan, G: galibiyet, B: beraberlik, M: mağlubiyet,
    AG: attığı gol, YG: yediği gol, P: puan, form: son 5 maç"""
    return {takim: {"O": 0, "G": 0, "B": 0, "M": 0, "AG": 0, "YG": 0, "P": 0, "form": []} for takim in takimlar}


def tabloyu_guncelle(tablo, sonuc):
    """Bir maçın sonucunu puan tablosuna işler."""
    # Aynı işlemi iki takım için de yapıyorum: (takım, attığı gol, yediği gol)
    for takim, attigi, yedigi in ((sonuc["ev"], sonuc["ev_gol"], sonuc["dep_gol"]),
                                  (sonuc["dep"], sonuc["dep_gol"], sonuc["ev_gol"])):
        satir = tablo[takim]
        satir["O"] += 1
        satir["AG"] += attigi
        satir["YG"] += yedigi
        if attigi > yedigi:
            satir["G"] += 1
            satir["P"] += PUAN_GALIBIYET
            satir["form"].append("G")
        elif attigi == yedigi:
            satir["B"] += 1
            satir["P"] += PUAN_BERABERLIK
            satir["form"].append("B")
        else:
            satir["M"] += 1
            satir["form"].append("M")
        if len(satir["form"]) > 5:
            satir["form"].pop(0)    # sadece son 5 maç tutulur


def siralama_anahtari(kayit):
    """Sıralama ölçütü: önce puan, sonra averaj, sonra atılan gol, en son takım adı.
    Eksi işareti büyükten küçüğe sıralamak için."""
    takim, satir = kayit
    return (-satir["P"], -(satir["AG"] - satir["YG"]), -satir["AG"], takim)


def ikili_averaj_tablosu(takimlar, sonuclar):
    """Puanı eşit takımların sadece kendi aralarında oynadığı maçlarla küçük bir puan tablosu kurar.

    Parametreler:
        takimlar : puanı eşit olan takımlar
        sonuclar : ligin hafta hafta maç sonuçları
    Döndürür: küçük puan tablosu ya da aralarındaki maçların hepsi henüz oynanmadıysa None
    """
    kume = set(takimlar)                 # "bu takım eşitler arasında mı?" sorusu için küme
    mini_tablo = bos_tablo(takimlar)
    oynanan = 0
    for hafta in sonuclar:
        for mac in hafta:
            if mac["ev"] in kume and mac["dep"] in kume:
                tabloyu_guncelle(mini_tablo, mac)
                oynanan += 1
    # k takım varsa aralarında k*(k-1) maç olmalı (her ikili bir evinde bir deplasmanda)
    if oynanan < len(takimlar) * (len(takimlar) - 1):
        return None
    return mini_tablo


def tabloyu_sirala(tablo, sonuclar=None):
    """Puan tablosunu sıralar: puan > ikili averaj > genel averaj > atılan gol > takım adı.

    Parametreler:
        tablo    : puan tablosu
        sonuclar : ligin maç sonuçları. Verilirse puanı eşit takımlar arasında ikili averaja
                   (aralarındaki maçlara) bakılır. Verilmezse sadece genel averaj kullanılır.
    Döndürür: [(takım, satır), (takım, satır), ...] - birinci takım başta
    """
    kayitlar = sorted(tablo.items(), key=siralama_anahtari)
    if sonuclar is None:
        return kayitlar

    # Aynı puanlı takım gruplarını bul ve her grubu ikili averaja göre yeniden sırala
    sirali = []
    i = 0
    while i < len(kayitlar):
        j = i
        while j < len(kayitlar) and kayitlar[j][1]["P"] == kayitlar[i][1]["P"]:
            j += 1
        grup = kayitlar[i:j]
        if len(grup) > 1:
            mini_tablo = ikili_averaj_tablosu([takim for takim, satir in grup], sonuclar)
            if mini_tablo is not None:
                grup.sort(key=lambda kayit: ikili_siralama_anahtari(kayit, mini_tablo))
        sirali += grup
        i = j
    return sirali


def ikili_siralama_anahtari(kayit, mini_tablo):
    """İkili averaj sıralaması: önce aralarındaki maçlarda puan, averaj, atılan gol;
    hâlâ eşitse genel sıralama anahtarı."""
    m = mini_tablo[kayit[0]]
    return (-m["P"], -(m["AG"] - m["YG"]), -m["AG"]) + siralama_anahtari(kayit)


def lig_siralamasi(lig):
    """Ligin güncel sıralaması: takım adlarının listesi (lider başta)."""
    return [takim for takim, satir in tabloyu_sirala(lig["tablo"], lig["sonuclar"])]


# ------------------------------------------------------------ istatistikler

def bos_takim_istat():
    """Bir takımın sezonluk maç istatistikleri (her sezon sıfırlanır)."""
    return {"mac": 0, "sut": 0, "isabetli_sut": 0, "korner": 0, "faul": 0, "ofsayt": 0,
            "sari": 0, "kirmizi": 0, "topla_oynama": 0, "beklenen_gol": 0.0, "gol_yemedi": 0}


def sakatliklari_isle(durum, sonuc):
    """Maçta sakatlanan oyuncuların sakatlık süresini (hafta) kaydeder."""
    for dakika, takim, oyuncu_id, ad, hafta in sonuc.get("sakatliklar", []):
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is not None:
            oyuncu["sakat"] = max(oyuncu.get("sakat", 0), hafta)


def istatistikleri_isle(durum, sonuc):
    """Lig maçından sonra oyuncu istatistiklerini, cezaları ve takım
    istatistiklerini günceller."""
    oyuncular = durum["oyuncular"]

    for taraf, yedigi_gol in (("ev", sonuc["dep_gol"]), ("dep", sonuc["ev_gol"])):
        takim = sonuc[taraf]
        # Oynayanlar: ilk 11 + sonradan oyuna girenler (canlı oynanan maçlarda)
        oynayanlar = sonuc["ilk11"][taraf] + sonuc.get("oyuna_girenler", {}).get(taraf, [])

        # 1) Cezalı olup bu maçı kaçıran oyuncunun cezası bir maç azalır
        for oyuncu_id in durum["kadrolar"][takim]:
            oyuncu = oyuncular[oyuncu_id]
            if oyuncu["ceza"] > 0 and oyuncu_id not in oynayanlar:
                oyuncu["ceza"] -= 1

        # 2) Oynayanların maç sayısı ve puan toplamı
        for oyuncu_id in oynayanlar:
            istatistik = oyuncular[oyuncu_id]["s"]
            istatistik["mac"] += 1
            istatistik["puan_toplam"] += sonuc["puanlar"][oyuncu_id]

        # 3) Takım istatistikleri
        takim_istat = durum["takim_istat"].setdefault(takim, bos_takim_istat())
        takim_istat["mac"] += 1
        for anahtar in ("sut", "isabetli_sut", "korner", "faul", "ofsayt", "sari", "kirmizi",
                        "topla_oynama", "beklenen_gol"):
            takim_istat[anahtar] += sonuc["istat"][taraf][anahtar]
        if yedigi_gol == 0:
            takim_istat["gol_yemedi"] += 1

    # 4) Gol ve asistler
    for dakika, takim, golcu_id, golcu, asist_id, asist in sonuc["goller"]:
        oyuncular[golcu_id]["s"]["gol"] += 1
        if asist_id is not None:
            oyuncular[asist_id]["s"]["asist"] += 1

    # 5) Kartlar ve yeni cezalar: kırmızı 1-2 maç, her 4. sarı 1 maç ceza
    for kart in sonuc["kartlar"]:
        oyuncu = oyuncular[kart[2]]
        if kart[4] == "Sarı":
            oyuncu["s"]["sari"] += 1
            if oyuncu["s"]["sari"] % 4 == 0:
                oyuncu["ceza"] += 1
        else:
            oyuncu["s"]["kirmizi"] += 1
            oyuncu["ceza"] += random.choice((1, 1, 2))

    oyuncular[sonuc["mac_adami"]]["s"]["mac_adami"] += 1
    sakatliklari_isle(durum, sonuc)


def avrupa_istatistiklerini_isle(durum, sonuc):
    """Avrupa maçından sonra oyuncuların kupa istatistiklerini ve Avrupa cezalarını günceller.
    Avrupa'daki kartlar lig cezalarını etkilemez: kırmızı kart 1 maç, her 3. sarı 1 maç
    Avrupa cezası getirir."""
    oyuncular = durum["oyuncular"]
    for taraf in ("ev", "dep"):
        oynayanlar = sonuc["ilk11"][taraf] + sonuc.get("oyuna_girenler", {}).get(taraf, [])
        for oyuncu_id in durum["kadrolar"][sonuc[taraf]]:
            oyuncu = oyuncular[oyuncu_id]
            if oyuncu.get("aceza", 0) > 0 and oyuncu_id not in oynayanlar:
                oyuncu["aceza"] -= 1
        for oyuncu_id in oynayanlar:
            if oyuncu_id in oyuncular:
                ks = oyuncular[oyuncu_id]["ks"]
                ks["mac"] += 1
                ks["puan_toplam"] += sonuc["puanlar"].get(oyuncu_id, 6.0)

    for dakika, takim, golcu_id, golcu, asist_id, asist in sonuc["goller"]:
        if golcu_id in oyuncular:
            oyuncular[golcu_id]["ks"]["gol"] += 1
        if asist_id in oyuncular:
            oyuncular[asist_id]["ks"]["asist"] += 1

    for kart in sonuc["kartlar"]:
        oyuncu = oyuncular.get(kart[2])
        if oyuncu is None:
            continue
        if kart[4] == "Sarı":
            oyuncu["asari"] = oyuncu.get("asari", 0) + 1
            if oyuncu["asari"] % 3 == 0:
                oyuncu["aceza"] = oyuncu.get("aceza", 0) + 1
        else:
            oyuncu["aceza"] = oyuncu.get("aceza", 0) + 1
    sakatliklari_isle(durum, sonuc)


def hafta_oyna(durum, kod, tarih=""):
    """Bir ligin sıradaki haftasındaki bütün maçları oynatır.

    Parametreler:
        kod   : ligin kodu ("TR", "ENG", ...)
        tarih : maçların oynandığı gün (maç kaydında saklanır)
    Döndürür: o haftanın maç sonuçlarının listesi
    """
    lig = durum["ligler"][kod]
    hafta_no = lig["hafta"]
    if hafta_no >= len(lig["fikstur"]):
        return []     # ligin bütün haftaları bitmiş

    sonuclar = []
    for ev, dep in lig["fikstur"][hafta_no]:
        if ev == "BAY" or dep == "BAY":
            continue   # bay geçen takım bu hafta oynamaz
        sonuc = mac_oyna(durum, ev, dep)
        sonuc.update({"tur": "lig", "lig": kod, "hafta": hafta_no + 1, "tarih": tarih,
                      "etiket": f"{lig['ad']} · {hafta_no + 1}. hafta"})
        tabloyu_guncelle(lig["tablo"], sonuc)
        istatistikleri_isle(durum, sonuc)
        sonuclar.append(sonuc)

    lig["sonuclar"].append(sonuclar)
    lig["hafta"] += 1

    # Grafik için: her takımın bu haftaki sırasını kaydet
    for sira, takim in enumerate(lig_siralamasi(lig), start=1):
        lig["sira_gecmisi"].setdefault(takim, []).append(sira)
    return sonuclar
