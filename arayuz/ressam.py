# =============================================================================
# arayuz/ressam.py
# Tkinter tuvali şekillerin kenarlarını yumuşatmaz (anti-aliasing yok); bu yüzden çizim pikselli
# görünür. Bu sınıf tuvalin create_polygon / create_line / create_oval / ... çağrılarını yakalar ve
# her şeyi Pillow ile bir resme çizer; kare bitince resim tuvalde tek bir görüntü olarak gösterilir.
#
# Bir kare üç katmanda çizilir:
#   1. arka katman (ekran çözünürlüğünde): gökyüzü, tribünler, seyirci, çim - büyük alanlar
#   2. ön katman (KAT kat büyük çözünürlükte): saha çizgileri, kaleler, oyuncular, top. Kare bitince
#      resim KAT kat küçültülür; her ekran pikseli KAT x KAT pikselin ortalaması olur, kenarlar yumuşar
#   3. üst katman (ekran çözünürlüğünde): yağmur, konfeti, skor tabelası, mini harita
# "#rrggbbaa" renklerle yarı saydam çizilebilir (gölge, ışık, yağmur). Yazılar önbellekte tutulur.
# =============================================================================

import math
import os
import tkinter as tk

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageTk

KAT = 2                                  # ön katmanın süper örnekleme katı
FONT_DOSYALARI = {"Segoe UI": "segoeui.ttf", "Segoe UI Semibold": "seguisb.ttf", "Segoe UI Bold": "segoeuib.ttf"}
CAPALAR = {"center": "mm", "w": "lm", "e": "rm", "n": "mt", "s": "mb", "nw": "lt", "ne": "rt", "sw": "lb", "se": "rb"}
_fontlar = {}
_yazilar = {}


def yazi_tipi(aile, piksel):
    anahtar = (aile, piksel)
    if anahtar not in _fontlar:
        dosya = FONT_DOSYALARI.get(aile, "segoeui.ttf")
        try:
            _fontlar[anahtar] = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts",
                                                                dosya), piksel)
        except OSError:
            try:
                _fontlar[anahtar] = ImageFont.truetype("DejaVuSans.ttf", piksel)
            except OSError:
                _fontlar[anahtar] = ImageFont.load_default()
    return _fontlar[anahtar]


def renk_karis(a, b, t):
    """İki rengin karışımı (t=0 -> a, t=1 -> b)."""
    ra, rb = ImageColor.getrgb(a), ImageColor.getrgb(b)
    return "#%02x%02x%02x" % tuple(round(ra[i] + (rb[i] - ra[i]) * t) for i in range(3))


def koyu(renk, t):
    return renk_karis(renk, "#000000", t)


def acik(renk, t):
    return renk_karis(renk, "#ffffff", t)


def saydam(renk, alfa):
    """Renge saydamlık ekler (alfa 0-255)."""
    r = ImageColor.getrgb(renk)
    return "#%02x%02x%02x%02x" % (r[0], r[1], r[2], max(0, min(255, int(alfa))))


def _renk(deger):
    return None if deger in (None, "") else deger


class PilTuval:
    """tk.Canvas alt sınıflarına karıştırılır: class X(PilTuval, tk.Canvas)."""

    # ---------------------------------------------------- katmanlar

    def kare_basla(self, genislik, yukseklik, arka="#000000"):
        self._boyut = (genislik, yukseklik)
        self._resim = Image.new("RGB", (genislik, yukseklik), arka)
        self._kalem = ImageDraw.Draw(self._resim, "RGBA")
        self._olcek = 1

    def on_katman(self):
        """Arka katman bitti: resim KAT kat büyütülür (en yakın komşu: görüntü değişmez)."""
        g, h = self._boyut
        self._resim = self._resim.resize((g * KAT, h * KAT), Image.NEAREST)
        self._kalem = ImageDraw.Draw(self._resim, "RGBA")
        self._olcek = KAT

    def ust_katman(self):
        if self._olcek != 1:
            self._resim = self._resim.reduce(self._olcek)
            self._kalem = ImageDraw.Draw(self._resim, "RGBA")
            self._olcek = 1

    def kare_bitir(self):
        self.ust_katman()
        resim = self._resim
        foto = getattr(self, "_foto", None)
        if foto is not None and foto.width() == resim.width and foto.height() == resim.height:
            foto.paste(resim)
        else:
            self._foto = ImageTk.PhotoImage(resim)
            tk.Canvas.delete(self, "all")
            tk.Canvas.create_image(self, 0, 0, image=self._foto, anchor="nw")

    def resim_yapistir(self, resim, x, y):
        """Hazır bir RGBA resmi (bulunulan katmanın ölçeğinde hazırlanmış) saydamlığıyla yapıştırır."""
        self._resim.paste(resim, (int(x * self._olcek), int(y * self._olcek)), resim)

    @property
    def olcek(self):
        return self._olcek

    # ---------------------------------------------------- tk.Canvas yerine geçen çizimler

    def _duzle(self, argumanlar):
        if len(argumanlar) == 1 and isinstance(argumanlar[0], (list, tuple)):
            argumanlar = argumanlar[0]
        k = self._olcek
        duz = []
        for a in argumanlar:
            if isinstance(a, (list, tuple)):
                duz += [v * k for v in a]
            else:
                duz.append(a * k)
        return duz

    def _kalinlik(self, width):
        return max(1, round(width * self._olcek))

    def delete(self, *etiketler):
        pass                                  # her kare zaten yeni bir resimle başlar

    def create_polygon(self, *nokta, fill="black", outline="", width=1, **ayarlar):
        duz = self._duzle(nokta)
        if len(duz) < 6:
            return
        cizgi = _renk(outline)
        self._kalem.polygon(duz, fill=_renk(fill), outline=cizgi, width=self._kalinlik(width) if cizgi else 0)

    def create_line(self, *nokta, fill="black", width=1, dash=None, capstyle=None, **ayarlar):
        duz = self._duzle(nokta)
        if len(duz) < 4 or not _renk(fill):
            return
        kalinlik = self._kalinlik(width)
        noktalar = [(duz[i], duz[i + 1]) for i in range(0, len(duz) - 1, 2)]
        if dash:
            self._kesikli(noktalar, fill, kalinlik, dash)
            return
        self._kalem.line(noktalar, fill=fill, width=kalinlik, joint="curve" if len(noktalar) > 2 else None)
        if capstyle == "round" and kalinlik >= 3:
            r = kalinlik / 2
            for px, py in (noktalar[0], noktalar[-1]):
                self._kalem.ellipse((px - r, py - r, px + r, py + r), fill=fill)

    def _kesikli(self, noktalar, renk, kalinlik, dash):
        dolu, bos = dash[0] * self._olcek, (dash[1] if len(dash) > 1 else dash[0]) * self._olcek
        for (x1, y1), (x2, y2) in zip(noktalar, noktalar[1:]):
            uzunluk = math.hypot(x2 - x1, y2 - y1)
            if uzunluk < 0.01:
                continue
            ux, uy = (x2 - x1) / uzunluk, (y2 - y1) / uzunluk
            d = 0.0
            while d < uzunluk:
                son = min(uzunluk, d + dolu)
                self._kalem.line((x1 + ux * d, y1 + uy * d, x1 + ux * son, y1 + uy * son), fill=renk, width=kalinlik)
                d = son + bos

    def _kutu(self, x1, y1, x2, y2):
        k = self._olcek
        x1, x2 = sorted((x1 * k, x2 * k))
        y1, y2 = sorted((y1 * k, y2 * k))
        return x1, y1, x2, y2

    def create_rectangle(self, x1, y1, x2, y2, fill="", outline="black", width=1, dash=None, **ayarlar):
        x1, y1, x2, y2 = self._kutu(x1, y1, x2, y2)
        cizgi = _renk(outline)
        if dash and cizgi:
            if _renk(fill):
                self._kalem.rectangle((x1, y1, x2, y2), fill=fill)
            self._kesikli([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], cizgi, self._kalinlik(width), dash)
            return
        self._kalem.rectangle((x1, y1, x2, y2), fill=_renk(fill), outline=cizgi,
                              width=self._kalinlik(width) if cizgi else 0)

    def create_oval(self, x1, y1, x2, y2, fill="", outline="black", width=1, **ayarlar):
        x1, y1, x2, y2 = self._kutu(x1, y1, x2, y2)
        if x2 - x1 < 0.5 or y2 - y1 < 0.5:
            return
        cizgi = _renk(outline)
        self._kalem.ellipse((x1, y1, x2, y2), fill=_renk(fill), outline=cizgi,
                            width=self._kalinlik(width) if cizgi else 0)

    def create_arc(self, x1, y1, x2, y2, start=0, extent=90, fill="", outline="black", **ayarlar):
        x1, y1, x2, y2 = self._kutu(x1, y1, x2, y2)
        if x2 - x1 < 0.5 or y2 - y1 < 0.5:
            return
        # Tk açıları saat yönünün tersine, Pillow'unkiler saat yönünde ölçer
        self._kalem.pieslice((x1, y1, x2, y2), -(start + extent), -start, fill=_renk(fill), outline=_renk(outline))

    def yuvarlak_kutu(self, x1, y1, x2, y2, yaricap, fill=None, outline=None, width=1):
        x1, y1, x2, y2 = self._kutu(x1, y1, x2, y2)
        self._kalem.rounded_rectangle((x1, y1, x2, y2), radius=yaricap * self._olcek, fill=_renk(fill),
                                      outline=_renk(outline), width=self._kalinlik(width) if outline else 0)

    def create_text(self, x, y, text="", fill="black", font=("Segoe UI", 9), anchor="center", **ayarlar):
        """Yazı bir kez maske olarak çizilip saklanır; sonra renkle yapıştırılır (hızlı)."""
        text = str(text)
        if not text:
            return
        piksel = max(6, round(abs(font[1]) * 1.333 * self._olcek))
        capa = CAPALAR.get(anchor, "mm")
        anahtar = (text, font[0], piksel, capa)
        kayit = _yazilar.get(anahtar)
        if kayit is None:
            yt = yazi_tipi(font[0], piksel)
            sol, ust, sag, alt = yt.getbbox(text, anchor=capa)
            maske = Image.new("L", (max(1, sag - sol), max(1, alt - ust)), 0)
            ImageDraw.Draw(maske).text((-sol, -ust), text, fill=255, font=yt, anchor=capa)
            kayit = (maske, sol, ust)
            if len(_yazilar) > 3000:
                _yazilar.clear()
            _yazilar[anahtar] = kayit
        maske, sol, ust = kayit
        renk = ImageColor.getrgb(fill)
        if len(renk) == 4 and renk[3] < 255:
            maske = maske.point(lambda v, a=renk[3]: v * a // 255)
        self._resim.paste(renk[:3], (int(x * self._olcek + sol), int(y * self._olcek + ust)), maske)

    def yazi_genisligi(self, metin, aile, boyut):
        return yazi_tipi(aile, max(6, round(boyut * 1.333))).getlength(metin)
