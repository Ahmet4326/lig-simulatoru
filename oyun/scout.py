# =============================================================================
# oyun/scout.py
# Scout ağı ve altyapı (kariyer modu).
#
# Scout ağı:
#   - Menajer scoutlarına görev verir: hangi ligde, hangi mevkide, en fazla kaç yaşında.
#   - Görev sürerken her birkaç günde bir rapor gelir. Scoutlar potansiyeli yüksek
#     oyuncuları daha çok fark eder (gizli yetenekler).
#   - Raporu olmayan oyuncuların gerçek reytingi bilinmez: ekranda aralık olarak görünür
#     (ör. "74-80"), potansiyeli "?" görünür. Scout ağı geliştikçe raporlar daha doğru olur.
#   - Tek bir oyuncu için de scout gönderilebilir (2 gün sonra rapor).
# Altyapı:
#   - Her kulübün 1-5 arası altyapı tesisi var. İyi tesis daha yetenekli gençler çıkarır.
#   - Menajerin kulübüne her sezon başında altyapıdan aday gençler gelir; menajer
#     hangilerini A takıma alacağını seçer, almadıkları sezon sonunda ayrılır.
# =============================================================================

import hashlib
import random

from oyun.finans import para_ekle
from oyun.oyuncu import piyasa_degeri, deger_yazisi, oyuncu_ekle, bos_forma_numarasi
from oyun.veriler import KADRO_EN_FAZLA, MEVKI_ADLARI

EN_YUKSEK_SEVIYE = 5
RAPOR_ARALIGI = 3                # görev sürerken kaç günde bir rapor gelir
GOREV_SURESI = 12                # bir scout görevi kaç gün sürer
UNLU_OYUNCU_SINIRI = 86          # bu reytingin üstündeki yıldızları herkes tanır
SCOUT_MALIYETI = {2: 0.8, 3: 2.0, 4: 4.0, 5: 7.0}        # bir sonraki seviyeye geçiş (M€)
ALTYAPI_MALIYETI = {2: 1.5, 3: 4.0, 4: 8.0, 5: 14.0}
YORUMLAR = ((10, "Geleceğin yıldızı olabilir"), (6, "Gelişmeye çok açık"), (3, "Biraz daha gelişebilir"),
            (0, "Zirvesinde"))


def menajer_takimi(durum):
    menajer = durum.get("menajer")
    return None if menajer is None else menajer.get("takim")


def scout_bilgisi(durum):
    return durum.setdefault("scout", {"seviye": 2, "gorevler": [], "raporlar": {}, "sonraki_no": 1})


def altyapi_seviyesi(durum, takim):
    """Kulübün altyapı tesisi (1-5). İlk kez sorulduğunda kulübün gücüne göre belirlenir."""
    bilgi = durum["takimlar"][takim]
    if "altyapi_seviye" not in bilgi:
        guc = bilgi["guc"]
        bilgi["altyapi_seviye"] = 5 if guc >= 86 else 4 if guc >= 80 else 3 if guc >= 74 else 2 if guc >= 68 else 1
    return bilgi["altyapi_seviye"]


# ------------------------------------------------------------ bilinen değerler

def _sabit(oyuncu, anahtar, en_az, en_cok):
    sayi = int(hashlib.md5(f"{oyuncu['id']}|{anahtar}".encode()).hexdigest()[:6], 16) / 0xFFFFFF
    return int(round(en_az + (en_cok - en_az) * sayi))


def bilinen(durum, oyuncu):
    """Menajerin oyuncu hakkında bildikleri.
    Döndürür: {"guc": yazı, "pot": yazı, "kesin": bool, "rapor": rapor ya da None}"""
    takim = menajer_takimi(durum)
    if takim is None or oyuncu.get("takim") == takim:
        return {"guc": str(oyuncu["guc"]), "pot": str(oyuncu["potansiyel"]), "kesin": True, "rapor": None}
    rapor = scout_bilgisi(durum)["raporlar"].get(oyuncu["id"])
    if rapor is not None:
        hata = rapor["hata"]
        pot_alt = max(oyuncu["guc"], oyuncu["potansiyel"] - hata)
        pot = str(oyuncu["potansiyel"]) if hata == 0 else f"{pot_alt}-{min(95, oyuncu['potansiyel'] + hata)}"
        guc = str(oyuncu["guc"]) if hata <= 1 else f"{oyuncu['guc'] - 1}-{oyuncu['guc'] + 1}"
        return {"guc": guc, "pot": pot, "kesin": hata == 0, "rapor": rapor}
    if oyuncu["guc"] >= UNLU_OYUNCU_SINIRI:
        return {"guc": str(oyuncu["guc"]), "pot": "?", "kesin": False, "rapor": None}
    kayma = _sabit(oyuncu, "aralik", 0, 5)          # aralık her oyuncu için hep aynı
    alt = oyuncu["guc"] - kayma
    return {"guc": f"{alt}-{alt + 6}", "pot": "?", "kesin": False, "rapor": None}


def raporu_var(durum, oyuncu):
    return oyuncu.get("takim") == menajer_takimi(durum) or oyuncu["id"] in scout_bilgisi(durum)["raporlar"]


def rapor_yaz(durum, oyuncu, gorev_no=None):
    """Oyuncu hakkında scout raporu oluşturur (scout ağının seviyesine göre hata payıyla)."""
    scout = scout_bilgisi(durum)
    hata = max(0, 4 - scout["seviye"]) + random.choice((0, 0, 1))
    fark = oyuncu["potansiyel"] - oyuncu["guc"]
    yorum = next(yazi for sinir, yazi in YORUMLAR if fark >= sinir)
    if oyuncu["yas"] >= 31:
        yorum = "Tecrübeli, kısa vadeli çözüm"
    rapor = {"tarih": durum.get("bugun", ""), "hata": min(hata, 5), "yorum": yorum, "gorev": gorev_no,
             "takim": oyuncu["takim"], "deger": round(piyasa_degeri(oyuncu), 2)}
    scout["raporlar"][oyuncu["id"]] = rapor
    return rapor


# ------------------------------------------------------------ görevler

BOLGELER = {"Bütün Avrupa": None}          # arayüz ligleri ekler


def gorev_ver(durum, bolge, mevki=None, en_cok_yas=40, en_az_reyting=0):
    """Yeni scout görevi. bolge: lig kodu, "DIGER" (diğer kulüpler) ya da None (her yer)."""
    scout = scout_bilgisi(durum)
    if len(scout["gorevler"]) >= scout["seviye"]:
        return False, f"Scout ağınız aynı anda en fazla {scout['seviye']} görev yürütebilir."
    gorev = {"no": scout["sonraki_no"], "bolge": bolge, "mevki": mevki, "en_cok_yas": en_cok_yas,
             "en_az_reyting": en_az_reyting, "kalan": GOREV_SURESI, "bulunan": 0, "oyuncu": None}
    scout["sonraki_no"] += 1
    scout["gorevler"].append(gorev)
    return True, "Scoutlarınız yola çıktı. Raporlar birkaç gün içinde gelmeye başlayacak."


def oyuncu_izle(durum, oyuncu_id):
    """Tek bir oyuncu için scout gönderir (2 gün sonra rapor)."""
    scout = scout_bilgisi(durum)
    if any(g.get("oyuncu") == oyuncu_id for g in scout["gorevler"]):
        return False, "Bu oyuncu zaten izleniyor."
    scout["gorevler"].append({"no": scout["sonraki_no"], "bolge": None, "mevki": None, "en_cok_yas": 40,
                              "en_az_reyting": 0, "kalan": 2, "bulunan": 0, "oyuncu": oyuncu_id})
    scout["sonraki_no"] += 1
    return True, "Bir scout oyuncuyu izlemeye gitti; 2 gün içinde rapor gelecek."


def gorev_iptal(durum, gorev_no):
    scout = scout_bilgisi(durum)
    scout["gorevler"] = [g for g in scout["gorevler"] if g["no"] != gorev_no]


def adaylar(durum, gorev):
    """Görevin şartlarına uyan, henüz raporu olmayan oyuncular."""
    takim = menajer_takimi(durum)
    raporlar = scout_bilgisi(durum)["raporlar"]
    sonuc = []
    for o in durum["oyuncular"].values():
        if o["takim"] == takim or o["id"] in raporlar:
            continue
        if gorev["mevki"] and o["mevki"] != gorev["mevki"]:
            continue
        if o["yas"] > gorev["en_cok_yas"] or o["guc"] < gorev["en_az_reyting"]:
            continue
        lig = durum["takimlar"][o["takim"]]["lig"]
        if gorev["bolge"] == "DIGER" and lig:
            continue
        if gorev["bolge"] not in (None, "DIGER") and lig != gorev["bolge"]:
            continue
        sonuc.append(o)
    return sonuc


def gun_gecti(durum):
    """Her oyun gününden sonra scout görevleri ilerler. Döndürür: yeni raporların listesi [(oyuncu, rapor)]"""
    if menajer_takimi(durum) is None or "scout" not in durum:
        return []
    from oyun.kariyer import haber_ekle
    scout = durum["scout"]
    yeniler = []
    for gorev in list(scout["gorevler"]):
        gorev["kalan"] -= 1
        if gorev.get("oyuncu"):
            if gorev["kalan"] <= 0:
                oyuncu = durum["oyuncular"].get(gorev["oyuncu"])
                if oyuncu:
                    yeniler.append((oyuncu, rapor_yaz(durum, oyuncu, gorev["no"])))
                scout["gorevler"].remove(gorev)
            continue
        if (GOREV_SURESI - gorev["kalan"]) % RAPOR_ARALIGI == 0:
            liste = adaylar(durum, gorev)
            adet = min(len(liste), 1 + scout["seviye"] // 2)
            for i in range(adet):
                # Potansiyeli yüksek ve genç oyuncular daha kolay dikkat çeker
                agirliklar = [max(1, o["potansiyel"] - 58) ** 2 + max(0, o["potansiyel"] - o["guc"]) * 8 for o in liste]
                secilen = random.choices(liste, weights=agirliklar)[0]
                liste.remove(secilen)
                yeniler.append((secilen, rapor_yaz(durum, secilen, gorev["no"])))
                gorev["bulunan"] += 1
        if gorev["kalan"] <= 0:
            scout["gorevler"].remove(gorev)
    if yeniler:
        satirlar = [f"• {o['ad']} ({MEVKI_ADLARI[o['mevki']]}, {o['yas']} yaş, {o['takim']}) — {r['yorum']}"
                    for o, r in yeniler]
        haber_ekle(durum, f"Scout raporu: {len(yeniler)} oyuncu", "Scoutlarınız şu oyuncuları inceledi:\n" +
                   "\n".join(satirlar) + "\n\nScout & Altyapı sayfasındaki 'Raporlar' bölümünden inceleyebilirsiniz.",
                   "transfer")
    return yeniler


def seviye_yukselt(durum, tur):
    """Scout ağını ya da altyapı tesisini bir seviye yükseltir (transfer bütçesinden ödenir).
    tur: "scout" ya da "altyapi". Döndürür: (başarılı mı, açıklama)"""
    takim = menajer_takimi(durum)
    if takim is None:
        return False, "Bir kulübü yönetmiyorsunuz."
    if tur == "scout":
        mevcut = scout_bilgisi(durum)["seviye"]
        maliyetler = SCOUT_MALIYETI
    else:
        mevcut = altyapi_seviyesi(durum, takim)
        maliyetler = ALTYAPI_MALIYETI
    if mevcut >= EN_YUKSEK_SEVIYE:
        return False, "Zaten en yüksek seviyede."
    maliyet = maliyetler[mevcut + 1]
    if durum["takimlar"][takim]["butce"] < maliyet:
        return False, f"Bütçeniz yetmiyor ({deger_yazisi(maliyet)} gerekiyor)."
    para_ekle(durum, takim, -maliyet, "Scout ağı geliştirme" if tur == "scout" else "Altyapı tesisi yatırımı")
    if tur == "scout":
        scout_bilgisi(durum)["seviye"] = mevcut + 1
    else:
        durum["takimlar"][takim]["altyapi_seviye"] = mevcut + 1
    return True, f"{'Scout ağınız' if tur == 'scout' else 'Altyapı tesisiniz'} {mevcut + 1}. seviyeye yükseldi."


# ------------------------------------------------------------ altyapı adayları

def altyapi_adaylari_uret(durum, adet=None):
    """Menajerin kulübüne sezon başında altyapıdan gelen aday gençler (kadroda değiller)."""
    from oyun.oyuncu import altyapi_oyuncusu_uret
    takim = menajer_takimi(durum)
    if takim is None:
        return []
    bilgi = durum["takimlar"][takim]
    seviye = altyapi_seviyesi(durum, takim)
    adet = adet or random.randint(3, 4) + (1 if seviye >= 4 else 0)
    isimler = {o["ad"] for o in durum["oyuncular"].values()}
    numaralar = {durum["oyuncular"][i]["forma_no"] for i in durum["kadrolar"][takim]}
    adaylar_ = []
    for i in range(adet):
        mevki = random.choices(("KL", "DF", "OS", "FV"), weights=(1, 4, 4, 3))[0]
        genc = altyapi_oyuncusu_uret(takim, mevki, bilgi["guc"], isimler, numaralar, bilgi["havuz"], bilgi["ulke"],
                                     tesis=seviye)
        genc["id"] = f"a{durum['sonraki_id']}"
        durum["sonraki_id"] += 1
        adaylar_.append(genc)
    durum["altyapi_adaylari"] = adaylar_
    return adaylar_


def aday_potansiyel_yazisi(durum, genc):
    """Altyapı sorumlusunun potansiyel tahmini: tesis iyileştikçe tahmin daralır."""
    seviye = altyapi_seviyesi(durum, menajer_takimi(durum))
    hata = (EN_YUKSEK_SEVIYE - seviye) * 2
    if hata == 0:
        return str(genc["potansiyel"])
    kayma = int(hashlib.md5(genc["ad"].encode()).hexdigest()[:4], 16) % (hata + 1)
    alt = genc["potansiyel"] - kayma
    return f"{alt}-{alt + hata}"


def adayi_al(durum, aday_id):
    """Aday genci A takıma alır. Döndürür: (başarılı mı, açıklama)"""
    takim = menajer_takimi(durum)
    aday = next((g for g in durum.get("altyapi_adaylari", []) if g["id"] == aday_id), None)
    if takim is None or aday is None:
        return False, "Aday bulunamadı."
    if len(durum["kadrolar"][takim]) >= KADRO_EN_FAZLA:
        return False, f"Kadronuz dolu ({KADRO_EN_FAZLA} oyuncu)."
    durum["altyapi_adaylari"].remove(aday)
    aday.pop("id")
    numaralar = {durum["oyuncular"][i]["forma_no"] for i in durum["kadrolar"][takim]}
    if aday.get("forma_no") in numaralar:
        aday["forma_no"] = bos_forma_numarasi(numaralar, (40, 99))
    durum["kadrolar"][takim].append(oyuncu_ekle(durum, aday))
    return True, f"{aday['ad']} A takıma yükseldi."


def adayi_gonder(durum, aday_id):
    durum["altyapi_adaylari"] = [g for g in durum.get("altyapi_adaylari", []) if g["id"] != aday_id]
    return True, "Aday gönderildi."
