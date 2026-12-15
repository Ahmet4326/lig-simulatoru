# =============================================================================
# oyun/transfer.py
# Transfer piyasası:
#   - Menajer başka kulüplerin oyuncularına teklif yapar; satıcı kulüp teklifi
#     oyuncunun değerine ve takımdaki önemine göre kabul ya da reddeder.
#   - Menajer kendi oyuncusunu satmak için kulüplerden teklif toplar.
#   - Yapay zekâ kulüpler de kendi aralarında transfer yapar ve menajerin
#     oyuncularına teklif gönderir.
# Transferler yalnızca transfer dönemlerinde yapılabilir (sezon arası, Ağustos, Ocak).
# =============================================================================

import random

from oyun.finans import para_ekle
from oyun.oyuncu import (piyasa_degeri, bos_forma_numarasi, altyapi_oyuncusu_uret, deger_yazisi, oyuncu_ekle,
                         AS_SAYISI)
from oyun.sozlesme import sozlesme_ver, maas_talebi, bos_maas, maas_yazisi
from oyun.takvim import transfer_donemi_mi
from oyun.veriler import KADRO_EN_AZ, KADRO_EN_FAZLA, MEVKILER, MEVKI_ADLARI

KADRO_IDEAL = 26          # yapay zekâ kulüpleri kadrolarını bu sayının üstüne çıkarmamaya çalışır


def menajer_takimi(durum):
    menajer = durum.get("menajer")
    return None if menajer is None else menajer.get("takim")


def transfer_acik_mi(durum):
    """Transfer dönemi açık mı? Sezon bittikten sonra ve Ağustos / Ocak aylarında açık."""
    return durum["asama"] == "sezon_bitti" or transfer_donemi_mi(durum["bugun"])


def kadro_oyunculari(durum, takim):
    return [durum["oyuncular"][oyuncu_id] for oyuncu_id in durum["kadrolar"][takim]]


def takimdaki_onemi(durum, oyuncu):
    """Oyuncunun kulübündeki yeri: 'yildiz' (en iyi 3), 'as' (en iyi 11) ya da 'yedek'."""
    sirali = sorted(kadro_oyunculari(durum, oyuncu["takim"]), key=lambda o: -o["guc"])
    sira = next(i for i, o in enumerate(sirali) if o["id"] == oyuncu["id"])
    if sira < 3:
        return "yildiz"
    return "as" if sira < 11 else "yedek"


def gunluk_sans(durum, *anahtarlar):
    """Aynı gün aynı soru sorulunca aynı cevabı vermek için sabit tohumlu rastgele sayı üreteci.
    (Aynı teklifi tekrar tekrar yapıp şans denemek işe yaramasın.)"""
    return random.Random("|".join(str(a) for a in (durum["sezon"], durum.get("takvim_sira", 0)) + anahtarlar))


# ------------------------------------------------------------ transferi gerçekleştirme

def oyuncuyu_tasi(durum, oyuncu_id, yeni_takim):
    """Oyuncuyu eski kulübünden yeni kulübüne taşır. Eski kulübün o mevkide
    oyuncusu en azın altına düşerse altyapıdan bir genç yükselir."""
    oyuncu = durum["oyuncular"][oyuncu_id]
    eski_takim = oyuncu["takim"]
    durum["kadrolar"][eski_takim].remove(oyuncu_id)
    taktik = durum.get("taktik", {})
    if oyuncu_id in taktik.get("ilk11", []):
        taktik["ilk11"].remove(oyuncu_id)

    numaralar = {durum["oyuncular"][diger]["forma_no"] for diger in durum["kadrolar"][yeni_takim]}
    oyuncu["forma_no"] = oyuncu["forma_no"] if oyuncu["forma_no"] not in numaralar else bos_forma_numarasi(numaralar)
    oyuncu["takim"] = yeni_takim
    oyuncu["ceza"] = 0
    durum["kadrolar"][yeni_takim].append(oyuncu_id)

    # Eski kulübün kadrosu eksik kalmasın
    kalan = sum(1 for diger in durum["kadrolar"][eski_takim] if durum["oyuncular"][diger]["mevki"] == oyuncu["mevki"])
    if kalan < KADRO_EN_AZ[oyuncu["mevki"]]:
        bilgi = durum["takimlar"][eski_takim]
        eski_numaralar = {durum["oyuncular"][diger]["forma_no"] for diger in durum["kadrolar"][eski_takim]}
        isimler = {o["ad"] for o in durum["oyuncular"].values()}
        genc = altyapi_oyuncusu_uret(eski_takim, oyuncu["mevki"], bilgi["guc"], isimler, eski_numaralar,
                                     bilgi["havuz"], bilgi["ulke"])
        durum["kadrolar"][eski_takim].append(oyuncu_ekle(durum, genc))


def transfer_yap(durum, oyuncu_id, yeni_takim, bedel, tur="Bonservis", maas=None):
    """Transferi tamamlar: para el değiştirir, oyuncu taşınır, yeni sözleşme imzalanır, kayıt tutulur.
    Döndürür: transfer kaydı"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    eski_takim = oyuncu["takim"]
    if bedel > 0:
        para_ekle(durum, yeni_takim, -bedel, f"{oyuncu['ad']} transferi")
        para_ekle(durum, eski_takim, bedel, f"{oyuncu['ad']} satışı")
    oyuncuyu_tasi(durum, oyuncu_id, yeni_takim)
    ilk_sezon = durum["sezon"] + (1 if durum["asama"] == "sezon_bitti" else 0)
    sozlesme_ver(oyuncu, ilk_sezon, random.randint(3, 5) if oyuncu["yas"] <= 29 else random.randint(1, 3),
                 maas if maas is not None else maas_talebi(durum, oyuncu, yeni_takim))
    kayit = {"Tarih": durum["bugun"], "sezon": durum["sezon"], "Oyuncu": oyuncu["ad"], "id": oyuncu_id,
             "Mevki": MEVKI_ADLARI[oyuncu["mevki"]], "Yaş": oyuncu["yas"], "Reyting": oyuncu["guc"],
             "Eski kulüp": eski_takim, "Yeni kulüp": yeni_takim, "Bedel": round(bedel, 2), "Tür": tur}
    durum["transferler"].append(kayit)
    return kayit


# ------------------------------------------------------------ menajerin teklifleri

def teklif_yap(durum, oyuncu_id, bedel):
    """Menajerin başka bir kulübün oyuncusuna teklifi.
    Döndürür: (kabul edildi mi, açıklama)"""
    benim = menajer_takimi(durum)
    oyuncu = durum["oyuncular"].get(oyuncu_id)
    if benim is None or oyuncu is None:
        return False, "Teklif yapılamadı."
    if not transfer_acik_mi(durum):
        return False, "Transfer dönemi kapalı. Dönemler: sezon arası, Ağustos ve Ocak."
    if oyuncu["takim"] == benim:
        return False, "Bu oyuncu zaten sizin kadronuzda."
    if bedel <= 0:
        return False, "Geçerli bir bedel girin."
    if bedel > durum["takimlar"][benim]["butce"]:
        return False, f"Bütçeniz yetmiyor (bütçe: {deger_yazisi(durum['takimlar'][benim]['butce'])})."
    if len(durum["kadrolar"][benim]) >= KADRO_EN_FAZLA:
        return False, f"Kadronuz dolu ({KADRO_EN_FAZLA} oyuncu). Önce oyuncu satın."

    satici = oyuncu["takim"]
    satici_guc = durum["takimlar"][satici]["guc"]
    alici_guc = durum["takimlar"][benim]["guc"]
    deger = piyasa_degeri(oyuncu)
    sans = gunluk_sans(durum, "teklif", oyuncu_id)

    # Oyuncu kendi seviyesinin çok altındaki bir kulübe gelmek istemez
    if oyuncu["guc"] - alici_guc > 7 and satici_guc > alici_guc:
        return False, f"{oyuncu['ad']} kulübünüze gelmeyi kabul etmedi (daha büyük bir kulüpte oynamak istiyor)."

    # Oyuncunun maaş talebi kulübün maaş bütçesine sığmalı
    talep = maas_talebi(durum, oyuncu, benim)
    if talep > bos_maas(durum, benim) + 1e-9:
        return False, (f"Maaş bütçeniz yetmiyor: {oyuncu['ad']} {maas_yazisi(talep)} istiyor, "
                       f"boşta {maas_yazisi(max(0, bos_maas(durum, benim)))} var.")

    esik = {"yildiz": 1.35, "as": 1.12, "yedek": 0.9}[takimdaki_onemi(durum, oyuncu)]
    esik += sans.uniform(-0.08, 0.08)
    if bedel < deger * esik:
        if bedel < deger * (esik - 0.3):
            return False, f"{satici} teklifi çok düşük buldu ve görüşmeyi reddetti."
        istenen = round(deger * esik * 1.02, 1)
        return False, f"{satici} teklifi reddetti. Kulüp yaklaşık {deger_yazisi(istenen)} istiyor."
    transfer_yap(durum, oyuncu_id, benim, bedel, maas=talep)
    return True, (f"{oyuncu['ad']} {deger_yazisi(bedel)} bedelle kadronuza katıldı! "
                  f"Sözleşme: {oyuncu['sozlesme'] + 1} yazına kadar, {maas_yazisi(talep)}.")


def satis_teklifleri(durum, oyuncu_id):
    """Menajerin oyuncusu için diğer kulüplerden gelen teklifler (en fazla 3).
    Aynı gün içinde sorulursa aynı teklifler gelir.
    Döndürür: [(kulüp, bedel), ...] bedele göre büyükten küçüğe"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    deger = piyasa_degeri(oyuncu)
    sans = gunluk_sans(durum, "satis", oyuncu_id)
    adaylar = []
    for takim, bilgi in durum["takimlar"].items():
        if takim == oyuncu["takim"] or not (bilgi.get("lig") or bilgi.get("diger")):
            continue
        if not (oyuncu["guc"] - 5 <= bilgi["guc"] + 3 and bilgi["guc"] <= oyuncu["guc"] + 10):
            continue        # oyuncu o kulübün seviyesine uygun değil
        if bilgi["butce"] < deger * 0.7 or len(durum["kadrolar"][takim]) >= KADRO_EN_FAZLA:
            continue
        adaylar.append(takim)
    adaylar.sort()
    sans.shuffle(adaylar)
    teklifler = []
    for takim in adaylar[:sans.randint(0, 3) if oyuncu["guc"] < 65 else 3]:
        bedel = min(durum["takimlar"][takim]["butce"], deger * sans.uniform(0.75, 1.12))
        teklifler.append((takim, round(bedel, 2)))
    teklifler.sort(key=lambda kayit: -kayit[1])
    return teklifler


def oyuncu_sat(durum, oyuncu_id, alici, bedel):
    """Menajer bir satış teklifini kabul eder. Döndürür: (başarılı mı, açıklama)"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    if not transfer_acik_mi(durum):
        return False, "Transfer dönemi kapalı."
    if oyuncu["takim"] != menajer_takimi(durum):
        return False, "Bu oyuncu artık sizin kadronuzda değil."
    if len(durum["kadrolar"][oyuncu["takim"]]) <= 18:
        return False, "Kadronuz çok küçük, daha fazla oyuncu satamazsınız."
    transfer_yap(durum, oyuncu_id, alici, bedel)
    return True, f"{oyuncu['ad']} {deger_yazisi(bedel)} bedelle {alici} kulübüne satıldı."


def gelen_teklif_uret(durum):
    """Transfer döneminde yapay zekâ kulüpler ara sıra menajerin oyuncularına teklif yapar.
    Döndürür: yeni teklif sözlüğü ya da None"""
    benim = menajer_takimi(durum)
    if benim is None or not transfer_acik_mi(durum) or random.random() > 0.35:
        return None
    oyuncular = sorted(kadro_oyunculari(durum, benim), key=lambda o: -o["guc"])[:14]
    if not oyuncular:
        return None
    oyuncu = random.choice(oyuncular)
    teklifler = [t for t in satis_teklifleri(durum, oyuncu["id"]) if durum["takimlar"][t[0]]["guc"] >= oyuncu["guc"] - 4]
    if not teklifler:
        return None
    takim, bedel = random.choice(teklifler)
    bedel = round(min(durum["takimlar"][takim]["butce"], bedel * random.uniform(1.0, 1.2)), 2)
    teklif = {"no": durum["sonraki_id"], "oyuncu_id": oyuncu["id"], "takim": takim, "bedel": bedel,
              "tarih": durum["bugun"]}
    durum["sonraki_id"] += 1
    durum.setdefault("gelen_teklifler", []).append(teklif)
    return teklif


def gelen_teklifi_yanitla(durum, teklif_no, kabul):
    """Menajer gelen bir teklifi kabul eder ya da reddeder. Döndürür: (başarılı mı, açıklama)"""
    teklifler = durum.get("gelen_teklifler", [])
    teklif = next((t for t in teklifler if t["no"] == teklif_no), None)
    if teklif is None:
        return False, "Teklif artık geçerli değil."
    teklifler.remove(teklif)
    oyuncu = durum["oyuncular"].get(teklif["oyuncu_id"])
    if not kabul:
        return True, f"{teklif['takim']} kulübünün teklifi reddedildi."
    if oyuncu is None or durum["takimlar"][teklif["takim"]]["butce"] < teklif["bedel"]:
        return False, "Teklif yapan kulübün bütçesi artık yetmiyor."
    return oyuncu_sat(durum, teklif["oyuncu_id"], teklif["takim"], teklif["bedel"])


# ------------------------------------------------------------ yapay zekâ transferleri

def mevkideki_en_zayif_as(durum, takim, mevki):
    """Takımın o mevkideki ilk 11 oyuncularının en zayıfının reytingi."""
    mevkidekiler = sorted((o["guc"] for o in kadro_oyunculari(durum, takim) if o["mevki"] == mevki), reverse=True)
    aslar = mevkidekiler[:AS_SAYISI[mevki]]
    if len(aslar) < AS_SAYISI[mevki]:
        return 0
    return aslar[-1]


def kadro_fazlasini_birak(durum, takim):
    """Kadrosu kalabalıklaşan yapay zekâ kulübü, en zayıf yaşlı oyuncusunu
    daha küçük bir kulübe bedelsiz gönderir."""
    while len(durum["kadrolar"][takim]) > KADRO_IDEAL:
        oyuncular = kadro_oyunculari(durum, takim)
        sayilar = {mevki: sum(1 for o in oyuncular if o["mevki"] == mevki) for mevki in MEVKILER}
        adaylar = [o for o in oyuncular if sayilar[o["mevki"]] > KADRO_EN_AZ[o["mevki"]] + 1]
        if not adaylar:
            return
        giden = min(adaylar, key=lambda o: (o["guc"] - max(0, o["yas"] - 30), o["id"]))
        hedefler = [t for t, b in durum["takimlar"].items()
                    if t != takim and t != menajer_takimi(durum) and b["guc"] < durum["takimlar"][takim]["guc"]
                    and len(durum["kadrolar"][t]) < KADRO_IDEAL and abs(b["guc"] - giden["guc"]) <= 8]
        if not hedefler:
            return
        transfer_yap(durum, giden["id"], random.choice(hedefler), 0, tur="Bedelsiz")


def yapay_zeka_transferleri(durum, adet):
    """Yapay zekâ kulüpleri arasında 'adet' kadar transfer yapar: kulüp zayıf olduğu
    bir mevkiye, bütçesinin yettiği, kendisinden daha küçük ya da benzer bir
    kulüpte oynayan daha iyi bir oyuncu alır.
    Döndürür: yapılan transferlerin kayıtları"""
    benim = menajer_takimi(durum)
    alicilar = [t for t, b in durum["takimlar"].items() if (b.get("lig") or b.get("diger")) and t != benim]
    butun_oyuncular = list(durum["oyuncular"])
    kayitlar = []
    for deneme in range(adet * 4):
        if len(kayitlar) >= adet:
            break
        alici = random.choice(alicilar)
        bilgi = durum["takimlar"][alici]
        if len(durum["kadrolar"][alici]) >= KADRO_EN_FAZLA - 1:
            continue
        mevki = random.choices(MEVKILER, weights=(1, 4, 4, 3))[0]
        hedef = max(mevkideki_en_zayif_as(durum, alici, mevki) + 2, bilgi["guc"] - 4)
        adaylar = []
        for oyuncu_id in random.sample(butun_oyuncular, min(500, len(butun_oyuncular))):
            oyuncu = durum["oyuncular"].get(oyuncu_id)
            if oyuncu is None or oyuncu["mevki"] != mevki or oyuncu["takim"] in (alici, benim):
                continue
            if not (hedef <= oyuncu["guc"] <= bilgi["guc"] + 5) or oyuncu["yas"] > 31:
                continue
            satici = durum["takimlar"][oyuncu["takim"]]
            if satici["guc"] > bilgi["guc"] + 1:
                continue        # oyuncular genelde daha büyük kulübe gider
            deger = piyasa_degeri(oyuncu)
            if deger * 1.05 > bilgi["butce"]:
                continue
            adaylar.append((oyuncu["guc"] - deger * 0.04 + random.uniform(0, 2), oyuncu_id, deger))
        if not adaylar:
            continue
        adaylar.sort(reverse=True)
        puan, oyuncu_id, deger = adaylar[0]
        bedel = round(min(bilgi["butce"], deger * random.uniform(1.0, 1.25)), 2)
        kayitlar.append(transfer_yap(durum, oyuncu_id, alici, bedel))
        kadro_fazlasini_birak(durum, alici)
    return kayitlar
