# =============================================================================
# oyun/mac_motoru.py
# Tek bir maçı oynatan dosya. Skor, goller, kartlar, sakatlıklar, istatistikler
# ve oyuncu puanları burada üretilir. Kupa maçları için uzatma ve penaltı
# atışları da buradadır.
#
# Maçı nasıl simüle ediyorum?
#   - Her takımın maçta 10 tehlikeli atağı olduğunu varsayıyorum.
#   - Her atağın gole dönme olasılığı takımın hücum gücü ile rakibin savunma
#     gücü arasındaki farka göre değişiyor. Güçler eşitse olasılık %13.
#   - Teknik direktörün reytingi ve takımın oyun anlayışı (defansif / dengeli /
#     hücum) bu olasılığı artırıp azaltıyor.
#   - Her atak için "zar atıyorum" (random.random()). Zar olasılıktan küçükse gol.
#   Örnek: olasılık %20 ise 10 ataktan ortalama 2 gol çıkar.
# =============================================================================

import random

from oyun.moral import etkin_guc, moral_etkisi
from oyun.oyuncu import ilk_onbir_sec, guc_degeri
from oyun.taktik import taktik_etkisi, yerlesim_cezasi
from oyun.veriler import MEVKILER, MENTALITELER

ATAK_SAYISI = 10                 # bir takımın maçtaki tehlikeli atak sayısı
UZATMA_ATAK_SAYISI = 3           # 30 dakikalık uzatmadaki atak sayısı
TEMEL_GOL_OLASILIGI = 0.13       # eşit güçteki takımlarda bir atağın gol olma olasılığı
EV_SAHIBI_AVANTAJI = 0.02        # ev sahibine eklenen olasılık

# Hangi mevkideki oyuncunun gol atma / asist yapma / kart görme ihtimali ne kadar?
# (Büyük sayı = daha yüksek ihtimal. Kaleci gol atmaz, o yüzden 0.)
GOL_AGIRLIGI = {"KL": 0.0, "DF": 0.5, "OS": 1.5, "FV": 6.0}
ASIST_AGIRLIGI = {"KL": 0.1, "DF": 1.5, "OS": 4.0, "FV": 3.0}
KART_AGIRLIGI = {"KL": 0.3, "DF": 3.0, "OS": 2.5, "FV": 1.2}

ORTALAMA_HOCA = 70              # bu reytingdeki hoca takımı ne güçlendirir ne zayıflatır
HOCA_ETKI_KATSAYISI = 0.15      # hoca reytingindeki her 1 puan, takım gücüne 0.15 eklenir
YEDEK_SAYISI = 9                # maç kadrosunda kaç yedek oyuncu olur

# Sakatlık: ilk 11'deki her oyuncunun maçta sakatlanma olasılığı ve kaç hafta süreceği
SAKATLIK_OLASILIGI = 0.011
SAKATLIK_SURELERI = (1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6, 8, 10, 14)
PENALTI_GOL_OLASILIGI = 0.76


def kac_kez(deneme_sayisi, olasilik):
    """Bir olay 'deneme_sayisi' kez denenir; her denemede 'olasilik' ihtimalle olur.
    Olayın toplam kaç kez gerçekleştiğini döndürür.
    Örnek: kac_kez(10, 0.13) -> 10 ataktan kaç gol çıktı?"""
    sayac = 0
    for deneme in range(deneme_sayisi):
        if random.random() < olasilik:
            sayac += 1
    return sayac


def ortalama(sayilar, varsayilan=60):
    """Listenin ortalamasını döndürür. Liste boşsa varsayılan değeri döndürür."""
    return sum(sayilar) / len(sayilar) if sayilar else varsayilan


def takim_gucleri(onbir):
    """İlk 11'deki oyunculardan takımın hücum, savunma ve orta saha gücünü hesaplar.
    Forvet ve orta sahalar hücum, kaleci ve defanslar savunma gücünü oluşturur.
    Döndürür: (hucum, savunma, orta_saha) demeti"""
    hucum = [etkin_guc(o) for o in onbir if o["mevki"] in ("FV", "OS")]
    savunma = [etkin_guc(o) for o in onbir if o["mevki"] not in ("FV", "OS")]
    orta_saha = [etkin_guc(o) for o in onbir if o["mevki"] == "OS"]
    return ortalama(hucum), ortalama(savunma), ortalama(orta_saha)


def hoca_etkisi(durum, takim):
    """Teknik direktörün takımın hücum ve savunma gücüne eklediği puan.
    Örn: 84 reytingli hoca +2.1, 60 reytingli hoca -1.5 puan."""
    hoca = durum.get("hocalar", {}).get(takim)
    return 0 if hoca is None else (hoca["reyting"] - ORTALAMA_HOCA) * HOCA_ETKI_KATSAYISI


def takim_etkisi(durum, takim):
    """Hoca ve moralin takımın hücum ve savunma gücüne toplam etkisi."""
    return hoca_etkisi(durum, takim) + moral_etkisi(durum, takim)


def hoca_adi(durum, takim):
    """Maç günü takımın başındaki teknik direktörün adı (maç kaydında saklanır)."""
    hoca = durum.get("hocalar", {}).get(takim)
    return "" if hoca is None else hoca["ad"]


def menajerin_takimi(durum):
    """Kariyer modunda oyuncunun yönettiği takım (izleyici modunda None)."""
    menajer = durum.get("menajer")
    return None if menajer is None else menajer.get("takim")


def mentalite_sec(durum, takim, rakip):
    """Takımın bu maçtaki oyun anlayışı. Menajerin takımı onun seçtiğini oynar;
    diğer takımlar rakibin gücüne bakarak karar verir (çok güçlü rakibe karşı
    kapanır, zayıf rakibe yüklenir)."""
    if takim == menajerin_takimi(durum):
        return durum.get("taktik", {}).get("mentalite", "Dengeli")
    fark = durum["takimlar"][takim]["guc"] - durum["takimlar"][rakip]["guc"]
    if fark <= -6 and random.random() < 0.6:
        return "Defansif"
    if fark >= 6 and random.random() < 0.5:
        return "Hücum"
    return "Dengeli"


def yedekleri_sec(uygunlar, onbir, adet=YEDEK_SAYISI):
    """İlk 11'e giremeyenlerden yedek kulübesini seçer: önce bir yedek kaleci,
    sonra en güçlü oyuncular. Döndürür: oyuncu kimliklerinin listesi (mevki sırasıyla)"""
    onbirdekiler = {oyuncu["id"] for oyuncu in onbir}
    adaylar = sorted([o for o in uygunlar if o["id"] not in onbirdekiler], key=guc_degeri, reverse=True)
    secilenler = [o for o in adaylar if o["mevki"] == "KL"][:1]                 # önce bir kaleci
    secilenler += [o for o in adaylar if o not in secilenler][:adet - len(secilenler)]   # sonra en güçlüler
    secilenler.sort(key=lambda oyuncu: MEVKILER.index(oyuncu["mevki"]))
    return [oyuncu["id"] for oyuncu in secilenler]


def gol_olasiligi(hucum, rakip_savunma, ev_sahibi=False):
    """Bir atağın gole dönme olasılığını hesaplar.
    Hücum, rakip savunmadan 1 puan güçlüyse olasılık 0.004 artar."""
    olasilik = TEMEL_GOL_OLASILIGI + (hucum - rakip_savunma) * 0.004
    if ev_sahibi:
        olasilik += EV_SAHIBI_AVANTAJI
    # Günlük form: her maç takım biraz daha iyi ya da kötü oynayabilir
    olasilik *= random.uniform(0.85, 1.15)
    # Olasılık 0.03 ile 0.35 arasında kalsın
    return max(0.03, min(0.35, olasilik))


def agirlikli_sec(oyuncular, mevki_agirliklari):
    """Oyunculardan birini seçer. Mevki ağırlığı ve gücü yüksek olanın seçilme
    şansı daha fazladır (ör. golü çoğunlukla forvetler atar)."""
    agirliklar = [mevki_agirliklari[o["mevki"]] * o["guc"] for o in oyuncular]
    if sum(agirliklar) == 0:
        return random.choice(oyuncular)
    return random.choices(oyuncular, weights=agirliklar)[0]


def oynayabilecekler(durum, takim, ceza_anahtari="ceza"):
    """Takımın maçta oynayabilecek oyuncularını döndürür (cezalılar ve sakatlar hariç).
    ceza_anahtari: lig maçında "ceza", Avrupa maçında "aceza" (cezalar ayrı tutulur)."""
    tum_kadro = [durum["oyuncular"][oyuncu_id] for oyuncu_id in durum["kadrolar"][takim]]
    kadro = [oyuncu for oyuncu in tum_kadro
             if oyuncu.get(ceza_anahtari, 0) == 0 and oyuncu.get("sakat", 0) == 0]
    # Çok fazla eksik varsa maç yine de oynansın diye tüm kadroyu kullan
    return kadro if len(kadro) >= 11 else tum_kadro


def kartlari_uret(onbir, takim, carpan=1.0):
    """Bir takımın maçta gördüğü kartları üretir.
    Döndürür: (kartlar, atilanlar)
        kartlar   -> [[dakika, takım, oyuncu_id, oyuncu_adı, kart türü], ...]
        atilanlar -> {oyuncu_id: oyundan atıldığı dakika}
    """
    kartlar = []
    sari_gorenler = set()
    atilanlar = {}
    kart_sayisi = kac_kez(20, 0.095 * carpan)          # ortalama 1.9 kart (yüksek preste daha çok)
    for dakika in sorted(random.sample(range(3, 91), kart_sayisi)):
        sahadakiler = [o for o in onbir if o["id"] not in atilanlar]
        if len(sahadakiler) <= 8:
            break   # bir takımdan en fazla 3 oyuncu atılabilsin

        oyuncu = agirlikli_sec(sahadakiler, KART_AGIRLIGI)
        if random.random() < 0.04:                 # %4 ihtimalle direkt kırmızı
            tur = "Kırmızı"
            atilanlar[oyuncu["id"]] = dakika
        elif oyuncu["id"] in sari_gorenler:        # ikinci sarı = kırmızı
            tur = "Kırmızı (2. sarı)"
            atilanlar[oyuncu["id"]] = dakika
        else:
            tur = "Sarı"
            sari_gorenler.add(oyuncu["id"])
        kartlar.append([dakika, takim, oyuncu["id"], oyuncu["ad"], tur])
    return kartlar, atilanlar


def bos_dakika_sec(kullanilan_dakikalar, en_az=1, en_cok=90):
    """Daha önce gol olmamış bir dakika seçer (iki gol aynı dakikada olmasın)."""
    for deneme in range(100):
        dakika = random.randint(en_az, en_cok)
        if dakika not in kullanilan_dakikalar:
            kullanilan_dakikalar.add(dakika)
            return dakika
    return random.randint(en_az, en_cok)


def golleri_uret(gol_sayisi, onbir, takim, atilanlar, kullanilan_dakikalar, dakika_araligi=(1, 90)):
    """Her gol için dakika, golcü ve asist yapan oyuncuyu belirler.
    Döndürür: [[dakika, takım, golcü_id, golcü_adı, asist_id, asist_adı], ...]"""
    goller = []
    for i in range(gol_sayisi):
        dakika = bos_dakika_sec(kullanilan_dakikalar, *dakika_araligi)
        # O dakikada sahada olan oyuncular (atılan oyuncu gol atamaz)
        sahadakiler = [o for o in onbir if o["id"] not in atilanlar or atilanlar[o["id"]] > dakika]
        if not sahadakiler:
            continue
        golcu = agirlikli_sec(sahadakiler, GOL_AGIRLIGI)

        asist_id = asist_adi = None
        if random.random() < 0.72:   # gollerin yaklaşık %72'si asistli
            digerleri = [o for o in sahadakiler if o["id"] != golcu["id"]]
            if digerleri:
                asistci = agirlikli_sec(digerleri, ASIST_AGIRLIGI)
                asist_id, asist_adi = asistci["id"], asistci["ad"]
        goller.append([dakika, takim, golcu["id"], golcu["ad"], asist_id, asist_adi])
    return goller


def sakatliklari_uret(onbir, takim):
    """Maçta sakatlanan oyuncular. Döndürür: [[dakika, takım, oyuncu_id, ad, kaç hafta], ...]"""
    sakatliklar = []
    for oyuncu in onbir:
        if random.random() < SAKATLIK_OLASILIGI:
            sakatliklar.append([random.randint(5, 88), takim, oyuncu["id"], oyuncu["ad"],
                                random.choice(SAKATLIK_SURELERI)])
    return sakatliklar


def takim_istatistigi_uret(olasilik, gol, topla_oynama, kartlar):
    """Takımın maç istatistiklerini üretir (şut, korner, faul...)."""
    sut = gol + kac_kez(20, 0.3 + olasilik)       # gol olasılığı yüksek takım daha çok şut atar
    isabetli_sut = gol + kac_kez(sut - gol, 0.3)
    sari = sum(1 for kart in kartlar if kart[4] == "Sarı")
    return {
        "beklenen_gol": round(ATAK_SAYISI * olasilik, 2),
        "topla_oynama": topla_oynama,
        "sut": sut,
        "isabetli_sut": isabetli_sut,
        "korner": kac_kez(12, topla_oynama / 120),
        "faul": kac_kez(25, 0.48),
        "ofsayt": kac_kez(6, 0.3),
        "sari": sari,
        "kirmizi": len(kartlar) - sari,
    }


def oyuncu_puanlari_hesapla(onbir, goller, kartlar, atilan_gol, yenilen_gol):
    """Her oyuncuya 3.0 ile 10.0 arasında maç puanı verir.
    Döndürür: {oyuncu_id: puan}"""
    puanlar = {}
    for oyuncu in onbir:
        oyuncu_id = oyuncu["id"]
        puan = 6.0 + (oyuncu["guc"] - 70) * 0.02 + random.uniform(-0.6, 0.8)

        for gol in goller:
            if gol[2] == oyuncu_id:      # gol attıysa
                puan += 1.0
            if gol[4] == oyuncu_id:      # asist yaptıysa
                puan += 0.6
        for kart in kartlar:
            if kart[2] == oyuncu_id:
                puan -= 0.4 if kart[4] == "Sarı" else 1.5

        if atilan_gol > yenilen_gol:     # takım kazandıysa
            puan += 0.3
        elif atilan_gol < yenilen_gol:   # takım kaybettiyse
            puan -= 0.3

        if oyuncu["mevki"] in ("KL", "DF") and yenilen_gol == 0:
            puan += 0.5                  # gol yemeyen savunmaya bonus
        if oyuncu["mevki"] == "KL":
            puan -= 0.25 * yenilen_gol
        puanlar[oyuncu_id] = round(max(3.0, min(10.0, puan)), 1)
    return puanlar


def mac_adamini_bul(puanlar):
    """En yüksek puanı alan oyuncunun id'sini döndürür."""
    return max(puanlar, key=puanlar.get, default=None)


def dizilis_yazisi(dizilis):
    """(4, 3, 3) -> "4-3-3" """
    return "-".join(str(sayi) for sayi in dizilis)


def mac_oyna(durum, ev, dep, tarafsiz=False, ceza_anahtari="ceza"):
    """İki takım arasında bir maç oynatır.

    Parametreler:
        durum         : oyunun bütün bilgilerini tutan sözlük
        ev, dep       : ev sahibi ve deplasman takımının adı
        tarafsiz      : True ise tarafsız sahada (final) oynanır, ev sahibi avantajı yok
        ceza_anahtari : hangi cezalar geçerli ("ceza" lig, "aceza" Avrupa)
    Döndürür: maçın bütün bilgilerini içeren bir sözlük
    """
    # Menajer bu maçı canlı oynadıysa sonucu hazırdır (oyun/canli_mac.py)
    hazir = durum.get("_hazir_mac")
    if hazir is not None and hazir["ev"] == ev and hazir["dep"] == dep:
        return durum.pop("_hazir_mac")

    menajer_takimi = menajerin_takimi(durum)
    tercih = durum.get("taktik", {}).get("ilk11")

    # 1) İlk 11'leri ve yedek kulübesini seç (cezalı ve sakat oyuncular oynayamaz)
    ev_dizilis = durum["dizilisler"][ev]
    dep_dizilis = durum["dizilisler"][dep]
    ev_uygunlar = oynayabilecekler(durum, ev, ceza_anahtari)
    dep_uygunlar = oynayabilecekler(durum, dep, ceza_anahtari)
    ev_onbir = ilk_onbir_sec(ev_uygunlar, ev_dizilis, tercih if ev == menajer_takimi else None)
    dep_onbir = ilk_onbir_sec(dep_uygunlar, dep_dizilis, tercih if dep == menajer_takimi else None)

    # 2) Takım güçlerini ve gol olasılıklarını hesapla.
    #    Teknik direktörün etkisi hücuma da savunmaya da eklenir.
    ev_hucum, ev_savunma, ev_orta = takim_gucleri(ev_onbir)
    dep_hucum, dep_savunma, dep_orta = takim_gucleri(dep_onbir)
    ev_hoca = takim_etkisi(durum, ev) + yerlesim_cezasi(durum, ev, ev_onbir)
    dep_hoca = takim_etkisi(durum, dep) + yerlesim_cezasi(durum, dep, dep_onbir)
    ev_olasilik = gol_olasiligi(ev_hucum + ev_hoca, dep_savunma + dep_hoca, ev_sahibi=not tarafsiz)
    dep_olasilik = gol_olasiligi(dep_hucum + dep_hoca, ev_savunma + ev_hoca)

    # 3) Oyun anlayışı: hücum eden takım daha çok gol atar ama daha çok gol de yer
    ev_mentalite = mentalite_sec(durum, ev, dep)
    dep_mentalite = mentalite_sec(durum, dep, ev)
    ev_kendi, ev_rakip = MENTALITELER[ev_mentalite]
    dep_kendi, dep_rakip = MENTALITELER[dep_mentalite]
    ev_olasilik *= ev_kendi * dep_rakip
    dep_olasilik *= dep_kendi * ev_rakip

    # 3b) Takım talimatları (pres, tempo, genişlik, savunma hattı, pas stili)
    ev_taktik, dep_taktik = taktik_etkisi(durum, ev), taktik_etkisi(durum, dep)
    ev_olasilik *= ev_taktik["kendi"] * dep_taktik["rakip"]
    dep_olasilik *= dep_taktik["kendi"] * ev_taktik["rakip"]

    # 4) Kartlar. Kırmızı kart gören takım eksik kalır: gol şansı düşer, rakibinki artar
    ev_kartlar, ev_atilanlar = kartlari_uret(ev_onbir, ev, ev_taktik["kart"])
    dep_kartlar, dep_atilanlar = kartlari_uret(dep_onbir, dep, dep_taktik["kart"])
    if ev_atilanlar:
        ev_olasilik *= 0.8
        dep_olasilik *= 1.15
    if dep_atilanlar:
        dep_olasilik *= 0.8
        ev_olasilik *= 1.15
    ev_olasilik = max(0.02, min(0.4, ev_olasilik))
    dep_olasilik = max(0.02, min(0.4, dep_olasilik))

    # 5) Goller: her takımın 10 atağından kaçı gol oldu?
    kullanilan_dakikalar = set()
    goller = (golleri_uret(kac_kez(ATAK_SAYISI, ev_olasilik), ev_onbir, ev, ev_atilanlar, kullanilan_dakikalar)
              + golleri_uret(kac_kez(ATAK_SAYISI, dep_olasilik), dep_onbir, dep, dep_atilanlar,
                             kullanilan_dakikalar))
    goller.sort()   # listeler ilk elemana (dakikaya) göre sıralanır
    ev_gol = sum(1 for gol in goller if gol[1] == ev)
    dep_gol = len(goller) - ev_gol

    # 6) Topla oynama: orta sahası güçlü olan topu daha çok tutar, ev sahibine +3
    topla_oynama = 50 + round(ev_orta - dep_orta) + random.randint(-5, 5) + (0 if tarafsiz else 3)
    topla_oynama += {"Defansif": -4, "Dengeli": 0, "Hücum": 4}[ev_mentalite]
    topla_oynama -= {"Defansif": -4, "Dengeli": 0, "Hücum": 4}[dep_mentalite]
    topla_oynama += ev_taktik["topla"] - dep_taktik["topla"]
    topla_oynama = max(25, min(75, topla_oynama))

    # 7) Oyuncu puanları, maçın adamı ve sakatlıklar
    kartlar = sorted(ev_kartlar + dep_kartlar)
    puanlar = oyuncu_puanlari_hesapla(ev_onbir, goller, kartlar, ev_gol, dep_gol)
    puanlar.update(oyuncu_puanlari_hesapla(dep_onbir, goller, kartlar, dep_gol, ev_gol))
    sakatliklar = sorted(sakatliklari_uret(ev_onbir, ev) + sakatliklari_uret(dep_onbir, dep))

    return {
        "ev": ev, "dep": dep,
        "ev_gol": ev_gol, "dep_gol": dep_gol,
        "goller": goller, "kartlar": kartlar, "sakatliklar": sakatliklar,
        "istat": {
            "ev": takim_istatistigi_uret(ev_olasilik, ev_gol, topla_oynama, ev_kartlar),
            "dep": takim_istatistigi_uret(dep_olasilik, dep_gol, 100 - topla_oynama, dep_kartlar),
        },
        "ilk11": {"ev": [o["id"] for o in ev_onbir], "dep": [o["id"] for o in dep_onbir]},
        "yedekler": {"ev": yedekleri_sec(ev_uygunlar, ev_onbir), "dep": yedekleri_sec(dep_uygunlar, dep_onbir)},
        "hocalar": {"ev": hoca_adi(durum, ev), "dep": hoca_adi(durum, dep)},
        "dizilis": {"ev": dizilis_yazisi(ev_dizilis), "dep": dizilis_yazisi(dep_dizilis)},
        "mentalite": {"ev": ev_mentalite, "dep": dep_mentalite},
        "puanlar": puanlar,
        "mac_adami": mac_adamini_bul(puanlar),
        "tarafsiz": tarafsiz,
    }


# ------------------------------------------------------------ kupa maçları: uzatma ve penaltılar

def atilan_oyuncular(sonuc):
    """Maçta kırmızı kart görüp oyundan atılan oyuncular: {oyuncu_id: dakika}"""
    return {kart[2]: kart[0] for kart in sonuc["kartlar"] if kart[4] != "Sarı"}


def uzatmayi_oyna(durum, sonuc):
    """Berabere biten (ya da toplam skoru eşit olan) eleme maçına 30 dakikalık uzatma ekler.
    Uzatmada atılan goller maç kaydına 91-120. dakikalar olarak eklenir."""
    atilanlar = atilan_oyuncular(sonuc)
    onbirler = {}
    for taraf in ("ev", "dep"):
        onbirler[taraf] = [durum["oyuncular"][oyuncu_id] for oyuncu_id in sonuc["ilk11"][taraf]
                           if oyuncu_id in durum["oyuncular"]]
    ev_hucum, ev_savunma, orta = takim_gucleri(onbirler["ev"])
    dep_hucum, dep_savunma, orta = takim_gucleri(onbirler["dep"])
    olasiliklar = {"ev": gol_olasiligi(ev_hucum, dep_savunma, ev_sahibi=not sonuc.get("tarafsiz")),
                   "dep": gol_olasiligi(dep_hucum, ev_savunma)}

    kullanilan = {gol[0] for gol in sonuc["goller"]}
    for taraf in ("ev", "dep"):
        yeni_goller = golleri_uret(kac_kez(UZATMA_ATAK_SAYISI, olasiliklar[taraf]), onbirler[taraf],
                                   sonuc[taraf], atilanlar, kullanilan, dakika_araligi=(91, 120))
        for gol in yeni_goller:
            sonuc[taraf + "_gol"] += 1
            sonuc["puanlar"][gol[2]] = round(min(10.0, sonuc["puanlar"].get(gol[2], 6.0) + 0.8), 1)
        sonuc["goller"] += yeni_goller
    sonuc["goller"].sort()
    sonuc["uzatma"] = True
    sonuc["mac_adami"] = mac_adamini_bul(sonuc["puanlar"])


def penaltilari_at(sonuc):
    """Penaltı atışları: önce beşer atış, eşitlik sürerse sırayla birer atış.
    Sonuç sonuc["penaltilar"] = [ev, dep] olarak kaydedilir.
    Döndürür: kazanan taraf ("ev" ya da "dep")"""
    ev = dep = 0
    for atis in range(5):
        ev += random.random() < PENALTI_GOL_OLASILIGI
        dep += random.random() < PENALTI_GOL_OLASILIGI
        kalan = 4 - atis
        if ev > dep + kalan or dep > ev + kalan:
            break       # diğer takım kalan atışlarla yetişemez
    while ev == dep:
        ev += random.random() < PENALTI_GOL_OLASILIGI
        dep += random.random() < PENALTI_GOL_OLASILIGI
    sonuc["penaltilar"] = [ev, dep]
    return "ev" if ev > dep else "dep"


def kazanan_taraf(sonuc):
    """Tek maçın kazananı: "ev", "dep" ya da berabereyse None (penaltılar dahil)."""
    if sonuc["ev_gol"] != sonuc["dep_gol"]:
        return "ev" if sonuc["ev_gol"] > sonuc["dep_gol"] else "dep"
    if sonuc.get("penaltilar"):
        return "ev" if sonuc["penaltilar"][0] > sonuc["penaltilar"][1] else "dep"
    return None
