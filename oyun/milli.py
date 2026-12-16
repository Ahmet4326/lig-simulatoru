# =============================================================================
# oyun/milli.py
# Milli takımlar ve turnuvalar.
#
#   - Milli takım kadroları oyuncuların uyruğuna göre kurulur: her ülkenin en iyi
#     23 oyuncusu (3 kaleci, 8 defans, 8 orta saha, 4 forvet) çağrılır.
#   - Her milli takımın bir ELO puanı var (dünya sıralaması). Kazanınca artar.
#   - Milli maç aralarında (Eylül, Ekim, Kasım, Mart) hazırlık maçları oynanır.
#     Oyuncular milli takımda sakatlanabilir.
#   - 4 yılda bir Dünya Kupası (32 takım) ve Avrupa Şampiyonası (24 takım) yapılır:
#     dörderli gruplar, sonra son 16'dan itibaren tek maç eleme (uzatma, penaltı).
# Milli maçlar normal maç motoruyla oynanır; motor için geçici bir "durum" görünümü kurulur.
# =============================================================================

import random

from oyun.lig import sakatliklari_isle
from oyun.mac_motoru import mac_oyna, uzatmayi_oyna, penaltilari_at, kazanan_taraf
from oyun.oyuncu import ilk_onbir_sec

KADRO_DAGILIMI = {"KL": 3, "DF": 8, "OS": 8, "FV": 4}
DIZILIS = (4, 3, 3)
AVRUPA = {"İngiltere", "İskoçya", "Galler", "Kuzey İrlanda", "İrlanda", "İspanya", "Fransa", "Almanya", "İtalya",
          "Portekiz", "Hollanda", "Belçika", "İsviçre", "Avusturya", "Danimarka", "Norveç", "İsveç", "Finlandiya",
          "İzlanda", "Polonya", "Çekya", "Slovakya", "Macaristan", "Romanya", "Bulgaristan", "Yunanistan", "Kıbrıs",
          "Türkiye", "Hırvatistan", "Sırbistan", "Slovenya", "Bosna-Hersek", "Karadağ", "Kuzey Makedonya",
          "Arnavutluk", "Kosova", "Ukrayna", "Gürcistan", "Ermenistan", "Azerbaycan", "Kazakistan", "Moldova",
          "Litvanya", "Letonya", "Estonya", "İsrail", "Lüksemburg", "Malta", "Faroe Adaları"}
# Bazı ülkelerin forma renkleri (diğerleri isminden türetilir)
RENKLER = {
    "Türkiye": ("#e30a17", "#ffffff"), "Almanya": ("#ffffff", "#111111"), "Fransa": ("#1f3a93", "#ffffff"),
    "İspanya": ("#c60b1e", "#ffc400"), "İngiltere": ("#ffffff", "#1d2f6f"), "İtalya": ("#1f5fbf", "#ffffff"),
    "Portekiz": ("#a50021", "#006233"), "Hollanda": ("#ff7f00", "#ffffff"), "Belçika": ("#c8102e", "#111111"),
    "Brezilya": ("#ffdf00", "#009c3b"), "Arjantin": ("#75aadb", "#ffffff"), "Hırvatistan": ("#e30a17", "#ffffff"),
    "Uruguay": ("#5cbfeb", "#111111"), "Danimarka": ("#c60c30", "#ffffff"), "İsviçre": ("#d52b1e", "#ffffff"),
    "Polonya": ("#ffffff", "#dc143c"), "Sırbistan": ("#c6363c", "#0c4076"), "Norveç": ("#ba0c2f", "#00205b"),
    "İsveç": ("#fecc00", "#006aa7"), "Fas": ("#c1272d", "#006233"), "Senegal": ("#ffffff", "#00853f"),
    "Japonya": ("#0b2a6b", "#ffffff"), "Güney Kore": ("#c60c30", "#003478"), "ABD": ("#ffffff", "#0a3161"),
    "Meksika": ("#006847", "#ce1126"), "Kolombiya": ("#fcd116", "#003893"), "Avusturya": ("#ed2939", "#ffffff"),
    "Ukrayna": ("#ffd500", "#005bbb"), "İskoçya": ("#0e2a63", "#ffffff"), "Galler": ("#c8102e", "#00b140"),
    "Nijerya": ("#008751", "#ffffff"), "Gana": ("#ffffff", "#006b3f"), "Kamerun": ("#007a5e", "#ce1126"),
    "Mısır": ("#ce1126", "#ffffff"), "Cezayir": ("#ffffff", "#006233"), "Fildişi Sahili": ("#f77f00", "#009e60"),
    "Yunanistan": ("#0d5eaf", "#ffffff"), "Çekya": ("#d7141a", "#11457e"), "Macaristan": ("#ce2939", "#477050"),
}
TURNUVALAR = {"dk": "Dünya Kupası", "avrupa": "Avrupa Şampiyonası"}


def renk(ulke):
    if ulke in RENKLER:
        return RENKLER[ulke]
    tohum = sum(map(ord, ulke))
    palet = ("#c62828", "#1565c0", "#2e7d32", "#f9a825", "#6a1b9a", "#ef6c00", "#00838f", "#ffffff", "#111111")
    return palet[tohum % len(palet)], palet[(tohum // 7 + 3) % len(palet)]


# ------------------------------------------------------------ kadrolar ve sıralama

def kadrolari_kur(durum):
    """Her ülkenin en iyi 23 oyuncusunu seçer. Yeterli oyuncusu olmayan ülkenin milli takımı olmaz.
    Döndürür: {ülke: [oyuncu kimlikleri]}"""
    ulkeler = {}
    for o in durum["oyuncular"].values():
        if o.get("uyruk"):
            ulkeler.setdefault(o["uyruk"], []).append(o)
    kadrolar = {}
    for ulke, oyuncular in ulkeler.items():
        secilen = []
        for mevki, sayi in KADRO_DAGILIMI.items():
            mevkidekiler = sorted((o for o in oyuncular if o["mevki"] == mevki), key=lambda o: -o["guc"])
            secilen += mevkidekiler[:sayi]
        if len(secilen) >= 18 and sum(1 for o in secilen if o["mevki"] == "KL") >= 2:
            kadrolar[ulke] = [o["id"] for o in secilen]
    return kadrolar


def takim_gucu(durum, kadro):
    onbir = ilk_onbir_sec([durum["oyuncular"][i] for i in kadro if not durum["oyuncular"][i].get("sakat")] or
                          [durum["oyuncular"][i] for i in kadro], DIZILIS)
    return round(sum(o["guc"] for o in onbir) / len(onbir), 1)


def milli_bilgisi(durum):
    """durum["milli"]: {"kadrolar", "elo", "guc", "maclar"} (ilk kez çağrılınca kurulur)."""
    if "milli" not in durum:
        durum["milli"] = {"kadrolar": {}, "elo": {}, "guc": {}, "maclar": []}
        kadrolari_guncelle(durum)
    return durum["milli"]


def kadrolari_guncelle(durum):
    milli = durum.setdefault("milli", {"kadrolar": {}, "elo": {}, "guc": {}, "maclar": []})
    milli["kadrolar"] = kadrolari_kur(durum)
    for ulke, kadro in milli["kadrolar"].items():
        milli["guc"][ulke] = takim_gucu(durum, kadro)
        if ulke not in milli["elo"]:
            milli["elo"][ulke] = round(1500 + (milli["guc"][ulke] - 70) * 28)
    return milli


def siralama(durum):
    """Dünya sıralaması: [(ülke, ELO, güç), ...] ELO'ya göre."""
    milli = milli_bilgisi(durum)
    return sorted(((u, milli["elo"][u], milli["guc"][u]) for u in milli["kadrolar"]), key=lambda k: -k[1])


def elo_guncelle(milli, a, b, a_gol, b_gol):
    beklenen = 1 / (1 + 10 ** ((milli["elo"][b] - milli["elo"][a]) / 400))
    sonuc = 1 if a_gol > b_gol else (0.5 if a_gol == b_gol else 0)
    k = 30 * (1 + min(3, abs(a_gol - b_gol)) * 0.25)
    milli["elo"][a] = round(milli["elo"][a] + k * (sonuc - beklenen))
    milli["elo"][b] = round(milli["elo"][b] - k * (sonuc - beklenen))


# ------------------------------------------------------------ maç

def gorunum(durum, a, b):
    """Maç motoru için geçici durum: iki milli takımın kadrosu ve gücü."""
    milli = durum["milli"]
    return {"oyuncular": durum["oyuncular"], "kadrolar": {a: milli["kadrolar"][a], b: milli["kadrolar"][b]},
            "dizilisler": {a: DIZILIS, b: DIZILIS}, "hocalar": {}, "taktik": {}, "menajer": None,
            "takimlar": {a: {"guc": milli["guc"][a], "moral": 60}, b: {"guc": milli["guc"][b], "moral": 60}}}


def mac(durum, a, b, eleme=False, etiket="Hazırlık maçı", tarih=""):
    """İki milli takım arasında maç. eleme=True ise beraberlikte uzatma ve penaltı.
    Döndürür: kısa maç kaydı"""
    gecici = gorunum(durum, a, b)
    sonuc = mac_oyna(gecici, a, b, tarafsiz=True, ceza_anahtari="mceza")
    if eleme and sonuc["ev_gol"] == sonuc["dep_gol"]:
        uzatmayi_oyna(gecici, sonuc)
        if sonuc["ev_gol"] == sonuc["dep_gol"]:
            penaltilari_at(sonuc)
    sakatliklari_isle(durum, sonuc)
    for dakika, takim, golcu_id, golcu, asist_id, asist in sonuc["goller"]:
        if golcu_id in durum["oyuncular"]:
            durum["oyuncular"][golcu_id].setdefault("milli", {"mac": 0, "gol": 0})["gol"] += 1
    for taraf in ("ev", "dep"):
        for oyuncu_id in sonuc["ilk11"][taraf]:
            if oyuncu_id in durum["oyuncular"]:
                durum["oyuncular"][oyuncu_id].setdefault("milli", {"mac": 0, "gol": 0})["mac"] += 1
    elo_guncelle(durum["milli"], a, b, sonuc["ev_gol"], sonuc["dep_gol"])
    kayit = {"ev": a, "dep": b, "ev_gol": sonuc["ev_gol"], "dep_gol": sonuc["dep_gol"], "etiket": etiket,
             "tarih": tarih, "uzatma": bool(sonuc.get("uzatma")), "penaltilar": sonuc.get("penaltilar"),
             "kazanan": sonuc[kazanan_taraf(sonuc)] if kazanan_taraf(sonuc) else None,
             "goller": [[g[0], g[1], g[3]] for g in sonuc["goller"]],
             "sakatliklar": [[s[1], s[3], s[4]] for s in sonuc.get("sakatliklar", [])]}
    return kayit


def ara_oyna(durum, tarih):
    """Milli maç arası: en güçlü 48 takım rakibine yakın güçte biriyle hazırlık maçı yapar.
    Döndürür: maç kayıtları"""
    kadrolari_guncelle(durum)
    milli = durum["milli"]
    sirali = [u for u, elo, guc in siralama(durum)][:48]
    random.shuffle(sirali)
    sirali.sort(key=lambda u: -milli["elo"][u] + random.uniform(-120, 120))
    kayitlar = []
    for i in range(0, len(sirali) - 1, 2):
        kayit = mac(durum, sirali[i], sirali[i + 1], tarih=tarih)
        kayitlar.append(kayit)
    milli["maclar"] = (milli["maclar"] + kayitlar)[-400:]
    return kayitlar


# ------------------------------------------------------------ turnuvalar

def turnuva_yili(sezon):
    """Sezonun sonundaki yazda turnuva var mı? Döndürür: "dk", "avrupa" ya da None"""
    yil = sezon + 1
    if yil % 4 == 2:
        return "dk"
    if yil % 4 == 0:
        return "avrupa"
    return None


def turnuva_oyna(durum, tur):
    """Dünya Kupası ya da Avrupa Şampiyonası'nı baştan sona oynatır. Döndürür: turnuva kaydı"""
    kadrolari_guncelle(durum)
    milli = durum["milli"]
    adaylar = [u for u, elo, guc in siralama(durum) if tur == "dk" or u in AVRUPA]
    katilimci_sayisi = 32 if tur == "dk" else 24
    katilimcilar = adaylar[:katilimci_sayisi]
    grup_sayisi = len(katilimcilar) // 4
    # Torbalar: güce göre 4 torba, her gruba her torbadan bir takım
    torbalar = [katilimcilar[i * grup_sayisi:(i + 1) * grup_sayisi] for i in range(4)]
    for torba in torbalar:
        random.shuffle(torba)
    harfler = "ABCDEFGH"[:grup_sayisi]
    kayit = {"tur": tur, "ad": TURNUVALAR[tur], "yil": durum["sezon"] + 1, "gruplar": {}, "eleme": {},
             "sampiyon": None, "finalist": None, "gol_krali": None}
    golcular = {}

    def gol_say(m):
        for dakika, takim, golcu in m["goller"]:
            golcular[(golcu, takim)] = golcular.get((golcu, takim), 0) + 1

    ucuncular = []
    birinciler, ikinciler = [], []
    for g, harf in enumerate(harfler):
        takimlar = [torbalar[t][g] for t in range(4) if g < len(torbalar[t])]
        tablo = {u: {"O": 0, "G": 0, "B": 0, "M": 0, "AG": 0, "YG": 0, "P": 0} for u in takimlar}
        maclar = []
        for i in range(len(takimlar)):
            for j in range(i + 1, len(takimlar)):
                m = mac(durum, takimlar[i], takimlar[j], etiket=f"{kayit['ad']} · {harf} Grubu")
                maclar.append(m)
                gol_say(m)
                for takim, attigi, yedigi in ((m["ev"], m["ev_gol"], m["dep_gol"]), (m["dep"], m["dep_gol"], m["ev_gol"])):
                    s = tablo[takim]
                    s["O"] += 1
                    s["AG"] += attigi
                    s["YG"] += yedigi
                    s["G"] += attigi > yedigi
                    s["B"] += attigi == yedigi
                    s["M"] += attigi < yedigi
                    s["P"] += 3 if attigi > yedigi else (1 if attigi == yedigi else 0)
        sirali = sorted(tablo, key=lambda u: (-tablo[u]["P"], -(tablo[u]["AG"] - tablo[u]["YG"]), -tablo[u]["AG"],
                                              -milli["elo"][u]))
        kayit["gruplar"][harf] = {"sira": sirali, "tablo": tablo, "maclar": maclar}
        birinciler.append(sirali[0])
        ikinciler.append(sirali[1])
        ucuncular.append(sirali[2])

    # Son 16: grup birincileri ikincilerle (farklı gruptan), Avrupa'da en iyi 4 üçüncü de katılır
    if tur == "avrupa":
        def puan(u):
            g = next(v for v in kayit["gruplar"].values() if u in v["tablo"])["tablo"][u]
            return (g["P"], g["AG"] - g["YG"], g["AG"])
        en_iyi_ucuncular = sorted(ucuncular, key=puan, reverse=True)[:4]
        ust = birinciler + ikinciler[:2]
        alt = ikinciler[2:] + en_iyi_ucuncular
        random.shuffle(alt)
        eslesmeler = list(zip(ust, alt))
    else:
        eslesmeler = [(birinciler[i], ikinciler[(i + 1) % grup_sayisi]) for i in range(grup_sayisi)]

    for tur_adi in ("Son 16", "Çeyrek final", "Yarı final", "Final"):
        kazananlar = []
        turun_maclari = []
        for a, b in eslesmeler:
            m = mac(durum, a, b, eleme=True, etiket=f"{kayit['ad']} · {tur_adi}")
            turun_maclari.append(m)
            gol_say(m)
            kazananlar.append(m["kazanan"])
        kayit["eleme"][tur_adi] = turun_maclari
        if tur_adi == "Final":
            kayit["sampiyon"] = kazananlar[0]
            f = turun_maclari[0]
            kayit["finalist"] = f["dep"] if f["kazanan"] == f["ev"] else f["ev"]
        eslesmeler = [(kazananlar[i], kazananlar[i + 1]) for i in range(0, len(kazananlar) - 1, 2)]

    if golcular:
        (ad, ulke), gol = max(golcular.items(), key=lambda k: k[1])
        kayit["gol_krali"] = {"ad": ad, "ulke": ulke, "gol": gol}
    # Şampiyon ülkenin oyuncuları kupayı kariyerlerine ekler
    for oyuncu_id in milli["kadrolar"].get(kayit["sampiyon"], []):
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu:
            oyuncu["kariyer"]["kupalar"].append(f"{kayit['yil']} {kayit['ad']}")
    durum.setdefault("gecmis", {}).setdefault("turnuvalar", []).append(kayit)
    return kayit


def ulke_yolculugu(kayit, ulke):
    """Bir ülkenin turnuvada nereye kadar geldiği."""
    if kayit["sampiyon"] == ulke:
        return "Şampiyon"
    if kayit["finalist"] == ulke:
        return "Final"
    for tur_adi in ("Yarı final", "Çeyrek final", "Son 16"):
        if any(ulke in (m["ev"], m["dep"]) for m in kayit["eleme"].get(tur_adi, [])):
            return tur_adi
    for grup in kayit["gruplar"].values():
        if ulke in grup["tablo"]:
            return "Grupta elendi"
    return "Katılamadı"
