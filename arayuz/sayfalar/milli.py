# =============================================================================
# arayuz/sayfalar/milli.py
# Milli takımlar: dünya sıralaması (ELO), ülke kadroları ve son maçları,
# Dünya Kupası / Avrupa Şampiyonası geçmişi (gruplar ve eleme turları).
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import milli
from oyun.veriler import MEVKILER
from arayuz.bilesenler import Tablo, sayfa_basligi, yazi_etiketi, temizle, KaydirilabilirCerceve
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, KART_ACIK, SOLUK_YAZI, ALTIN, ARKA_PLAN
from arayuz.yuzler import yuz_resmi


def bayrak(ust, ulke, boyut=14):
    """Ülkenin forma renklerinde küçük iki renkli kutu."""
    ana, ikinci = milli.renk(ulke)
    kutu = tk.Frame(ust, background=ana, width=boyut + 6, height=boyut, highlightthickness=1,
                    highlightbackground="#555555")
    tk.Frame(kutu, background=ikinci, width=(boyut + 6) // 3, height=boyut).place(relx=1, rely=0, anchor="ne")
    return kutu


class MilliSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Milli Takımlar")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Dünya sıralaması")
        self.siralama = Tablo(sekme, ("#", "Ülke", "Puan", "Takım gücü", "Oyuncu"), {"Ülke": 240}, yukseklik=20,
                              cift_tik=lambda s: self.ulke_ac(s["Ülke"]))
        self.siralama.agac.tag_configure("turkiye", foreground=ALTIN)
        self.siralama.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Milli takım")
        ust_satir = ttk.Frame(sekme)
        ust_satir.pack(fill="x", pady=(0, 8))
        ttk.Label(ust_satir, text="Ülke").pack(side="left")
        self.ulke = ttk.Combobox(ust_satir, state="readonly", width=26)
        self.ulke.pack(side="left", padx=8)
        self.ulke.bind("<<ComboboxSelected>>", lambda olay: self.ulke_doldur())
        self.ulke_ozet = yazi_etiketi(ust_satir, "", 10, True, renk=ALTIN, zemin=ARKA_PLAN)
        self.ulke_ozet.pack(side="left", padx=12)
        govde = ttk.Frame(sekme)
        govde.pack(fill="both", expand=True)
        self.kadro = Tablo(govde, ("Oyuncu", "Mvk", "Yaş", "Reyting", "Kulüp", "Milli maç", "Milli gol"),
                           {"Oyuncu": 190, "Kulüp": 170}, yukseklik=16,
                           resim=lambda s: yuz_resmi(self.durum["oyuncular"][s["id"]], self.durum, 30),
                           cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]))
        self.kadro.agac.tag_configure("benim", foreground=ALTIN)
        self.kadro.pack(side="left", fill="both", expand=True)
        sag = ttk.Frame(govde)
        sag.pack(side="left", fill="both", padx=(12, 0))
        yazi_etiketi(sag, "SON MAÇLAR", 8, True, renk="#7a7a7a", zemin=ARKA_PLAN).pack(anchor="w")
        self.maclar = Tablo(sag, ("Maç", "Skor"), {"Maç": 260}, yukseklik=16, siralanabilir=False,
                            bos_yazi="Henüz maç yok")
        self.maclar.sutun_genisligi("Skor", 80)
        self.maclar.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Turnuvalar")
        ust_satir = ttk.Frame(sekme)
        ust_satir.pack(fill="x", pady=(0, 8))
        self.turnuva = ttk.Combobox(ust_satir, state="readonly", width=34)
        self.turnuva.pack(side="left")
        self.turnuva.bind("<<ComboboxSelected>>", lambda olay: self.turnuva_doldur())
        self.turnuva_ozet = yazi_etiketi(ust_satir, "", 11, True, renk=ALTIN, zemin=ARKA_PLAN)
        self.turnuva_ozet.pack(side="left", padx=14)
        self.turnuva_alani = KaydirilabilirCerceve(sekme)
        self.turnuva_alani.pack(fill="both", expand=True)
        self.defter.bind("<<NotebookTabChanged>>", lambda olay: self.yenile())

    # -------------------------------------------------------- yenileme

    def yenile(self):
        sirali = milli.siralama(self.durum)
        sonraki = milli.turnuva_yili(self.durum["sezon"])
        yazi = f"{len(sirali)} milli takım"
        if sonraki:
            yazi += f" · bu sezonun sonunda {self.durum['sezon'] + 1} {milli.TURNUVALAR[sonraki]} oynanacak"
        self.alt_yazi.configure(text=yazi)
        secili = self.defter.index("current")
        if secili == 0:
            kadrolar = self.durum["milli"]["kadrolar"]
            self.siralama.doldur([{"#": i, "Ülke": u, "Puan": elo, "Takım gücü": guc, "Oyuncu": len(kadrolar[u])}
                                  for i, (u, elo, guc) in enumerate(sirali, start=1)],
                                 etiketler=lambda s: ("turkiye",) if s["Ülke"] == "Türkiye" else ())
        elif secili == 1:
            ulkeler = [u for u, elo, guc in sirali]
            self.ulke.configure(values=ulkeler)
            if self.ulke.get() not in ulkeler:
                self.ulke.set("Türkiye" if "Türkiye" in ulkeler else ulkeler[0])
            self.ulke_doldur()
        else:
            gecmis = self.durum.get("gecmis", {}).get("turnuvalar", [])
            adlar = [f"{k['yil']} {k['ad']}" for k in reversed(gecmis)]
            self.turnuva.configure(values=adlar)
            if adlar and self.turnuva.get() not in adlar:
                self.turnuva.set(adlar[0])
            self.turnuva_doldur()

    def ulke_ac(self, ulke):
        self.ulke.set(ulke)
        self.defter.select(1)

    def ulke_doldur(self):
        ulke = self.ulke.get()
        bilgi = self.durum["milli"]
        if ulke not in bilgi["kadrolar"]:
            return
        sira = next(i for i, (u, e, g) in enumerate(milli.siralama(self.durum), start=1) if u == ulke)
        self.ulke_ozet.configure(text=f"Dünya sıralaması: {sira}.  ·  Puan {bilgi['elo'][ulke]}  ·  "
                                      f"Takım gücü {bilgi['guc'][ulke]}")
        benim = self.benim
        sirasi = {m: i for i, m in enumerate(MEVKILER)}
        satirlar = []
        for oyuncu_id in bilgi["kadrolar"][ulke]:
            o = self.durum["oyuncular"].get(oyuncu_id)
            if o is None:
                continue
            m = o.get("milli", {"mac": 0, "gol": 0})
            satirlar.append({"Oyuncu": o["ad"], "Mvk": o["mevki"], "Yaş": o["yas"], "Reyting": o["guc"],
                             "Kulüp": o["takim"], "Milli maç": m["mac"], "Milli gol": m["gol"], "id": oyuncu_id,
                             "sira": (sirasi[o["mevki"]], -o["guc"])})
        satirlar.sort(key=lambda s: s["sira"])
        self.kadro.doldur(satirlar, etiketler=lambda s: ("benim",) if s["Kulüp"] == benim else ())
        maclar = [m for m in reversed(bilgi["maclar"]) if ulke in (m["ev"], m["dep"])][:20]
        self.maclar.doldur([{"Maç": f"{m['ev']} - {m['dep']}",
                             "Skor": f"{m['ev_gol']} - {m['dep_gol']}" + (" (p)" if m.get("penaltilar") else "")}
                            for m in maclar])

    # -------------------------------------------------------- turnuvalar

    def turnuva_doldur(self):
        ic = self.turnuva_alani.ic
        temizle(ic)
        gecmis = self.durum.get("gecmis", {}).get("turnuvalar", [])
        kayit = next((k for k in gecmis if f"{k['yil']} {k['ad']}" == self.turnuva.get()), None)
        if kayit is None:
            self.turnuva_ozet.configure(text="")
            sonraki = milli.turnuva_yili(self.durum["sezon"])
            yazi = ("Henüz turnuva oynanmadı. Dünya Kupası ve Avrupa Şampiyonası 4 yılda bir, sezon bittikten sonraki "
                    "yazda oynanır.")
            if sonraki:
                yazi += f"\n\nBu sezonun sonunda {self.durum['sezon'] + 1} {milli.TURNUVALAR[sonraki]} oynanacak."
            yazi_etiketi(ic, yazi, 11, renk=SOLUK_YAZI, zemin=ARKA_PLAN, justify="left").pack(anchor="w", pady=20)
            return
        kral = kayit["gol_krali"]
        self.turnuva_ozet.configure(text=f"🏆 {kayit['sampiyon']}  ·  finalist {kayit['finalist']}" +
                                         (f"  ·  gol kralı {kral['ad']} ({kral['gol']})" if kral else ""))
        # Gruplar
        yazi_etiketi(ic, "GRUPLAR", 9, True, renk=SOLUK_YAZI, zemin=ARKA_PLAN).grid(row=0, column=0, sticky="w")
        gruplar = tk.Frame(ic, background=ARKA_PLAN)
        gruplar.grid(row=1, column=0, sticky="nw", pady=(4, 14))
        for i, (harf, grup) in enumerate(kayit["gruplar"].items()):
            kart = tk.Frame(gruplar, background=KART_RENGI)
            kart.grid(row=i // 4, column=i % 4, sticky="nw", padx=(0, 10), pady=(0, 10))
            yazi_etiketi(kart, f"{harf} Grubu", 10, True, renk=ALTIN).grid(row=0, column=0, columnspan=4, sticky="w",
                                                                            padx=10, pady=(6, 2))
            for j, ulke in enumerate(grup["sira"], start=1):
                s = grup["tablo"][ulke]
                renk = "white" if j <= 2 else SOLUK_YAZI
                bayrak(kart, ulke).grid(row=j, column=0, padx=(10, 6), pady=1)
                yazi_etiketi(kart, ulke, 9, j <= 2, renk=renk, width=16, anchor="w").grid(row=j, column=1, sticky="w")
                yazi_etiketi(kart, f"{s['AG']}-{s['YG']}", 9, renk=SOLUK_YAZI, width=5).grid(row=j, column=2)
                yazi_etiketi(kart, str(s["P"]), 10, True, renk=renk, width=3).grid(row=j, column=3, padx=(0, 8))
        # Eleme turları
        yazi_etiketi(ic, "ELEME TURLARI", 9, True, renk=SOLUK_YAZI, zemin=ARKA_PLAN).grid(row=2, column=0, sticky="w")
        eleme = tk.Frame(ic, background=ARKA_PLAN)
        eleme.grid(row=3, column=0, sticky="nw", pady=(4, 10))
        for sutun, tur_adi in enumerate(("Son 16", "Çeyrek final", "Yarı final", "Final")):
            kolon = tk.Frame(eleme, background=ARKA_PLAN)
            kolon.grid(row=0, column=sutun, sticky="n", padx=(0, 10))
            yazi_etiketi(kolon, tur_adi.upper(), 8, True, renk="#7a7a7a", zemin=ARKA_PLAN).pack(anchor="w")
            bosluk = {"Son 16": 0, "Çeyrek final": 22, "Yarı final": 66, "Final": 150}[tur_adi]
            for k, m in enumerate(kayit["eleme"].get(tur_adi, [])):
                kart = tk.Frame(kolon, background=KART_RENGI, highlightthickness=1, highlightbackground="#333333")
                kart.pack(fill="x", pady=(bosluk if k == 0 else bosluk * 2 + 6, 0) if bosluk else (4, 0))
                for ulke, gol in ((m["ev"], m["ev_gol"]), (m["dep"], m["dep_gol"])):
                    kazandi = m["kazanan"] == ulke
                    satir = tk.Frame(kart, background=KART_ACIK if kazandi else KART_RENGI)
                    satir.pack(fill="x")
                    bayrak(satir, ulke, 10).pack(side="left", padx=(6, 4), pady=3)
                    yazi_etiketi(satir, ulke, 9, kazandi, renk="white" if kazandi else "#8a8a8a",
                                 zemin=KART_ACIK if kazandi else KART_RENGI, width=15, anchor="w").pack(side="left")
                    yazi_etiketi(satir, str(gol), 10, True, zemin=KART_ACIK if kazandi else KART_RENGI).pack(
                        side="right", padx=6)
                if m.get("penaltilar"):
                    yazi_etiketi(kart, f"pen. {m['penaltilar'][0]}-{m['penaltilar'][1]}", 8, renk=SOLUK_YAZI).pack(
                        anchor="w", padx=8)
                elif m.get("uzatma"):
                    yazi_etiketi(kart, "uzatmada", 8, renk=SOLUK_YAZI).pack(anchor="w", padx=8)
