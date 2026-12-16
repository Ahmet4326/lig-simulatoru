# =============================================================================
# oyun/basarimlar.py
# Kariyer başarımları ve istatistik merkezi.
#   - Menajerin bütün maçları kaydedilir (menajer["maclar"]); seriler ve rekorlar buradan hesaplanır.
#   - Başarımlar her oyun gününden sonra kontrol edilir; açılan başarım gelen kutusuna düşer.
#   - Tüm zamanların rekorları: en golcüler, en çok şampiyon olan kulüpler, turnuva şampiyonları.
# =============================================================================

from oyun.ligler_veri import LIGLER, KUPALAR
from oyun.ulusal_kupa import ULUSAL_KUPALAR

DERBILER = [
    {"Galatasaray", "Fenerbahçe", "Beşiktaş", "Trabzonspor"}, {"Real Madrid", "Barcelona"},
    {"Real Madrid", "Atlético Madrid"}, {"Manchester United", "Manchester City"}, {"Liverpool", "Everton"},
    {"Liverpool", "Manchester United"}, {"Arsenal", "Tottenham Hotspur"}, {"Inter", "Milan"}, {"Roma", "Lazio"},
    {"Juventus", "Inter"}, {"Bayern München", "Borussia Dortmund"}, {"Benfica", "Sporting CP"},
    {"Porto", "Benfica"}, {"Ajax", "Feyenoord"}, {"Paris Saint-Germain", "Marseille"}, {"Celtic", "Rangers"},
    {"Sevilla", "Real Betis"},
]


def menajer(durum):
    return durum.get("menajer")


def maclar(durum):
    m = menajer(durum)
    return m.setdefault("maclar", []) if m else []


def mac_kaydet(durum, sonuc, takim):
    """Menajerin maçını kariyer kaydına ekler (kariyer.mac_sonrasi çağırır)."""
    taraf = "ev" if sonuc["ev"] == takim else "dep"
    rakip_taraf = "dep" if taraf == "ev" else "ev"
    attigi, yedigi = sonuc[taraf + "_gol"], sonuc[rakip_taraf + "_gol"]
    harf = "G" if attigi > yedigi else ("B" if attigi == yedigi else "M")
    if harf == "B" and sonuc.get("penaltilar"):
        harf = "G" if (sonuc["penaltilar"][0] > sonuc["penaltilar"][1]) == (taraf == "ev") else "M"
    maclar(durum).append({"tarih": sonuc.get("tarih", ""), "sezon": durum["sezon"], "takim": takim,
                          "rakip": sonuc[rakip_taraf], "attigi": attigi, "yedigi": yedigi, "sonuc": harf,
                          "yarisma": sonuc.get("etiket", "").split(" · ")[0], "tur": sonuc.get("tur", "lig")})


# ------------------------------------------------------------ seriler ve rekorlar

def en_uzun_seri(liste, kosul):
    en_uzun = simdiki = 0
    for kayit in liste:
        simdiki = simdiki + 1 if kosul(kayit) else 0
        en_uzun = max(en_uzun, simdiki)
    return en_uzun


def menajer_rekorlari(durum):
    """Menajerin kariyer rekorları. Döndürür: [(başlık, değer yazısı), ...]"""
    liste = maclar(durum)
    if not liste:
        return []
    galibiyet = sum(1 for m in liste if m["sonuc"] == "G")
    beraberlik = sum(1 for m in liste if m["sonuc"] == "B")
    attigi = sum(m["attigi"] for m in liste)
    yedigi = sum(m["yedigi"] for m in liste)
    en_farkli = max(liste, key=lambda m: (m["attigi"] - m["yedigi"], m["attigi"]))
    en_agir = min(liste, key=lambda m: (m["attigi"] - m["yedigi"], -m["yedigi"]))
    return [
        ("Maç", f"{len(liste)}  ({galibiyet}G {beraberlik}B {len(liste) - galibiyet - beraberlik}M)"),
        ("Galibiyet oranı", f"%{100 * galibiyet / len(liste):.0f}"),
        ("Atılan / yenen gol", f"{attigi} / {yedigi}"),
        ("En uzun yenilmezlik serisi", f"{en_uzun_seri(liste, lambda m: m['sonuc'] != 'M')} maç"),
        ("En uzun galibiyet serisi", f"{en_uzun_seri(liste, lambda m: m['sonuc'] == 'G')} maç"),
        ("Üst üste gol yemeden", f"{en_uzun_seri(liste, lambda m: m['yedigi'] == 0)} maç"),
        ("En farklı galibiyet", f"{en_farkli['takim']} {en_farkli['attigi']}-{en_farkli['yedigi']} {en_farkli['rakip']}"),
        ("En ağır yenilgi", f"{en_agir['takim']} {en_agir['attigi']}-{en_agir['yedigi']} {en_agir['rakip']}"),
        ("Kupa", str(len(menajer(durum).get("kupalar", [])))),
    ]


def tum_zamanlar_golculer(durum, ilk=20):
    """Simülasyon boyunca en çok gol atanlar (aktif + emekli oyuncular, lig + Avrupa)."""
    liste = []
    for o in durum["oyuncular"].values():
        k = o["kariyer"]
        gol = k["gol"] + o["s"]["gol"] + k["avrupa_gol"] + o["ks"]["gol"]
        mac = k["mac"] + o["s"]["mac"] + k["avrupa_mac"] + o["ks"]["mac"]
        if gol:
            liste.append({"Oyuncu": o["ad"], "Takım": o["takim"], "Durum": "Aktif", "Maç": mac, "Gol": gol,
                          "id": o["id"]})
    for e in durum.get("emekliler", []):
        if e.get("Gol"):
            liste.append({"Oyuncu": e["Oyuncu"], "Takım": e["Takım"], "Durum": "Emekli", "Maç": e["Maç"], "Gol": e["Gol"]})
    liste.sort(key=lambda s: (-s["Gol"], s["Maç"]))
    return liste[:ilk]


def kupa_sayilari(durum):
    """Kulüplerin simülasyonda kazandığı kupalar. Döndürür: [{"Kulüp", "Lig", "Avrupa", "Kupa", "Toplam"}, ...]"""
    sayac = {}

    def ekle(takim, tur):
        if takim:
            satir = sayac.setdefault(takim, {"Kulüp": takim, "Lig": 0, "Avrupa": 0, "Kupa": 0})
            satir[tur] += 1
    gecmis = durum.get("gecmis", {})
    for kayitlar in gecmis.get("ligler", {}).values():
        for k in kayitlar:
            ekle(k["sampiyon"], "Lig")
    for k in gecmis.get("avrupa", []):
        for kod in KUPALAR:
            ekle((k.get(kod) or {}).get("sampiyon"), "Avrupa")
    for k in gecmis.get("ulusal", []):
        for kod in ULUSAL_KUPALAR:
            ekle((k.get(kod) or {}).get("sampiyon"), "Kupa")
    satirlar = list(sayac.values())
    for s in satirlar:
        s["Toplam"] = s["Lig"] + s["Avrupa"] + s["Kupa"]
    satirlar.sort(key=lambda s: (-s["Toplam"], -s["Avrupa"], s["Kulüp"]))
    return satirlar


def turnuva_sampiyonlari(durum):
    return [{"Yıl": k["yil"], "Turnuva": k["ad"], "Şampiyon": k["sampiyon"], "Finalist": k["finalist"],
             "Gol kralı": f"{k['gol_krali']['ad']} ({k['gol_krali']['gol']})" if k.get("gol_krali") else "-"}
            for k in reversed(durum.get("gecmis", {}).get("turnuvalar", []))]


def zaman_cizelgesi(durum):
    """Menajerin kariyerindeki önemli olaylar (en yenisi üstte): [(zaman, simge, metin), ...]"""
    m = menajer(durum)
    if not m:
        return []
    olaylar = []
    for k in m.get("kariyer", []):
        sezon = f"{k['sezon']}-{str(k['sezon'] + 1)[2:]}"
        if k.get("sira"):
            olaylar.append((f"{k['sezon'] + 1}-06", "📊", f"{sezon}: {k['takim']} ligi {k['sira']}. bitirdi "
                                                         f"(hedef: {k.get('hedef', '-')})"))
        if k["sonuc"] == "Kovuldu":
            olaylar.append((f"{k['sezon'] + 1}-06", "✖", f"{k['takim']} görevine son verdi: {k.get('aciklama', '')}"))
        elif k["sonuc"] == "Ayrıldı":
            olaylar.append((f"{k['sezon'] + 1}-06", "→", f"{k['takim']} kulübünden ayrıldı ({k.get('aciklama', '')})"))
    for kupa in m.get("kupalar", []):
        yil = kupa.split(" ")[0]
        olaylar.append((f"20{yil[-2:]}-05" if "-" in yil else yil, "🏆", kupa))
    for anahtar, kayit in durum.get("basarimlar", {}).items():
        tanim = TANIMLAR.get(anahtar)
        if tanim:
            olaylar.append((kayit.get("tarih", ""), tanim[2], f"Başarım: {tanim[0]}"))
    olaylar.sort(key=lambda o: o[0], reverse=True)
    return olaylar


# ------------------------------------------------------------ başarımlar

def _kupa_var(durum, adlar):
    return any(any(ad in kupa for ad in adlar) for kupa in (menajer(durum) or {}).get("kupalar", []))


def _derbi_galibiyeti(durum):
    for m in maclar(durum):
        if m["sonuc"] == "G" and any({m["takim"], m["rakip"]} <= d for d in DERBILER):
            return True
    return False


def _cifte_kupa(durum):
    sezonlar = {}
    for kupa in (menajer(durum) or {}).get("kupalar", []):
        sezon = kupa.split(" ")[0]
        sezonlar.setdefault(sezon, set())
        if any(lig["ad"] in kupa for lig in LIGLER.values()):
            sezonlar[sezon].add("lig")
        if any(ad in kupa for ad in ULUSAL_KUPALAR.values()):
            sezonlar[sezon].add("kupa")
    return any(len(s) == 2 for s in sezonlar.values())


def _avrupa_ceyrek(durum):
    takim = (menajer(durum) or {}).get("takim")
    return any(kupa["ilerleme"].get(takim) in ("Çeyrek final", "Yarı final", "Final", "Finalist", "Şampiyon")
               for kupa in durum.get("kupalar", {}).values()) if takim else False


def _transfer(durum, tur, bedel):
    takim = (menajer(durum) or {}).get("takim")
    alan = "Eski kulüp" if tur == "satis" else "Yeni kulüp"
    return any(k[alan] == takim and k["Bedel"] >= bedel for k in durum.get("transferler", []))


def _altyapi(durum):
    takim = (menajer(durum) or {}).get("takim")
    if not takim:
        return False
    return sum(1 for i in durum["kadrolar"][takim] if durum["oyuncular"][i].get("altyapi")
               and durum["oyuncular"][i]["s"]["mac"] >= 10) >= 3


def _ayni_kulup(durum):
    seri = en_uzun = 0
    onceki = None
    for k in (menajer(durum) or {}).get("kariyer", []):
        seri = seri + 1 if k["takim"] == onceki and k["sonuc"] == "Devam" else (1 if k["sonuc"] == "Devam" else 0)
        onceki = k["takim"]
        en_uzun = max(en_uzun, seri)
    return en_uzun >= 3


def _turnuva_sampiyonu_oyuncu(durum):
    takim = (menajer(durum) or {}).get("takim")
    turnuvalar = durum.get("gecmis", {}).get("turnuvalar", [])
    if not takim or not turnuvalar:
        return False
    son = turnuvalar[-1]
    return any(durum["oyuncular"][i].get("uyruk") == son["sampiyon"] and
               i in durum.get("milli", {}).get("kadrolar", {}).get(son["sampiyon"], [])
               for i in durum["kadrolar"][takim])


# (ad, açıklama, simge, kontrol)
TANIMLAR = {
    "ilk_galibiyet": ("İlk galibiyet", "Menajer olarak ilk maçınızı kazanın.", "⚽",
                      lambda d: any(m["sonuc"] == "G" for m in maclar(d))),
    "derbi": ("Derbinin galibi", "Büyük bir derbiyi kazanın (ör. Galatasaray-Fenerbahçe, El Clásico).", "🔥",
              _derbi_galibiyeti),
    "farkli": ("Gol yağmuru", "Bir maçı 5 ya da daha fazla farkla kazanın.", "💥",
               lambda d: any(m["attigi"] - m["yedigi"] >= 5 for m in maclar(d))),
    "seri5": ("Seri başladı", "Üst üste 5 maç kazanın.", "📈",
              lambda d: en_uzun_seri(maclar(d), lambda m: m["sonuc"] == "G") >= 5),
    "yenilmez10": ("Yenilmez", "10 maç üst üste yenilmeyin.", "🛡",
                   lambda d: en_uzun_seri(maclar(d), lambda m: m["sonuc"] != "M") >= 10),
    "yenilmez20": ("Durdurulamaz", "20 maç üst üste yenilmeyin.", "🧱",
                   lambda d: en_uzun_seri(maclar(d), lambda m: m["sonuc"] != "M") >= 20),
    "kale5": ("Kilit savunma", "5 maç üst üste gol yemeyin.", "🔒",
              lambda d: en_uzun_seri(maclar(d), lambda m: m["yedigi"] == 0) >= 5),
    "mac100": ("Yüzüncü maç", "Kariyerinizde 100 maça çıkın.", "💯", lambda d: len(maclar(d)) >= 100),
    "mac300": ("Usta menajer", "Kariyerinizde 300 maça çıkın.", "🎖", lambda d: len(maclar(d)) >= 300),
    "lig": ("Şampiyon!", "Bir lig şampiyonluğu kazanın.", "🏆",
            lambda d: _kupa_var(d, [lig["ad"] + " şampiyonluğu" for lig in LIGLER.values()])),
    "ulusal": ("Kupa kaldıran", "Bir ulusal kupa kazanın (Türkiye Kupası, FA Cup...).", "🥇",
               lambda d: _kupa_var(d, list(ULUSAL_KUPALAR.values()))),
    "cifte": ("Çifte kupa", "Aynı sezonda hem ligi hem ulusal kupayı kazanın.", "👑", _cifte_kupa),
    "avrupa": ("Avrupa fatihi", "Bir Avrupa kupası kazanın.", "🌍",
               lambda d: _kupa_var(d, [k["ad"] for k in KUPALAR.values()])),
    "sl": ("Kulağı büyük kupa", "Şampiyonlar Ligi'ni kazanın.", "⭐", lambda d: _kupa_var(d, ["Şampiyonlar Ligi"])),
    "ceyrek": ("Avrupa'da iz", "Bir Avrupa kupasında çeyrek finale yükselin.", "🚀", _avrupa_ceyrek),
    "satis30": ("İyi pazarlıkçı", "Bir oyuncuyu 30 M€ ya da daha fazlasına satın.", "💰",
                lambda d: _transfer(d, "satis", 30)),
    "alis40": ("Rekor transfer", "40 M€ ya da daha pahalı bir oyuncu alın.", "✍", lambda d: _transfer(d, "alis", 40)),
    "altyapi": ("Altyapı ürünü", "Altyapıdan gelen 3 oyuncu aynı sezonda 10+ maç oynasın.", "🌱", _altyapi),
    "sadakat": ("Kulüp efsanesi", "Aynı kulüpte 3 sezon üst üste görevde kalın.", "🏛", _ayni_kulup),
    "scout": ("Her yerde gözümüz var", "Scout ağınızı en yüksek seviyeye (5) çıkarın.", "🔭",
              lambda d: d.get("scout", {}).get("seviye", 0) >= 5),
    "dunya": ("Dünya şampiyonu oyuncum", "Kadronuzda Dünya Kupası ya da Avrupa Şampiyonası kazanmış bir oyuncu olsun.",
              "🌐", _turnuva_sampiyonu_oyuncu),
    "kovulma": ("Zor günler", "Bir kez kovulun. Her büyük menajerin başına geldi.", "🌧",
                lambda d: any(k["sonuc"] == "Kovuldu" for k in (menajer(d) or {}).get("kariyer", []))),
}


def kontrol_et(durum):
    """Yeni açılan başarımları bulur, kaydeder ve gelen kutusuna yazar. Döndürür: açılanların listesi"""
    if not menajer(durum):
        return []
    from oyun.kariyer import haber_ekle
    acilanlar = durum.setdefault("basarimlar", {})
    yeniler = []
    for anahtar, (ad, aciklama, simge, kontrol) in TANIMLAR.items():
        if anahtar in acilanlar:
            continue
        try:
            sonuc = kontrol(durum)
        except (KeyError, IndexError, TypeError):
            sonuc = False
        if sonuc:
            acilanlar[anahtar] = {"tarih": durum.get("bugun", ""), "sezon": durum["sezon"]}
            yeniler.append(anahtar)
            haber_ekle(durum, f"Başarım açıldı: {ad} {simge}", f"{aciklama}\n\nİstatistik Merkezi > Başarımlar "
                                                                f"sayfasından bütün başarımları görebilirsiniz.", "odul")
    return yeniler
