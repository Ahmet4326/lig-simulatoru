# =============================================================================
# arayuz/sayfalar/gelen_kutusu.py
# Gelen kutusu: maç sonuçları, yönetimin mesajları, transfer teklifleri,
# Avrupa kupası haberleri. Solda liste, sağda seçilen haberin metni.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun.takvim import tarih_yazisi
from arayuz.bilesenler import Tablo, sayfa_basligi
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, HABER_RENKLERI, HABER_TURLERI, KALIN_YAZI_TIPI, YAZI_TIPI, SOLUK_YAZI


class GelenKutusu(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Gelen Kutusu")
        araclar = ttk.Frame(self)
        araclar.pack(fill="x", pady=(0, 8))
        ttk.Label(araclar, text="Göster:").pack(side="left")
        self.filtre = ttk.Combobox(araclar, values=["Hepsi"] + list(HABER_TURLERI.values()), state="readonly",
                                   width=14)
        self.filtre.current(0)
        self.filtre.pack(side="left", padx=8)
        self.filtre.bind("<<ComboboxSelected>>", lambda olay: self.yenile())
        ttk.Button(araclar, text="Tümünü okundu say", command=self.hepsini_oku).pack(side="right")

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)
        self.liste = Tablo(govde, ("Tarih", "Tür", "Başlık"), {"Başlık": 360}, yukseklik=20,
                           secildi=self.haber_secildi, siralanabilir=False, bos_yazi="Gelen kutunuz boş")
        self.liste.sutun_genisligi("Tarih", 90)
        self.liste.sutun_genisligi("Tür", 80)
        self.liste.agac.tag_configure("okunmamis", font=(KALIN_YAZI_TIPI, 10), foreground="#ffffff")
        for tur, renk in HABER_RENKLERI.items():
            self.liste.agac.tag_configure("tur_" + tur, foreground=renk)
        self.liste.pack(side="left", fill="both", expand=True)

        sag = tk.Frame(govde, background=KART_RENGI, width=520)
        sag.pack(side="left", fill="both", padx=(14, 0))
        sag.pack_propagate(False)
        self.serit = tk.Frame(sag, background=KART_RENGI, height=4)
        self.serit.pack(fill="x")
        self.metin = tk.Text(sag, background=KART_RENGI, foreground="#dddddd", relief="flat", wrap="word",
                             font=(YAZI_TIPI, 11), padx=22, pady=18, cursor="arrow", spacing2=3)
        self.metin.pack(fill="both", expand=True)
        self.metin.tag_configure("baslik", font=(KALIN_YAZI_TIPI, 15), foreground="white", spacing3=4)
        self.metin.tag_configure("tarih", font=(YAZI_TIPI, 9), foreground=SOLUK_YAZI, spacing3=14)
        self.metin.configure(state="disabled")

    def yenile(self):
        haberler = self.durum.get("haberler", [])
        secili_tur = self.filtre.get()
        satirlar = []
        for haber in haberler:
            tur_adi = HABER_TURLERI.get(haber["tur"], "Genel")
            if secili_tur != "Hepsi" and tur_adi != secili_tur:
                continue
            satirlar.append({"Tarih": haber["tarih"][8:10] + "." + haber["tarih"][5:7] if haber["tarih"] else "",
                             "Tür": tur_adi, "Başlık": haber["baslik"], "haber": haber})
        okunmamis = sum(1 for h in haberler if not h["okundu"])
        self.alt_yazi.configure(text=f"{len(haberler)} mesaj · {okunmamis} okunmamış")
        self.liste.doldur(satirlar, etiketler=lambda s: (("okunmamis",) if not s["haber"]["okundu"] else ())
                          + ("tur_" + s["haber"]["tur"],))
        ilk = self.liste.agac.get_children()
        if ilk and not self.liste.agac.selection():
            self.liste.agac.selection_set(ilk[0])

    def haber_secildi(self, satir):
        haber = satir["haber"]
        self.serit.configure(background=HABER_RENKLERI.get(haber["tur"], "#555"))
        self.metin.configure(state="normal")
        self.metin.delete("1.0", "end")
        self.metin.insert("end", haber["baslik"] + "\n", "baslik")
        self.metin.insert("end", (tarih_yazisi(haber["tarih"]) if haber["tarih"] else "") + "  ·  " +
                          HABER_TURLERI.get(haber["tur"], "Genel") + "\n", "tarih")
        self.metin.insert("end", haber["metin"])
        self.metin.configure(state="disabled")
        if not haber["okundu"]:
            haber["okundu"] = True
            secim = self.liste.agac.selection()
            if secim:
                etiketler = [e for e in self.liste.agac.item(secim[0], "tags") if e != "okunmamis"]
                self.liste.agac.item(secim[0], tags=etiketler)
            self.uyg.ust_cubugu_yenile()
            self.uyg.menu_isaretle()

    def hepsini_oku(self):
        for haber in self.durum.get("haberler", []):
            haber["okundu"] = True
        self.yenile()
        self.uyg.ust_cubugu_yenile()
        self.uyg.menu_isaretle()
