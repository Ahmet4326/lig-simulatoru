# =============================================================================
# oyun/kiralik.py
# Kiralık oyuncular:
#   - Menajer başka kulüpten oyuncu kiralar: maaşın ne kadarını üstleneceğini, kiralama
#     ücretini ve isterse satın alma opsiyonunu (zorunlu ya da isteğe bağlı) teklif eder.
#   - Menajer kendi oyuncusunu kiralık gönderir: oyuncuyu oynatmak isteyen kulüplerden
#     talepler gelir.
#   - Yapay zekâ kulüpler genç yedeklerini daha küçük kulüplere kiralar.
#   - Kiralık sezon sonunda biter: zorunlu opsiyonda oyuncu kalır (bedel gelecek yaz ödenir),
#     isteğe bağlı opsiyonu kiralayan kulüp kullanabilir, yoksa oyuncu kulübüne döner.
# Kiralık oyuncu: oyuncu["kiralik"] = {"sahip", "pay" (kiralayanın maaş payı), "opsiyon",
# "zorunlu", "bitis" (son sezonu), "ucret"}; hepsinin kimlikleri durum["kiraliklar"] listesinde.
# =============================================================================

import random

from oyun.finans import para_ekle
from oyun.oyuncu import piyasa_degeri, deger_yazisi
from oyun.sozlesme import bos_maas, maas_yazisi, sozlesme_ver
from oyun.transfer import (menajer_takimi, transfer_acik_mi, takimdaki_onemi, gunluk_sans, oyuncuyu_tasi,
                           satici_esigi, kiralik_mi, taksit_ekle, mevkideki_en_zayif_as)
from oyun.veriler import KADRO_EN_FAZLA, MEVKI_ADLARI

PAY_SECENEKLERI = (0.25, 0.5, 0.75, 1.0)


def kiralama_kaydi(durum, oyuncu, eski, yeni, bedel, tur):
    kayit = {"Tarih": durum["bugun"], "sezon": durum["sezon"], "Oyuncu": oyuncu["ad"], "id": oyuncu["id"],
             "Mevki": MEVKI_ADLARI[oyuncu["mevki"]], "Yaş": oyuncu["yas"], "Reyting": oyuncu["guc"],
             "Eski kulüp": eski, "Yeni kulüp": yeni, "Bedel": round(bedel, 2), "Tür": tur}
    durum["transferler"].append(kayit)
    return kayit


def kirala(durum, oyuncu_id, alan, pay, ucret=0.0, opsiyon=None, zorunlu=False):
    """Kiralamayı gerçekleştirir (kontroller çağıranda). Döndürür: transfer kaydı"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    sahip = oyuncu["takim"]
    if ucret > 0:
        para_ekle(durum, alan, -ucret, f"{oyuncu['ad']} kiralama ücreti")
        para_ekle(durum, sahip, ucret, f"{oyuncu['ad']} kiralama geliri")
    oyuncuyu_tasi(durum, oyuncu_id, alan)
    oyuncu["kiralik"] = {"sahip": sahip, "pay": round(pay, 2), "opsiyon": opsiyon,
                         "zorunlu": bool(zorunlu and opsiyon), "ucret": round(ucret, 2),
                         "bitis": durum["sezon"] + (1 if durum["asama"] == "sezon_bitti" else 0)}
    durum.setdefault("kiraliklar", []).append(oyuncu_id)
    return kiralama_kaydi(durum, oyuncu, sahip, alan, ucret, "Kiralık")


def kiralik_yazisi(oyuncu):
    """'Fenerbahçe'den kiralık · maaşın %50'si · opsiyon 12 M€ (zorunlu)' gibi."""
    k = oyuncu.get("kiralik")
    if not k:
        return ""
    yazi = f"{k['sahip']} kulübünden kiralık · maaşın %{round(k['pay'] * 100)}'ini kiralayan öder"
    if k.get("opsiyon"):
        yazi += f" · satın alma opsiyonu {deger_yazisi(k['opsiyon'])}" + (" (zorunlu)" if k["zorunlu"] else "")
    return yazi


# ------------------------------------------------------------ menajer oyuncu kiralar

def kiralik_teklifi(durum, oyuncu_id, pay, ucret=0.0, opsiyon=None, zorunlu=False):
    """Menajer başka kulübün oyuncusunu kiralamak ister.
    pay: maaşın kiralayan (menajer) tarafından ödenen payı (0.25-1), ucret: kiralama ücreti (M€),
    opsiyon: satın alma bedeli (None: opsiyon yok), zorunlu: sezon sonunda satın alma zorunlu mu.
    Döndürür: (kabul edildi mi, açıklama)"""
    benim = menajer_takimi(durum)
    oyuncu = durum["oyuncular"].get(oyuncu_id)
    if benim is None or oyuncu is None:
        return False, "Kiralık teklifi yapılamadı."
    if not transfer_acik_mi(durum):
        return False, "Transfer dönemi kapalı. Dönemler: sezon arası, Ağustos ve Ocak."
    if oyuncu["takim"] == benim:
        return False, "Bu oyuncu zaten sizin kadronuzda."
    if kiralik_mi(oyuncu):
        return False, f"{oyuncu['ad']} zaten kiralık oynuyor."
    if not 0.25 <= pay <= 1:
        return False, "Maaş payı %25 ile %100 arasında olmalı."
    if ucret < 0 or (opsiyon is not None and opsiyon <= 0):
        return False, "Ücret ve opsiyon bedeli için geçerli sayılar girin."
    if ucret > durum["takimlar"][benim]["butce"]:
        return False, f"Bütçeniz kiralama ücretine yetmiyor (bütçe: {deger_yazisi(durum['takimlar'][benim]['butce'])})."
    if len(durum["kadrolar"][benim]) >= KADRO_EN_FAZLA:
        return False, f"Kadronuz dolu ({KADRO_EN_FAZLA} oyuncu)."
    maas_payi = oyuncu.get("maas", 0) * pay
    if maas_payi > bos_maas(durum, benim) + 1e-9:
        return False, (f"Maaş bütçeniz yetmiyor: maaşın üstlendiğiniz kısmı {maas_yazisi(maas_payi)}, "
                       f"boşta {maas_yazisi(max(0, bos_maas(durum, benim)))} var.")
    sahip = oyuncu["takim"]
    onem = takimdaki_onemi(durum, oyuncu)
    if onem == "yildiz":
        return False, f"{sahip} yıldızını kiralık vermek istemiyor. Satın almayı deneyin."
    if oyuncu["guc"] - durum["takimlar"][benim]["guc"] > 6 and durum["takimlar"][sahip]["guc"] > durum["takimlar"][benim]["guc"]:
        return False, f"{oyuncu['ad']} kulübünüze kiralık gelmek istemiyor (daha üst seviyede oynamak istiyor)."
    deger = piyasa_degeri(oyuncu)
    sans = gunluk_sans(durum, "kiralik", oyuncu_id)
    # Kulübün kiralığa bakışı: maaş yükünden kurtulmak, ücret, oyuncunun süre alması, opsiyon
    puan = pay * 0.6 + min(1.0, ucret / max(0.05, deger * 0.1)) * 0.3
    puan += {"as": -0.35, "yedek": 0.25}[onem]
    if oyuncu["yas"] <= 21 and oyuncu["potansiyel"] - oyuncu["guc"] >= 5:
        puan += 0.15                 # genç oyuncunun süre alması kulübün işine gelir
    if opsiyon is not None:
        esik = satici_esigi(durum, oyuncu) - (0.1 if zorunlu else 0)
        if opsiyon < deger * esik:
            return False, (f"{sahip} opsiyon bedelini düşük buldu. Yaklaşık "
                           f"{deger_yazisi(round(deger * esik * 1.02, 1))} istiyor.")
        puan += 0.15 if zorunlu else 0.05
    puan += sans.uniform(-0.1, 0.1)
    if puan < 0.55:
        return False, (f"{sahip} kiralık teklifini reddetti. Maaşın daha büyük kısmını üstlenin ya da "
                       "kiralama ücretini artırın.")
    kirala(durum, oyuncu_id, benim, pay, ucret, opsiyon, zorunlu)
    mesaj = f"{oyuncu['ad']} sezon sonuna kadar kiralık olarak kadronuza katıldı ({kiralik_yazisi(oyuncu)})."
    return True, mesaj


def opsiyonu_kullan(durum, oyuncu_id):
    """Menajer kiraladığı oyuncunun satın alma opsiyonunu kullanır. Döndürür: (başarılı mı, açıklama)"""
    benim = menajer_takimi(durum)
    oyuncu = durum["oyuncular"].get(oyuncu_id)
    if oyuncu is None or oyuncu["takim"] != benim or not kiralik_mi(oyuncu):
        return False, "Bu oyuncu kulübünüzde kiralık değil."
    k = oyuncu["kiralik"]
    if not k.get("opsiyon"):
        return False, "Bu kiralık anlaşmasında satın alma opsiyonu yok."
    if not transfer_acik_mi(durum):
        return False, "Opsiyon transfer döneminde kullanılabilir (Ağustos, Ocak, sezon arası)."
    if k["opsiyon"] > durum["takimlar"][benim]["butce"]:
        return False, f"Bütçeniz yetmiyor (opsiyon {deger_yazisi(k['opsiyon'])})."
    satin_al(durum, oyuncu, benim, pesin=True)
    return True, f"Opsiyon kullanıldı: {oyuncu['ad']} {deger_yazisi(k['opsiyon'])} bedelle kulübünüze katıldı."


def satin_al(durum, oyuncu, alan, pesin):
    """Kiralık oyuncuyu opsiyon bedeliyle kalıcı yapar."""
    k = oyuncu.pop("kiralik")
    if oyuncu["id"] in durum.get("kiraliklar", []):
        durum["kiraliklar"].remove(oyuncu["id"])
    if pesin:
        para_ekle(durum, alan, -k["opsiyon"], f"{oyuncu['ad']} satın alma opsiyonu")
        para_ekle(durum, k["sahip"], k["opsiyon"], f"{oyuncu['ad']} satışı (opsiyon)")
    else:
        taksit_ekle(durum, alan, k["sahip"], k["opsiyon"], f"{oyuncu['ad']} zorunlu satın alma")
    ilk_sezon = durum["sezon"] + (1 if durum["asama"] == "sezon_bitti" else 0)
    sozlesme_ver(oyuncu, ilk_sezon, random.randint(2, 4), oyuncu.get("maas"))
    kiralama_kaydi(durum, oyuncu, k["sahip"], alan, k["opsiyon"], "Opsiyon")


# ------------------------------------------------------------ menajer oyuncu kiralık gönderir

def kiralik_talepleri(durum, oyuncu_id):
    """Menajerin oyuncusunu kiralamak isteyen kulüpler (en fazla 3); aynı gün aynı cevaplar.
    Döndürür: [{"takim", "pay", "ucret", "opsiyon", "zorunlu"}, ...]"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    if kiralik_mi(oyuncu):
        return []
    deger = piyasa_degeri(oyuncu)
    sans = gunluk_sans(durum, "kiraliga", oyuncu_id)
    adaylar = []
    for takim, bilgi in durum["takimlar"].items():
        if takim == oyuncu["takim"] or not (bilgi.get("lig") or bilgi.get("diger")):
            continue
        if not oyuncu["guc"] - 10 <= bilgi["guc"] <= oyuncu["guc"] + 1:
            continue
        if len(durum["kadrolar"][takim]) >= KADRO_EN_FAZLA - 1:
            continue
        if mevkideki_en_zayif_as(durum, takim, oyuncu["mevki"]) >= oyuncu["guc"]:
            continue                 # o kulüpte oynayamaz
        adaylar.append(takim)
    adaylar.sort()
    sans.shuffle(adaylar)
    talepler = []
    for takim in adaylar[:3]:
        zengin = durum["takimlar"][takim]["butce"] > deger
        opsiyon = round(deger * sans.uniform(1.0, 1.35), 1) if sans.random() < 0.35 else None
        talepler.append({"takim": takim, "pay": sans.choice(PAY_SECENEKLERI[1:] if zengin else PAY_SECENEKLERI[:3]),
                         "ucret": round(min(durum["takimlar"][takim]["butce"], deger * sans.uniform(0, 0.08)), 2),
                         "opsiyon": opsiyon, "zorunlu": bool(opsiyon) and sans.random() < 0.3})
    talepler.sort(key=lambda t: -(t["pay"] + t["ucret"]))
    return talepler


def kiraliga_gonder(durum, oyuncu_id, takim):
    """Menajer bir kiralık talebini kabul eder. Döndürür: (başarılı mı, açıklama)"""
    oyuncu = durum["oyuncular"].get(oyuncu_id)
    benim = menajer_takimi(durum)
    if oyuncu is None or oyuncu["takim"] != benim:
        return False, "Bu oyuncu sizin kadronuzda değil."
    if kiralik_mi(oyuncu):
        return False, f"{oyuncu['ad']} zaten kiralık."
    if not transfer_acik_mi(durum):
        return False, "Transfer dönemi kapalı."
    if len(durum["kadrolar"][benim]) <= 18:
        return False, "Kadronuz çok küçük, daha fazla oyuncu gönderemezsiniz."
    talep = next((t for t in kiralik_talepleri(durum, oyuncu_id) if t["takim"] == takim), None)
    if talep is None:
        return False, "Bu talep artık geçerli değil."
    kirala(durum, oyuncu_id, takim, talep["pay"], talep["ucret"], talep["opsiyon"], talep["zorunlu"])
    return True, f"{oyuncu['ad']} sezon sonuna kadar {takim} kulübüne kiralandı."


# ------------------------------------------------------------ yapay zekâ ve sezon sonu

def yapay_zeka_kiralamalari(durum, adet):
    """Büyük kulüpler süre bulamayan genç ve yetenekli oyuncularını daha küçük kulüplere kiralar.
    Döndürür: kayıtlar"""
    benim = menajer_takimi(durum)
    adaylar = [o for o in durum["oyuncular"].values()
               if o["yas"] <= 22 and o["takim"] != benim and not kiralik_mi(o)
               and o["potansiyel"] >= o["guc"] + 4 and durum["takimlar"][o["takim"]]["guc"] >= 72]
    random.shuffle(adaylar)
    kayitlar = []
    for oyuncu in adaylar:
        if len(kayitlar) >= adet:
            break
        sahip = durum["takimlar"][oyuncu["takim"]]
        if takimdaki_onemi(durum, oyuncu) != "yedek":
            continue
        hedefler = [t for t, b in durum["takimlar"].items()
                    if t not in (benim, oyuncu["takim"]) and (b.get("lig") or b.get("diger"))
                    and oyuncu["guc"] - 6 <= b["guc"] <= sahip["guc"] - 4
                    and len(durum["kadrolar"][t]) < KADRO_EN_FAZLA - 2]
        if not hedefler:
            continue
        opsiyon = round(piyasa_degeri(oyuncu) * random.uniform(1.1, 1.5), 1) if random.random() < 0.3 else None
        kayitlar.append(kirala(durum, oyuncu["id"], random.choice(hedefler), random.choice(PAY_SECENEKLERI[1:]),
                               0.0, opsiyon, opsiyon is not None and random.random() < 0.25))
    return kayitlar


def kiralik_donusleri(durum):
    """Sezon sonu: süresi biten kiralıklar sona erer. Zorunlu opsiyonda oyuncu kalır (bedel gelecek yaz
    ödenir); yapay zekâ kulüpler beğendikleri oyuncunun isteğe bağlı opsiyonunu bazen kullanır;
    geri kalanlar kulüplerine döner.
    Döndürür: menajerin kulübünü ilgilendiren satırlar"""
    benim = menajer_takimi(durum)
    satirlar = []
    for oyuncu_id in list(durum.get("kiraliklar", [])):
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is None or not kiralik_mi(oyuncu):
            durum["kiraliklar"].remove(oyuncu_id)
            continue
        k = oyuncu["kiralik"]
        if k["bitis"] > durum["sezon"]:
            continue
        alan, sahip = oyuncu["takim"], k["sahip"]
        ilgili = benim in (alan, sahip)
        if k.get("opsiyon"):
            begendi = (alan != benim and oyuncu["s"]["mac"] >= 12 and random.random() < 0.5
                       and durum["takimlar"][alan]["butce"] >= k["opsiyon"])
            if k["zorunlu"] or begendi:
                tutar = k["opsiyon"]
                satin_al(durum, oyuncu, alan, pesin=not k["zorunlu"])
                if ilgili:
                    satirlar.append(f"• {oyuncu['ad']}: {alan} satın alma opsiyonunu "
                                    f"{'(zorunlu) ' if k['zorunlu'] else ''}kullandı, {deger_yazisi(tutar)}")
                continue
        durum["kiraliklar"].remove(oyuncu_id)
        oyuncu.pop("kiralik")
        if sahip in durum["kadrolar"]:
            oyuncuyu_tasi(durum, oyuncu_id, sahip)
        if ilgili:
            satirlar.append(f"• {oyuncu['ad']}: kiralık süresi bitti, {sahip} kulübüne döndü "
                            f"(bu sezon {oyuncu['s']['mac']} maç, {oyuncu['s']['gol']} gol)")
    return satirlar


def kiraliklarim(durum):
    """Menajerin kiraladığı ve kiraya verdiği oyuncular. Döndürür: (gelenler, gidenler)"""
    benim = menajer_takimi(durum)
    gelenler, gidenler = [], []
    for oyuncu_id in durum.get("kiraliklar", []):
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is None or not kiralik_mi(oyuncu):
            continue
        if oyuncu["takim"] == benim:
            gelenler.append(oyuncu)
        elif oyuncu["kiralik"]["sahip"] == benim:
            gidenler.append(oyuncu)
    return gelenler, gidenler
