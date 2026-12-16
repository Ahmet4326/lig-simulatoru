# =============================================================================
# oyun/sezon.py
# Oyunu yöneten dosya:
#   - yeni oyun kurma (bütün ligler, kulüpler, kadrolar, hocalar)
#   - sezonu hazırlama (fikstürler, Avrupa kupaları, takvim)
#   - günlük / sonraki maça kadar / aylık / sezonluk simülasyon
#   - sezon sonu: şampiyonlar, krallar, ödüller, küme düşme ve yükselme
#   - oyuncu gelişimi, emeklilik ve yeni sezona geçiş
#   - kaydet / yükle ve kullanıcı girişini kontrol etme
#
# Programın bütün bilgisi "durum" adında tek bir sözlükte tutulur.
# Bu sayede kaydetmek de kolay: sözlüğü JSON dosyasına yazmak yeterli.
# =============================================================================

import json
import os
import random

from oyun import istatistik
from oyun.finans import baslangic_butcesi, para_ekle, lig_odulu
from oyun.hoca import hocalari_yukle, hoca_uret, hoca_dizilisi, hoca_maclarini_isle, kovma_kontrolu
from oyun.isimler import yabanci_havuz_sec, uyruk_sec
from oyun.kariyer import (menajer_olustur, kulube_gec, hedef_belirle, mac_sonrasi, lig_haftasi_degerlendir,
                          sezon_sonu_degerlendir, haber_ekle)
from oyun.kupa import katilimcilari_belirle, kupa_kur, kupa_gunu_oyna, takimin_kupasi
from oyun.lig import fikstur_olustur, bos_tablo, hafta_oyna, lig_siralamasi
from oyun.ligler_veri import LIGLER, DIGER_KULUPLER, KUPALAR, KUPA_SIRASI
from oyun.oyuncu import (kadrolari_yukle, kadro_uret, kadro_tamamla, forma_numaralarini_ver, oyuncu_ekle,
                         altyapi_oyuncusu_uret, en_iyi_onbir_ortalamasi, bos_oyuncu_istat, bos_avrupa_istat,
                         deger_yazisi)
from oyun import moral, sozlesme, ulusal_kupa, scout, milli, basarimlar, kiralik
from oyun.kariyer import guveni_degistir
from oyun.takvim import takvim_olustur, tarih_yazisi, ay_adi, transfer_donemi_mi, ASAMA_ADLARI
from oyun.transfer import yapay_zeka_transferleri, gelen_teklif_uret, taksitleri_ode
from oyun.veriler import (BASLANGIC_SEZONU, DIZILISLER, HOCA_DOSYASI, KADRO_DOSYASI, KAYIT_SURUMU,
                          EN_DUSUK_REYTING, EN_YUKSEK_REYTING, MEVKI_ADLARI, KADRO_EN_AZ, KADRO_EN_FAZLA)

SERBEST_HOCA_SAYISI = 45        # oyun başında üretilen boştaki hoca sayısı (CSV'dekilere ek)
YAZ_TRANSFER_SAYISI = 70        # sezon arasında yapay zekâ kulüplerinin yaptığı transfer sayısı
OCAK_TRANSFER_SAYISI = 25       # devre arasında


# ------------------------------------------------------------ yardımcılar

def sezon_adi(yil):
    """2026 -> "2026-27" """
    return f"{yil}-{str(yil + 1)[2:]}"


def sayi_dogrula(metin, en_az, en_cok):
    """Kullanıcının yazdığı metnin geçerli bir sayı olup olmadığını kontrol eder.

    Döndürür: (True, sayı) ya da (False, hata mesajı)
    Örnek: sayi_dogrula("abc", 1, 5) -> (False, "'abc' bir tam sayı değil.")
    """
    metin = str(metin).strip()
    if metin == "":
        return False, "Boş bırakılamaz."
    try:
        sayi = int(metin)
    except ValueError:
        return False, "'" + metin + "' bir tam sayı değil."
    if not en_az <= sayi <= en_cok:
        return False, f"Lütfen {en_az} ile {en_cok} arasında bir sayı girin."
    return True, sayi


def menajer_takimi(durum):
    menajer = durum.get("menajer")
    return None if menajer is None else menajer.get("takim")


def kalan_gun(durum):
    return len(durum["takvim"]) - durum["takvim_sira"]


# ------------------------------------------------------------ oyunu kurma

def takim_ekle(durum, ad, guc, renkler, lig, ulke, havuz, yabanci_orani, gercek_oyuncular, kullanilan_isimler,
               diger=False):
    """Bir kulübü kadrosuyla birlikte oyuna ekler.
    Gerçek kadrosu varsa (kadrolar.csv) o kullanılır, yoksa kadro üretilir.
    Kulübün gücü kadronun en iyi 11 oyuncusunun ortalamasıdır."""
    if gercek_oyuncular:
        kadro = kadro_tamamla(gercek_oyuncular, guc, kullanilan_isimler, havuz, ulke)
    else:
        kadro = kadro_uret(ad, guc, kullanilan_isimler, havuz, ulke, yabanci_orani)
    forma_numaralarini_ver(kadro, ad)
    durum["kadrolar"][ad] = [oyuncu_ekle(durum, oyuncu) for oyuncu in kadro]
    gercek_guc = round(en_iyi_onbir_ortalamasi(kadro))
    durum["takimlar"][ad] = {"lig": lig, "ulke": ulke, "havuz": havuz, "yabanci_orani": yabanci_orani,
                             "guc": gercek_guc, "renk": list(renkler), "butce": baslangic_butcesi(gercek_guc),
                             "diger": diger, "alt_lig": None}


def yeni_oyun(veri_klasoru, menajer_adi=None, takim=None):
    """Başlangıç verilerinden yeni bir oyun kurar.

    Parametreler:
        veri_klasoru : kadrolar.csv ve teknik_direktorler.csv dosyalarının klasörü
        menajer_adi  : kariyer modunda menajerin adı (None ise izleyici modu)
        takim        : kariyer modunda yönetilecek kulüp
    Döndürür: durum sözlüğü
    """
    gercek_kadrolar, uyarilar = kadrolari_yukle(os.path.join(veri_klasoru, KADRO_DOSYASI))
    durum = {
        "surum": KAYIT_SURUMU,
        "sezon": BASLANGIC_SEZONU,
        "asama": "sezon",           # "sezon" -> "sezon_bitti"
        "mod": "kariyer" if menajer_adi else "izleyici",
        "menajer": None,
        "takimlar": {},             # {takım: {lig, ülke, güç, renk, bütçe...}}
        "ligler": {},
        "alt_ligler": {},           # {lig kodu: [alt ligdeki kulüpler]}
        "kupalar": {},
        "oyuncular": {},            # {oyuncu_id: oyuncu sözlüğü}
        "kadrolar": {},             # {takım: [oyuncu_id, ...]}
        "dizilisler": {},
        "taktik": {"mentalite": "Dengeli", "ilk11": []},
        "takim_istat": {},
        "takvim": [], "takvim_sira": 0, "bugun": "",
        "sezon_sonu": None,         # sezon sonu raporu
        "gecmis": {"ligler": {kod: [] for kod in LIGLER}, "avrupa": [], "oduller": []},
        "emekliler": [],            # futbolu bırakan oyuncuların kariyer özetleri
        "transferler": [],
        "haberler": [],
        "finans": [],
        "gelen_teklifler": [],
        "is_teklifleri": [],
        "hoca_degisiklikleri": [],
        "serbest_oyuncular": [],    # sözleşmesi bitip kulübü olmayan oyuncular
        "uyarilar": uyarilar,
        "sonraki_id": 1,
    }

    kullanilan_isimler = {oyuncu["ad"] for oyuncular in gercek_kadrolar.values() for oyuncu in oyuncular}
    for kod, lig in LIGLER.items():
        for ad, guc, renk1, renk2 in lig["takimlar"]:
            takim_ekle(durum, ad, guc, (renk1, renk2), kod, lig["ulke"], lig["havuz"], lig["yabanci_orani"],
                       gercek_kadrolar.get(ad), kullanilan_isimler)
        durum["ligler"][kod] = {"ad": lig["ad"], "takimlar": [ad for ad, guc, r1, r2 in lig["takimlar"]]}
        durum["alt_ligler"][kod] = [ad for ad, guc, r1, r2 in lig["alt_lig"]]
        # Alt lig kulüplerinin gerçek kadroları, ligi yükselince kullanılmak üzere saklanır
        durum.setdefault("alt_lig_kadrolari", {}).update(
            {ad: gercek_kadrolar[ad] for ad, guc, r1, r2 in lig["alt_lig"] if ad in gercek_kadrolar})
    for ad, ulke, havuz, guc, renk1, renk2 in DIGER_KULUPLER:
        takim_ekle(durum, ad, guc, (renk1, renk2), None, ulke, havuz, 0.3, gercek_kadrolar.get(ad),
                   kullanilan_isimler, diger=True)

    # CSV'de yazılan takım adı oyunda yoksa (yazım hatası vb.) kullanıcıyı uyar
    for ad in gercek_kadrolar:
        if ad not in durum["takimlar"] and ad not in durum["alt_lig_kadrolari"]:
            uyarilar.append("kadrolar.csv: '" + ad + "' oyunda yok, oyuncuları kullanılmadı.")

    hocalari_kur(durum, os.path.join(veri_klasoru, HOCA_DOSYASI), kullanilan_isimler)

    # İlk sezonda Avrupa'ya gidecek takımlar geçen sezonun sırası yerine güçlerine göre belirlenir
    siralamalar = {kod: sorted(lig["takimlar"], key=lambda t: -durum["takimlar"][t]["guc"])
                   for kod, lig in durum["ligler"].items()}
    sezonu_hazirla(durum, siralamalar)

    sozlesme.maas_butcelerini_guncelle(durum)
    if menajer_adi:
        durum["menajer"] = menajer_olustur(menajer_adi)
        kulube_gec(durum, takim)
        scout.scout_bilgisi(durum)
        scout.altyapi_adaylari_uret(durum)
    haber_ekle(durum, f"{sezon_adi(durum['sezon'])} sezonu başlıyor",
               sezon_basi_haberi(durum), "genel")
    return durum


def hocalari_kur(durum, hoca_dosyasi, kullanilan_isimler):
    """Teknik direktörleri yükler. Süper Lig hocaları CSV dosyasından gelir;
    diğer kulüplere kendi ülkelerinden hoca üretilir. Ayrıca boştaki hocalar listesi hazırlanır."""
    takim_hocalari, serbestler, uyarilar = hocalari_yukle(hoca_dosyasi)
    durum["uyarilar"] += uyarilar
    durum["hocalar"] = {}
    for takim, bilgi in durum["takimlar"].items():
        if takim in takim_hocalari:
            hoca = takim_hocalari[takim]
        else:
            hoca = hoca_uret(kullanilan_isimler, bilgi["havuz"], uyruk_sec(bilgi["havuz"]), bilgi["guc"])
        hoca["baslangic"] = "sezon başı " + sezon_adi(durum["sezon"])
        durum["hocalar"][takim] = hoca
    for takim in takim_hocalari:
        if takim not in durum["takimlar"]:
            durum["uyarilar"].append(HOCA_DOSYASI + ": '" + takim + "' oyunda yok, hocası kullanılmadı.")

    # Boştaki hocalar: CSV'dekiler + farklı ülkelerden üretilenler (her seviyeden)
    for i in range(SERBEST_HOCA_SAYISI):
        havuz = yabanci_havuz_sec()
        serbestler.append(hoca_uret(kullanilan_isimler, havuz, uyruk_sec(havuz), random.randint(64, 92)))
    durum["serbest_hocalar"] = serbestler


def sezonu_hazirla(durum, siralamalar):
    """Yeni sezon için fikstürleri, puan tablolarını, Avrupa kupalarını ve takvimi kurar.
    siralamalar: geçen sezonun lig sıralamaları (Avrupa kupalarına kimin gideceği için)"""
    for kod, lig in durum["ligler"].items():
        lig["fikstur"] = fikstur_olustur(lig["takimlar"])
        lig["tablo"] = bos_tablo(lig["takimlar"])
        lig["hafta"] = 0                # kaç hafta oynandı
        lig["sonuclar"] = []            # her hafta için o haftanın maçları
        lig["sira_gecmisi"] = {}        # {takım: [1. haftadaki sırası, 2. haftadaki sırası, ...]}

    # Her takım hocasının sevdiği dizilişle oynar (menajer kendi seçtiğini korur)
    for takim in durum["kadrolar"]:
        if takim == menajer_takimi(durum) and takim in durum["dizilisler"]:
            continue
        if takim in durum["hocalar"]:
            durum["dizilisler"][takim] = hoca_dizilisi(durum["hocalar"][takim])
        else:
            durum["dizilisler"][takim] = random.choice(DIZILISLER)
    for oyuncu in durum["oyuncular"].values():
        oyuncu["s"] = bos_oyuncu_istat()
        oyuncu["ks"] = bos_avrupa_istat()
        oyuncu["ceza"] = oyuncu["aceza"] = oyuncu["asari"] = 0
        oyuncu["sakat"] = 0             # yaz arasında herkes iyileşir

    durum["takvim"] = takvim_olustur(durum["sezon"], {kod: len(lig["fikstur"]) for kod, lig in durum["ligler"].items()},
                                     {kod: KUPALAR[kod]["lig_mac"] for kod in KUPA_SIRASI})
    durum["takvim_sira"] = 0
    durum["bugun"] = durum["takvim"][0]["tarih"]

    katilimcilar = katilimcilari_belirle(durum, siralamalar)
    durum["kupalar"] = {kod: kupa_kur(durum, kod, katilimcilar[kod]) for kod in KUPA_SIRASI}

    ulusal_kupa.kupalari_kur(durum)
    moral.sezon_basi(durum)
    for oyuncu in durum["oyuncular"].values():
        oyuncu["uceza"] = 0
    durum["takim_istat"] = {}
    durum["son_gun"] = None         # en son oynanan günün sırası ve özeti
    durum["asama"] = "sezon"
    durum["sezon_sonu"] = None
    durum["ocak_transferleri"] = False
    if menajer_takimi(durum):
        hedef_belirle(durum)


def sezon_basi_haberi(durum):
    """Sezon başında gelen kutusuna düşen haberin metni."""
    satirlar = [f"{sezon_adi(durum['sezon'])} sezonu {tarih_yazisi(durum['bugun'], False)} tarihinde başlıyor."]
    takim = menajer_takimi(durum)
    if takim:
        menajer = durum["menajer"]
        satirlar.append(f"\nYönetimin hedefi: {menajer['hedef']['yazi']}.")
        satirlar.append(f"Transfer bütçeniz: {deger_yazisi(durum['takimlar'][takim]['butce'])}.")
        kupa = takimin_kupasi(durum, takim)
        if kupa:
            satirlar.append(f"Bu sezon {KUPALAR[kupa]['ad']}'nde mücadele edeceksiniz.")
        satirlar.append("\nTransfer dönemi Ağustos sonuna kadar açık.")
    for kod in KUPA_SIRASI:
        turk = [t for t in durum["kupalar"][kod]["takimlar"] if durum["takimlar"][t]["lig"] == "TR"]
        if turk:
            satirlar.append(f"{KUPALAR[kod]['ad']}: " + ", ".join(turk))
    return "\n".join(satirlar)


# ------------------------------------------------------------ simülasyon

def gunu_oyna(durum):
    """Takvimdeki sıradaki günü oynatır: o günün lig maçları ve Avrupa maçları.
    Son gün oynanınca sezon sonu işlemleri yapılır.
    Döndürür: (oynanan maçların listesi, mesaj)"""
    if durum["asama"] == "sezon_bitti":
        return [], "Sezon tamamlandı. Devam etmek için yeni sezona geçin."
    if durum.get("menajer") is not None and durum["menajer"]["takim"] is None:
        return [], "Devam etmeden önce Kariyer sayfasından yeni kulübünüzü seçin."

    gun = gun_hazirla(durum)
    tarih = gun["tarih"]

    sonuclar = []
    hoca_degisiklikleri = []
    for kod, hafta in gun["ligler"].items():
        haftanin = hafta_oyna(durum, kod, tarih)
        hoca_maclarini_isle(durum, haftanin)
        hoca_degisiklikleri += kovma_kontrolu(durum, kod, f"{sezon_adi(durum['sezon'])} · {tarih_yazisi(tarih, False)}")
        sonuclar += haftanin
    for kod, asama, indeks in gun["kupalar"]:
        kupa_sonuclari = kupa_gunu_oyna(durum, kod, asama, indeks, tarih)
        hoca_maclarini_isle(durum, kupa_sonuclari)
        sonuclar += kupa_sonuclari
    if gun["tur"] == "milli":
        milli_arasi_haberleri(durum, milli.ara_oyna(durum, tarih))
    if gun.get("ulusal"):
        for kod in list(durum.get("ulusal", {})):
            kupa_sonuclari = ulusal_kupa.tur_oyna(durum, kod, gun["ulusal"], tarih)
            hoca_maclarini_isle(durum, kupa_sonuclari)
            sonuclar += kupa_sonuclari
    durum.pop("_hazir_mac", None)      # kullanılmadıysa (ör. maç yoktu) silinir
    for sonuc in sonuclar:
        moral.mac_sonrasi(durum, sonuc)

    mesaj = gun_mesaji(durum, gun, sonuclar)
    menajer_haberleri(durum, gun, sonuclar, hoca_degisiklikleri)
    transfer_gunu_isleri(durum)
    scout.gun_gecti(durum)
    basarimlar.kontrol_et(durum)

    durum["son_gun"] = {"sira": durum["takvim_sira"], "hoca_degisiklikleri": hoca_degisiklikleri}
    durum["takvim_sira"] += 1
    if durum["takvim_sira"] < len(durum["takvim"]):
        durum["bugun"] = durum["takvim"][durum["takvim_sira"]]["tarih"]
    else:
        mesaj += " " + sezon_sonu_islemleri(durum)
    return sonuclar, mesaj


def gun_hazirla(durum):
    """Sıradaki günü maça hazırlar: tarih ilerler, hafta sonuysa sakatlıklar bir hafta iyileşir.
    Menajerin maçı canlı oynanmadan önce de çağrılır; bir gün iki kez hazırlanmaz."""
    gun = durum["takvim"][durum["takvim_sira"]]
    durum["bugun"] = gun["tarih"]
    if gun["tur"] in ("hafta_sonu", "milli") and not gun.get("hazir"):
        for oyuncu in durum["oyuncular"].values():
            if oyuncu["sakat"] > 0:
                oyuncu["sakat"] -= 1          # sakatlıklar haftada bir iyileşir
    gun["hazir"] = True
    return gun


def menajerin_gunluk_maci(durum):
    """Sıradaki günde menajerin takımının maçı varsa bilgisi, yoksa None.
    Döndürür: {"ev", "dep", "tarafsiz", "ceza_anahtari", "etiket", "uzatma_kurali"}"""
    takim = menajer_takimi(durum)
    if takim is None or durum["asama"] != "sezon" or durum["takvim_sira"] >= len(durum["takvim"]):
        return None
    gun = durum["takvim"][durum["takvim_sira"]]
    kod = durum["takimlar"][takim]["lig"]
    if kod in gun["ligler"]:
        lig = durum["ligler"][kod]
        if lig["hafta"] < len(lig["fikstur"]):
            for ev, dep in lig["fikstur"][lig["hafta"]]:
                if takim in (ev, dep):
                    return {"ev": ev, "dep": dep, "tarafsiz": False, "ceza_anahtari": "ceza",
                            "etiket": f"{lig['ad']} · {lig['hafta'] + 1}. hafta", "uzatma_kurali": None,
                            "tarih": gun["tarih"]}
    for kupa_kodu, asama, indeks in gun["kupalar"]:
        kupa = durum["kupalar"][kupa_kodu]
        if takim not in kupa["takimlar"]:
            continue
        eslesme = istatistik.kupa_eslesmesi(durum, kupa_kodu, asama, indeks, takim)
        if eslesme is None:
            continue
        if asama != "lig" and not any(takim in (e["ev1"], e["dep1"]) and len(e["maclar"]) == indeks
                                      for e in kupa["turlar"].get(asama, [])):
            continue
        ev, dep = eslesme
        kural = None
        if asama == "final":
            def kural(ev_gol, dep_gol):
                return ev_gol == dep_gol
        elif asama != "lig" and indeks == 1:
            ilk = next(e["maclar"][0] for e in kupa["turlar"][asama] if takim in (e["ev1"], e["dep1"]))

            def kural(ev_gol, dep_gol, ilk=ilk):
                # Rövanşın ev sahibi ilk maçın deplasman takımı
                return ilk["ev_gol"] + dep_gol == ilk["dep_gol"] + ev_gol
        etiket = f"{kupa['ad']} · " + (f"Lig aşaması {indeks + 1}. maç" if asama == "lig" else
                                       ASAMA_ADLARI[asama] + ("" if asama == "final" else
                                                              (", 1. maç" if indeks == 0 else ", rövanş")))
        return {"ev": ev, "dep": dep, "tarafsiz": asama == "final", "ceza_anahtari": "aceza", "etiket": etiket,
                "uzatma_kurali": kural, "tarih": gun["tarih"]}
    if gun.get("ulusal") and kod in durum.get("ulusal", {}):
        eslesme = ulusal_kupa.takimin_eslesmesi(durum, kod, gun["ulusal"], takim)
        if eslesme:
            kupa = durum["ulusal"][kod]
            return {"ev": eslesme[0], "dep": eslesme[1], "tarafsiz": gun["ulusal"] == "final",
                    "ceza_anahtari": "uceza", "uzatma_kurali": lambda ev_gol, dep_gol: ev_gol == dep_gol,
                    "etiket": f"{kupa['ad']} · {ulusal_kupa.TUR_ADLARI[gun['ulusal']]}", "tarih": gun["tarih"]}
    return None


def milli_arasi_haberleri(durum, kayitlar):
    """Menajerin oyuncularının milli takım maçları ve sakatlıkları gelen kutusuna yazılır."""
    takim = menajer_takimi(durum)
    if takim is None:
        return
    kadrom = set(durum["kadrolar"][takim])
    cagrilanlar = [durum["oyuncular"][i] for kadro in durum["milli"]["kadrolar"].values() for i in kadro if i in kadrom]
    satirlar = []
    for kayit in kayitlar:
        satirlar.append(f"{kayit['ev']} {kayit['ev_gol']} - {kayit['dep_gol']} {kayit['dep']}")
        for ulke, ad, hafta in kayit["sakatliklar"]:
            if any(o["ad"] == ad for o in cagrilanlar):
                haber_ekle(durum, f"Milli takımda sakatlık: {ad}",
                           f"{ad}, {ulke} milli takımındaki maçta sakatlandı. Tahmini dönüş: {hafta} hafta.", "mac")
    turkiye = next((s for s in satirlar if "Türkiye" in s), None)
    metin = (f"{len(cagrilanlar)} oyuncunuz milli takımına çağrıldı: " +
             ", ".join(f"{o['ad']} ({o['uyruk']})" for o in cagrilanlar[:12]) + "\n\n") if cagrilanlar else ""
    metin += ("Türkiye'nin maçı: " + turkiye + "\n\n" if turkiye else "") + "Öne çıkan sonuçlar:\n" + \
        "\n".join("• " + s for s in satirlar[:10])
    haber_ekle(durum, "Milli maç arası", metin, "genel")


def gun_mesaji(durum, gun, sonuclar):
    """Oynanan gün için kısa bir özet cümlesi."""
    if gun["tur"] == "milli":
        return f"{tarih_yazisi(gun['tarih'], False)}: Milli maç arası, kulüpler maç oynamadı."
    if gun["tur"] == "ulusal":
        return (f"{tarih_yazisi(gun['tarih'], False)}: Ulusal kupalar "
                f"({ulusal_kupa.TUR_ADLARI[gun['ulusal']].lower()}) · {len(sonuclar)} maç.")
    if gun["tur"] == "avrupa":
        adlar = sorted({KUPALAR[kod]["kisa"] + " " + ASAMA_ADLARI[asama].lower() for kod, asama, i in gun["kupalar"]})
        return f"{tarih_yazisi(gun['tarih'], False)}: Avrupa gecesi ({', '.join(adlar)}) · {len(sonuclar)} maç."
    return f"{tarih_yazisi(gun['tarih'], False)}: {len(gun['ligler'])} ligde {len(sonuclar)} maç oynandı."


def menajer_haberleri(durum, gun, sonuclar, hoca_degisiklikleri):
    """Kariyer modunda menajeri ilgilendiren gelişmeleri gelen kutusuna yazar ve
    yönetimin güvenini günceller."""
    takim = menajer_takimi(durum)
    if takim is None:
        return
    for sonuc in sonuclar:
        if takim not in (sonuc["ev"], sonuc["dep"]):
            continue
        mac_sonrasi(durum, sonuc)
        taraf = "ev" if sonuc["ev"] == takim else "dep"
        rakip = sonuc["dep" if taraf == "ev" else "ev"]
        attigi = sonuc[taraf + "_gol"]
        yedigi = sonuc[("dep" if taraf == "ev" else "ev") + "_gol"]
        sonuc_yazisi = "Galibiyet" if attigi > yedigi else ("Beraberlik" if attigi == yedigi else "Mağlubiyet")
        if sonuc.get("penaltilar"):
            sonuc_yazisi = "Penaltılarla " + ("tur" if (sonuc["penaltilar"][0] > sonuc["penaltilar"][1]) == (taraf == "ev")
                                               else "veda")
        golcular = ", ".join(g[3] + f" {g[0]}'" for g in sonuc["goller"] if g[1] == takim) or "-"
        haber_ekle(durum, f"{sonuc_yazisi}: {istatistik.skor_metni(sonuc)}",
                   f"{sonuc['etiket']}\nRakip: {rakip}\nGollerimiz: {golcular}\n"
                   f"Maçın adamı: {durum['oyuncular'][sonuc['mac_adami']]['ad']}", "mac")
        for dakika, sakat_takim, oyuncu_id, ad, hafta in sonuc.get("sakatliklar", []):
            if sakat_takim == takim:
                haber_ekle(durum, f"Sakatlık: {ad}", f"{ad} maçın {dakika}. dakikasında sakatlandı. "
                                                      f"Tahmini dönüş süresi: {hafta} hafta.", "mac")

    # Avrupa'da kura / tur haberleri
    for kod, asama, indeks in gun["kupalar"]:
        kupa = durum["kupalar"][kod]
        if takim not in kupa["takimlar"]:
            continue
        durum_yazisi = kupa["ilerleme"].get(takim, "")
        if (asama == "lig" and indeks == len(kupa["fikstur"]) - 1) or (indeks == 1 and asama != "lig"):
            haber_ekle(durum, f"{kupa['ad']}: {durum_yazisi}",
                       f"{kupa['ad']} macerasında son durum: {durum_yazisi}.", "kupa")
        if asama == "final":
            haber_ekle(durum, f"{kupa['ad']} finali", f"Şampiyon: {kupa['sampiyon']}", "kupa")

    lig_oynandi = durum["takimlar"][takim]["lig"] in gun["ligler"]
    for kayit in hoca_degisiklikleri:
        if durum["takimlar"][kayit["Takım"]]["lig"] == durum["takimlar"][takim]["lig"]:
            haber_ekle(durum, f"{kayit['Takım']}'da hoca değişikliği",
                       f"{kayit['Ayrılan']} görevden alındı ({kayit['Sebep']}). Yerine {kayit['Yerine gelen']} geldi.",
                       "genel")
    if lig_oynandi:
        lig_haftasi_degerlendir(durum)


def transfer_gunu_isleri(durum):
    """Transfer döneminde kulüplerin menajere tekliflerini ve Ocak ayındaki
    yapay zekâ transferlerini yürütür. Dönem kapanınca bekleyen teklifler düşer."""
    if transfer_donemi_mi(durum["bugun"]):
        teklif = gelen_teklif_uret(durum)
        if teklif is not None:
            oyuncu = durum["oyuncular"][teklif["oyuncu_id"]]
            haber_ekle(durum, f"Teklif: {oyuncu['ad']}",
                       f"{teklif['takim']}, {oyuncu['ad']} için {deger_yazisi(teklif['bedel'])} teklif etti.\n"
                       "Transfer sayfasındaki 'Gelen teklifler' bölümünden yanıtlayabilirsiniz.", "transfer")
        if ay_adi(durum["bugun"]) == "Ocak" and not durum.get("ocak_transferleri"):
            durum["ocak_transferleri"] = True
            transferler = yapay_zeka_transferleri(durum, OCAK_TRANSFER_SAYISI)
            transferler += kiralik.yapay_zeka_kiralamalari(durum, 8)
            transfer_haberi(durum, transferler, "Devre arası transfer dönemi açıldı")
            takim = menajer_takimi(durum)
            bitenler = sozlesme.biten_sozlesmeler(durum, takim) if takim else []
            if bitenler:
                haber_ekle(durum, "Sözleşmesi biten oyuncular",
                           "Şu oyuncuların sözleşmesi bu sezonun sonunda bitiyor. Uzatmazsanız sezon sonunda "
                           "bonservissiz ayrılacaklar:\n" +
                           "\n".join(f"• {o['ad']} ({MEVKI_ADLARI[o['mevki']]}, {o['yas']} yaş, reyting {o['guc']}, "
                                     f"{sozlesme.maas_yazisi(o.get('maas', 0))})"
                                     for o in sorted(bitenler, key=lambda o: -o["guc"])) +
                           "\n\nKadro & Taktik sayfasından sözleşmelerini uzatabilirsiniz.", "transfer")
    elif durum.get("gelen_teklifler"):
        durum["gelen_teklifler"] = []


def transfer_haberi(durum, transferler, baslik):
    """En pahalı transferleri bir haber olarak yazar."""
    if not transferler:
        return
    en_pahali = sorted(transferler, key=lambda t: -t["Bedel"])[:6]
    satirlar = [f"• {t['Oyuncu']}: {t['Eski kulüp']} → {t['Yeni kulüp']} ({deger_yazisi(t['Bedel'])})"
                for t in en_pahali]
    haber_ekle(durum, baslik, f"Kulüpler {len(transferler)} transfer yaptı. Öne çıkanlar:\n" + "\n".join(satirlar),
               "transfer")


def gunleri_oyna(durum, dur, ilerleme=None):
    """Durma koşulu sağlanana kadar günleri oynatır.

    Parametreler:
        dur      : her günden sonra (oynanan maçlarla) çağrılan fonksiyon; True dönerse durulur
        ilerleme : her günden sonra çağrılan fonksiyon (ekranı güncellemek için, isteğe bağlı)
    Döndürür: (son günün maçları, oynanan maç sayısı, son mesaj)
    """
    toplam = 0
    sonuclar, mesaj = [], ""
    while durum["asama"] == "sezon":
        onceki_sira = durum["takvim_sira"]
        sonuclar, mesaj = gunu_oyna(durum)
        if durum["takvim_sira"] == onceki_sira:
            break                       # ilerlenemedi (ör. menajerin kulübü yok)
        toplam += len(sonuclar)
        if ilerleme is not None:
            ilerleme()
        if dur(sonuclar):
            break
    return sonuclar, toplam, mesaj


def sonraki_maca_kadar(durum, ilerleme=None):
    """Menajerin takımının bir sonraki maçı oynanana kadar ilerler (o maç dahil).
    Döndürür: (menajerin maçı ya da None, mesaj)"""
    takim = menajer_takimi(durum)
    if takim is None:
        sonuclar, mesaj = gunu_oyna(durum)
        return None, mesaj

    def macim_oynandi(sonuclar):
        return any(takim in (mac["ev"], mac["dep"]) for mac in sonuclar)
    sonuclar, toplam, mesaj = gunleri_oyna(durum, macim_oynandi, ilerleme)
    macim = next((mac for mac in sonuclar if takim in (mac["ev"], mac["dep"])), None)
    return macim, mesaj


def ayi_oyna(durum, ilerleme=None):
    """İçinde bulunulan ayın kalan bütün günlerini oynatır. Döndürür: mesaj"""
    if durum["asama"] != "sezon":
        return "Sezon tamamlandı. Yeni sezona geçin."
    bu_ay = ay_adi(durum["bugun"])

    def ay_bitti(sonuclar):
        return durum["asama"] != "sezon" or ay_adi(durum["bugun"]) != bu_ay
    sonuclar, toplam, mesaj = gunleri_oyna(durum, ay_bitti, ilerleme)
    if durum["asama"] == "sezon_bitti":
        return mesaj
    return f"{bu_ay} ayı oynandı: {toplam} maç."


def sezonu_bitir(durum, ilerleme=None):
    """Kalan bütün günleri oynatır (son günden sonra sezon sonu işlemleri kendiliğinden yapılır).
    Döndürür: mesaj"""
    if durum["asama"] == "sezon_bitti":
        return "Sezon zaten tamamlandı. Yeni sezona geçin."
    sonuclar, toplam, mesaj = gunleri_oyna(durum, lambda sonuclar: False, ilerleme)
    if durum["asama"] != "sezon_bitti":
        return mesaj
    return f"Sezon tamamlandı ({toplam} maç). " + durum["sezon_sonu"]["ozet"]


# ------------------------------------------------------------ sezon sonu

def sezon_sonu_islemleri(durum):
    """Sezon bitince şampiyonları, krallıkları, ödülleri, düşen takımları kaydeder,
    lig gelirlerini dağıtır ve menajeri değerlendirir.
    Döndürür: kısa özet mesajı"""
    sezon_yazisi = sezon_adi(durum["sezon"])
    siralamalar = {}
    dusenler = {}
    for kod, lig in durum["ligler"].items():
        sira = lig_siralamasi(lig)
        siralamalar[kod] = sira
        dusenler[kod] = sira[len(sira) - LIGLER[kod]["dusme"]:]
        krallar = {"gol": istatistik.gol_kralligi_ilk(durum, kod), "asist": istatistik.asist_kralligi_ilk(durum, kod)}
        durum["gecmis"]["ligler"][kod].append({"sezon": sezon_yazisi, "sampiyon": sira[0], "ikinci": sira[1],
                                               "ucuncu": sira[2], "krallar": krallar, "dusenler": dusenler[kod]})
        for takim_sirasi, takim in enumerate(sira, start=1):
            para_ekle(durum, takim, lig_odulu(takim_sirasi, len(sira), durum["takimlar"][takim]["guc"]),
                      f"{lig['ad']} sezon sonu geliri ({takim_sirasi}. sıra)")
        kupa_kazandir(durum, sira[0], f"{lig['ad']} şampiyonluğu")

    kupa_sonuclari = {}
    avrupa_kaydi = {"sezon": sezon_yazisi}
    for kod, kupa in durum["kupalar"].items():
        kupa_sonuclari[kod] = {"sampiyon": kupa["sampiyon"], "finalist": kupa["finalist"]}
        avrupa_kaydi[kod] = {"sampiyon": kupa["sampiyon"], "finalist": kupa["finalist"],
                             "gol_krali": istatistik.kupa_gol_krali(durum, kod)}
        if kupa["sampiyon"]:
            kupa_kazandir(durum, kupa["sampiyon"], f"{kupa['ad']} şampiyonluğu")
    durum["gecmis"]["avrupa"].append(avrupa_kaydi)

    # Ulusal kupalar
    ulusal_kaydi = {"sezon": sezon_yazisi}
    menajerin = menajer_takimi(durum)
    for kod, kupa in durum.get("ulusal", {}).items():
        ulusal_kaydi[kod] = {"sampiyon": kupa["sampiyon"], "finalist": kupa["finalist"]}
        if kupa["sampiyon"]:
            kupa_kazandir(durum, kupa["sampiyon"], f"{kupa['ad']} şampiyonluğu")
            if kupa["sampiyon"] == menajerin:
                durum["menajer"]["kupalar"].append(f"{sezon_yazisi} {kupa['ad']} şampiyonluğu")
                guveni_degistir(durum, 8)
    durum["gecmis"].setdefault("ulusal", []).append(ulusal_kaydi)

    oduller = istatistik.sezon_bireysel_odulleri(durum)
    durum["gecmis"]["oduller"].append({"sezon": sezon_yazisi, "oduller": oduller})

    # Yaz turnuvası (4 yılda bir Dünya Kupası, 4 yılda bir Avrupa Şampiyonası)
    turnuva_turu = milli.turnuva_yili(durum["sezon"])
    if turnuva_turu:
        milli.milli_bilgisi(durum)
        turnuva = milli.turnuva_oyna(durum, turnuva_turu)
        kral = turnuva["gol_krali"]
        haber_ekle(durum, f"{turnuva['yil']} {turnuva['ad']}: şampiyon {turnuva['sampiyon']}",
                   f"Final: {turnuva['sampiyon']} - {turnuva['finalist']}\n"
                   f"Türkiye: {milli.ulke_yolculugu(turnuva, 'Türkiye')}\n" +
                   (f"Gol kralı: {kral['ad']} ({kral['ulke']}, {kral['gol']} gol)\n" if kral else "") +
                   "\nMilli Takımlar sayfasındaki 'Turnuvalar' bölümünden bütün maçları görebilirsiniz.", "odul")

    durum["sezon_sonu"] = {"dusenler": dusenler}       # iş tekliflerinde düşen kulüpler olmasın diye
    menajer_yazisi = sezon_sonu_degerlendir(durum, siralamalar, kupa_sonuclari)

    ozet = ", ".join(f"{LIGLER[kod]['ad']}: {sira[0]}" for kod, sira in siralamalar.items() if kod == "TR")
    ozet += f" · ŞL: {durum['kupalar']['SL']['sampiyon']}"
    durum["sezon_sonu"] = {"siralamalar": siralamalar, "dusenler": dusenler, "kupalar": kupa_sonuclari,
                           "oduller": oduller, "menajer": menajer_yazisi, "ozet": "Şampiyonlar — " + ozet}
    durum["asama"] = "sezon_bitti"
    basarimlar.kontrol_et(durum)

    metin = [f"{LIGLER[kod]['ad']}: {sira[0]}" for kod, sira in siralamalar.items()]
    metin += [f"{KUPALAR[kod]['ad']}: {bilgi['sampiyon']}" for kod, bilgi in kupa_sonuclari.items()]
    metin += [f"{kupa['ad']}: {kupa['sampiyon']}" for kupa in durum.get("ulusal", {}).values() if kupa["sampiyon"]]
    metin += [f"{odul['baslik']}: {odul['ad']} ({odul['takim']})" for odul in oduller]
    if menajer_yazisi:
        metin.insert(0, "Yönetimin değerlendirmesi: " + menajer_yazisi + "\n")
    haber_ekle(durum, f"{sezon_yazisi} sezonu sona erdi", "\n".join(metin), "odul")
    return durum["sezon_sonu"]["ozet"]


def kupa_kazandir(durum, takim, kupa_adi):
    """Kupayı kazanan takımın kadrosundaki oyuncuların kariyerine kupayı yazar."""
    yazi = f"{sezon_adi(durum['sezon'])} {kupa_adi}"
    for oyuncu_id in durum["kadrolar"].get(takim, []):
        durum["oyuncular"][oyuncu_id]["kariyer"]["kupalar"].append(yazi)


# Yaşa göre bir sezonda reytingin değişebileceği aralık: (yaşa kadar, (en az, en çok))
# Gençler hızlı gelişir, 30'dan sonra yavaş yavaş düşüş başlar.
YAS_GELISIM_ARALIKLARI = (
    (20, (2, 5)),
    (23, (1, 4)),
    (26, (0, 2)),
    (29, (-1, 1)),
    (31, (-1, 0)),
    (33, (-2, -1)),
    (35, (-4, -2)),
    (40, (-5, -3)),
)
# Yaşa göre sezon sonunda emekli olma olasılığı (32'den küçükler emekli olmaz, 40'ta herkes bırakır)
EMEKLILIK_OLASILIKLARI = {32: 0.03, 33: 0.07, 34: 0.13, 35: 0.24, 36: 0.38, 37: 0.55, 38: 0.70, 39: 0.85}
KADRO_IDEAL = 26                # yapay zekâ kulüpleri sezon başında kadrolarını bu sayıya indirir


def yas_araligi(yas):
    """Oyuncunun yaşına göre sezonluk reyting değişiminin (en az, en çok) aralığı."""
    for sinir, aralik in YAS_GELISIM_ARALIKLARI:
        if yas <= sinir:
            return aralik
    return YAS_GELISIM_ARALIKLARI[-1][1]


def performans_etkisi(mac_sayisi, ortalama):
    """Sezon performansının reytinge etkisi. Maç puanlarının ortalaması 6.0 civarında,
    sınırları buna göre seçtim. 5 maçtan az oynayanın performansı belli olmaz."""
    if mac_sayisi < 5:
        return 0
    elif ortalama >= 6.8:
        return 2
    elif ortalama >= 6.3:
        return 1
    elif ortalama >= 5.7:
        return 0
    return -1


def toplam_mac(oyuncu):
    """Oyuncunun bu sezon lig + Avrupa'da oynadığı maç sayısı."""
    return oyuncu["s"]["mac"] + oyuncu["ks"]["mac"]


def reyting_degisimi(oyuncu):
    """Bir oyuncunun reytinginin sezon sonunda ne kadar değişeceğini bulur.

    Üç şeye bakılır:
      1) yaşı       -> genç gelişir, yaşlı geriler (biraz da şans payı var)
      2) performansı -> iyi oynayan artı, kötü oynayan eksi puan alır
      3) potansiyeli -> oyuncu potansiyelinin üstüne çıkamaz
    """
    s = oyuncu["s"]
    en_az, en_cok = yas_araligi(oyuncu["yas"])
    performans = performans_etkisi(s["mac"], istatistik.ortalama_puan(s))
    # 30 yaşından sonra iyi oynamak düşüşü yavaşlatır ama durduramaz,
    # 33 yaşından sonra artık sadece kötü performans etkili olur
    if oyuncu["yas"] >= 33:
        performans = min(performans, 0)
    elif oyuncu["yas"] >= 30:
        performans = min(performans, 1)
    degisim = random.randint(en_az, en_cok) + performans

    # Forma bulamayan oyuncu biraz daha yavaş gelişir
    if toplam_mac(oyuncu) < 5 and degisim > 0:
        degisim -= 1

    if degisim > 0:
        # Zirvedeki oyuncu daha zor gelişir; yoksa yıldızlar birkaç sezonda 95 olurdu
        if oyuncu["guc"] >= 85:
            degisim -= 1
        if oyuncu["guc"] >= 90:
            degisim -= 1
        # Potansiyelin üstüne çıkılamaz
        degisim = min(degisim, max(0, oyuncu["potansiyel"] - oyuncu["guc"]))
    return degisim


def emeklilik_olasiligi(oyuncu):
    """Oyuncunun bu sezon sonunda futbolu bırakma olasılığı (0 ile 1 arası).
    Yıldızlar biraz daha uzun oynar, forma bulamayan ya da reytingi düşük olan erken bırakır."""
    yas = oyuncu["yas"]
    if yas >= 40:
        return 1.0
    if yas not in EMEKLILIK_OLASILIKLARI:
        return 0.0
    olasilik = EMEKLILIK_OLASILIKLARI[yas]
    if oyuncu["guc"] >= 80:
        olasilik -= 0.10
    elif oyuncu["guc"] < 60:
        olasilik += 0.15
    if toplam_mac(oyuncu) < 5:
        olasilik += 0.10
    return max(0.0, min(1.0, olasilik))


def kariyer_guncelle(oyuncu):
    """Biten sezonun istatistiklerini oyuncunun kariyer toplamına ekler
    (sadece simülasyondaki kariyeri; 2026 öncesi bilinmiyor)."""
    kariyer = oyuncu["kariyer"]
    kariyer["sezon"] += 1
    for anahtar in ("mac", "gol", "asist"):
        kariyer[anahtar] += oyuncu["s"][anahtar]
    kariyer["avrupa_mac"] += oyuncu["ks"]["mac"]
    kariyer["avrupa_gol"] += oyuncu["ks"]["gol"]
    kariyer["en_yuksek"] = max(kariyer["en_yuksek"], oyuncu["guc"])


def emekli_et(durum, oyuncu_id, kullanilan_isimler):
    """Oyuncuyu emekli eder, yerine takımın altyapısından aynı mevkide bir genç yükseltir.
    Emekli oyuncunun kariyer özeti durum["emekliler"] listesine yazılır.
    Döndürür: yeni gencin sözlüğü"""
    oyuncu = durum["oyuncular"][oyuncu_id]
    takim = oyuncu["takim"]
    kadro = durum["kadrolar"][takim]
    bilgi = durum["takimlar"][takim]

    numaralar = {durum["oyuncular"][diger_id]["forma_no"] for diger_id in kadro}
    genc = altyapi_oyuncusu_uret(takim, oyuncu["mevki"], bilgi["guc"], kullanilan_isimler, numaralar,
                                 bilgi["havuz"], bilgi["ulke"])
    genc_id = oyuncu_ekle(durum, genc)

    kariyer = oyuncu["kariyer"]
    durum["emekliler"].append({
        "Sezon": sezon_adi(durum["sezon"]), "Oyuncu": oyuncu["ad"], "Takım": takim,
        "Mevki": MEVKI_ADLARI[oyuncu["mevki"]], "Yaş": oyuncu["yas"], "En yüksek reyting": kariyer["en_yuksek"],
        "Sezon sayısı": kariyer["sezon"], "Maç": kariyer["mac"], "Gol": kariyer["gol"], "Asist": kariyer["asist"],
        "Kupa": len(kariyer["kupalar"]),
        "Yerine gelen": f"{genc['ad']} ({genc['yas']}, pot. {genc['potansiyel']})",
    })

    # Kadroda emeklinin yerine geçer, sonra emekli oyuncu silinir
    kadro[kadro.index(oyuncu_id)] = genc_id
    if oyuncu_id in durum["taktik"].get("ilk11", []):
        durum["taktik"]["ilk11"].remove(oyuncu_id)
    del durum["oyuncular"][oyuncu_id]
    return genc


def oyuncu_gelisimi(durum):
    """Sezon bitince her oyuncu için:
      1) sezon istatistikleri kariyerine eklenir,
      2) yaşı yeterliyse olasılığa göre emekli olur, yerine altyapıdan genç gelir,
      3) emekli olmadıysa reytingi değişir ve yaşı 1 artar.
    İstatistikler yeni sezonda sıfırlanacağı için bu fonksiyon ondan önce çağrılmalı.
    Döndürür: (emekli olan sayısı, altyapıdan yükselen gençlerin listesi)"""
    kullanilan_isimler = {oyuncu["ad"] for oyuncu in durum["oyuncular"].values()}
    gencler = []
    # Döngü sırasında sözlükten oyuncu sileceğim için kimliklerin bir kopyası üzerinde dönüyorum
    for oyuncu_id in list(durum["oyuncular"]):
        oyuncu = durum["oyuncular"][oyuncu_id]
        kariyer_guncelle(oyuncu)

        if random.random() < emeklilik_olasiligi(oyuncu):
            gencler.append(emekli_et(durum, oyuncu_id, kullanilan_isimler))
            continue

        yeni_guc = max(EN_DUSUK_REYTING, min(EN_YUKSEK_REYTING, oyuncu["guc"] + reyting_degisimi(oyuncu)))
        oyuncu["degisim"] = yeni_guc - oyuncu["guc"]
        oyuncu["guc"] = yeni_guc
        oyuncu["yas"] += 1
    return len(gencler), gencler


def kadrodan_cikar(durum, oyuncu_id):
    """Oyuncuyu oyundan çıkarır (sözleşmesi biten ve yurt dışında küçük bir kulübe giden oyuncu).
    Sadece sezon arasında çağrılır; sezon içindeki maç kayıtları bu oyuncuya bakıyor olabilir."""
    oyuncu = durum["oyuncular"].pop(oyuncu_id)
    durum["kadrolar"][oyuncu["takim"]].remove(oyuncu_id)
    if oyuncu_id in durum["taktik"].get("ilk11", []):
        durum["taktik"]["ilk11"].remove(oyuncu_id)


def altyapi_ve_kadro_duzeni(durum):
    """Sezon arası kadro işleri:
      1) Her kulübün altyapısından 1-2 genç A takıma yükselir.
      2) Yapay zekâ kulüpleri kadrolarını KADRO_IDEAL sayısına indirir: sözleşmesi
         uzatılmayan (yaşlı ve zayıf) oyuncular takımdan ayrılır.
    Döndürür: menajerin kulübüne yükselen gençlerin listesi"""
    menajerin = menajer_takimi(durum)
    kullanilan_isimler = {oyuncu["ad"] for oyuncu in durum["oyuncular"].values()}
    menajerin_gencleri = []
    for takim, bilgi in durum["takimlar"].items():
        if not (bilgi["lig"] or bilgi["diger"]):
            continue
        kadro = durum["kadrolar"][takim]
        # Menajerin kulübünde gençler aday olarak gelir; hangilerinin yükseleceğini menajer seçer
        for i in range(0 if takim == menajerin else random.choice((1, 1, 2))):
            if len(kadro) >= KADRO_EN_FAZLA:
                break
            numaralar = {durum["oyuncular"][oyuncu_id]["forma_no"] for oyuncu_id in kadro}
            mevki = random.choices(("KL", "DF", "OS", "FV"), weights=(1, 4, 4, 3))[0]
            genc = altyapi_oyuncusu_uret(takim, mevki, bilgi["guc"], kullanilan_isimler, numaralar,
                                         bilgi["havuz"], bilgi["ulke"], scout.altyapi_seviyesi(durum, takim))
            kadro.append(oyuncu_ekle(durum, genc))
        # Sözleşmesi biten oyuncular yüzünden bir mevkide oyuncu eksik kalırsa altyapıdan tamamlanır
        for mevki, en_az in KADRO_EN_AZ.items():
            while sum(1 for i in kadro if durum["oyuncular"][i]["mevki"] == mevki) < en_az:
                numaralar = {durum["oyuncular"][oyuncu_id]["forma_no"] for oyuncu_id in kadro}
                genc = altyapi_oyuncusu_uret(takim, mevki, bilgi["guc"], kullanilan_isimler, numaralar,
                                             bilgi["havuz"], bilgi["ulke"])
                kadro.append(oyuncu_ekle(durum, genc))
                if takim == menajerin:
                    menajerin_gencleri.append(genc)
        if takim == menajerin:
            continue
        # Kadro fazlası: en az değerli oyuncular ayrılır (gençlerin potansiyeli hesaba katılır)
        while len(kadro) > KADRO_IDEAL:
            oyuncular = [durum["oyuncular"][oyuncu_id] for oyuncu_id in kadro]
            sayilar = {mevki: sum(1 for o in oyuncular if o["mevki"] == mevki) for mevki in KADRO_EN_AZ}
            adaylar = [o for o in oyuncular if sayilar[o["mevki"]] > KADRO_EN_AZ[o["mevki"]] + 1]
            if not adaylar:
                break
            giden = min(adaylar, key=lambda o: (o["guc"] + (max(0, o["potansiyel"] - o["guc"]) * 0.6
                                                            if o["yas"] <= 23 else 0)
                                                - max(0, o["yas"] - 29) * 2, o["id"]))
            kadrodan_cikar(durum, giden["id"])
    return menajerin_gencleri


def lig_degisiklikleri(durum):
    """Küme düşme ve yükselme: her ligin son sıralarındaki takımlar alt lige iner,
    alt ligden (güçlüler daha şanslı) aynı sayıda takım yükselir.
    Alt lige ilk kez çıkan takım burada oluşturulur.
    Döndürür: {lig kodu: (düşenler, yükselenler)}"""
    degisiklikler = {}
    kullanilan_isimler = {oyuncu["ad"] for oyuncu in durum["oyuncular"].values()}
    for kod, lig in durum["ligler"].items():
        dusenler = durum["sezon_sonu"]["dusenler"][kod]
        havuz = durum["alt_ligler"][kod]
        veri = {ad: (guc, (r1, r2)) for ad, guc, r1, r2 in LIGLER[kod]["alt_lig"]}

        def havuz_gucu(takim):
            return durum["takimlar"][takim]["guc"] if takim in durum["takimlar"] else veri[takim][0]
        yukselenler = []
        adaylar = list(havuz)
        for i in range(len(dusenler)):
            if not adaylar:
                break
            secilen = random.choices(adaylar, weights=[max(1, havuz_gucu(t) - 55) ** 2 for t in adaylar])[0]
            adaylar.remove(secilen)
            yukselenler.append(secilen)

        for takim in dusenler:
            durum["takimlar"][takim]["lig"] = None
            durum["takimlar"][takim]["alt_lig"] = kod
            havuz.append(takim)
        for takim in yukselenler:
            havuz.remove(takim)
            if takim not in durum["takimlar"]:
                guc, renkler = veri[takim]
                bilgi = LIGLER[kod]
                # Alt ligin gerçek kadrosu varsa o kullanılır (aradan geçen yıllar kadar yaşlanmış olarak)
                gercek = durum.get("alt_lig_kadrolari", {}).pop(takim, None)
                if gercek:
                    gecen_yil = durum["sezon"] - BASLANGIC_SEZONU
                    gercek = [dict(o, yas=min(40, o["yas"] + gecen_yil)) for o in gercek]
                takim_ekle(durum, takim, guc, renkler, kod, bilgi["ulke"], bilgi["havuz"], bilgi["yabanci_orani"],
                           gercek, kullanilan_isimler)
                durum["hocalar"][takim] = hoca_uret(kullanilan_isimler, bilgi["havuz"], bilgi["ulke"],
                                                    durum["takimlar"][takim]["guc"])
                durum["dizilisler"][takim] = hoca_dizilisi(durum["hocalar"][takim])
            durum["takimlar"][takim]["lig"] = kod
            durum["takimlar"][takim]["alt_lig"] = None
        lig["takimlar"] = [t for t in lig["takimlar"] if t not in dusenler] + yukselenler
        degisiklikler[kod] = (dusenler, yukselenler)
    return degisiklikler


def kulup_guclerini_guncelle(durum):
    """Sezon arasında kulüplerin gücü kadrolarına göre yenilenir, bütçeleri tazelenir.
    Alt ligdeki kulüpler her sezon biraz zayıflar."""
    for takim, bilgi in durum["takimlar"].items():
        kadro = [durum["oyuncular"][oyuncu_id] for oyuncu_id in durum["kadrolar"][takim]]
        kadro_gucu = en_iyi_onbir_ortalamasi(kadro)
        bilgi["guc"] = round(0.5 * bilgi["guc"] + 0.5 * kadro_gucu)
        if bilgi["alt_lig"]:
            bilgi["guc"] -= 1
        # Yönetim, kalan paranın %60'ını devreder ve yeni sezon ödeneği ekler
        bilgi["butce"] = round(max(0.0, bilgi["butce"]) * 0.6 + baslangic_butcesi(bilgi["guc"]) * 0.6, 1)


def yeni_sezon_baslat(durum):
    """Sezon arası işlemlerini yapar ve yeni sezonu kurar:
    oyuncu gelişimi ve emeklilik, küme düşme/yükselme, kulüp güçleri ve bütçeler,
    yapay zekâ transferleri, Avrupa kupaları ve yeni takvim.
    Döndürür: (başarılı mı, mesaj)"""
    if durum["asama"] != "sezon_bitti":
        return False, "Yeni sezona geçmek için önce bu sezonu bitirin."
    if durum.get("menajer") is not None and durum["menajer"]["takim"] is None:
        return False, "Yeni sezondan önce Kariyer sayfasından yeni kulübünüzü seçin."

    siralamalar = durum["sezon_sonu"]["siralamalar"]
    emekli_sayisi, gencler = oyuncu_gelisimi(durum)
    for oyuncu in durum.get("serbest_oyuncular", []):
        oyuncu["yas"] += 1
    kiralik_satirlari = kiralik.kiralik_donusleri(durum)
    ayrilanlar = sozlesme.sezon_sonu_sozlesmeler(durum)
    for hoca in list(durum["hocalar"].values()) + durum["serbest_hocalar"]:
        hoca["yas"] += 1
    degisiklikler = lig_degisiklikleri(durum)
    menajerin_gencleri = altyapi_ve_kadro_duzeni(durum)
    kulup_guclerini_guncelle(durum)

    durum["sezon"] += 1
    sezonu_hazirla(durum, siralamalar)
    # Avrupa kupaları kurulduktan sonra transferler (katılım ödülleri bütçeye eklendi)
    taksit_satirlari = taksitleri_ode(durum)
    transferler = yapay_zeka_transferleri(durum, YAZ_TRANSFER_SAYISI)
    transferler += kiralik.yapay_zeka_kiralamalari(durum, 30)
    sozlesme.yapay_zeka_serbest_imzalari(durum)
    sozlesme.maas_butcelerini_guncelle(durum)
    durum["gelen_teklifler"] = []
    if ayrilanlar:
        haber_ekle(durum, "Sözleşmesi biten oyuncular ayrıldı",
                   "Sözleşmesi uzatılmayan şu oyuncular kulüpten ayrıldı:\n" +
                   "\n".join("• " + ad for ad in ayrilanlar), "transfer")

    if kiralik_satirlari:
        haber_ekle(durum, "Kiralıklar sona erdi", "Kiralık anlaşmaları sezonla birlikte bitti:\n" +
                   "\n".join(kiralik_satirlari), "transfer")
    if taksit_satirlari:
        haber_ekle(durum, "Transfer taksitleri", "Geçen yaz ertelenen transfer ödemeleri yapıldı:\n" +
                   "\n".join(taksit_satirlari), "transfer")

    mesaj = sezon_adi(durum["sezon"]) + " sezonu başladı!"
    if emekli_sayisi > 0:
        # En yüksek potansiyelli genci haber olarak yaz
        en_iyi = max(gencler, key=lambda genc: genc["potansiyel"])
        mesaj += (f" {emekli_sayisi} oyuncu futbolu bıraktı, yerlerine altyapıdan genç oyuncular yükseldi"
                  f" (en büyük yetenek: {en_iyi['ad']}, {en_iyi['takim']}, potansiyel {en_iyi['potansiyel']}).")
    yukselme = "\n".join(f"{LIGLER[kod]['ad']}: düşen {', '.join(d)} · yükselen {', '.join(y)}"
                         for kod, (d, y) in degisiklikler.items())
    haber_ekle(durum, f"{sezon_adi(durum['sezon'])} sezonu başlıyor",
               sezon_basi_haberi(durum) + "\n\nLig değişiklikleri:\n" + yukselme, "genel")
    transfer_haberi(durum, transferler, "Yaz transfer dönemi")
    if menajerin_gencleri:
        haber_ekle(durum, "Altyapıdan zorunlu takviye",
                   "Bazı mevkilerde oyuncu sayısı yetmediği için şu gençler A takıma alındı:\n" +
                   "\n".join(f"• {g['ad']} ({MEVKI_ADLARI[g['mevki']]}, {g['yas']} yaş, reyting {g['guc']})"
                             for g in menajerin_gencleri), "genel")
    if menajer_takimi(durum):
        adaylar = scout.altyapi_adaylari_uret(durum)
        haber_ekle(durum, f"Altyapıdan {len(adaylar)} aday",
                   "Altyapı sorumlunuz bu sezon A takıma hazır olabilecek şu gençleri önerdi:\n" +
                   "\n".join(f"• {g['ad']} ({MEVKI_ADLARI[g['mevki']]}, {g['yas']} yaş, reyting {g['guc']}, "
                             f"tahmini potansiyel {scout.aday_potansiyel_yazisi(durum, g)})" for g in adaylar) +
                   "\n\nScout & Altyapı sayfasından A takıma almak istediklerinizi seçin.", "genel")
    return True, mesaj


# ------------------------------------------------------------ kaydet / yükle

ESKI_KAYIT = "Bu kayıt programın eski sürümüne ait. Lütfen yeni oyun başlatın."
GEREKLI_ANAHTARLAR = {"surum", "sezon", "asama", "oyuncular", "kadrolar", "takimlar", "ligler", "kupalar", "takvim"}


def durumu_metne_cevir(durum):
    """Oyunun durumunu JSON metnine çevirir (dosyaya yazmak için)."""
    return json.dumps(durum, ensure_ascii=False, separators=(",", ":"))


def metinden_durum(metin):
    """JSON metninden oyun durumunu geri yükler.
    Döndürür: (durum ya da None, mesaj)"""
    try:
        durum = json.loads(metin)
    except json.JSONDecodeError:
        return None, "Kayıt dosyası bozuk, okunamadı."
    if not isinstance(durum, dict):
        return None, "Bu dosya geçerli bir kayıt değil."
    if "surum" not in durum and {"sezon", "oyuncular"}.issubset(durum.keys()):
        return None, ESKI_KAYIT
    # Gerekli bilgilerin hepsi dosyada var mı? (küme işlemi: alt küme mi?)
    if not GEREKLI_ANAHTARLAR.issubset(durum.keys()):
        return None, "Bu dosya bu programın kayıt dosyası değil."
    if durum["surum"] != KAYIT_SURUMU:
        return None, ESKI_KAYIT
    eski_kaydi_guncelle(durum)
    return durum, sezon_adi(durum["sezon"]) + " sezonu kaydı yüklendi."


def eski_kaydi_guncelle(durum):
    """Form/moral, sözleşmeler ve ulusal kupalar eklenmeden önceki kayıtlara eksik bilgileri ekler."""
    for oyuncu in durum["oyuncular"].values():
        oyuncu.setdefault("form", 0.0)
        oyuncu.setdefault("formlar", [])
        oyuncu.setdefault("uceza", 0)
    for bilgi in durum["takimlar"].values():
        bilgi.setdefault("moral", moral.NORMAL_MORAL)
    sozlesme.eksikleri_tamamla(durum)
    if "maas_butcesi" not in next(iter(durum["takimlar"].values())):
        sozlesme.maas_butcelerini_guncelle(durum)
    durum.setdefault("ulusal", {})              # eski sezonun takviminde kupa günü yok; yeni sezonda kurulur
    durum["gecmis"].setdefault("ulusal", [])
    durum.setdefault("alt_lig_kadrolari", {})
    durum.setdefault("altyapi_adaylari", [])
    if durum.get("menajer"):
        scout.scout_bilgisi(durum)


def kaydet(durum, dosya):
    """Oyunu dosyaya kaydeder. Önce geçici dosyaya yazıp sonra yerine koyuyorum ki
    yazma yarıda kalırsa eski kayıt bozulmasın. Döndürür: (başarılı mı, mesaj)"""
    gecici = dosya + ".tmp"
    try:
        with open(gecici, "w", encoding="utf-8") as f:
            f.write(durumu_metne_cevir(durum))
        os.replace(gecici, dosya)
    except OSError:
        return False, "Dosya kaydedilemedi."
    return True, "Oyun '" + os.path.basename(dosya) + "' dosyasına kaydedildi."


def yukle(dosya):
    """Kayıtlı oyunu dosyadan yükler. Döndürür: (durum ya da None, mesaj)"""
    try:
        with open(dosya, encoding="utf-8") as f:
            metin = f.read()
    except FileNotFoundError:
        return None, "'" + dosya + "' bulunamadı."
    except (OSError, UnicodeDecodeError):
        return None, "Dosya okunamadı."
    return metinden_durum(metin)
