# =============================================================================
# oyun/sozlesme.py
# Sözleşmeler ve maaşlar.
#   - Her oyuncunun sözleşmesi bir sezonun sonunda biter (oyuncu["sozlesme"] = son sezon)
#     ve yıllık bir maaşı vardır (milyon €).
#   - Her kulübün yıllık maaş bütçesi var. Menajer bu bütçeyi aşacak transfer ya da
#     sözleşme yapamaz. (Maaşlar transfer bütçesinden düşülmez; ayrı bir sınırdır.)
#   - Sözleşmesi biten oyuncu uzatılmazsa sezon sonunda serbest kalır. Serbest oyuncular
#     bonservissiz imzalanabilir; bir sezon boyunca kimse almazsa futbolu bırakır.
# =============================================================================

import math
import random

from oyun.veriler import KADRO_EN_AZ, KADRO_EN_FAZLA, MEVKI_ADLARI

MAAS_BUTCESI_PAYI = 1.10        # kulübün maaş bütçesi, mevcut maaşların bu katı


def piyasa_maasi(guc, yas):
    """Bir oyuncunun yıllık piyasa maaşı (M€). 70 reyting ~0.12, 80 ~0.5, 90 ~2 M€."""
    maas = 0.03 * math.exp((guc - 60) * 0.14)
    if yas <= 21:
        maas *= 0.7
    elif yas >= 33:
        maas *= 0.8
    return maas


def maas_yazisi(maas):
    """Yıllık maaşı okunur yazar: 1.85 -> '1.85 M€/yıl', 0.24 -> '240 B€/yıl'"""
    if maas >= 1:
        return f"{maas:.2f} M€/yıl"
    return f"{round(maas * 1000)} B€/yıl"


def sozlesme_ver(oyuncu, sezon, yil=None, maas=None):
    """Oyuncuya yeni sözleşme verir. yil verilmezse yaşa göre seçilir."""
    if yil is None:
        if oyuncu["yas"] <= 23:
            yil = random.randint(2, 5)
        elif oyuncu["yas"] >= 33:
            yil = random.randint(1, 2)
        else:
            yil = random.randint(1, 4)
    oyuncu["sozlesme"] = sezon + yil - 1          # bu sezonun sonunda biter
    if maas is None:
        maas = piyasa_maasi(oyuncu["guc"], oyuncu["yas"]) * random.uniform(0.85, 1.15)
    oyuncu["maas"] = round(maas, 3)


def sozlesme_yazisi(oyuncu):
    """'Haziran 2028' gibi; sözleşme sezonu 2027 ise 2028 yazında biter."""
    return f"Haz {oyuncu.get('sozlesme', 0) + 1}"


def toplam_maas(durum, takim):
    """Kulübün ödediği yıllık maaşlar. Kiralık oyuncunun maaşı, anlaşmadaki paya göre
    kiralayan kulüple sahibi arasında bölünür."""
    toplam = 0.0
    for oyuncu_id in durum["kadrolar"][takim]:
        oyuncu = durum["oyuncular"][oyuncu_id]
        kiralik = oyuncu.get("kiralik")
        toplam += oyuncu.get("maas", 0) * (kiralik["pay"] if kiralik else 1)
    for oyuncu_id in durum.get("kiraliklar", []):
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu and oyuncu.get("kiralik") and oyuncu["kiralik"]["sahip"] == takim:
            toplam += oyuncu.get("maas", 0) * (1 - oyuncu["kiralik"]["pay"])
    return toplam


def maas_butcesi(durum, takim):
    bilgi = durum["takimlar"][takim]
    if "maas_butcesi" not in bilgi:
        bilgi["maas_butcesi"] = round(toplam_maas(durum, takim) * MAAS_BUTCESI_PAYI, 3)
    return bilgi["maas_butcesi"]


def bos_maas(durum, takim):
    """Maaş bütçesinde kalan pay."""
    return maas_butcesi(durum, takim) - toplam_maas(durum, takim)


def gunluk_sans(durum, *anahtarlar):
    return random.Random("|".join(str(a) for a in (durum["sezon"], durum.get("takvim_sira", 0)) + anahtarlar))


def maas_talebi(durum, oyuncu, takim, uzatma=False):
    """Oyuncunun bu kulüpten istediği yıllık maaş. Büyük kulüpten daha çok ister,
    sözleşme uzatırken de biraz zam ister."""
    talep = piyasa_maasi(oyuncu["guc"], oyuncu["yas"])
    talep *= 1 + max(-0.15, min(0.25, (durum["takimlar"][takim]["guc"] - oyuncu["guc"]) * 0.02))
    if uzatma:
        talep = max(talep * 1.05, oyuncu.get("maas", 0) * 1.05)
    talep *= gunluk_sans(durum, "maas", oyuncu["id"]).uniform(0.95, 1.12)
    return round(talep, 3)


def menajer_takimi(durum):
    menajer = durum.get("menajer")
    return None if menajer is None else menajer.get("takim")


# ------------------------------------------------------------ menajerin işlemleri

def sozlesme_uzat(durum, oyuncu_id, yil, maas):
    """Menajer kendi oyuncusunun sözleşmesini uzatmak ister. Döndürür: (kabul mü, açıklama)"""
    oyuncu = durum["oyuncular"].get(oyuncu_id)
    takim = menajer_takimi(durum)
    sahibi = (oyuncu or {}).get("kiralik", {}).get("sahip") if oyuncu and oyuncu.get("kiralik") else None
    if oyuncu is None or (oyuncu["takim"] != takim and sahibi != takim):
        return False, "Bu oyuncu sizin kadronuzda değil."
    if sahibi is not None and sahibi != takim:
        return False, f"{oyuncu['ad']} kiralık; sözleşmesini sadece sahibi {sahibi} uzatabilir."
    if not 1 <= yil <= 5:
        return False, "Sözleşme 1 ile 5 yıl arasında olmalı."
    if maas - oyuncu.get("maas", 0) > bos_maas(durum, takim) + 1e-9:
        return False, f"Maaş bütçeniz yetmiyor (boşta {maas_yazisi(max(0, bos_maas(durum, takim)))})."
    talep = maas_talebi(durum, oyuncu, takim, uzatma=True)
    if oyuncu["yas"] >= 32 and yil > 2:
        talep *= 0.9        # yaşlı oyuncu uzun sözleşme için maaştan biraz feragat eder
    if maas < talep * 0.97:
        return False, f"{oyuncu['ad']} teklifi reddetti. Yaklaşık {maas_yazisi(talep)} istiyor."
    # Sözleşme bugünden itibaren 'yil' yaz sonra biter (sezon bittiyse yeni sezondan sayılır)
    ilk_sezon = durum["sezon"] + (1 if durum["asama"] == "sezon_bitti" else 0)
    oyuncu["sozlesme"] = max(oyuncu.get("sozlesme", 0), ilk_sezon + yil - 1)
    oyuncu["maas"] = round(maas, 3)
    return True, f"{oyuncu['ad']} sözleşmesini uzattı ({sozlesme_yazisi(oyuncu)}'e kadar, {maas_yazisi(maas)})."


def serbest_oyuncu_bul(durum, oyuncu_id):
    return next((o for o in durum.get("serbest_oyuncular", []) if o["id"] == oyuncu_id), None)


def serbest_imzala(durum, oyuncu, takim, yil=None, maas=None):
    """Serbest oyuncuyu kulübe katar."""
    from oyun.oyuncu import bos_forma_numarasi
    durum["serbest_oyuncular"].remove(oyuncu)
    numaralar = {durum["oyuncular"][i]["forma_no"] for i in durum["kadrolar"][takim]}
    if oyuncu.get("forma_no") in numaralar or not oyuncu.get("forma_no"):
        oyuncu["forma_no"] = bos_forma_numarasi(numaralar)
    oyuncu["takim"] = takim
    oyuncu.pop("eski_takim", None)
    sozlesme_ver(oyuncu, durum["sezon"] + (1 if durum["asama"] == "sezon_bitti" else 0), yil, maas)
    durum["oyuncular"][oyuncu["id"]] = oyuncu
    durum["kadrolar"][takim].append(oyuncu["id"])
    durum["transferler"].append({"Tarih": durum.get("bugun", ""), "sezon": durum["sezon"], "Oyuncu": oyuncu["ad"],
                                 "id": oyuncu["id"], "Mevki": MEVKI_ADLARI[oyuncu["mevki"]], "Yaş": oyuncu["yas"],
                                 "Reyting": oyuncu["guc"], "Eski kulüp": "Serbest", "Yeni kulüp": takim,
                                 "Bedel": 0, "Tür": "Bonservissiz"})


def serbest_teklif(durum, oyuncu_id, yil, maas):
    """Menajer serbest bir oyuncuya sözleşme teklif eder. Döndürür: (kabul mü, açıklama)"""
    from oyun.transfer import transfer_acik_mi
    takim = menajer_takimi(durum)
    oyuncu = serbest_oyuncu_bul(durum, oyuncu_id)
    if takim is None or oyuncu is None:
        return False, "Oyuncu artık serbest değil."
    if not transfer_acik_mi(durum):
        return False, "Transfer dönemi kapalı. Dönemler: sezon arası, Ağustos ve Ocak."
    if len(durum["kadrolar"][takim]) >= KADRO_EN_FAZLA:
        return False, f"Kadronuz dolu ({KADRO_EN_FAZLA} oyuncu)."
    if maas > bos_maas(durum, takim) + 1e-9:
        return False, f"Maaş bütçeniz yetmiyor (boşta {maas_yazisi(max(0, bos_maas(durum, takim)))})."
    if oyuncu["guc"] - durum["takimlar"][takim]["guc"] > 8:
        return False, f"{oyuncu['ad']} daha büyük bir kulüpte oynamak istiyor."
    talep = maas_talebi(durum, oyuncu, takim)
    if maas < talep * 0.97:
        return False, f"{oyuncu['ad']} teklifi reddetti. Yaklaşık {maas_yazisi(talep)} istiyor."
    serbest_imzala(durum, oyuncu, takim, yil, maas)
    return True, f"{oyuncu['ad']} bonservissiz olarak kadronuza katıldı ({maas_yazisi(maas)})."


# ------------------------------------------------------------ sezon sonu

def biten_sozlesmeler(durum, takim):
    """Bu sezonun sonunda sözleşmesi bitecek oyuncular."""
    return [durum["oyuncular"][i] for i in durum["kadrolar"][takim]
            if durum["oyuncular"][i].get("sozlesme", 99999) <= durum["sezon"]]


def sezon_sonu_sozlesmeler(durum):
    """Sözleşmesi biten oyuncular: yapay zekâ kulüpleri çoğunu uzatır, gerisi serbest kalır.
    Menajerin uzatmadığı oyuncular da serbest kalır. Bir sezondur boşta olan serbest oyuncular
    futbolu bırakır. Döndürür: menajerin kulübünden ayrılan oyuncuların adları"""
    menajerin = menajer_takimi(durum)
    durum.setdefault("serbest_oyuncular", [])
    # Geçen yazdan beri kimsenin almadığı serbest oyuncular futbolu bırakır
    durum["serbest_oyuncular"] = [o for o in durum["serbest_oyuncular"]
                                  if o.get("serbest_sezon", durum["sezon"]) >= durum["sezon"] and o["yas"] < 36]
    ayrilanlar = []
    for takim, kadro in durum["kadrolar"].items():
        bilgi = durum["takimlar"][takim]
        if not (bilgi.get("lig") or bilgi.get("diger")):
            continue
        for oyuncu in biten_sozlesmeler(durum, takim):
            if takim != menajerin:
                sirali = sorted((durum["oyuncular"][i] for i in kadro), key=lambda o: -o["guc"])
                onemli = oyuncu in sirali[:14]
                olasilik = (0.93 if onemli else 0.72) - (0.3 if oyuncu["yas"] >= 33 else 0)
                ayni_mevki = sum(1 for o in sirali if o["mevki"] == oyuncu["mevki"])
                if random.random() < olasilik or ayni_mevki <= KADRO_EN_AZ[oyuncu["mevki"]]:
                    sozlesme_ver(oyuncu, durum["sezon"] + 1)
                    continue
            else:
                ayrilanlar.append(oyuncu["ad"])
            serbest_birak(durum, oyuncu)
    return ayrilanlar


def serbest_birak(durum, oyuncu):
    """Oyuncu kulübünden ayrılır ve serbest oyuncular listesine geçer."""
    takim = oyuncu["takim"]
    durum["kadrolar"][takim].remove(oyuncu["id"])
    if oyuncu["id"] in durum.get("taktik", {}).get("ilk11", []):
        durum["taktik"]["ilk11"].remove(oyuncu["id"])
    del durum["oyuncular"][oyuncu["id"]]
    oyuncu["eski_takim"] = takim
    oyuncu["serbest_sezon"] = durum["sezon"] + 1
    oyuncu["ceza"] = oyuncu["aceza"] = oyuncu["sakat"] = 0
    durum["serbest_oyuncular"].append(oyuncu)


def yapay_zeka_serbest_imzalari(durum):
    """Kadrosu eksik ya da zayıf kalan yapay zekâ kulüpleri serbest oyuncu alır.
    Döndürür: imza sayısı"""
    menajerin = menajer_takimi(durum)
    imzalar = 0
    for takim, bilgi in sorted(durum["takimlar"].items(), key=lambda kayit: -kayit[1]["guc"]):
        if takim == menajerin or not (bilgi.get("lig") or bilgi.get("diger")):
            continue
        kadro = durum["kadrolar"][takim]
        for deneme in range(8):
            if not durum["serbest_oyuncular"]:
                break
            sayilar = {m: sum(1 for i in kadro if durum["oyuncular"][i]["mevki"] == m) for m in KADRO_EN_AZ}
            eksik = [m for m, en_az in KADRO_EN_AZ.items() if sayilar[m] < en_az + 1]
            if len(kadro) >= 24 and not eksik:
                break
            uygun = [o for o in durum["serbest_oyuncular"] if bilgi["guc"] - 12 <= o["guc"] <= bilgi["guc"] + 2
                     and (not eksik or o["mevki"] in eksik)]
            if not uygun:
                break
            secilen = max(uygun, key=lambda o: o["guc"] - max(0, o["yas"] - 30))
            serbest_imzala(durum, secilen, takim)
            imzalar += 1
    return imzalar


def maas_butcelerini_guncelle(durum):
    """Sezon başında kulüplerin maaş bütçesi mevcut maaşlara göre yenilenir
    (menajerin kulübünde, kulübün gücü arttıysa bütçe de artar)."""
    for takim, bilgi in durum["takimlar"].items():
        if takim not in durum["kadrolar"]:
            continue
        yeni = toplam_maas(durum, takim) * MAAS_BUTCESI_PAYI
        bilgi["maas_butcesi"] = round(max(yeni, bilgi.get("maas_butcesi", 0) * 0.95), 3)


def eksikleri_tamamla(durum):
    """Eski kayıtlarda ve yeni üretilen oyuncularda sözleşme yoksa verir."""
    for oyuncu in durum["oyuncular"].values():
        if "sozlesme" not in oyuncu:
            sozlesme_ver(oyuncu, durum["sezon"])
    durum.setdefault("serbest_oyuncular", [])
