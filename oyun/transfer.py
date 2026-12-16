# =============================================================================
# oyun/transfer.py
# Transfer piyasası:
#   - Menajer başka kulüplerin oyuncularına teklif yapar; satıcı kulüp teklifi
#     oyuncunun değerine ve takımdaki önemine göre kabul ya da reddeder.
#   - Menajer kendi oyuncusunu satmak için kulüplerden teklif toplar.
#   - Yapay zekâ kulüpler de kendi aralarında transfer yapar ve menajerin
#     oyuncularına teklif gönderir.
# Gelişmiş teklif: taksitli ödeme, sonraki satıştan pay, maaş ve süre pazarlığı,
# menajer ücreti ve serbest kalma bedeli (bu bedeli ödeyen kulübe satıcı hayır diyemez).
# Transferler yalnızca transfer dönemlerinde yapılabilir (sezon arası, Ağustos, Ocak).
# =============================================================================

import random

from oyun.finans import para_ekle
from oyun.oyuncu import (piyasa_degeri, bos_forma_numarasi, altyapi_oyuncusu_uret, deger_yazisi, oyuncu_ekle,
                         AS_SAYISI)
from oyun.sozlesme import sozlesme_ver, maas_talebi, bos_maas, maas_yazisi, piyasa_maasi
from oyun.takvim import transfer_donemi_mi
from oyun.veriler import KADRO_EN_AZ, KADRO_EN_FAZLA, MEVKILER, MEVKI_ADLARI

KADRO_IDEAL = 26          # yapay zekâ kulüpleri kadrolarını bu sayının üstüne çıkarmamaya çalışır
# Ödeme biçimleri: peşin ödenen pay (kalanı gelecek yaz ödenir)
ODEME_SECENEKLERI = {"Peşin": 1.0, "%50 peşin, kalanı gelecek yaz": 0.5, "%25 peşin, kalanı gelecek yaz": 0.25}
EN_FAZLA_SATIS_PAYI = 0.3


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

def kiralik_mi(oyuncu):
    return bool(oyuncu.get("kiralik"))


def satici_esigi(durum, oyuncu):
    """Satıcı kulübün kabul edeceği en düşük bedelin piyasa değerine oranı (her gün sabit)."""
    esik = {"yildiz": 1.35, "as": 1.12, "yedek": 0.9}[takimdaki_onemi(durum, oyuncu)]
    return esik + gunluk_sans(durum, "teklif", oyuncu["id"]).uniform(-0.08, 0.08)


def istenen_bedel(durum, oyuncu):
    """Satıcı kulübün peşin ödemede istediği yaklaşık bedel (karşı teklif)."""
    return round(piyasa_degeri(oyuncu) * satici_esigi(durum, oyuncu) * 1.02, 1)


def serbest_kalma_bedeli(durum, oyuncu):
    """Oyuncunun sözleşmesindeki serbest kalma bedeli (yoksa None). İspanya'da her oyuncunun
    sözleşmesinde vardır, başka liglerde oyuncuların yaklaşık üçte birinde."""
    sans = random.Random(f"serbest_kalma|{oyuncu['id']}")
    lig = durum["takimlar"].get(oyuncu["takim"], {}).get("lig")
    if lig != "ESP" and sans.random() > 0.3:
        return None
    return round(max(1.0, piyasa_degeri(oyuncu) * sans.uniform(1.8, 3.2)), 1)


def menajer_ucreti(oyuncu, bedel=0):
    """Oyuncunun menajerine ödenen aracılık ücreti (milyon €)."""
    return round(max(0.05, bedel * 0.04, piyasa_maasi(oyuncu["guc"], oyuncu["yas"]) * 0.5), 2)


def taksit_ekle(durum, borclu, alacakli, tutar, aciklama):
    """Ödemenin kalanını gelecek yaza (yeni sezon başlarken) erteler."""
    if tutar <= 0:
        return
    vade = durum["sezon"] + (2 if durum["asama"] == "sezon_bitti" else 1)
    durum.setdefault("taksitler", []).append({"borclu": borclu, "alacakli": alacakli, "tutar": round(tutar, 2),
                                              "aciklama": aciklama, "vade": vade})


def taksitleri_ode(durum):
    """Vadesi gelen taksitleri öder (yeni sezon kurulduktan sonra).
    Döndürür: menajerin kulübünü ilgilendiren satırlar"""
    benim = menajer_takimi(durum)
    satirlar = []
    kalan = []
    for taksit in durum.get("taksitler", []):
        if taksit["vade"] > durum["sezon"]:
            kalan.append(taksit)
            continue
        para_ekle(durum, taksit["borclu"], -taksit["tutar"], taksit["aciklama"] + " (taksit)")
        para_ekle(durum, taksit["alacakli"], taksit["tutar"], taksit["aciklama"] + " (taksit)")
        if benim == taksit["borclu"]:
            satirlar.append(f"• Ödenen: {taksit['aciklama']} → {taksit['alacakli']}, {deger_yazisi(taksit['tutar'])}")
        elif benim == taksit["alacakli"]:
            satirlar.append(f"• Alınan: {taksit['aciklama']} ← {taksit['borclu']}, {deger_yazisi(taksit['tutar'])}")
    durum["taksitler"] = kalan
    return satirlar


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


def transfer_yap(durum, oyuncu_id, yeni_takim, bedel, tur="Bonservis", maas=None, pesin=1.0, yil=None):
    """Transferi tamamlar: para el değiştirir (peşin olmayan kısım gelecek yaza ertelenir),
    önceki kulübün 'sonraki satıştan payı' ödenir, oyuncu taşınır, yeni sözleşme imzalanır, kayıt tutulur.
    Döndürür: transfer kaydı"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    eski_takim = oyuncu["takim"]
    if bedel > 0:
        simdi = round(bedel * pesin, 2)
        para_ekle(durum, yeni_takim, -simdi, f"{oyuncu['ad']} transferi")
        para_ekle(durum, eski_takim, simdi, f"{oyuncu['ad']} satışı")
        taksit_ekle(durum, yeni_takim, eski_takim, bedel - simdi, f"{oyuncu['ad']} transferi")
    pay = oyuncu.pop("satis_payi", None)
    if pay and bedel > 0 and pay["takim"] in durum["takimlar"] and pay["takim"] != yeni_takim:
        tutar = round(bedel * pay["oran"], 2)
        para_ekle(durum, eski_takim, -tutar, f"{oyuncu['ad']} satışından {pay['takim']} payı")
        para_ekle(durum, pay["takim"], tutar, f"{oyuncu['ad']} satışından pay (%{round(pay['oran'] * 100)})")
    if oyuncu.pop("kiralik", None) is not None and oyuncu_id in durum.get("kiraliklar", []):
        durum["kiraliklar"].remove(oyuncu_id)
    oyuncuyu_tasi(durum, oyuncu_id, yeni_takim)
    ilk_sezon = durum["sezon"] + (1 if durum["asama"] == "sezon_bitti" else 0)
    if yil is None:
        yil = random.randint(3, 5) if oyuncu["yas"] <= 29 else random.randint(1, 3)
    sozlesme_ver(oyuncu, ilk_sezon, yil, maas if maas is not None else maas_talebi(durum, oyuncu, yeni_takim))
    kayit = {"Tarih": durum["bugun"], "sezon": durum["sezon"], "Oyuncu": oyuncu["ad"], "id": oyuncu_id,
             "Mevki": MEVKI_ADLARI[oyuncu["mevki"]], "Yaş": oyuncu["yas"], "Reyting": oyuncu["guc"],
             "Eski kulüp": eski_takim, "Yeni kulüp": yeni_takim, "Bedel": round(bedel, 2), "Tür": tur}
    durum["transferler"].append(kayit)
    return kayit


# ------------------------------------------------------------ menajerin teklifleri

def teklif_yap(durum, oyuncu_id, bedel, pesin=1.0, satis_payi=0.0, maas=None, yil=None):
    """Menajerin başka bir kulübün oyuncusuna teklifi.
    pesin      : bedelin şimdi ödenen payı (kalanı gelecek yaz)
    satis_payi : oyuncu ileride satılırsa satıcı kulübe verilecek pay (0-0.3)
    maas, yil  : oyuncuya önerilen yıllık maaş ve sözleşme süresi (boşsa oyuncunun talebi)
    Döndürür: (kabul edildi mi, açıklama)"""
    benim = menajer_takimi(durum)
    oyuncu = durum["oyuncular"].get(oyuncu_id)
    if benim is None or oyuncu is None:
        return False, "Teklif yapılamadı."
    if not transfer_acik_mi(durum):
        return False, "Transfer dönemi kapalı. Dönemler: sezon arası, Ağustos ve Ocak."
    if oyuncu["takim"] == benim:
        return False, "Bu oyuncu zaten sizin kadronuzda."
    if kiralik_mi(oyuncu):
        return False, (f"{oyuncu['ad']}, {oyuncu['kiralik']['sahip']} kulübünden kiralık oynuyor; "
                       "kiralık oyuncular için teklif yapılamaz.")
    if bedel <= 0:
        return False, "Geçerli bir bedel girin."
    if not 0 <= satis_payi <= EN_FAZLA_SATIS_PAYI:
        return False, f"Sonraki satıştan pay en fazla %{round(EN_FAZLA_SATIS_PAYI * 100)} olabilir."
    if yil is not None and not 1 <= yil <= 5:
        return False, "Sözleşme 1 ile 5 yıl arasında olmalı."
    ucret = menajer_ucreti(oyuncu, bedel)
    simdi = round(bedel * pesin, 2) + ucret
    if simdi > durum["takimlar"][benim]["butce"]:
        return False, (f"Bütçeniz yetmiyor: şimdi {deger_yazisi(simdi)} ödemeniz gerekiyor (menajer ücreti dahil), "
                       f"bütçe {deger_yazisi(durum['takimlar'][benim]['butce'])}.")
    if len(durum["kadrolar"][benim]) >= KADRO_EN_FAZLA:
        return False, f"Kadronuz dolu ({KADRO_EN_FAZLA} oyuncu). Önce oyuncu satın."

    satici = oyuncu["takim"]
    satici_guc = durum["takimlar"][satici]["guc"]
    alici_guc = durum["takimlar"][benim]["guc"]
    deger = piyasa_degeri(oyuncu)

    # Oyuncu kendi seviyesinin çok altındaki bir kulübe gelmek istemez
    if oyuncu["guc"] - alici_guc > 7 and satici_guc > alici_guc:
        return False, f"{oyuncu['ad']} kulübünüze gelmeyi kabul etmedi (daha büyük bir kulüpte oynamak istiyor)."

    # Maaş pazarlığı: oyuncunun talebi kulübün maaş bütçesine sığmalı
    talep = maas_talebi(durum, oyuncu, benim)
    if yil is not None and oyuncu["yas"] >= 30 and yil >= 3:
        talep *= 0.93           # yaşlı oyuncu uzun sözleşme için maaştan biraz feragat eder
    if maas is None:
        maas = talep
    elif maas < talep * 0.97:
        return False, f"{oyuncu['ad']} maaş teklifinizi az buldu. Yaklaşık {maas_yazisi(talep)} istiyor."
    if maas > bos_maas(durum, benim) + 1e-9:
        return False, (f"Maaş bütçeniz yetmiyor: {oyuncu['ad']} {maas_yazisi(maas)} alacak, "
                       f"boşta {maas_yazisi(max(0, bos_maas(durum, benim)))} var.")

    serbest = serbest_kalma_bedeli(durum, oyuncu)
    if serbest is not None and bedel >= serbest:
        aciklama = f"serbest kalma bedeli ({deger_yazisi(serbest)}) ödendi, {satici} itiraz edemedi"
    else:
        # Kulüp ertelenen ödemeyi daha az, sonraki satıştan payı biraz daha çok değerli bulur
        algilanan = bedel * (1 - 0.15 * (1 - pesin)) + satis_payi * deger * 0.5
        esik = satici_esigi(durum, oyuncu)
        if algilanan < deger * esik:
            if algilanan < deger * (esik - 0.3):
                return False, f"{satici} teklifi çok düşük buldu ve görüşmeyi reddetti."
            return False, (f"{satici} teklifi reddetti. Kulüp peşin ödemede yaklaşık "
                           f"{deger_yazisi(istenen_bedel(durum, oyuncu))} istiyor.")
        aciklama = None
    transfer_yap(durum, oyuncu_id, benim, bedel, maas=maas, pesin=pesin, yil=yil)
    para_ekle(durum, benim, -ucret, f"{oyuncu['ad']} menajer ücreti")
    if satis_payi > 0:
        oyuncu["satis_payi"] = {"takim": satici, "oran": round(satis_payi, 2)}
    ayrinti = [f"Sözleşme: {oyuncu['sozlesme'] + 1} yazına kadar, {maas_yazisi(maas)}",
               f"menajer ücreti {deger_yazisi(ucret)}"]
    if pesin < 1:
        ayrinti.append(f"{deger_yazisi(round(bedel * (1 - pesin), 2))} gelecek yaz ödenecek")
    if satis_payi > 0:
        ayrinti.append(f"sonraki satışta {satici} %{round(satis_payi * 100)} alacak")
    if aciklama:
        ayrinti.insert(0, aciklama)
    return True, f"{oyuncu['ad']} {deger_yazisi(bedel)} bedelle kadronuza katıldı! " + "; ".join(ayrinti) + "."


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
    if kiralik_mi(oyuncu):
        return False, f"{oyuncu['ad']} kulübünüzde kiralık oynuyor, onu satamazsınız."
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
    oyuncular = [o for o in sorted(kadro_oyunculari(durum, benim), key=lambda o: -o["guc"])[:14] if not kiralik_mi(o)]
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
        adaylar = [o for o in oyuncular if sayilar[o["mevki"]] > KADRO_EN_AZ[o["mevki"]] + 1 and not kiralik_mi(o)]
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
            if oyuncu is None or oyuncu["mevki"] != mevki or oyuncu["takim"] in (alici, benim) or kiralik_mi(oyuncu):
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
