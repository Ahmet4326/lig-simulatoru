# =============================================================================
# oyun/ozellikler.py
# Oyuncu özellikleri (1-20): teknik, zihinsel, fiziksel ve kalecilik.
# Özellikler kayıtta saklanmaz; oyuncunun reytinginden, mevkisinden, yaşından
# ve isminden her seferinde aynı sonucu verecek şekilde hesaplanır. Böylece
# oyuncu geliştikçe özellikleri de kendiliğinden gelişir.
# =============================================================================

import hashlib

GRUPLAR = {
    "Teknik": ("Bitiricilik", "Pas", "Dribbling", "Top kontrolü", "Orta", "Uzaktan şut"),
    "Zihinsel": ("Pozisyon alma", "Vizyon", "Karar verme", "Soğukkanlılık", "Takım oyunu", "Liderlik"),
    "Fiziksel": ("Hız", "Dayanıklılık", "Güç", "Çeviklik", "Hava topu"),
}
KALECI_GRUBU = ("Refleks", "Elle oyun", "Bire bir", "Ayakla oyun", "Hava hakimiyeti")
SAVUNMA = ("Top kapma", "Markaj")

# Mevkiye göre özelliklerin ortalamadan farkı (pozitif = o mevkide güçlü)
MEVKI_ETKISI = {
    "KL": {"Bitiricilik": -9, "Dribbling": -7, "Orta": -8, "Uzaktan şut": -8, "Hız": -3, "Top kapma": -8,
           "Markaj": -8, "Pas": -3, "Vizyon": -3, "Hava topu": -2},
    "DF": {"Bitiricilik": -5, "Dribbling": -3, "Uzaktan şut": -3, "Top kapma": 3, "Markaj": 3, "Pozisyon alma": 2,
           "Hava topu": 2, "Güç": 1, "Vizyon": -2},
    "OS": {"Pas": 2, "Vizyon": 2, "Takım oyunu": 2, "Top kontrolü": 1, "Dayanıklılık": 2, "Bitiricilik": -2,
           "Hava topu": -2, "Markaj": -1},
    "FV": {"Bitiricilik": 3, "Soğukkanlılık": 2, "Dribbling": 2, "Hız": 2, "Top kapma": -6, "Markaj": -6,
           "Pozisyon alma": -1, "Takım oyunu": -1},
}


def _sans(oyuncu, anahtar, en_az, en_cok):
    """Oyuncuya ve özelliğe özgü, her seferinde aynı çıkan sayı."""
    deger = int(hashlib.md5(f"{oyuncu['ad']}|{anahtar}".encode("utf-8")).hexdigest()[:6], 16) / 0xFFFFFF
    return en_az + (en_cok - en_az) * deger


def ozellikler(oyuncu):
    """Oyuncunun özellikleri. Döndürür: {grup: [(özellik, değer 1-20), ...]}"""
    temel = (oyuncu["guc"] - 38) / 57 * 17 + 2          # 40 reyting ~2.6, 95 reyting ~19
    yas = oyuncu["yas"]
    mevki = oyuncu["mevki"]
    etkiler = MEVKI_ETKISI[mevki]
    gruplar = dict(GRUPLAR)
    if mevki == "KL":
        gruplar = {"Kalecilik": KALECI_GRUBU, "Zihinsel": GRUPLAR["Zihinsel"],
                   "Fiziksel": GRUPLAR["Fiziksel"], "Teknik": ("Pas", "Top kontrolü")}
    else:
        gruplar["Teknik"] = GRUPLAR["Teknik"] + SAVUNMA
    sonuc = {}
    for grup, adlar in gruplar.items():
        degerler = []
        for ad in adlar:
            deger = temel + etkiler.get(ad, 0) + _sans(oyuncu, ad, -2.6, 2.6)
            if ad in KALECI_GRUBU:
                deger += 1
            if grup == "Fiziksel" and ad in ("Hız", "Çeviklik", "Dayanıklılık"):
                deger -= max(0, yas - 29) * 0.7          # yaşla birlikte fizik düşer
                deger += 1 if yas <= 23 else 0
            if grup == "Zihinsel":
                deger += min(3, max(-2, (yas - 25) * 0.35))  # tecrübe zihinsel özellikleri artırır
            degerler.append((ad, int(round(max(1, min(20, deger))))))
        sonuc[grup] = degerler
    return sonuc


def one_cikanlar(oyuncu, adet=3):
    """Oyuncunun en güçlü özellikleri (ör. ['Hız', 'Bitiricilik', 'Dribbling'])."""
    hepsi = [kayit for degerler in ozellikler(oyuncu).values() for kayit in degerler]
    return [ad for ad, deger in sorted(hepsi, key=lambda kayit: -kayit[1])[:adet]]


def ozellik_rengi(deger):
    """Özellik değerinin rengi: 16+ yeşil, 11-15 açık yeşil/sarı, 6-10 turuncu, altı kırmızı."""
    if deger >= 16:
        return "#2fbf71"
    if deger >= 13:
        return "#9ccc3c"
    if deger >= 10:
        return "#e6c229"
    if deger >= 6:
        return "#e8892f"
    return "#d9534f"
