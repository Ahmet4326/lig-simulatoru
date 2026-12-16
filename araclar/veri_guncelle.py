# =============================================================================
# araclar/veri_guncelle.py
# Gerçek kadroları ve kulüp logolarını internetten indirip veri/ klasörüne yazar.
#
#   python -m araclar.veri_guncelle            -> kadrolar + logolar
#   python -m araclar.veri_guncelle --kadro    -> sadece kadrolar
#   python -m araclar.veri_guncelle --logo     -> sadece logolar
#
# Kaynaklar:
#   - Kadrolar: İngilizce Wikipedia'daki kulüp makalelerinin "First-team squad"
#     bölümü ({{Fs player|no=|nat=|pos=|name=}} şablonları)
#   - Yaşlar  : Wikidata (doğum tarihi, P569)
#   - Logolar : kulüp makalesinin bilgi kutusundaki resim
#   - Reyting : açık bir kaynakta yok. Tanınmış oyuncular elle (YILDIZ_REYTINGLERI),
#               diğerleri kulübün gücü, yaş ve forma numarasına göre tahmin edilir.
# Süper Lig kulüplerinin reytingleri elle girildiği için veri/kadrolar.csv'den korunur;
# sadece uyruk ve forma numarası Wikipedia'dan eklenir.
# İndirilenler araclar/onbellek/ klasörüne kaydedilir; tekrar çalıştırınca internete
# yeniden gitmez (silerseniz yeniden indirilir).
# =============================================================================

import csv
import datetime
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from araclar.wiki_basliklari import WIKI_BASLIKLARI, ULKE_KODLARI, YILDIZ_REYTINGLERI  # noqa: E402
from oyun.istatistik import aramaya_hazirla, logo_dosya_adi  # noqa: E402
from oyun.ligler_veri import LIGLER, DIGER_KULUPLER  # noqa: E402
from oyun.veriler import BASLANGIC_SEZONU, KADRO_EN_FAZLA  # noqa: E402

VERI = os.path.join(KOK, "veri")
ONBELLEK = os.path.join(KOK, "araclar", "onbellek")
KADRO_DOSYASI = os.path.join(VERI, "kadrolar.csv")
LOGO_KLASORU = os.path.join(VERI, "logolar")
BASLIKLAR = {"User-Agent": "LigSimulatoru/2.0 (egitim amacli futbol simulasyonu; github.com/Ahmet4326/lig-simulatoru)"}
MEVKI = {"GK": "KL", "DF": "DF", "MF": "OS", "FW": "FV"}
SEZON_BASI = datetime.date(BASLANGIC_SEZONU, 8, 1)


# ------------------------------------------------------------ internet

def indir(url, ikili=False, deneme=8):
    """URL'yi indirir; bağlantı koparsa birkaç kez tekrar dener."""
    for i in range(deneme):
        try:
            istek = urllib.request.Request(url, headers=BASLIKLAR)
            with urllib.request.urlopen(istek, timeout=25) as yanit:
                veri = yanit.read()
                return veri if ikili else json.loads(veri)
        except urllib.error.HTTPError as hata:
            if hata.code in (404, 400):
                return None
            time.sleep(2 + i * 2)
        except (OSError, ValueError):
            time.sleep(2 + i * 2)
    return None


def wiki_api(parametreler, site="en.wikipedia.org"):
    parametreler = dict(parametreler, format="json", formatversion=2)
    return indir(f"https://{site}/w/api.php?" + urllib.parse.urlencode(parametreler))


def onbellekten(ad, uret):
    """Sonucu araclar/onbellek/ad.json dosyasında saklar; varsa oradan okur."""
    os.makedirs(ONBELLEK, exist_ok=True)
    yol = os.path.join(ONBELLEK, re.sub(r"[^\w.-]+", "_", ad) + ".json")
    if os.path.exists(yol):
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    sonuc = uret()
    if sonuc is not None:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(sonuc, f, ensure_ascii=False)
    return sonuc


# ------------------------------------------------------------ Wikipedia

def sayfa_metni(baslik):
    """Makalenin wikitext'i (yönlendirmeler takip edilir). Döndürür: (gerçek başlık, metin) ya da None"""
    cevap = wiki_api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                      "titles": baslik, "redirects": 1})
    if not cevap:
        return None
    sayfa = cevap["query"]["pages"][0]
    if sayfa.get("missing") or "revisions" not in sayfa:
        return None
    return sayfa["title"], sayfa["revisions"][0]["slots"]["main"]["content"]


def kulup_makalesi(takim):
    """Kulübün Wikipedia makalesi. Önce elle verilen başlık, olmazsa arama."""
    adaylar = []
    if takim in WIKI_BASLIKLARI:
        adaylar.append(WIKI_BASLIKLARI[takim])
    adaylar += [takim, takim + " FC", takim + " F.C."]
    arama = wiki_api({"action": "query", "list": "search", "srsearch": f"{takim} football club", "srlimit": 3})
    if arama and "query" in arama:          # hata yanıtı (ör. istek sınırı) gelirse arama atlanır
        adaylar += [s["title"] for s in arama["query"]["search"]]
    for baslik in adaylar:
        sonuc = sayfa_metni(baslik)
        # "Infobox football club season" sezon makalesidir, kulüp makalesi değil
        if sonuc and re.search(r"\{\{\s*(Infobox (football|soccer) club|Football club infobox)\s*(\||\n)",
                               sonuc[1], re.I):
            return sonuc
    return None


OYUNCU_SABLONU = re.compile(r"\{\{\s*(?:Fs|Football squad) player\s*\|(.*?)\}\}(?=\s*(?:\n|\{\{|<|$))", re.I | re.S)
KADRO_BASLIGI = re.compile(r"^==+\s*(First[- ]team squad|Current squad|First team squad|Squad|Players|"
                           r"Current first[- ]team squad|First team)\s*==+\s*$", re.I | re.M)


def baglanti_coz(metin):
    """'[[Ben White (footballer)|Ben White]]' -> (görünen ad, makale başlığı)"""
    metin = re.sub(r"\{\{\s*sortname\s*\|([^|}]*)\|([^|}]*)[^}]*\}\}", r"\1 \2", metin, flags=re.I)
    eslesme = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", metin)
    if eslesme:
        return (eslesme.group(2) or eslesme.group(1)).strip(), eslesme.group(1).strip()
    return re.sub(r"\{\{.*?\}\}|<.*?>|'''?", "", metin).strip(), None


def sablon_alanlari(govde):
    """'no=1|nat=ESP|pos=GK|name=[[A|B]]' -> sözlük (köşeli parantez içindeki | işaretlerini bölmeden)"""
    alanlar = {}
    parcalar, derinlik, parca = [], 0, ""
    for harf in govde:
        if harf in "[{":
            derinlik += 1
        elif harf in "]}":
            derinlik -= 1
        if harf == "|" and derinlik == 0:
            parcalar.append(parca)
            parca = ""
        else:
            parca += harf
    parcalar.append(parca)
    for parca in parcalar:
        if "=" in parca:
            anahtar, deger = parca.split("=", 1)
            alanlar[anahtar.strip().lower()] = deger.strip()
    return alanlar


def kadroyu_ayikla(metin):
    """Makaledeki ilk takım kadrosunu (kiralık oyuncular hariç) okur.
    Döndürür: [{"ad", "baslik", "no", "ulke_kodu", "mevki"}, ...]"""
    baslik = KADRO_BASLIGI.search(metin)
    bas = baslik.end() if baslik else 0
    # Şablon adı bazı sayfalarda küçük harfle yazılıyor ({{fs start}})
    blok_bas = re.search(r"\{\{\s*Fs start", metin[bas:], re.I)
    blok_bas = bas + blok_bas.start() if blok_bas else bas
    blok_son = re.search(r"\{\{\s*Fs end", metin[blok_bas:], re.I)
    blok = metin[blok_bas: blok_bas + blok_son.start()] if blok_son else metin[blok_bas:blok_bas + 20000]
    oyuncular = []
    for eslesme in OYUNCU_SABLONU.finditer(blok):
        alanlar = sablon_alanlari(eslesme.group(1))
        mevki = MEVKI.get(alanlar.get("pos", "").upper()[:2])
        if not mevki or not alanlar.get("name"):
            continue
        ad, makale = baglanti_coz(alanlar["name"])
        if not ad:
            continue
        no = re.sub(r"\D", "", alanlar.get("no", ""))
        oyuncular.append({"ad": ad, "baslik": makale, "no": int(no) if no else None,
                          "ulke_kodu": alanlar.get("nat", "").upper()[:3], "mevki": mevki})
    return oyuncular


def logo_dosyasi_adi(metin):
    """Bilgi kutusundaki logo dosyasının adı ('Arsenal FC.svg')."""
    eslesme = re.search(r"^\s*\|\s*(?:image|logo|crest)\s*=\s*(?:\[\[(?:File|Image):)?([^|\]\n<]+\.(?:svg|png|jpg|jpeg|gif))",
                        metin, re.I | re.M)
    return eslesme.group(1).strip() if eslesme else None


# ------------------------------------------------------------ Wikidata (yaşlar)

def dogum_tarihleri(basliklar):
    """{makale başlığı: doğum tarihi (date)} - Wikidata'dan 50'şer 50'şer."""
    sonuc = {}
    basliklar = sorted({b for b in basliklar if b})
    for i in range(0, len(basliklar), 50):
        grup = basliklar[i:i + 50]
        cevap = onbellekten("wikidata_" + hashlib.md5("|".join(grup).encode()).hexdigest(),
                            lambda grup=grup: wiki_api({"action": "wbgetentities", "sites": "enwiki",
                                                        "titles": "|".join(grup), "props": "claims|sitelinks",
                                                        "sitefilter": "enwiki"}, site="www.wikidata.org"))
        if not cevap:
            continue
        for varlik in cevap.get("entities", {}).values():
            baslik = varlik.get("sitelinks", {}).get("enwiki", {}).get("title")
            iddia = varlik.get("claims", {}).get("P569")
            if not baslik or not iddia:
                continue
            try:
                zaman = iddia[0]["mainsnak"]["datavalue"]["value"]["time"]      # "+1999-04-12T00:00:00Z"
                sonuc[baslik] = datetime.date(int(zaman[1:5]), max(1, int(zaman[6:8])), max(1, int(zaman[9:11])))
            except (KeyError, ValueError, IndexError):
                pass
        print(f"  Wikidata: {min(i + 50, len(basliklar))}/{len(basliklar)}", flush=True)
    return sonuc


def yas_hesapla(dogum):
    return SEZON_BASI.year - dogum.year - ((SEZON_BASI.month, SEZON_BASI.day) < (dogum.month, dogum.day))


# ------------------------------------------------------------ reyting tahmini

def sabit_sans(metin, en_az, en_cok):
    """Aynı isim için hep aynı 'rastgele' sayı (program her çalıştığında aynı reyting çıksın)."""
    sayi = int(hashlib.md5(metin.encode("utf-8")).hexdigest()[:8], 16) / 0xFFFFFFFF
    return en_az + (en_cok - en_az) * sayi


YILDIZLAR = {aramaya_hazirla(ad.strip()): reyting for ad, reyting in YILDIZ_REYTINGLERI.items()}


def ham_reyting(oyuncu, kulup_gucu):
    """Forma numarası ve yaşa göre kulübün gücü etrafında tahmini reyting."""
    no = oyuncu["no"] or 40
    if no <= 11:
        fark = 1.0
    elif no <= 25:
        fark = -2.0
    elif no <= 35:
        fark = -5.0
    else:
        fark = -8.0
    yas = oyuncu["yas"]
    if yas <= 18:
        fark -= 8
    elif yas <= 20:
        fark -= 5
    elif yas <= 22:
        fark -= 2
    elif yas >= 34:
        fark -= 3
    elif yas >= 32:
        fark -= 1
    if oyuncu["mevki"] == "KL" and no not in (1, 13, 25, 31, 99):
        fark -= 3          # yedek kaleciler genelde daha zayıf
    return kulup_gucu + fark + sabit_sans(oyuncu["ad"], -1.5, 1.5)


# Oyunun reyting ölçeği FIFA'nınkinden birkaç puan yukarıda (Süper Lig kadroları da bu ölçekte);
# elle verilen yıldız reytingleri FIFA ölçeğinde olduğu için bu kadar eklenir.
YILDIZ_OLCEK_FARKI = 3
ORTA_OYUNCU_FARKI = -4      # yıldız olmayan bir as oyuncu kulübün gücünün bu kadar altında başlar


def reytingleri_ver(oyuncular, kulup_gucu):
    """Kadronun reytinglerini verir. Tanınmış oyuncular elle verilen reytingi alır,
    diğerleri kulübün gücü, forma numarası ve yaşa göre tahmin edilir."""
    for oyuncu in oyuncular:
        yildiz = YILDIZLAR.get(aramaya_hazirla(oyuncu["ad"]))
        if yildiz is not None:
            oyuncu["guc"] = int(min(95, yildiz + YILDIZ_OLCEK_FARKI))
        else:
            tahmin = ham_reyting(oyuncu, kulup_gucu + ORTA_OYUNCU_FARKI)
            oyuncu["guc"] = int(round(max(45, min(91, tahmin))))


# ------------------------------------------------------------ ana işler

def butun_kulupler():
    """[(oyundaki ad, ülke, nominal güç)] - ligler, alt ligler ve diğer Avrupa kulüpleri."""
    kulupler = []
    for kod, lig in LIGLER.items():
        for ad, guc, r1, r2 in lig["takimlar"] + lig["alt_lig"]:
            kulupler.append((ad, lig["ulke"], guc, kod))
    for ad, ulke, havuz, guc, r1, r2 in DIGER_KULUPLER:
        kulupler.append((ad, ulke, guc, None))
    return kulupler


def kulup_verisi(takim):
    """Kulübün makale başlığı, kadrosu ve logo dosyası (önbellekli)."""
    def uret():
        makale = kulup_makalesi(takim)
        if makale is None:
            return {"baslik": None, "kadro": [], "logo": None}
        baslik, metin = makale
        return {"baslik": baslik, "kadro": kadroyu_ayikla(metin), "logo": logo_dosyasi_adi(metin)}
    return onbellekten("kulup_" + takim, uret)


def mevcut_super_lig():
    """Elle hazırlanmış Süper Lig kadroları (reytingleri korunur)."""
    satirlar = {}
    if os.path.exists(KADRO_DOSYASI):
        with open(KADRO_DOSYASI, encoding="utf-8-sig", newline="") as f:
            for satir in csv.DictReader(f):
                if satir.get("kaynak", "elle") == "elle":
                    satirlar.setdefault(satir["takim"], []).append(satir)
    return satirlar


def kadrolari_guncelle():
    kulupler = butun_kulupler()
    super_lig = {ad for ad, guc, r1, r2 in LIGLER["TR"]["takimlar"]}
    elle = mevcut_super_lig()
    veriler = {}
    for i, (takim, ulke, guc, kod) in enumerate(kulupler, start=1):
        veriler[takim] = kulup_verisi(takim)
        print(f"[{i}/{len(kulupler)}] {takim}: {len(veriler[takim]['kadro'])} oyuncu "
              f"({veriler[takim]['baslik'] or 'BULUNAMADI'})", flush=True)

    print("Yaşlar Wikidata'dan alınıyor...", flush=True)
    dogumlar = dogum_tarihleri(o["baslik"] for v in veriler.values() for o in v["kadro"])

    satirlar = []
    rapor = {"wikipedia": 0, "elle": 0, "bos": []}
    for takim, ulke, guc, kod in kulupler:
        wiki = veriler[takim]["kadro"]
        if takim in super_lig and takim in elle:
            # Elle girilmiş reytingler korunur; uyruk ve numara Wikipedia'dan eşleştirilir
            wiki_ad = {aramaya_hazirla(o["ad"]): o for o in wiki}
            for satir in elle[takim]:
                eslesen = wiki_ad.get(aramaya_hazirla(satir["ad"]))
                uyruk = satir.get("uyruk") or (ULKE_KODLARI.get(eslesen["ulke_kodu"], "") if eslesen else "")
                no = satir.get("no") or (eslesen["no"] if eslesen and eslesen["no"] else "")
                satirlar.append({"takim": takim, "ad": satir["ad"], "mevki": satir["mevki"], "guc": satir["guc"],
                                 "yas": satir["yas"], "uyruk": uyruk, "no": no, "kaynak": "elle"})
                rapor["elle"] += 1
            continue
        if len(wiki) < 11:
            rapor["bos"].append(takim)
            continue
        # Aynı oyuncu iki kez yazılmış olabilir (ör. kaptan notu); ilkini al
        gorulen, kadro = set(), []
        for oyuncu in wiki:
            anahtar = aramaya_hazirla(oyuncu["ad"])
            if anahtar not in gorulen:
                gorulen.add(anahtar)
                kadro.append(dict(oyuncu))
        for oyuncu in kadro:
            dogum = dogumlar.get(oyuncu["baslik"]) if oyuncu["baslik"] else None
            oyuncu["yas"] = yas_hesapla(dogum) if dogum else int(sabit_sans(oyuncu["ad"] + "yas", 20, 30))
            oyuncu["yas"] = max(16, min(40, oyuncu["yas"]))
        reytingleri_ver(kadro, guc)
        kadro.sort(key=lambda o: -o["guc"])
        for oyuncu in kadro[:KADRO_EN_FAZLA]:
            satirlar.append({"takim": takim, "ad": oyuncu["ad"], "mevki": oyuncu["mevki"], "guc": oyuncu["guc"],
                             "yas": oyuncu["yas"], "uyruk": ULKE_KODLARI.get(oyuncu["ulke_kodu"], ""),
                             "no": oyuncu["no"] or "", "kaynak": "wikipedia"})
            rapor["wikipedia"] += 1

    with open(KADRO_DOSYASI, "w", encoding="utf-8", newline="") as f:
        yazici = csv.DictWriter(f, fieldnames=["takim", "ad", "mevki", "guc", "yas", "uyruk", "no", "kaynak"])
        yazici.writeheader()
        yazici.writerows(satirlar)
    print(f"\nkadrolar.csv yazıldı: {len(satirlar)} oyuncu ({rapor['elle']} elle, {rapor['wikipedia']} Wikipedia)")
    if rapor["bos"]:
        print("Kadrosu bulunamayan kulüpler (oyunda üretilmiş kadro kullanılır):", ", ".join(rapor["bos"]))


def logolari_guncelle():
    from PIL import Image
    os.makedirs(LOGO_KLASORU, exist_ok=True)
    eksik = []
    kulupler = butun_kulupler()
    for i, (takim, ulke, guc, kod) in enumerate(kulupler, start=1):
        hedef = os.path.join(LOGO_KLASORU, logo_dosya_adi(takim))
        if os.path.exists(hedef):
            continue
        dosya = kulup_verisi(takim)["logo"]
        if not dosya:
            eksik.append(takim)
            continue
        veri = indir("https://en.wikipedia.org/wiki/Special:FilePath/" + urllib.parse.quote(dosya) + "?width=160",
                     ikili=True)
        if not veri:
            eksik.append(takim)
            continue
        try:
            resim = Image.open(io.BytesIO(veri)).convert("RGBA")
            resim.thumbnail((128, 128), Image.LANCZOS)
            resim.save(hedef, optimize=True)
            print(f"[{i}/{len(kulupler)}] logo: {takim}", flush=True)
        except OSError:
            eksik.append(takim)
        time.sleep(0.2)
    if eksik:
        print("Logosu indirilemeyen kulüpler (renkli rozet kullanılır):", ", ".join(eksik))


def stadyum_bilgisi(metin):
    """Bilgi kutusundaki stadyum adı ve kapasitesi. Döndürür: (ad, kapasite) ya da (None, None)"""
    ad = kapasite = None
    eslesme = re.search(r"^\s*\|\s*(?:ground|stadium)\s*=\s*(.+)$", metin, re.I | re.M)
    if eslesme:
        ham = re.sub(r"<ref.*?(</ref>|/>)|<br\s*/?>.*|\{\{.*?\}\}", "", eslesme.group(1))
        ad, _ = baglanti_coz(ham)
        ad = re.sub(r"\s+", " ", ad.replace("''", "")).strip(" ,;") or None
    eslesme = re.search(r"^\s*\|\s*capacity\s*=\s*([^\n]+)$", metin, re.I | re.M)
    if eslesme:
        sayi = re.search(r"\d{1,3}(?:[,.\s]\d{3})+|\d{4,6}", eslesme.group(1))
        if sayi:
            kapasite = int(re.sub(r"\D", "", sayi.group(0)))
    return ad, kapasite


def stadyumlari_guncelle():
    """Kulüplerin stadyum adlarını ve kapasitelerini veri/stadyumlar.csv dosyasına yazar."""
    satirlar = []
    kulupler = butun_kulupler()
    for i, (takim, ulke, guc, kod) in enumerate(kulupler, start=1):
        def uret(takim=takim):
            makale = kulup_makalesi(takim)
            if makale is None:
                return {"stadyum": None, "kapasite": None}
            ad, kapasite = stadyum_bilgisi(makale[1])
            return {"stadyum": ad, "kapasite": kapasite}
        bilgi = onbellekten("stadyum_" + takim, uret)
        print(f"[{i}/{len(kulupler)}] {takim}: {bilgi['stadyum']} ({bilgi['kapasite']})", flush=True)
        if bilgi["stadyum"]:
            satirlar.append({"takim": takim, "stadyum": bilgi["stadyum"], "kapasite": bilgi["kapasite"] or ""})
    with open(os.path.join(VERI, "stadyumlar.csv"), "w", encoding="utf-8", newline="") as f:
        yazici = csv.DictWriter(f, fieldnames=["takim", "stadyum", "kapasite"])
        yazici.writeheader()
        yazici.writerows(satirlar)
    print(f"stadyumlar.csv yazıldı: {len(satirlar)} kulüp")


if __name__ == "__main__":
    if "--stadyum" in sys.argv:
        stadyumlari_guncelle()
        sys.exit()
    if "--logo" not in sys.argv:
        kadrolari_guncelle()
    if "--kadro" not in sys.argv:
        logolari_guncelle()
