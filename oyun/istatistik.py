# =============================================================================
# oyun/istatistik.py
# Ekranda gösterilecek bilgileri hazırlayan fonksiyonlar: gol krallığı,
# puan tablosu satırları, takım istatistikleri, maç olayları, sezon özeti,
# transfer piyasası, ödüller... Masaüstü uygulaması bu fonksiyonların
# sonuçlarını ekranda gösterir. Bu dosya ekranla ilgili hiçbir şey çizmez.
# =============================================================================

from oyun.lig import tabloyu_sirala
from oyun.ligler_veri import LIGLER, KUPALAR, KUPA_SIRASI
from oyun.moral import form_yazisi
from oyun.oyuncu import piyasa_degeri, deger_yazisi
from oyun.sozlesme import maas_yazisi
from oyun.takvim import tarih_yazisi, kisa_tarih
from oyun.veriler import MEVKI_ADLARI

# Oyuncu sıralaması seçenekleri: ekranda görünen ad -> oyuncu_siralamasi() ölçütü
KRITERLER = {"Gol krallığı": "gol", "Asist krallığı": "asist", "Kartlar": "kart",
             "Ortalama puan (en az 5 maç)": "puan", "En yüksek reyting": "reyting",
             "En değerli oyuncular": "deger", "En çok gelişen (geçen sezona göre)": "gelisim",
             "Genç yetenekler (21 yaş ve altı)": "genc"}
AVRUPA_KRITERLERI = {"Gol krallığı": "gol", "Asist krallığı": "asist", "Ortalama puan (en az 3 maç)": "puan"}


def kucuk_harfe_cevir(metin):
    """Türkçeye uygun küçük harf: Python'un lower() fonksiyonu 'I' harfini 'i'
    yapar, Türkçede 'ı' olmalı. O yüzden önce I ve İ harflerini kendim çeviriyorum."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


# Aramada şapkalı/noktalı harfler sade hâliyle de bulunsun diye: "leao" -> Leão, "ozil" -> Özil
SADE_HARFLER = {
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "á": "a", "à": "a", "â": "a", "ã": "a", "ä": "a", "å": "a",
    "é": "e", "è": "e", "ê": "e", "ë": "e", "í": "i", "î": "i", "ï": "i",
    "ó": "o", "ò": "o", "ô": "o", "õ": "o", "ø": "o", "ú": "u", "ù": "u", "û": "u",
    "ñ": "n", "ć": "c", "č": "c", "š": "s", "ž": "z", "đ": "d", "ý": "y", "ł": "l",
    "ř": "r", "ě": "e", "ů": "u", "ą": "a", "ę": "e", "ś": "s", "ź": "z", "ż": "z", "ń": "n", "ă": "a",
    "ț": "t", "ș": "s",
}


def aramaya_hazirla(metin):
    """Metni aramaya uygun hale getirir: Türkçe küçük harf ve sade harfler."""
    return "".join(SADE_HARFLER.get(harf, harf) for harf in kucuk_harfe_cevir(metin.strip()))


def logo_dosya_adi(takim):
    """Kulübün logo dosyasının adı: 'Bayern München' -> 'bayern_munchen.png', 'Bodø/Glimt' -> 'bodo_glimt.png'"""
    import re
    return re.sub(r"[^a-z0-9]+", "_", aramaya_hazirla(takim)).strip("_") + ".png"


def eslesme_derecesi(ad, aranan):
    """Aranan metin isme ne kadar iyi uyuyor?
    0: isim bununla başlıyor, 1: bir kelimesi (ör. soyadı) bununla başlıyor,
    2: ismin içinde geçiyor, None: hiç geçmiyor."""
    ad = aramaya_hazirla(ad)
    if ad.startswith(aranan):
        return 0
    if any(kelime.startswith(aranan) for kelime in ad.split()):
        return 1
    if aranan in ad:
        return 2
    return None


def takim_ara(durum, aranan, en_fazla=None):
    """Adı aranan metne uyan takımları bulur (büyük/küçük harf fark etmez).
    Önce oynatılan liglerdeki kulüpler gelir."""
    aranan = aramaya_hazirla(aranan)
    if aranan == "":
        return []
    bulunanlar = []
    for takim, bilgi in durum["takimlar"].items():
        derece = eslesme_derecesi(takim, aranan)
        if derece is not None:
            bulunanlar.append((derece, bilgi["lig"] is None, takim))
    bulunanlar.sort()
    return [kayit[2] for kayit in bulunanlar[:en_fazla]]


def oyuncu_ara(durum, aranan, en_fazla=30):
    """Adı aranan metne uyan oyuncuları bulur. Önce adı ya da soyadı bununla başlayanlar,
    sonra isminin içinde geçenler; her grupta reytingi yüksek olanlar önde.
    Döndürür: oyuncu kimliklerinin listesi"""
    aranan = aramaya_hazirla(aranan)
    if aranan == "":
        return []
    bulunanlar = []
    for oyuncu in durum["oyuncular"].values():
        derece = eslesme_derecesi(oyuncu["ad"], aranan)
        if derece == 1:
            derece = 0
        if derece is not None:
            bulunanlar.append((derece, -oyuncu["guc"], oyuncu["ad"], oyuncu["id"]))
    bulunanlar.sort()
    return [kayit[3] for kayit in bulunanlar[:en_fazla]]


# ------------------------------------------------------------ yarışma adları ve maçlar

def takim_ligi_adi(durum, takim):
    """Takımın oynadığı ligin adı (alt ligde ya da başka ülkedeyse açıklaması)."""
    bilgi = durum["takimlar"][takim]
    if bilgi["lig"]:
        return LIGLER[bilgi["lig"]]["ad"]
    if bilgi.get("alt_lig"):
        return LIGLER[bilgi["alt_lig"]]["ulke"] + " 2. Ligi"
    return bilgi["ulke"] + " Ligi"


def takimin_maclari(durum, takim):
    """Takımın bu sezonki bütün resmi maçları (lig + Avrupa), en yenisi başta.
    Her maç için (maç, taraf, rakip, yer, attığı, yediği) verir."""
    maclar = []
    kod = durum["takimlar"][takim]["lig"]
    if kod:
        for hafta in durum["ligler"][kod]["sonuclar"]:
            maclar += [mac for mac in hafta if takim in (mac["ev"], mac["dep"])]
    for kupa in durum["kupalar"].values():
        if takim in kupa["takimlar"]:
            from oyun.kupa import kupa_maclari
            maclar += [mac for mac in kupa_maclari(kupa) if takim in (mac["ev"], mac["dep"])]
    ulusal = durum.get("ulusal", {}).get(kod) if kod else None
    if ulusal and takim in ulusal["takimlar"]:
        from oyun.ulusal_kupa import kupa_maclari as ulusal_maclari
        maclar += [mac for mac in ulusal_maclari(ulusal) if takim in (mac["ev"], mac["dep"])]
    maclar.sort(key=lambda mac: mac.get("tarih", ""), reverse=True)
    for mac in maclar:
        if mac["ev"] == takim:
            yer = "Tarafsız" if mac.get("tarafsiz") else "İç saha"
            yield mac, "ev", mac["dep"], yer, mac["ev_gol"], mac["dep_gol"]
        else:
            yer = "Tarafsız" if mac.get("tarafsiz") else "Deplasman"
            yield mac, "dep", mac["ev"], yer, mac["dep_gol"], mac["ev_gol"]


def yarisma_kisaltmasi(mac):
    """Maçın yarışmasının kısa adı: 'Lig' ya da 'ŞL', 'AL', 'KL'."""
    if mac.get("tur") == "ulusal":
        return "Kupa"
    return KUPALAR[mac["kupa"]]["kisa"] if mac.get("tur") == "avrupa" else "Lig"


def oyuncu_mac_gecmisi(durum, oyuncu_id, adet=10):
    """Oyuncunun bu sezon ilk 11'de oynadığı son maçlar (en yenisi başta).
    Döndürür: [{"Tarih", "Yarışma", "Rakip", "Yer", "Skor", "Puan", "Gol", "Asist", "mac"}, ...]"""
    maclar = []
    for mac, taraf, rakip, yer, attigi, yedigi in takimin_maclari(durum, durum["oyuncular"][oyuncu_id]["takim"]):
        if len(maclar) >= adet:
            break
        if oyuncu_id not in mac["ilk11"][taraf]:
            continue        # bu maçta oynamamış (yedek, cezalı ya da sakat)
        maclar.append({"Tarih": kisa_tarih(mac["tarih"]), "Yarışma": yarisma_kisaltmasi(mac), "Rakip": rakip,
                       "Yer": yer, "Skor": f"{attigi} - {yedigi}", "Puan": mac["puanlar"][oyuncu_id],
                       "Gol": sum(1 for gol in mac["goller"] if gol[2] == oyuncu_id),
                       "Asist": sum(1 for gol in mac["goller"] if gol[4] == oyuncu_id), "mac": mac})
    return maclar


def ortalama_puan(istatistik):
    """Oyuncunun maç başına ortalama puanı."""
    if istatistik["mac"] == 0:
        return 0.0
    return round(istatistik["puan_toplam"] / istatistik["mac"], 2)


# --- Oyuncu sıralamaları için sıralama ölçütleri -----------------------------
# Eksi işareti büyükten küçüğe sıralamak için kullanılıyor. "a" lig ya da Avrupa istatistiği.

def gol_siralamasi(oyuncu, a):
    return (-a["gol"], -a["asist"], a["mac"])


def asist_siralamasi(oyuncu, a):
    return (-a["asist"], -a["gol"], a["mac"])


def kart_siralamasi(oyuncu, a):
    # Kırmızı kart 3 sarı değerinde sayılıyor
    return (-(a.get("kirmizi", 0) * 3 + a.get("sari", 0)), -a.get("kirmizi", 0))


def puan_siralamasi(oyuncu, a):
    return (-ortalama_puan(a), -a["mac"])


def reyting_siralamasi(oyuncu, a):
    return (-oyuncu["guc"], oyuncu["ad"])


def deger_siralamasi(oyuncu, a):
    return (-piyasa_degeri(oyuncu), -oyuncu["guc"])


def gelisim_siralamasi(oyuncu, a):
    return (-oyuncu.get("degisim", 0), -oyuncu["guc"])


def genc_siralamasi(oyuncu, a):
    return (-oyuncu["potansiyel"], -oyuncu["guc"], oyuncu["yas"])


SIRALAMA_OLCUTLERI = {"gol": gol_siralamasi, "asist": asist_siralamasi, "kart": kart_siralamasi,
                      "puan": puan_siralamasi, "reyting": reyting_siralamasi, "deger": deger_siralamasi,
                      "gelisim": gelisim_siralamasi, "genc": genc_siralamasi}
GENC_YAS_SINIRI = 21        # "genç yetenekler" listesine girmek için en fazla yaş
MAC_SARTSIZ = ("reyting", "deger", "gelisim", "genc")


def evre_yazisi(yas):
    """Oyuncunun kariyerinin hangi döneminde olduğu."""
    if yas <= 23:
        return "Gelişiyor"
    elif yas <= 29:
        return "Zirve çağı"
    elif yas <= 33:
        return "Tecrübeli"
    return "Kariyerinin sonu"


def altyapidan_yeni_mi(oyuncu):
    """Bu sezon altyapıdan yeni yükselmiş mi (henüz hiç sezon tamamlamadı)?"""
    return oyuncu["altyapi"] and oyuncu["kariyer"]["sezon"] == 0


def kariyer_yazisi(oyuncu):
    """Simülasyondaki kariyer toplamı (bu sezon dahil). Hiç sezon bitmediyse boş döndürür."""
    kariyer = oyuncu["kariyer"]
    if kariyer["sezon"] == 0:
        return ""
    s = oyuncu["s"]
    yazi = (f"Kariyeri ({kariyer['sezon'] + 1}. sezon): {kariyer['mac'] + s['mac']} lig maçı, "
            f"{kariyer['gol'] + s['gol']} gol, {kariyer['asist'] + s['asist']} asist")
    if kariyer["avrupa_mac"] + oyuncu["ks"]["mac"] > 0:
        yazi += f" · Avrupa: {kariyer['avrupa_mac'] + oyuncu['ks']['mac']} maç, " \
                f"{kariyer['avrupa_gol'] + oyuncu['ks']['gol']} gol"
    return yazi


def emekli_satirlari(durum, en_az_reyting=0):
    """Futbolu bırakan oyuncular: en son sezon en üstte, her sezonda en iyi oyuncular başta."""
    satirlar = [kayit for kayit in durum["emekliler"] if kayit["En yüksek reyting"] >= en_az_reyting]
    satirlar.sort(key=lambda kayit: (kayit["Sezon"], kayit["En yüksek reyting"]), reverse=True)
    return satirlar


def degisim_yazisi(oyuncu):
    """Reyting değişimini '+2', '-1' gibi yazar; değişim yoksa boş döndürür.
    Altyapıdan bu sezon yükselen oyuncu için 'Yeni' yazar."""
    if altyapidan_yeni_mi(oyuncu):
        return "Yeni"
    degisim = oyuncu.get("degisim", 0)
    if degisim > 0:
        return "+" + str(degisim)
    elif degisim < 0:
        return str(degisim)
    return ""


def durum_yazisi(oyuncu):
    """Oyuncunun maç günü durumu: sakat, cezalı ya da boş."""
    if oyuncu.get("sakat", 0) > 0:
        return f"Sakat ({oyuncu['sakat']} hf)"
    if oyuncu.get("ceza", 0) > 0:
        return "Cezalı"
    return ""


def oyuncu_satiri(oyuncu, a):
    """Sıralama ve kadro tablolarında bir oyuncunun satırı. a: lig ya da Avrupa istatistikleri"""
    return {
        "Oyuncu": oyuncu["ad"], "Takım": oyuncu["takim"], "Mevki": MEVKI_ADLARI[oyuncu["mevki"]],
        "Mvk": oyuncu["mevki"], "Uyruk": oyuncu.get("uyruk") or "-",
        "Yaş": oyuncu["yas"], "Reyting": oyuncu["guc"], "Pot.": oyuncu["potansiyel"],
        "Değer": deger_yazisi(piyasa_degeri(oyuncu)), "deger": piyasa_degeri(oyuncu),
        "Değişim": degisim_yazisi(oyuncu), "Maç": a["mac"], "Gol": a["gol"], "Asist": a["asist"],
        "Sarı": a.get("sari", 0), "Kırmızı": a.get("kirmizi", 0), "Ort. Puan": ortalama_puan(a),
        "Maçın Adamı": a.get("mac_adami", 0), "Durum": durum_yazisi(oyuncu), "id": oyuncu["id"],
    }


def oyuncu_siralamasi(durum, kriter="gol", lig=None, kupa=None, takim=None, ilk=10, en_az_mac=1):
    """Oyuncuları istenen ölçüte göre sıralar.

    Parametreler:
        kriter    : "gol", "asist", "kart", "puan", "reyting", "deger", "gelisim" veya "genc"
        lig       : sadece bu ligin oyuncuları (lig istatistikleri)
        kupa      : sadece bu Avrupa kupasının oyuncuları (kupa istatistikleri)
        takim     : sadece bu takımın oyuncuları
        ilk       : en fazla kaç oyuncu gösterilecek
        en_az_mac : listeye girmek için gereken en az maç sayısı
    Döndürür: tablo halinde gösterilecek sözlüklerin listesi
    """
    kupa_takimlari = set(durum["kupalar"][kupa]["takimlar"]) if kupa else None
    secilenler = []
    for oyuncu in durum["oyuncular"].values():
        if takim is not None and oyuncu["takim"] != takim:
            continue
        if lig is not None and durum["takimlar"][oyuncu["takim"]]["lig"] != lig:
            continue
        if kupa_takimlari is not None and oyuncu["takim"] not in kupa_takimlari:
            continue
        a = oyuncu["ks"] if kupa else oyuncu["s"]
        if kriter == "gelisim" and oyuncu.get("degisim", 0) == 0:
            continue
        if kriter == "genc" and oyuncu["yas"] > GENC_YAS_SINIRI:
            continue
        if kriter not in MAC_SARTSIZ and a["mac"] < en_az_mac:
            continue
        if kriter in ("gol", "asist") and a[kriter] == 0:
            continue
        if kriter == "kart" and a.get("sari", 0) + a.get("kirmizi", 0) == 0:
            continue
        secilenler.append((SIRALAMA_OLCUTLERI.get(kriter, puan_siralamasi)(oyuncu, a), oyuncu["id"]))
    secilenler.sort()
    satirlar = []
    for anahtar, oyuncu_id in secilenler[:ilk]:
        oyuncu = durum["oyuncular"][oyuncu_id]
        satirlar.append(oyuncu_satiri(oyuncu, oyuncu["ks"] if kupa else oyuncu["s"]))
    return satirlar


def gol_kralligi_ilk(durum, lig):
    """Ligin gol kralı (hiç gol yoksa None)."""
    liste = oyuncu_siralamasi(durum, "gol", lig=lig, ilk=1)
    return liste[0] if liste else None


def asist_kralligi_ilk(durum, lig):
    """Ligin asist kralı (hiç asist yoksa None)."""
    liste = oyuncu_siralamasi(durum, "asist", lig=lig, ilk=1)
    return liste[0] if liste else None


def kupa_gol_krali(durum, kupa):
    liste = oyuncu_siralamasi(durum, "gol", kupa=kupa, ilk=1)
    return liste[0] if liste else None


# ------------------------------------------------------------ puan tabloları

BOLGE_ADLARI = {"Şampiyon": "Şampiyon", "SL": "Şampiyonlar Ligi", "AL": "Avrupa Ligi", "KL": "Konferans Ligi",
                "Düşme": "Küme düşme"}


def bolge(sira, kod, takim_sayisi):
    """Takımın tablodaki yerine göre bölgesi: "Şampiyon", "SL", "AL", "KL", "Düşme" ya da ""."""
    if sira == 1:
        return "Şampiyon"
    for kupa, (ilk, son) in LIGLER[kod]["avrupa"].items():
        if ilk <= sira <= son:
            return kupa
    if sira > takim_sayisi - LIGLER[kod]["dusme"]:
        return "Düşme"
    return ""


def bolge_aciklamalari(kod):
    """Puan tablosunun altındaki renk açıklamaları: [(bölge, yazı), ...]"""
    lig = LIGLER[kod]
    aciklamalar = [("Şampiyon", "Şampiyon")]
    for kupa, (ilk, son) in lig["avrupa"].items():
        sira = f"{ilk}." if ilk == son else f"{ilk}-{son}."
        aciklamalar.append((kupa, f"{sira} {KUPALAR[kupa]['ad']}"))
    aciklamalar.append(("Düşme", f"Son {lig['dusme']}: küme düşme"))
    return aciklamalar


def takim_yorumu(sira, kod, takim_sayisi):
    """Takımın sırasına göre kısa bir yorum cümlesi döndürür."""
    takim_bolgesi = bolge(sira, kod, takim_sayisi)
    if takim_bolgesi == "Şampiyon":
        return LIGLER[kod]["ad"] + " lideri!"
    if takim_bolgesi in KUPALAR:
        return KUPALAR[takim_bolgesi]["ad"] + " hattında."
    if takim_bolgesi == "Düşme":
        return "Düşme hattında, toparlanması lazım."
    if sira <= takim_sayisi // 2:
        return "Tablonun üst yarısında."
    return "Alt sıralarda."


def puan_tablosu_satirlari(durum, kod):
    """Ligin puan tablosunu ekranda gösterilecek hale getirir."""
    lig = durum["ligler"][kod]
    sirali = tabloyu_sirala(lig["tablo"], lig["sonuclar"])
    satirlar = []
    for sira, (takim, s) in enumerate(sirali, start=1):
        satirlar.append({
            "#": sira, "Takım": takim, "O": s["O"], "G": s["G"], "B": s["B"], "M": s["M"],
            "AG": s["AG"], "YG": s["YG"], "AV": s["AG"] - s["YG"], "P": s["P"],
            "Form": " ".join(s["form"]),
            # Henüz hiç maç oynanmadıysa bölgeler gösterilmez
            "Durum": bolge(sira, kod, len(sirali)) if lig["hafta"] > 0 else "",
        })
    return satirlar


def kupa_tablosu_satirlari(durum, kod):
    """Avrupa kupasının lig aşaması tablosu. 1-8 son 16, 9-24 play-off, 25-36 elenir."""
    kupa = durum["kupalar"][kod]
    satirlar = []
    for sira, (takim, s) in enumerate(tabloyu_sirala(kupa["tablo"]), start=1):
        if kupa["mac_gunu"] == 0:
            bolge_adi = ""
        elif sira <= 8:
            bolge_adi = "Son16"
        elif sira <= 24:
            bolge_adi = "Playoff"
        else:
            bolge_adi = "Elenme"
        satirlar.append({"#": sira, "Takım": takim, "Ülke": durum["takimlar"][takim]["ulke"], "O": s["O"],
                         "G": s["G"], "B": s["B"], "M": s["M"], "AG": s["AG"], "YG": s["YG"],
                         "AV": s["AG"] - s["YG"], "P": s["P"], "Form": " ".join(s["form"]), "Durum": bolge_adi})
    return satirlar


def takim_sirasi(durum, takim):
    """Takımın liginde kaçıncı sırada olduğu. Döndürür: (sıra, ligdeki takım sayısı) ya da None"""
    kod = durum["takimlar"][takim]["lig"]
    if kod is None:
        return None
    lig = durum["ligler"][kod]
    for sira, (ad, satir) in enumerate(tabloyu_sirala(lig["tablo"], lig["sonuclar"]), start=1):
        if ad == takim:
            return sira, len(lig["takimlar"])
    return None


def mac_basi_degerler(durum, takimlar):
    """Verilen takımların lig maçlarındaki maç başına ortalamaları.
    Döndürür: {"gol": .., "yenen_gol": .., "sut": .., ...} ya da hiç maç yoksa boş sözlük"""
    toplam = {"mac": 0, "gol": 0, "yenen_gol": 0, "beklenen_gol": 0.0, "sut": 0, "isabetli_sut": 0,
              "topla_oynama": 0, "korner": 0, "faul": 0, "sari": 0, "gol_yemedi": 0}
    for takim in takimlar:
        if takim not in durum["takim_istat"]:
            continue
        t = durum["takim_istat"][takim]
        tablo_satiri = durum["ligler"][durum["takimlar"][takim]["lig"]]["tablo"][takim]
        toplam["mac"] += t["mac"]
        toplam["gol"] += tablo_satiri["AG"]
        toplam["yenen_gol"] += tablo_satiri["YG"]
        for anahtar in ("beklenen_gol", "sut", "isabetli_sut", "topla_oynama", "korner", "faul",
                        "sari", "gol_yemedi"):
            toplam[anahtar] += t[anahtar]
    if toplam["mac"] == 0:
        return {}
    return {anahtar: deger / toplam["mac"] for anahtar, deger in toplam.items() if anahtar != "mac"}


# Takım sayfasındaki karşılaştırma satırları: (anahtar, ekranda görünen ad, ondalık basamak)
TAKIM_ISTATISTIKLERI = (
    ("gol", "Attığı gol", 2), ("yenen_gol", "Yediği gol", 2), ("beklenen_gol", "Beklenen gol", 2),
    ("sut", "Şut", 1), ("isabetli_sut", "İsabetli şut", 1), ("topla_oynama", "Topla oynama %", 1),
    ("korner", "Korner", 1), ("faul", "Faul", 1), ("sari", "Sarı kart", 2),
)


def takim_karsilastirma_satirlari(durum, takim):
    """Takımın maç başı istatistiklerini kendi liginin ortalamasıyla karşılaştırır.
    Döndürür: [(takımın değeri, istatistik adı, lig ortalaması), ...]"""
    kod = durum["takimlar"][takim]["lig"]
    if kod is None:
        return []
    takim_degerleri = mac_basi_degerler(durum, [takim])
    if len(takim_degerleri) == 0:
        return []
    lig_degerleri = mac_basi_degerler(durum, durum["ligler"][kod]["takimlar"])
    return [(round(takim_degerleri[anahtar], basamak), ad, round(lig_degerleri[anahtar], basamak))
            for anahtar, ad, basamak in TAKIM_ISTATISTIKLERI]


def takim_liderleri(durum, takim):
    """Takımın bu sezonki liderleri: en golcü, en çok asist yapan ve ortalama puanı en yüksek
    oyuncu (en az 3 maç). Döndürür: [(başlık, oyuncu sözlüğü ya da None, değer yazısı), ...]"""
    oyuncular = [durum["oyuncular"][oyuncu_id] for oyuncu_id in durum["kadrolar"][takim]]

    def toplam(o, anahtar):
        return o["s"][anahtar] + o["ks"][anahtar]
    en_golcu = max([o for o in oyuncular if toplam(o, "gol") > 0], key=lambda o: toplam(o, "gol"), default=None)
    en_asistci = max([o for o in oyuncular if toplam(o, "asist") > 0], key=lambda o: toplam(o, "asist"),
                     default=None)
    en_iyi_puan = max([o for o in oyuncular if o["s"]["mac"] >= 3], key=lambda o: ortalama_puan(o["s"]),
                      default=None)
    return [("En golcü", en_golcu, str(toplam(en_golcu, "gol")) if en_golcu else "-"),
            ("En çok asist", en_asistci, str(toplam(en_asistci, "asist")) if en_asistci else "-"),
            ("En yüksek puan", en_iyi_puan, str(ortalama_puan(en_iyi_puan["s"])) if en_iyi_puan else "-")]


def kadro_ozeti(durum, takim):
    """Kadronun kısa özeti: oyuncu sayısı, yaş ortalaması, en iyi 11'in reytingi, kadro değeri."""
    oyuncular = [durum["oyuncular"][oyuncu_id] for oyuncu_id in durum["kadrolar"][takim]]
    yaslar = [oyuncu["yas"] for oyuncu in oyuncular]
    ilk11 = sorted([oyuncu["guc"] for oyuncu in oyuncular], reverse=True)[:11]
    return {"oyuncu_sayisi": len(yaslar), "yas_ortalamasi": round(sum(yaslar) / len(yaslar), 1),
            "ilk11_reyting": round(sum(ilk11) / len(ilk11), 1),
            "kadro_degeri": round(sum(piyasa_degeri(o) for o in oyuncular), 1),
            "yabanci": sum(1 for o in oyuncular if o.get("uyruk") and o["uyruk"] != durum["takimlar"][takim]["ulke"])}


def takim_son_maclari(durum, takim, adet=5):
    """Takımın son maçları (en yenisi başta, lig + Avrupa).
    Döndürür: [{"Tarih", "Yarışma", "Rakip", "Yer", "Skor", "Sonuç", "mac"}, ...]"""
    maclar = []
    for mac, taraf, rakip, yer, attigi, yedigi in takimin_maclari(durum, takim):
        if len(maclar) >= adet:
            break
        if attigi > yedigi:
            sonuc_harfi = "G"
        elif attigi == yedigi:
            sonuc_harfi = "B"
            if mac.get("penaltilar"):
                kazandi = (mac["penaltilar"][0] > mac["penaltilar"][1]) == (taraf == "ev")
                sonuc_harfi = "G" if kazandi else "M"
        else:
            sonuc_harfi = "M"
        maclar.append({"Tarih": kisa_tarih(mac["tarih"]), "Yarışma": yarisma_kisaltmasi(mac), "Rakip": rakip,
                       "Yer": yer, "Skor": f"{attigi} - {yedigi}", "Sonuç": sonuc_harfi, "mac": mac})
    return maclar


def takimin_fiksturu(durum, takim, adet=5):
    """Takımın bundan sonraki maçları (takvimden). Döndürür: [{"Tarih", "Yarışma", "Rakip", "Yer", "gun"}, ...]"""
    gelecek = []
    kod = durum["takimlar"][takim]["lig"]
    kupa_kodu = next((k for k, kupa in durum["kupalar"].items() if takim in kupa["takimlar"]), None)
    for sira in range(durum["takvim_sira"], len(durum["takvim"])):
        if len(gelecek) >= adet:
            break
        gun = durum["takvim"][sira]
        if kod in gun["ligler"]:
            hafta = gun["ligler"][kod]
            for ev, dep in durum["ligler"][kod]["fikstur"][hafta]:
                if takim in (ev, dep):
                    gelecek.append({"Tarih": kisa_tarih(gun["tarih"]), "Yarışma": "Lig",
                                    "Rakip": dep if ev == takim else ev, "Yer": "İç saha" if ev == takim else "Deplasman",
                                    "tarih": gun["tarih"]})
        if gun.get("ulusal") and kod in durum.get("ulusal", {}):
            from oyun.ulusal_kupa import takimin_eslesmesi
            eslesme = takimin_eslesmesi(durum, kod, gun["ulusal"], takim)
            if eslesme:
                ev, dep = eslesme
                yer = "Tarafsız" if gun["ulusal"] == "final" else ("İç saha" if ev == takim else "Deplasman")
                gelecek.append({"Tarih": kisa_tarih(gun["tarih"]), "Yarışma": "Kupa",
                                "Rakip": dep if ev == takim else ev, "Yer": yer, "tarih": gun["tarih"]})
        for kupa, asama, indeks in gun["kupalar"]:
            if kupa != kupa_kodu:
                continue
            eslesme = kupa_eslesmesi(durum, kupa, asama, indeks, takim)
            if eslesme is not None:
                ev, dep = eslesme
                yer = "Tarafsız" if asama == "final" else ("İç saha" if ev == takim else "Deplasman")
                gelecek.append({"Tarih": kisa_tarih(gun["tarih"]), "Yarışma": KUPALAR[kupa]["kisa"],
                                "Rakip": dep if ev == takim else ev, "Yer": yer, "tarih": gun["tarih"]})
    return gelecek


def kupa_eslesmesi(durum, kod, asama, indeks, takim):
    """Takımın kupada o günkü maçı (ev, dep) — kura henüz çekilmediyse None."""
    kupa = durum["kupalar"][kod]
    if asama == "lig":
        if indeks < len(kupa["fikstur"]):
            for ev, dep in kupa["fikstur"][indeks]:
                if takim in (ev, dep):
                    return ev, dep
        return None
    for e in kupa["turlar"].get(asama, []):
        if takim in (e["ev1"], e["dep1"]):
            return (e["ev1"], e["dep1"]) if indeks == 0 else (e["dep1"], e["ev1"])
    return None


def lig_maclari(durum, kod):
    """Ligde bu sezon oynanan bütün maçlar."""
    return [mac for hafta in durum["ligler"][kod]["sonuclar"] for mac in hafta]


def sezon_ozeti(durum, kod):
    """Bir ligin sezon istatistikleri: toplam gol, en farklı skor, sonuç dağılımı..."""
    maclar = lig_maclari(durum, kod)
    if len(maclar) == 0:
        return {}

    toplam_gol = 0
    ev_kazandi = berabere = dep_kazandi = 0
    farkli_skorlar = set()      # aynı skor iki kez sayılmasın diye küme
    gol_dagilimi = {}           # {maçtaki toplam gol: kaç maç}
    en_farkli = en_gollu = maclar[0]

    for mac in maclar:
        gol = mac["ev_gol"] + mac["dep_gol"]
        toplam_gol += gol
        gol_dagilimi[gol] = gol_dagilimi.get(gol, 0) + 1
        farkli_skorlar.add(f"{max(mac['ev_gol'], mac['dep_gol'])}-{min(mac['ev_gol'], mac['dep_gol'])}")
        if mac["ev_gol"] > mac["dep_gol"]:
            ev_kazandi += 1
        elif mac["ev_gol"] == mac["dep_gol"]:
            berabere += 1
        else:
            dep_kazandi += 1
        if abs(mac["ev_gol"] - mac["dep_gol"]) > abs(en_farkli["ev_gol"] - en_farkli["dep_gol"]):
            en_farkli = mac
        if gol > en_gollu["ev_gol"] + en_gollu["dep_gol"]:
            en_gollu = mac

    mac_sayisi = len(maclar)
    return {
        "mac_sayisi": mac_sayisi, "toplam_gol": toplam_gol, "mac_basi_gol": round(toplam_gol / mac_sayisi, 2),
        "ev_galibiyet_yuzde": round(100 * ev_kazandi / mac_sayisi, 1),
        "beraberlik_yuzde": round(100 * berabere / mac_sayisi, 1),
        "dep_galibiyet_yuzde": round(100 * dep_kazandi / mac_sayisi, 1),
        "en_farkli": skor_metni(en_farkli), "en_gollu": skor_metni(en_gollu),
        "en_farkli_mac": en_farkli, "en_gollu_mac": en_gollu,
        "farkli_skor_sayisi": len(farkli_skorlar),
        "gol_dagilimi": dict(sorted(gol_dagilimi.items())),
    }


def sezon_odulleri(durum, kod):
    """Ligin sezon yıldızları: gol kralı, asist kralı, sezonun oyuncusu, en golcü takım,
    en az gol yiyen takım. Döndürür: [(ödül adı, ad, takım, değer yazısı), ...]"""
    oduller = []
    for baslik, kriter, anahtar, birim in (("Gol kralı", "gol", "Gol", "gol"),
                                           ("Asist kralı", "asist", "Asist", "asist")):
        liste = oyuncu_siralamasi(durum, kriter, lig=kod, ilk=1)
        if liste:
            oduller.append((baslik, liste[0]["Oyuncu"], liste[0]["Takım"], f"{liste[0][anahtar]} {birim}"))

    lig = durum["ligler"][kod]
    liste = oyuncu_siralamasi(durum, "puan", lig=kod, ilk=1, en_az_mac=max(1, lig["hafta"] // 2))
    if liste:
        oduller.append(("Sezonun oyuncusu", liste[0]["Oyuncu"], liste[0]["Takım"], f"{liste[0]['Ort. Puan']} puan"))

    takimlar = [(takim, satir) for takim, satir in lig["tablo"].items() if satir["O"] > 0]
    if takimlar:
        en_golcu = max(takimlar, key=lambda kayit: kayit[1]["AG"])
        en_saglam = min(takimlar, key=lambda kayit: kayit[1]["YG"])
        oduller.append(("En golcü takım", en_golcu[0], en_golcu[0], f"{en_golcu[1]['AG']} gol"))
        oduller.append(("En az gol yiyen", en_saglam[0], en_saglam[0], f"{en_saglam[1]['YG']} gol"))
    return oduller


def altin_top_puani(durum, oyuncu):
    """Yılın oyuncusu (Altın Top) puanı: lig ve Avrupa performansı, goller ve kupa başarısı."""
    s, ks = oyuncu["s"], oyuncu["ks"]
    if s["mac"] + ks["mac"] < 20:
        return None
    puan = ortalama_puan(s) * 10 + s["gol"] * 0.55 + s["asist"] * 0.35 + ks["gol"] * 0.9 + ks["asist"] * 0.5
    puan += (oyuncu["guc"] - 75) * 0.4
    takim = oyuncu["takim"]
    kod = durum["takimlar"][takim]["lig"]
    if kod and durum["ligler"][kod]["tablo"]:
        if takim_sirasi(durum, takim) and takim_sirasi(durum, takim)[0] == 1:
            puan += 6 + (2 if kod != "TR" else 0)
    sl = durum["kupalar"].get("SL", {})
    if sl.get("sampiyon") == takim:
        puan += 12
    elif sl.get("finalist") == takim:
        puan += 6
    return puan


def sezon_bireysel_odulleri(durum):
    """Sezon sonu bireysel ödülleri (bütün ligler): Altın Top, Avrupa'nın gol kralı,
    yılın genç oyuncusu. Döndürür: [{"baslik", "ad", "takim", "deger", "id"}, ...]"""
    oduller = []
    adaylar = [(altin_top_puani(durum, o), o) for o in durum["oyuncular"].values()
               if durum["takimlar"][o["takim"]]["lig"] or o["ks"]["mac"] > 0]
    adaylar = [(puan, o) for puan, o in adaylar if puan is not None]
    adaylar.sort(key=lambda kayit: -kayit[0])
    if adaylar:
        o = adaylar[0][1]
        oduller.append({"baslik": "Altın Top", "ad": o["ad"], "takim": o["takim"], "id": o["id"],
                        "deger": f"{o['s']['gol'] + o['ks']['gol']} gol · {ortalama_puan(o['s'])} ort."})
        gencler = [kayit for kayit in adaylar if kayit[1]["yas"] <= 21]
        if gencler:
            g = gencler[0][1]
            oduller.append({"baslik": "Yılın genç oyuncusu", "ad": g["ad"], "takim": g["takim"], "id": g["id"],
                            "deger": f"{g['yas']} yaş · {g['s']['gol'] + g['ks']['gol']} gol"})
    # Avrupa'nın gol kralı: bütün liglerde en çok lig golü atan
    en_golcu = max(durum["oyuncular"].values(), key=lambda o: (o["s"]["gol"], o["s"]["asist"]), default=None)
    if en_golcu and en_golcu["s"]["gol"] > 0:
        oduller.append({"baslik": "Altın Ayakkabı", "ad": en_golcu["ad"], "takim": en_golcu["takim"],
                        "id": en_golcu["id"], "deger": f"{en_golcu['s']['gol']} lig golü"})
    return oduller


def altin_top_yarisi(durum, ilk=10):
    """Sezon içinde Altın Top yarışının güncel sıralaması."""
    adaylar = []
    for o in durum["oyuncular"].values():
        if not (durum["takimlar"][o["takim"]]["lig"] or o["ks"]["mac"] > 0):
            continue
        puan = altin_top_puani(durum, o) if o["s"]["mac"] + o["ks"]["mac"] >= 20 else None
        if puan is None and o["s"]["mac"] + o["ks"]["mac"] >= 5:
            # Sezon başında maç şartı aranmadan geçici puan
            puan = ortalama_puan(o["s"]) * 10 + o["s"]["gol"] * 0.55 + o["s"]["asist"] * 0.35 + \
                o["ks"]["gol"] * 0.9 + (o["guc"] - 75) * 0.4
        if puan is not None:
            adaylar.append((puan, o))
    adaylar.sort(key=lambda kayit: -kayit[0])
    return [dict(oyuncu_satiri(o, o["s"]), **{"Avrupa gol": o["ks"]["gol"], "Puan": round(puan, 1)})
            for puan, o in adaylar[:ilk]]


def hoca_degisikligi_satirlari(durum, kod=None):
    """Bu sezonki teknik direktör değişiklikleri (en yenisi üstte). kod verilirse sadece o lig."""
    satirlar = []
    for kayit in durum.get("hoca_degisiklikleri", []):
        if kayit.get("sezon") != durum["sezon"]:
            continue
        if kod is not None and durum["takimlar"][kayit["Takım"]]["lig"] != kod:
            continue
        satirlar.append({**kayit, "Ne zaman": kayit["Zaman"].split(" · ")[-1]})
    return satirlar[::-1]


def gunun_maclari(durum, sira):
    """Takvimdeki bir günün maçları, yarışmalara göre gruplanmış.
    Döndürür: [(başlık, [maçlar]), ...] (oynanmadıysa boş liste)"""
    if sira is None or sira >= durum["takvim_sira"]:
        return []
    gun = durum["takvim"][sira]
    gruplar = []
    for kod in LIGLER:
        if kod in gun["ligler"]:
            hafta = gun["ligler"][kod]
            lig = durum["ligler"][kod]
            if hafta < len(lig["sonuclar"]):
                gruplar.append((f"{lig['ad']} · {hafta + 1}. hafta", lig["sonuclar"][hafta]))
    from oyun.kupa import kupa_maclari
    for kod, asama, indeks in gun["kupalar"]:
        kupa = durum["kupalar"][kod]
        maclar = [mac for mac in kupa_maclari(kupa) if mac.get("tarih") == gun["tarih"]]
        if maclar:
            gruplar.append((maclar[0]["etiket"], maclar))
    if gun.get("ulusal"):
        from oyun.ulusal_kupa import kupa_maclari as ulusal_maclari
        for kupa in durum.get("ulusal", {}).values():
            maclar = [mac for mac in ulusal_maclari(kupa) if mac.get("tarih") == gun["tarih"]]
            if maclar:
                gruplar.append((maclar[0]["etiket"], maclar))
    return gruplar


def skor_metni(sonuc):
    """Maç sonucunu yazıya çevirir: 'Galatasaray 2 - 1 Fenerbahçe'"""
    return f"{sonuc['ev']} {sonuc['ev_gol']} - {sonuc['dep_gol']} {sonuc['dep']}"


def skor_eki(sonuc):
    """Skorun yanına yazılacak ek: '(uz.)', '(pen. 4-3)' ya da rövanşta '(toplam 3-2)'."""
    ekler = []
    if sonuc.get("penaltilar"):
        ekler.append(f"pen. {sonuc['penaltilar'][0]}-{sonuc['penaltilar'][1]}")
    elif sonuc.get("uzatma"):
        ekler.append("uz.")
    if sonuc.get("toplam"):
        ekler.append(f"top. {sonuc['toplam']['ev']}-{sonuc['toplam']['dep']}")
    return "  (" + ", ".join(ekler) + ")" if ekler else ""


def mac_olaylari(sonuc):
    """Gol, kart ve sakatlıkları dakika sırasına göre tek listede birleştirir.
    Döndürür: [(dakika, olay türü, açıklama, takım), ...]"""
    olaylar = []
    for dakika, takim, golcu_id, golcu, asist_id, asist in sonuc["goller"]:
        aciklama = golcu
        if asist is not None:
            aciklama += " (asist: " + asist + ")"
        olaylar.append((dakika, "GOL", aciklama, takim))
    for dakika, takim, oyuncu_id, ad, tur in sonuc["kartlar"]:
        olaylar.append((dakika, tur, ad, takim))
    for dakika, takim, oyuncu_id, ad, hafta in sonuc.get("sakatliklar", []):
        olaylar.append((dakika, "Sakatlık", ad, takim))
    for dakika, takim, cikan_id, cikan, giren_id, giren in sonuc.get("degisiklikler", []):
        olaylar.append((dakika, "Değişiklik", f"{giren} ↔ {cikan}", takim))
    olaylar.sort(key=lambda olay: olay[0])
    return olaylar


# Maç istatistiklerinin ekranda görünecek adları (sıralı olsun diye demet)
ISTATISTIK_ADLARI = (
    ("beklenen_gol", "Beklenen gol"), ("topla_oynama", "Topla oynama %"), ("sut", "Şut"),
    ("isabetli_sut", "İsabetli şut"), ("korner", "Korner"), ("faul", "Faul"),
    ("ofsayt", "Ofsayt"), ("sari", "Sarı kart"), ("kirmizi", "Kırmızı kart"),
)


def mac_istatistik_satirlari(sonuc):
    """Maç istatistiklerini karşılaştırmalı satırlara çevirir.
    Döndürür: [(ev değeri, istatistik adı, deplasman değeri), ...]"""
    return [(sonuc["istat"]["ev"][anahtar], ad, sonuc["istat"]["dep"][anahtar]) for anahtar, ad in ISTATISTIK_ADLARI]


def oyuncu_puan_satirlari(durum, sonuc, taraf):
    """Bir takımın ilk 11'ini maç puanlarıyla birlikte döndürür. taraf: "ev" ya da "dep" """
    satirlar = []
    girenler = sonuc.get("oyuna_girenler", {}).get(taraf, [])
    for oyuncu_id in sonuc["ilk11"][taraf] + girenler:
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is None or oyuncu_id not in sonuc["puanlar"]:
            continue        # o zamandan beri emekli olmuş ya da başka kulübe gitmiş
        satirlar.append({"No": oyuncu["forma_no"], "Oyuncu": ("↑ " if oyuncu_id in girenler else "") + oyuncu["ad"],
                         "Mevki": oyuncu["mevki"], "Reyting": oyuncu["guc"], "Puan": sonuc["puanlar"][oyuncu_id],
                         "id": oyuncu_id})
    return satirlar


def kadro_satirlari(durum, takim):
    """Takımın kadrosunu sezon istatistikleriyle birlikte döndürür."""
    satirlar = []
    for oyuncu_id in durum["kadrolar"][takim]:
        oyuncu = durum["oyuncular"][oyuncu_id]
        satir = oyuncu_satiri(oyuncu, oyuncu["s"])
        satir.update({"No": oyuncu["forma_no"], "Avr. Maç": oyuncu["ks"]["mac"], "Avr. Gol": oyuncu["ks"]["gol"],
                      "Form": form_yazisi(oyuncu.get("form", 0)), "Sözleşme": oyuncu.get("sozlesme", 0) + 1,
                      "Maaş": maas_yazisi(oyuncu.get("maas", 0)).replace("/yıl", ""), "maas": oyuncu.get("maas", 0)})
        if oyuncu.get("kiralik"):
            satir["Oyuncu"] += "  (kiralık)"
        satirlar.append(satir)
    return satirlar


def gecmis_satirlari(durum, kod):
    """Bir ligin biten sezonlarının özet tablosu (en yeni sezon en üstte)."""
    satirlar = []
    for kayit in reversed(durum["gecmis"]["ligler"].get(kod, [])):
        gol_krali = kayit["krallar"]["gol"]
        asist_krali = kayit["krallar"]["asist"]
        satirlar.append({
            "Sezon": kayit["sezon"], "Şampiyon": kayit["sampiyon"], "İkinci": kayit["ikinci"],
            "Gol Kralı": "-" if gol_krali is None else f"{gol_krali['Oyuncu']} ({gol_krali['Gol']})",
            "Asist Kralı": "-" if asist_krali is None else f"{asist_krali['Oyuncu']} ({asist_krali['Asist']})",
            "Düşenler": ", ".join(kayit.get("dusenler", [])),
        })
    return satirlar


def avrupa_gecmisi_satirlari(durum):
    """Avrupa kupalarının şampiyonları (en yeni sezon en üstte)."""
    satirlar = []
    for kayit in reversed(durum["gecmis"]["avrupa"]):
        satir = {"Sezon": kayit["sezon"]}
        for kod in KUPA_SIRASI:
            bilgi = kayit.get(kod, {})
            satir[KUPALAR[kod]["ad"]] = bilgi.get("sampiyon") or "-"
        satirlar.append(satir)
    return satirlar


def ulusal_gecmisi_satirlari(durum):
    """Ulusal kupaların şampiyonları (en yeni sezon en üstte)."""
    from oyun.ulusal_kupa import ULUSAL_KUPALAR
    satirlar = []
    for kayit in reversed(durum["gecmis"].get("ulusal", [])):
        satir = {"Sezon": kayit["sezon"]}
        for kod, ad in ULUSAL_KUPALAR.items():
            satir[ad] = (kayit.get(kod) or {}).get("sampiyon") or "-"
        satirlar.append(satir)
    return satirlar


def serbest_oyuncu_satirlari(durum, aranan="", mevki=None, en_az_reyting=0):
    """Serbest oyuncular (reytinge göre)."""
    from oyun.sozlesme import piyasa_maasi
    aranan = aramaya_hazirla(aranan)
    satirlar = []
    for o in sorted(durum.get("serbest_oyuncular", []), key=lambda o: -o["guc"]):
        if o["guc"] < en_az_reyting or (mevki and o["mevki"] != mevki):
            continue
        if aranan and eslesme_derecesi(o["ad"], aranan) is None:
            continue
        satirlar.append({"Oyuncu": o["ad"], "Mvk": o["mevki"], "Yaş": o["yas"], "Reyting": o["guc"],
                         "Pot.": o["potansiyel"], "Uyruk": o.get("uyruk") or "-", "Eski kulüp": o.get("eski_takim", ""),
                         "Maaş beklentisi": maas_yazisi(piyasa_maasi(o["guc"], o["yas"])), "id": o["id"]})
    return satirlar


def odul_gecmisi_satirlari(durum):
    satirlar = []
    for kayit in reversed(durum["gecmis"]["oduller"]):
        satir = {"Sezon": kayit["sezon"]}
        for odul in kayit["oduller"]:
            satir[odul["baslik"]] = f"{odul['ad']} ({odul['takim']})"
        satirlar.append(satir)
    return satirlar


# ------------------------------------------------------------ transfer piyasası

def piyasa_satirlari(durum, aranan="", mevki=None, en_az_reyting=0, en_cok_yas=40, en_cok_deger=None,
                     lig=None, ilk=150):
    """Transfer piyasasında filtrelere uyan oyuncular (menajerin kendi oyuncuları hariç),
    reytinge göre sıralı."""
    benim = durum.get("menajer", {}) and durum["menajer"].get("takim")
    aranan = aramaya_hazirla(aranan)
    satirlar = []
    for oyuncu in durum["oyuncular"].values():
        if oyuncu["takim"] == benim or oyuncu["guc"] < en_az_reyting or oyuncu["yas"] > en_cok_yas:
            continue
        if mevki and oyuncu["mevki"] != mevki:
            continue
        bilgi = durum["takimlar"][oyuncu["takim"]]
        if lig == "DIGER":
            if bilgi["lig"]:
                continue
        elif lig and bilgi["lig"] != lig:
            continue
        if aranan and eslesme_derecesi(oyuncu["ad"], aranan) is None:
            continue
        deger = piyasa_degeri(oyuncu)
        if en_cok_deger is not None and deger > en_cok_deger:
            continue
        satirlar.append(oyuncu)
    satirlar.sort(key=lambda o: (-o["guc"], -o["potansiyel"], o["ad"]))
    return [oyuncu_satiri(o, o["s"]) for o in satirlar[:ilk]]


def transfer_satirlari(durum, sadece_bu_sezon=True, takim=None):
    """Yapılan transferler (en yenisi üstte)."""
    satirlar = []
    for kayit in reversed(durum.get("transferler", [])):
        if sadece_bu_sezon and kayit["sezon"] != durum["sezon"]:
            continue
        if takim is not None and takim not in (kayit["Eski kulüp"], kayit["Yeni kulüp"]):
            continue
        satirlar.append({**kayit, "Tarih": kisa_tarih(kayit["Tarih"]) if kayit["Tarih"] else "",
                         "Bedel": deger_yazisi(kayit["Bedel"]) if kayit["Bedel"] > 0 else "Bedelsiz",
                         "Tür": kayit.get("Tür", "Bonservis")})
    return satirlar


def finans_satirlari(durum):
    """Menajerin kulübünün bu sezonki gelir ve giderleri (en yenisi üstte)."""
    return [{"Tarih": kisa_tarih(kayit["tarih"]) if kayit["tarih"] else "", "Açıklama": kayit["aciklama"],
             "Miktar": ("+" if kayit["miktar"] > 0 else "") + deger_yazisi(kayit["miktar"])}
            for kayit in reversed(durum.get("finans", [])[-200:])]


def bugun_yazisi(durum):
    return tarih_yazisi(durum["bugun"]) if durum.get("bugun") else ""
