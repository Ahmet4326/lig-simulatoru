# =============================================================================
# arayuz/yuzler.py
# Oyuncu portreleri. Her oyuncunun yüzü isminden türetilir ve hep aynı çıkar:
# ten rengi, yüz şekli, saç modeli ve rengi, kaşlar, gözler, burun, ağız,
# sakal/bıyık, yaşa göre kırışıklık ve beyaz saç, altta kulübün forması.
# Resimler Pillow ile 4 kat büyük çizilip küçültülür (pürüzsüz kenarlar).
# =============================================================================

import hashlib
import random

TEN_RENKLERI = ("#f6d7c3", "#eec1a2", "#e0ac86", "#c98e66", "#b07650", "#8d5a3b", "#6e4429", "#4f2f1c")
SAC_RENKLERI = ("#1b1410", "#2b1d14", "#3d2a1c", "#5a3a22", "#7a5230", "#a7773f", "#d4b06a", "#8c3b1f")
GOZ_RENKLERI = ("#2b1d14", "#3e2a1a", "#4a6b8a", "#3f6b4a", "#5b4632")
SAC_MODELLERI = ("kisa", "kisa", "kisa", "yan", "kivircik", "uzun", "kel", "tepe", "asker", "dalgali")

_ONBELLEK = {}
_PIL_ONBELLEK = {}


def _rng(oyuncu):
    tohum = int(hashlib.md5(oyuncu["ad"].encode("utf-8")).hexdigest()[:12], 16)
    return random.Random(tohum)


def _koyulastir(renk, oran):
    r, g, b = (int(renk[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * oran))) for c in (r, g, b))


def portre(oyuncu, forma=("#444444", "#aaaaaa"), boyut=128):
    """Oyuncunun portresini Pillow resmi (RGBA) olarak çizer."""
    from PIL import Image, ImageDraw
    anahtar = (oyuncu["ad"], tuple(forma), boyut, oyuncu["yas"] >= 33)
    if anahtar in _PIL_ONBELLEK:
        return _PIL_ONBELLEK[anahtar]
    r = _rng(oyuncu)
    olcek = 4
    B = boyut * olcek
    resim = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    c = ImageDraw.Draw(resim)

    def k(*sayilar):
        return [s * B / 100 for s in sayilar]

    # Arka plan: koyu, yuvarlatılmış kare
    c.rounded_rectangle(k(0, 0, 100, 100), radius=B * 0.14, fill="#2a2f36")
    c.rounded_rectangle(k(0, 55, 100, 100), radius=B * 0.14, fill="#242830")

    ten = r.choice(TEN_RENKLERI)
    ten_golge = _koyulastir(ten, 0.85)
    yas = oyuncu["yas"]
    sac_rengi = r.choice(SAC_RENKLERI)
    if yas >= 33 and r.random() < 0.45:
        sac_rengi = r.choice(("#8a8a8a", "#a5a5a5", "#6e6a66"))
    model = r.choice(SAC_MODELLERI)
    if yas >= 31 and r.random() < 0.2:
        model = "kel"
    yuz_eni = r.uniform(30, 36)
    yuz_boyu = r.uniform(40, 45)
    cx, cy = 50, 44

    # Forma (omuzlar) ve boyun
    ana, ikinci = forma
    c.ellipse(k(10, 78, 90, 118), fill=ana)
    c.polygon([tuple(k(38, 80)), tuple(k(62, 80)), tuple(k(50, 92))], fill=ikinci)       # V yaka
    c.rectangle(k(43, 62, 57, 82), fill=ten_golge)

    # Uzun saç arkada kalır
    if model == "uzun":
        c.ellipse(k(cx - yuz_eni / 2 - 5, cy - yuz_boyu / 2 - 4, cx + yuz_eni / 2 + 5, cy + yuz_boyu / 2 + 10),
                  fill=sac_rengi)

    # Kulaklar ve yüz
    for yon in (-1, 1):
        ex = cx + yon * yuz_eni / 2
        c.ellipse(k(ex - 4, cy - 4, ex + 4, cy + 6), fill=ten_golge)
    c.ellipse(k(cx - yuz_eni / 2, cy - yuz_boyu / 2, cx + yuz_eni / 2, cy + yuz_boyu / 2), fill=ten)

    # Saç
    ust = cy - yuz_boyu / 2
    if model in ("kisa", "asker", "yan", "dalgali", "uzun"):
        kalinlik = {"asker": 3, "kisa": 6, "yan": 7, "dalgali": 8, "uzun": 8}[model]
        c.chord(k(cx - yuz_eni / 2 - 1, ust - kalinlik, cx + yuz_eni / 2 + 1, ust + yuz_boyu * 0.55),
                180, 360, fill=sac_rengi)
        if model == "yan":
            c.polygon([tuple(k(cx - yuz_eni / 2, ust + 8)), tuple(k(cx + 4, ust - 4)),
                       tuple(k(cx + yuz_eni / 2, ust + 4)), tuple(k(cx + yuz_eni / 2, ust + 10))], fill=sac_rengi)
        if model == "dalgali":
            for i in range(5):
                x = cx - yuz_eni / 2 + 2 + i * yuz_eni / 5
                c.ellipse(k(x - 4, ust - 6, x + 5, ust + 4), fill=sac_rengi)
        # favoriler
        for yon in (-1, 1):
            x = cx + yon * (yuz_eni / 2 - 1.5)
            c.rectangle(k(min(x, x - yon * 3), cy - 10, max(x, x - yon * 3), cy - 1), fill=sac_rengi)
    elif model == "kivircik":
        for i in range(9):
            aci_x = cx - yuz_eni / 2 + i * yuz_eni / 8
            c.ellipse(k(aci_x - 6, ust - 9 + (i % 2) * 2, aci_x + 6, ust + 6), fill=sac_rengi)
    elif model == "tepe":
        c.chord(k(cx - yuz_eni / 2 + 2, ust - 12, cx + yuz_eni / 2 - 2, ust + 14), 180, 360, fill=sac_rengi)
        c.chord(k(cx - yuz_eni / 2, ust - 2, cx + yuz_eni / 2, ust + yuz_boyu * 0.45), 180, 360,
                fill=_koyulastir(sac_rengi, 0.8))
    else:   # kel: sadece yanlarda hafif saç
        for yon in (-1, 1):
            x = cx + yon * (yuz_eni / 2 - 2)
            c.chord(k(x - 4, cy - 12, x + 4, cy + 2), 90 if yon > 0 else 270, 270 if yon > 0 else 90,
                    fill=_koyulastir(sac_rengi, 1.0))

    # Kaşlar
    kas_y = cy - r.uniform(5, 8)
    kas_rengi = _koyulastir(sac_rengi if sac_rengi[1] < "8" else "#3d2a1c", 0.9)
    egim = r.uniform(-1.5, 1.5)
    for yon in (-1, 1):
        x1, x2 = cx + yon * 4, cx + yon * 13
        c.line(k(x1, kas_y + egim * (yon < 0), x2, kas_y - egim * (yon < 0) - 0.5), fill=kas_rengi,
               width=int(B * r.uniform(0.012, 0.022)))

    # Gözler
    goz_y = cy - 2
    aralik = r.uniform(7, 9)
    goz = r.choice(GOZ_RENKLERI)
    for yon in (-1, 1):
        x = cx + yon * aralik
        c.ellipse(k(x - 3.6, goz_y - 2, x + 3.6, goz_y + 2.2), fill="#f4f1ec")
        c.ellipse(k(x - 1.8, goz_y - 1.8, x + 1.8, goz_y + 1.8), fill=goz)
        c.ellipse(k(x - 0.8, goz_y - 0.8, x + 0.8, goz_y + 0.8), fill="#111111")

    # Burun
    burun = r.uniform(5, 8)
    c.line(k(cx, goz_y + 1, cx - 1.5, goz_y + burun + 1), fill=ten_golge, width=int(B * 0.012))
    c.arc(k(cx - 4, goz_y + burun - 1, cx + 4, goz_y + burun + 3), 20, 160, fill=_koyulastir(ten, 0.7),
          width=int(B * 0.012))

    # Sakal / bıyık
    sakal = r.random()
    agiz_y = cy + yuz_boyu * 0.26
    if sakal < 0.22:          # dolgun sakal
        c.chord(k(cx - yuz_eni / 2 + 1, cy + 2, cx + yuz_eni / 2 - 1, cy + yuz_boyu / 2 + 2), 0, 180,
                fill=_koyulastir(sac_rengi, 1.0))
        c.ellipse(k(cx - 5, agiz_y - 2, cx + 5, agiz_y + 3), fill=ten)
    elif sakal < 0.45:        # kirli sakal
        golge = Image.new("RGBA", (B, B), (0, 0, 0, 0))
        g = ImageDraw.Draw(golge)
        r_, g_, b_ = (int(sac_rengi[i:i + 2], 16) for i in (1, 3, 5))
        g.chord(k(cx - yuz_eni / 2 + 1, cy + 3, cx + yuz_eni / 2 - 1, cy + yuz_boyu / 2), 0, 180,
                fill=(r_, g_, b_, 90))
        resim.alpha_composite(golge)
        c = ImageDraw.Draw(resim)
    if 0.22 <= sakal < 0.32:  # bıyık
        c.chord(k(cx - 6, agiz_y - 4.5, cx + 6, agiz_y + 1), 180, 360, fill=_koyulastir(sac_rengi, 1.0))

    # Ağız
    gulumseme = r.uniform(-1, 2.5)
    c.arc(k(cx - 5, agiz_y - 2 - gulumseme, cx + 5, agiz_y + 2 + gulumseme), 15, 165,
          fill=_koyulastir(ten, 0.55), width=int(B * 0.014))

    # Yaşa göre kırışıklık
    if yas >= 31:
        for yon in (-1, 1):
            x = cx + yon * (aralik + 5)
            c.line(k(x, goz_y + 1, x + yon * 1.5, goz_y + 3), fill=_koyulastir(ten, 0.78), width=int(B * 0.008))

    kucuk = resim.resize((boyut, boyut), Image.LANCZOS)
    _PIL_ONBELLEK[anahtar] = kucuk
    return kucuk


def yuz_resmi(oyuncu, durum=None, boyut=40):
    """Tkinter'da gösterilecek portre (önbellekli)."""
    forma = ("#444444", "#aaaaaa")
    if durum is not None and oyuncu.get("takim") in durum.get("takimlar", {}):
        forma = tuple(durum["takimlar"][oyuncu["takim"]].get("renk") or forma)
    anahtar = (oyuncu["ad"], forma, boyut)
    if anahtar not in _ONBELLEK:
        try:
            from PIL import ImageTk
            _ONBELLEK[anahtar] = ImageTk.PhotoImage(portre(oyuncu, forma, boyut))
        except ImportError:
            return ""
    return _ONBELLEK[anahtar]


def onbellegi_temizle():
    _ONBELLEK.clear()
