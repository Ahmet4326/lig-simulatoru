# =============================================================================
# arayuz/sayfalar/oyuncular.py
# Oyuncu sıralamaları (gol, asist, ortalama puan, reyting, değer, gelişim,
# genç yetenekler) lig ya da Avrupa kupası bazında, Altın Top yarışı ve
# oyuncu arama (yazdıkça öneri). Bir oyuncuya çift tıklayınca profili açılır.
# =============================================================================

from tkinter import ttk

from oyun import istatistik
from oyun.ligler_veri import LIGLER, KUPALAR, KUPA_SIRASI
from arayuz import saha
from arayuz.bilesenler import (Tablo, sayfa_basligi, grafik_olustur, grafigi_koyu_yap, oneri_listesi_bagla)
from arayuz.sayfalar import Sayfa
from arayuz.tema import SOLUK_YAZI

# Her ölçütte grafikte gösterilecek değer
GRAFIK_DEGERLERI = {"gol": ("Gol", "Gol"), "asist": ("Asist", "Asist"), "kart": ("Sarı", "Sarı kart"),
                    "puan": ("Ort. Puan", "Ortalama puan"), "reyting": ("Reyting", "Reyting"),
                    "deger": ("deger", "Piyasa değeri (M€)"), "gelisim": ("Değişim", "Reyting değişimi"),
                    "genc": ("Pot.", "Potansiyel"), "altin": ("Puan", "Altın Top puanı")}


class OyuncularSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Oyuncular")
        araclar = ttk.Frame(self)
        araclar.pack(fill="x", pady=(0, 10))
        ttk.Label(araclar, text="Sıralama").grid(row=0, column=0, sticky="w")
        self.kriterler = dict(istatistik.KRITERLER)
        self.kriterler["Altın Top yarışı"] = "altin"
        self.kriter = ttk.Combobox(araclar, values=list(self.kriterler), state="readonly", width=32)
        self.kriter.current(0)
        self.kriter.grid(row=1, column=0, padx=(0, 12))
        ttk.Label(araclar, text="Yarışma").grid(row=0, column=1, sticky="w")
        self.kapsamlar = {"Bütün ligler": (None, None)}
        self.kapsamlar.update({lig["ad"]: (kod, None) for kod, lig in LIGLER.items()})
        self.kapsamlar.update({KUPALAR[kod]["ad"]: (None, kod) for kod in KUPA_SIRASI})
        self.kapsam = ttk.Combobox(araclar, values=list(self.kapsamlar), state="readonly", width=24)
        self.kapsam.current(0)
        self.kapsam.grid(row=1, column=1, padx=(0, 12))
        for kutu in (self.kriter, self.kapsam):
            kutu.bind("<<ComboboxSelected>>", lambda olay: self.yenile())
        ttk.Label(araclar, text="Oyuncu ara").grid(row=0, column=2, sticky="w")
        self.arama = ttk.Entry(araclar, width=30)
        self.arama.grid(row=1, column=2)
        oneri_listesi_bagla(self.arama, self.oneriler, self.uyg.oyuncu_ac)

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)
        govde.columnconfigure(0, weight=3)
        govde.columnconfigure(1, weight=2)
        govde.rowconfigure(0, weight=1)
        self.tablo = Tablo(govde, ("#", "Oyuncu", "Takım", "Mvk", "Yaş", "Reyting", "Değer", "Maç", "Gol", "Asist",
                                   "Ort. Puan", "Sarı", "Kırmızı"),
                           {"Oyuncu": 170, "Takım": 160}, yukseklik=22, rozet_sutunu="Takım",
                           cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                           bos_yazi="Bu sıralama için henüz yeterli maç oynanmadı")
        for sutun, genislik in (("#", 36), ("Mvk", 44), ("Yaş", 44), ("Değer", 80), ("Ort. Puan", 70)):
            self.tablo.sutun_genisligi(sutun, genislik)
        self.tablo.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        alan = ttk.Frame(govde)
        alan.grid(row=0, column=1, sticky="nsew")
        self.figur, self.eksen, self.tuval = grafik_olustur(alan, 5, 5)
        self.figur.subplots_adjust(left=0.36, right=0.95, top=0.93, bottom=0.07)

    def oneriler(self, yazilan):
        sonuc = []
        for oyuncu_id in istatistik.oyuncu_ara(self.durum, yazilan, 8):
            o = self.durum["oyuncular"][oyuncu_id]
            sonuc.append((f"{o['ad']}  ·  {o['takim']}  ·  {o['mevki']} {o['guc']}", oyuncu_id))
        return sonuc

    def yenile(self):
        kriter = self.kriterler[self.kriter.get()]
        lig, kupa = self.kapsamlar[self.kapsam.get()]
        if kriter == "altin":
            satirlar = istatistik.altin_top_yarisi(self.durum, 30)
            self.alt_yazi.configure(text="Yılın oyuncusu yarışı: lig ve Avrupa performansı, goller ve kupa başarısı")
        else:
            en_az = 5 if kriter == "puan" and not kupa else (3 if kriter == "puan" else 1)
            satirlar = istatistik.oyuncu_siralamasi(self.durum, kriter, lig=lig, kupa=kupa, ilk=50, en_az_mac=en_az)
            self.alt_yazi.configure(text=f"{self.kriter.get()} · {self.kapsam.get()}")
        for sira, satir in enumerate(satirlar, start=1):
            satir["#"] = sira
        takim = self.benim
        self.tablo.doldur(satirlar, etiketler=lambda s: ("benim",) if s["Takım"] == takim else ())
        self.grafigi_ciz(satirlar[:12], kriter)

    def grafigi_ciz(self, satirlar, kriter):
        e = self.eksen
        e.clear()
        grafigi_koyu_yap(e)
        e.grid(axis="y", visible=False)
        e.grid(axis="x", color="#333333")
        anahtar, baslik = GRAFIK_DEGERLERI[kriter]
        if not satirlar:
            e.text(0.5, 0.5, "Veri yok", ha="center", va="center", color=SOLUK_YAZI, transform=e.transAxes)
            self.tuval.draw_idle()
            return

        def deger(satir):
            d = satir.get(anahtar, 0)
            if isinstance(d, str):
                d = d.replace("+", "")
                try:
                    return float(d)
                except ValueError:
                    return 0
            return d
        degerler = [deger(s) for s in satirlar][::-1]
        adlar = [f"{s['Oyuncu']}" for s in satirlar][::-1]
        renkler = [saha.takim_vurgusu(self.durum, s["Takım"]) for s in satirlar][::-1]
        e.barh(range(len(degerler)), degerler, color=renkler, height=0.66)
        e.set_yticks(range(len(degerler)))
        e.set_yticklabels(adlar, fontsize=8.5, color="#dddddd")
        for i, d in enumerate(degerler):
            e.text(d, i, f"  {d:g}", va="center", color="#dddddd", fontsize=8)
        e.set_title(baslik, color="#dddddd", fontsize=10, loc="left")
        e.set_xlim(0, max(degerler) * 1.15 if max(degerler) > 0 else 1)
        self.tuval.draw_idle()
