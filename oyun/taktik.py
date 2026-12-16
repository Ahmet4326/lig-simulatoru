# =============================================================================
# oyun/taktik.py
# Takım talimatları ve sahadaki yerleşim.
#
# Talimatlar (her birinin 3 seçeneği var) maçı şöyle etkiler:
#   - Pres        : yüksek pres rakibin gol şansını azaltır ama daha çok kart getirir
#   - Tempo       : hızlı tempo iki takıma da daha çok pozisyon verir
#   - Genişlik    : geniş oyun daha çok gol şansı, ama arkada boşluk
#   - Savunma hattı: önde savunma topu kazandırır ama arkaya atılan toplara açık
#   - Pas stili   : kısa pas topa sahip olmayı, uzun pas direkt oyunu artırır
# Yapay zekâ takımları dengeli (orta) talimatlarla oynar.
#
# Yerleşim: oyuncuların sahadaki noktaları (taktik tahtasında sürüklenir).
# Koordinatlar 0-100: x kendi kalesinden rakip kaleye, y soldan sağa.
# =============================================================================

TALIMATLAR = {
    "pres": ("Pres", ("Düşük", "Orta", "Yüksek")),
    "tempo": ("Tempo", ("Yavaş", "Normal", "Hızlı")),
    "genislik": ("Genişlik", ("Dar", "Normal", "Geniş")),
    "savunma_hatti": ("Savunma hattı", ("Derin", "Normal", "Önde")),
    "pas": ("Pas stili", ("Kısa", "Karışık", "Uzun")),
}
VARSAYILAN_TALIMATLAR = {anahtar: secenekler[1] for anahtar, (ad, secenekler) in TALIMATLAR.items()}

# (kendi gol olasılığı çarpanı, rakibin gol olasılığı çarpanı, kart çarpanı, topla oynama farkı)
ETKILER = {
    ("pres", "Düşük"): (0.97, 1.04, 0.8, -3), ("pres", "Yüksek"): (1.05, 0.94, 1.3, 3),
    ("tempo", "Yavaş"): (0.93, 0.92, 0.9, 2), ("tempo", "Hızlı"): (1.08, 1.07, 1.1, -1),
    ("genislik", "Dar"): (0.96, 0.96, 1.0, 0), ("genislik", "Geniş"): (1.04, 1.03, 1.0, 1),
    ("savunma_hatti", "Derin"): (0.95, 0.93, 0.9, -4), ("savunma_hatti", "Önde"): (1.05, 1.06, 1.1, 4),
    ("pas", "Kısa"): (0.98, 0.97, 1.0, 5), ("pas", "Uzun"): (1.03, 1.02, 1.0, -5),
}

ACIKLAMALAR = {
    ("pres", "Düşük"): "Rakibe alan bırakırsınız; daha az kart.", ("pres", "Orta"): "Dengeli baskı.",
    ("pres", "Yüksek"): "Rakibin hata yapmasını zorlarsınız; daha çok kart görürsünüz.",
    ("tempo", "Yavaş"): "Maç sakin geçer, iki taraf da az pozisyon bulur.", ("tempo", "Normal"): "Doğal tempo.",
    ("tempo", "Hızlı"): "Bol pozisyonlu, açık bir maç.",
    ("genislik", "Dar"): "Merkezden oynarsınız, daha sağlam ama daha az yaratıcı.",
    ("genislik", "Normal"): "Dengeli genişlik.", ("genislik", "Geniş"): "Kanatları kullanırsınız; daha çok orta.",
    ("savunma_hatti", "Derin"): "Kalenize yakın savunursunuz; az gol yer, az atarsınız.",
    ("savunma_hatti", "Normal"): "Dengeli savunma hattı.",
    ("savunma_hatti", "Önde"): "Topu yukarıda kazanırsınız ama arkanız açık kalır.",
    ("pas", "Kısa"): "Topa daha çok sahip olursunuz.", ("pas", "Karışık"): "Duruma göre pas.",
    ("pas", "Uzun"): "Direkt oyun; topa daha az sahip olursunuz.",
}


def talimatlar(durum, takim):
    """Takımın talimatları (menajerin takımı kendi seçtiklerini, diğerleri varsayılanları kullanır)."""
    menajer = durum.get("menajer")
    if menajer is not None and menajer.get("takim") == takim:
        kayitli = durum.get("taktik", {}).get("talimatlar") or {}
        return {**VARSAYILAN_TALIMATLAR, **kayitli}
    return dict(VARSAYILAN_TALIMATLAR)


def taktik_etkisi(durum, takim):
    """Talimatların toplam etkisi. Döndürür: {"kendi", "rakip", "kart", "topla"}"""
    kendi = rakip = kart = 1.0
    topla = 0
    for anahtar, secim in talimatlar(durum, takim).items():
        etki = ETKILER.get((anahtar, secim))
        if etki:
            kendi *= etki[0]
            rakip *= etki[1]
            kart *= etki[2]
            topla += etki[3]
    return {"kendi": kendi, "rakip": rakip, "kart": kart, "topla": topla}


def varsayilan_konumlar(dizilis):
    """Dizilişe göre 11 oyuncunun sahadaki noktaları: [(mevki, x, y), ...] (kaleci başta).
    dizilis: (defans, orta saha, forvet)"""
    konumlar = [("KL", 5, 50)]
    for mevki, sayi, x in (("DF", dizilis[0], 24), ("OS", dizilis[1], 50), ("FV", dizilis[2], 76)):
        for i in range(sayi):
            y = 100 * (i + 1) / (sayi + 1)
            # Orta sahada 5 kişi varsa kanatlar biraz öne çıkar, forvette tek kişi ortada
            ileri = 6 if mevki == "OS" and sayi >= 5 and i in (0, sayi - 1) else 0
            konumlar.append((mevki, x + ileri, y))
    return konumlar


def yerlesim(durum, takim, onbir):
    """İlk 11'in sahadaki noktaları {oyuncu_id: (x, y)}. Menajerin elle yerleştirdiği oyuncular
    kendi noktasında durur, diğerleri dizilişin boş noktalarına mevkilerine göre yerleşir."""
    kayitli = {}
    if takim == (durum.get("menajer") or {}).get("takim"):
        kayitli = durum.get("taktik", {}).get("yerlesim") or {}
    noktalar = varsayilan_konumlar(tuple(durum["dizilisler"][takim]))
    sonuc = {}
    bos = list(noktalar)
    for oyuncu in onbir:
        if oyuncu["id"] in kayitli:
            sonuc[oyuncu["id"]] = tuple(kayitli[oyuncu["id"]])
    for oyuncu in onbir:
        if oyuncu["id"] in sonuc:
            continue
        uygun = [n for n in bos if n[0] == oyuncu["mevki"]] or bos
        if not uygun:
            sonuc[oyuncu["id"]] = (50, 50)
            continue
        secilen = uygun[0]
        bos.remove(secilen)
        sonuc[oyuncu["id"]] = (secilen[1], secilen[2])
    return sonuc


def bolge(x):
    """Sahadaki noktanın mevki bölgesi (x: 0 kendi kalesi, 100 rakip kalesi)."""
    if x < 14:
        return "KL"
    if x < 38:
        return "DF"
    if x < 64:
        return "OS"
    return "FV"


MEVKI_DISI_CEZASI = 6        # mevkisi dışında oynayan bir oyuncunun takıma etkisi (puan, 11'e bölünür)


def mevki_disi_oyuncular(durum, takim, onbir):
    """Elle yerleştirilip kendi mevkisi dışındaki bölgede oynayan oyuncular."""
    if takim != (durum.get("menajer") or {}).get("takim"):
        return []
    kayitli = durum.get("taktik", {}).get("yerlesim") or {}
    return [o for o in onbir if o["id"] in kayitli and bolge(kayitli[o["id"]][0]) != o["mevki"]]


def yerlesim_cezasi(durum, takim, onbir):
    """Mevki dışı oyuncuların takımın gücüne etkisi (puan, eksi)."""
    return -MEVKI_DISI_CEZASI * len(mevki_disi_oyuncular(durum, takim, onbir)) / 11
