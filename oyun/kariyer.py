# =============================================================================
# oyun/kariyer.py
# Kariyer modu: oyuncunun menajer olarak bir kulübü yönetmesi.
#   - Yönetimin sezon hedefi (şampiyonluk, Avrupa, ligde kalma...)
#   - Yönetimin menajere güveni: her maçtan sonra artar ya da azalır
#   - Güven tükenirse ya da hedefin çok gerisinde kalınırsa menajer kovulur,
#     ona daha küçük kulüplerden iş teklifi gelir
#   - Başarılı menajere daha büyük kulüplerden teklif gelir
#   - Gelen kutusu (haberler)
# =============================================================================

import random

from oyun.hoca import beklenen_siralar, hoca_olustur, yeni_hoca_sec, hoca_dizilisi
from oyun.ligler_veri import LIGLER, KUPALAR
from oyun.veriler import (MENAJER_BASLANGIC_REYTINGI, BASLANGIC_GUVENI, KOVULMA_GUVENI, DIZILIS_YAZILARI)

EN_FAZLA_HABER = 400


# ------------------------------------------------------------ haberler

def haber_ekle(durum, baslik, metin, tur="genel"):
    """Gelen kutusuna bir haber ekler (en yenisi başta).
    tur: "genel", "mac", "transfer", "yonetim", "kupa", "odul" (ekranda simge ve renk için)"""
    durum.setdefault("haberler", []).insert(0, {"tarih": durum.get("bugun", ""), "baslik": baslik,
                                                "metin": metin, "tur": tur, "okundu": False})
    del durum["haberler"][EN_FAZLA_HABER:]


def okunmamis_haber_sayisi(durum):
    return sum(1 for haber in durum.get("haberler", []) if not haber["okundu"])


# ------------------------------------------------------------ menajer

def menajer_olustur(ad):
    """Yeni bir menajer profili."""
    return {"ad": ad, "takim": None, "reyting": MENAJER_BASLANGIC_REYTINGI, "guven": BASLANGIC_GUVENI,
            "hedef": None, "kariyer": [], "kupalar": [], "toplam": {"mac": 0, "g": 0, "b": 0, "m": 0},
            "kovuldu": False}


def menajer_hocasi(menajer, dizilis="4-3-3"):
    """Menajerin kulüpteki teknik direktör kaydı (maç motoru hoca reytingini buradan okur)."""
    hoca = hoca_olustur(menajer["ad"], "Türkiye", 38, menajer["reyting"], dizilis)
    hoca["kullanici"] = True
    return hoca


def hedef_belirle(durum):
    """Yönetimin bu sezon menajerden beklediği sıra ve hedefin yazısı.
    Takımın ligdeki güç sırasına göre belirlenir."""
    menajer = durum["menajer"]
    takim = menajer["takim"]
    kod = durum["takimlar"][takim]["lig"]
    lig = LIGLER[kod]
    takimlar = durum["ligler"][kod]["takimlar"]
    beklenen = beklenen_siralar(durum, takimlar)[takim]
    sl_son = lig["avrupa"]["SL"][1]
    avrupa_son = max(son for ilk, son in lig["avrupa"].values())
    n = len(takimlar)
    if beklenen == 1:
        hedef_sira, yazi = 1, "Şampiyonluk"
    elif beklenen <= sl_son:
        hedef_sira, yazi = sl_son, "Şampiyonlar Ligi'ne katılmak (ilk " + str(sl_son) + ")"
    elif beklenen <= avrupa_son + 1:
        hedef_sira, yazi = avrupa_son, "Avrupa kupalarına katılmak (ilk " + str(avrupa_son) + ")"
    elif beklenen <= n // 2:
        hedef_sira, yazi = n // 2, "Üst yarıda bitirmek (ilk " + str(n // 2) + ")"
    else:
        hedef_sira, yazi = n - lig["dusme"], "Ligde kalmak"
    menajer["hedef"] = {"sira": hedef_sira, "yazi": yazi, "beklenen": beklenen}
    return menajer["hedef"]


def guven_yazisi(guven):
    """Yönetimin güven seviyesinin sözlü karşılığı."""
    if guven >= 80:
        return "Çok memnun"
    if guven >= 60:
        return "Memnun"
    if guven >= 40:
        return "Kararsız"
    if guven >= 25:
        return "Endişeli"
    return "Sabrı tükeniyor"


def guveni_degistir(durum, miktar):
    menajer = durum["menajer"]
    menajer["guven"] = round(max(0, min(100, menajer["guven"] + miktar)), 1)


def mac_sonrasi(durum, sonuc):
    """Menajerin takımının maçından sonra güveni ve kariyer sayılarını günceller."""
    menajer = durum.get("menajer")
    if menajer is None or menajer["takim"] not in (sonuc["ev"], sonuc["dep"]):
        return
    taraf = "ev" if sonuc["ev"] == menajer["takim"] else "dep"
    rakip = sonuc["dep" if taraf == "ev" else "ev"]
    attigi, yedigi = sonuc[taraf + "_gol"], sonuc[("dep" if taraf == "ev" else "ev") + "_gol"]
    fark = durum["takimlar"][rakip]["guc"] - durum["takimlar"][menajer["takim"]]["guc"]   # + ise rakip güçlü
    carpan = 0.7 if sonuc.get("tur") == "avrupa" else 1.0

    from oyun.basarimlar import mac_kaydet
    mac_kaydet(durum, sonuc, menajer["takim"])
    toplam = menajer["toplam"]
    toplam["mac"] += 1
    if attigi > yedigi:
        toplam["g"] += 1
        degisim = 1.6 + max(0, fark) * 0.15
    elif attigi == yedigi:
        toplam["b"] += 1
        degisim = 0.3 if fark >= 0 else -0.6
    else:
        toplam["m"] += 1
        degisim = -1.8 - max(0, -fark) * 0.15
    guveni_degistir(durum, degisim * carpan)


def lig_haftasi_degerlendir(durum):
    """Her lig haftasından sonra yönetim gidişata bakar. Hedefin çok gerisindeyse güven azalır.
    Güven tükenirse menajer sezon ortasında kovulur.
    Döndürür: kovulduysa açıklama, yoksa None"""
    menajer = durum.get("menajer")
    if menajer is None or menajer["takim"] is None:
        return None
    takim = menajer["takim"]
    kod = durum["takimlar"][takim]["lig"]
    lig = durum["ligler"][kod]
    if lig["hafta"] < 8:
        return None
    from oyun.lig import lig_siralamasi
    sira = lig_siralamasi(lig).index(takim) + 1
    fark = sira - menajer["hedef"]["sira"]
    if fark >= 6:
        guveni_degistir(durum, -1.2)
    elif fark <= -3:
        guveni_degistir(durum, 0.5)
    if menajer["guven"] < KOVULMA_GUVENI and lig["hafta"] >= 10:
        return kovul(durum, f"Kötü gidişat nedeniyle görevinize son verildi ({sira}. sıradasınız).")
    if menajer["guven"] < 25 and not menajer.get("uyarildi"):
        menajer["uyarildi"] = True
        haber_ekle(durum, "Yönetimden uyarı",
                   f"{takim} yönetimi takımın gidişatından memnun değil. Sonuçlar düzelmezse "
                   "görevinize son verilecek.", "yonetim")
    if menajer["guven"] >= 40:
        menajer["uyarildi"] = False
    return None


# ------------------------------------------------------------ kovulma ve iş teklifleri

def is_teklifi_uret(durum, en_az_guc, en_cok_guc, adet=3):
    """Gücü verilen aralıkta olan lig kulüplerinden iş teklifleri seçer.
    Aralıkta yeterli kulüp yoksa aralığın ortasına en yakın kulüpler seçilir."""
    orta = (en_az_guc + en_cok_guc) / 2
    # Bu yaz küme düşecek kulüpler teklif yapmaz
    dusenler = {t for liste in ((durum.get("sezon_sonu") or {}).get("dusenler") or {}).values() for t in liste}
    adaylar = [t for t, b in durum["takimlar"].items()
               if b.get("lig") and t != durum["menajer"].get("takim") and t not in dusenler]
    aralikta = [t for t in adaylar if en_az_guc <= durum["takimlar"][t]["guc"] <= en_cok_guc]
    random.shuffle(aralikta)
    if len(aralikta) < adet:
        yakinlar = sorted((t for t in adaylar if t not in aralikta),
                          key=lambda t: abs(durum["takimlar"][t]["guc"] - orta))
        aralikta += yakinlar[:adet - len(aralikta)]
    return aralikta[:adet]


def kovul(durum, sebep, kayit=None):
    """Menajer kovulur: kulübe yeni bir hoca gelir, menajere iş teklifleri sunulur.
    kayit: kariyer geçmişine yazılacak kayıt (verilmezse kısa bir kayıt oluşturulur)"""
    menajer = durum["menajer"]
    eski = menajer["takim"]
    eski_guc = durum["takimlar"][eski]["guc"]
    yeni_hoca = yeni_hoca_sec(durum, eski)
    durum["serbest_hocalar"].remove(yeni_hoca)
    yeni_hoca.update({"mac": 0, "g": 0, "b": 0, "m": 0, "baslangic": durum["bugun"]})
    durum["hocalar"][eski] = yeni_hoca
    durum["dizilisler"][eski] = hoca_dizilisi(yeni_hoca)
    durum["hoca_degisiklikleri"].append({"Zaman": durum["bugun"], "Takım": eski, "Ayrılan": menajer["ad"],
                                         "Ayrılanın karnesi": "", "Sebep": sebep,
                                         "Yerine gelen": yeni_hoca["ad"], "sezon": durum["sezon"]})
    menajer["kariyer"].append(kayit or {"sezon": durum["sezon"], "takim": eski, "sonuc": "Kovuldu",
                                        "aciklama": sebep})
    menajer["takim"] = None
    menajer["kovuldu"] = True
    menajer["reyting"] = max(50, menajer["reyting"] - 2)
    durum["is_teklifleri"] = is_teklifi_uret(durum, eski_guc - 10, eski_guc - 2)
    haber_ekle(durum, "Görevinize son verildi", f"{eski} yönetimi: {sebep}\n\nYeni bir kulüp bulmak için "
               "Kariyer sayfasındaki iş tekliflerine bakın.", "yonetim")
    return sebep


def kulube_gec(durum, takim):
    """Menajer yeni bir kulübün başına geçer (ilk kulüp, iş teklifi ya da kovulduktan sonra)."""
    menajer = durum["menajer"]
    eski = menajer.get("takim")
    if eski is not None:
        # Eski kulübe boştaki hocalardan biri gelir
        yeni_hoca = yeni_hoca_sec(durum, eski)
        durum["serbest_hocalar"].remove(yeni_hoca)
        yeni_hoca.update({"mac": 0, "g": 0, "b": 0, "m": 0, "baslangic": durum.get("bugun", "")})
        durum["hocalar"][eski] = yeni_hoca
        durum["dizilisler"][eski] = hoca_dizilisi(yeni_hoca)
        menajer["kariyer"].append({"sezon": durum["sezon"], "takim": eski, "sonuc": "Ayrıldı",
                                   "aciklama": f"{takim} kulübünün teklifini kabul etti"})
    eski_hoca = durum["hocalar"].get(takim)
    if eski_hoca is not None and not eski_hoca.get("kullanici"):
        durum["serbest_hocalar"].append(eski_hoca)
    dizilis = eski_hoca["dizilis"] if eski_hoca else "4-3-3"
    hoca = menajer_hocasi(menajer, dizilis)
    hoca["baslangic"] = durum.get("bugun", "")
    durum["hocalar"][takim] = hoca
    durum["dizilisler"][takim] = DIZILIS_YAZILARI[dizilis]
    menajer["takim"] = takim
    menajer["kovuldu"] = False
    menajer["guven"] = BASLANGIC_GUVENI
    menajer["uyarildi"] = False
    durum["taktik"] = {"mentalite": "Dengeli", "ilk11": []}
    durum["is_teklifleri"] = []
    hedef = hedef_belirle(durum)
    haber_ekle(durum, f"{takim} kulübüne hoş geldiniz!",
               f"{takim} yönetimi sizi yeni teknik direktör olarak duyurdu.\n\n"
               f"Sezon hedefi: {hedef['yazi']}.\n"
               f"Transfer bütçesi: {durum['takimlar'][takim]['butce']:.1f} M€.\n\n"
               "Kadro ve Taktik sayfasından dizilişinizi ve ilk 11'inizi belirleyebilirsiniz.", "yonetim")


# ------------------------------------------------------------ sezon sonu

def sezon_sonu_degerlendir(durum, siralamalar, kupa_sonuclari):
    """Sezon sonunda yönetim menajeri değerlendirir.

    Parametreler:
        siralamalar     : {lig kodu: [takımlar sıralı]}
        kupa_sonuclari  : {kupa kodu: {"sampiyon": takım, ...}}
    Döndürür: değerlendirme yazısı
    """
    menajer = durum.get("menajer")
    if menajer is None or menajer["takim"] is None:
        return ""
    takim = menajer["takim"]
    kod = durum["takimlar"][takim]["lig"]
    sira = siralamalar[kod].index(takim) + 1
    n = len(siralamalar[kod])
    hedef = menajer["hedef"]
    fark = hedef["sira"] - sira          # + ise hedefin üstünde

    kupalar = []
    if sira == 1:
        kupalar.append(f"{LIGLER[kod]['ad']} şampiyonluğu")
    for kupa_kodu, bilgi in kupa_sonuclari.items():
        if bilgi.get("sampiyon") == takim:
            kupalar.append(f"{KUPALAR[kupa_kodu]['ad']} şampiyonluğu")
    menajer["kupalar"] += [f"{durum['sezon']}-{str(durum['sezon'] + 1)[2:]} {kupa}" for kupa in kupalar]

    guveni_degistir(durum, fark * 4 + len(kupalar) * 15)
    menajer["reyting"] = max(50, min(95, menajer["reyting"] + max(-3, min(3, fark // 2)) + len(kupalar) * 2))
    durum["hocalar"][takim]["reyting"] = menajer["reyting"]

    dustu = sira > n - LIGLER[kod]["dusme"]
    kayit = {"sezon": durum["sezon"], "takim": takim, "lig": LIGLER[kod]["ad"], "sira": sira,
             "hedef": hedef["yazi"], "kupalar": kupalar}
    if dustu or menajer["guven"] < 25 or fark <= -6:
        sebep = "Takım küme düştü." if dustu else f"Sezon hedefinin çok gerisinde kalındı ({sira}. sıra)."
        kayit.update({"sonuc": "Kovuldu", "aciklama": sebep})
        kovul(durum, sebep, kayit)
        return f"{sira}. sıra. {sebep} Görevinize son verildi."

    kayit["sonuc"] = "Devam"
    menajer["kariyer"].append(kayit)
    if fark >= 2 or kupalar:
        yazi = f"Yönetim harika bir sezon geçirdiğinizi düşünüyor ({sira}. sıra)."
        # Başarılı menajere büyük kulüplerden teklif gelebilir
        guc = durum["takimlar"][takim]["guc"]
        if random.random() < 0.6:
            durum["is_teklifleri"] = is_teklifi_uret(durum, guc + 2, guc + 12, adet=2)
            if durum["is_teklifleri"]:
                haber_ekle(durum, "Size iş teklifi var!",
                           "Başarınız dikkat çekti. " + " ve ".join(durum["is_teklifleri"]) +
                           " sizi teknik direktör olarak istiyor. Kariyer sayfasından teklifleri "
                           "değerlendirebilirsiniz.", "yonetim")
    elif fark >= 0:
        yazi = f"Yönetim hedefe ulaştığınız için memnun ({sira}. sıra)."
    else:
        yazi = f"Yönetim hedefin gerisinde kalınmasından memnun değil ({sira}. sıra)."
    return yazi
