# =============================================================================
# arayuz/sayfalar/merkez.py
# İstatistik merkezi:
#   Başarımlar      -> açılan ve kilitli kariyer başarımları
#   Kariyerim       -> menajer rekorları ve sezon sezon grafik (lig sırası, galibiyet oranı)
#   Tüm zamanlar    -> en golcü oyuncular, kulüplerin kupaları, milli turnuva şampiyonları
#   Zaman çizelgesi -> kariyerdeki önemli olaylar
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import basarimlar
from arayuz.bilesenler import (Tablo, sayfa_basligi, yazi_etiketi, temizle, KaydirilabilirCerceve, grafik_olustur,
                               grafigi_koyu_yap)
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, ARKA_PLAN, VURGU, BASARI_RENGI, GRAFIK_RENKLERI


class MerkezSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "İstatistik Merkezi")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Başarımlar")
        self.basarim_alani = KaydirilabilirCerceve(sekme)
        self.basarim_alani.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Kariyerim")
        self.rekorlar = tk.Frame(sekme, background=ARKA_PLAN)
        self.rekorlar.pack(fill="x")
        alan = ttk.Frame(sekme)
        alan.pack(fill="both", expand=True, pady=(10, 0))
        self.figur, self.eksen, self.tuval = grafik_olustur(alan, 9, 3.4)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Tüm zamanlar")
        sekme.columnconfigure(0, weight=1)
        sekme.columnconfigure(1, weight=1)
        sekme.rowconfigure(1, weight=1)
        yazi_etiketi(sekme, "EN GOLCÜLER (lig + Avrupa)", 8, True, renk="#7a7a7a", zemin=ARKA_PLAN).grid(
            row=0, column=0, sticky="w")
        yazi_etiketi(sekme, "KULÜPLERİN KUPALARI", 8, True, renk="#7a7a7a", zemin=ARKA_PLAN).grid(
            row=0, column=1, sticky="w", padx=(12, 0))
        self.golculer = Tablo(sekme, ("#", "Oyuncu", "Takım", "Durum", "Maç", "Gol"), {"Oyuncu": 170, "Takım": 140},
                              yukseklik=12, cift_tik=lambda s: s.get("id") and self.uyg.oyuncu_ac(s["id"]),
                              bos_yazi="Henüz gol yok")
        self.golculer.grid(row=1, column=0, sticky="nsew", pady=(4, 10))
        self.kupalar = Tablo(sekme, ("Kulüp", "Lig", "Avrupa", "Kupa", "Toplam"), {"Kulüp": 180}, yukseklik=12,
                             rozet_sutunu="Kulüp", cift_tik=lambda s: self.uyg.takim_ac(s["Kulüp"]),
                             bos_yazi="İlk sezon bitince burada görünecek")
        self.kupalar.grid(row=1, column=1, sticky="nsew", padx=(12, 0), pady=(4, 10))
        yazi_etiketi(sekme, "MİLLİ TURNUVA ŞAMPİYONLARI", 8, True, renk="#7a7a7a", zemin=ARKA_PLAN).grid(
            row=2, column=0, columnspan=2, sticky="w")
        self.turnuvalar = Tablo(sekme, ("Yıl", "Turnuva", "Şampiyon", "Finalist", "Gol kralı"),
                                {"Turnuva": 170, "Gol kralı": 220}, yukseklik=5,
                                bos_yazi="Dünya Kupası ve Avrupa Şampiyonası 4 yılda bir oynanır")
        self.turnuvalar.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=(4, 0))

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Zaman çizelgesi")
        self.cizelge_alani = KaydirilabilirCerceve(sekme)
        self.cizelge_alani.pack(fill="both", expand=True)
        self.defter.bind("<<NotebookTabChanged>>", lambda olay: self.yenile())

    def yenile(self):
        acilanlar = self.durum.get("basarimlar", {})
        toplam = len(basarimlar.TANIMLAR)
        if self.durum.get("menajer"):
            self.alt_yazi.configure(text=f"{len(acilanlar)}/{toplam} başarım açıldı")
        else:
            self.alt_yazi.configure(text="İzleyici modu: başarımlar ve kariyer istatistikleri kariyer modunda tutulur")
        secili = self.defter.index("current")
        if secili == 0:
            self.basarimlari_doldur(acilanlar)
        elif secili == 1:
            self.kariyeri_doldur()
        elif secili == 2:
            golculer = basarimlar.tum_zamanlar_golculer(self.durum, 30)
            for i, s in enumerate(golculer, start=1):
                s["#"] = i
            self.golculer.doldur(golculer)
            self.kupalar.doldur(basarimlar.kupa_sayilari(self.durum)[:40])
            self.turnuvalar.doldur(basarimlar.turnuva_sampiyonlari(self.durum))
        else:
            self.cizelgeyi_doldur()

    def basarimlari_doldur(self, acilanlar):
        ic = self.basarim_alani.ic
        temizle(ic)
        for i, (anahtar, (ad, aciklama, simge, kontrol)) in enumerate(basarimlar.TANIMLAR.items()):
            acik = anahtar in acilanlar
            kart = tk.Frame(ic, background=KART_RENGI if acik else "#202020", highlightthickness=1,
                            highlightbackground=ALTIN if acik else "#2c2c2c")
            kart.grid(row=i // 4, column=i % 4, sticky="nsew", padx=(0, 10), pady=(0, 10))
            ic.columnconfigure(i % 4, weight=1, uniform="b")
            yazi_etiketi(kart, simge if acik else "🔒", 22, zemin=kart.cget("background"),
                         renk="white" if acik else "#555555").pack(anchor="w", padx=12, pady=(10, 0))
            yazi_etiketi(kart, ad, 11, True, renk=ALTIN if acik else "#8a8a8a",
                         zemin=kart.cget("background")).pack(anchor="w", padx=12)
            yazi_etiketi(kart, aciklama, 9, renk="#cfcfcf" if acik else "#6a6a6a", zemin=kart.cget("background"),
                         wraplength=260, justify="left").pack(anchor="w", padx=12)
            alt = (f"Açıldı: {acilanlar[anahtar]['tarih']}" if acik else "Kilitli")
            yazi_etiketi(kart, alt, 8, renk=BASARI_RENGI if acik else "#555555", zemin=kart.cget("background")).pack(
                anchor="w", padx=12, pady=(4, 10))

    def kariyeri_doldur(self):
        temizle(self.rekorlar)
        rekorlar = basarimlar.menajer_rekorlari(self.durum)
        if not rekorlar:
            yazi_etiketi(self.rekorlar, "Kariyer istatistikleri ilk maçınızdan sonra burada görünecek.", 10,
                         renk=SOLUK_YAZI, zemin=ARKA_PLAN).pack(anchor="w")
        for i, (baslik, deger) in enumerate(rekorlar):
            kutu = tk.Frame(self.rekorlar, background=KART_RENGI)
            kutu.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0, 10), pady=(0, 8))
            self.rekorlar.columnconfigure(i % 3, weight=1, uniform="r")
            yazi_etiketi(kutu, baslik.upper(), 8, True, renk="#7a7a7a").pack(anchor="w", padx=12, pady=(8, 0))
            yazi_etiketi(kutu, deger, 12, True).pack(anchor="w", padx=12, pady=(0, 8))
        self.grafik_ciz()

    def grafik_ciz(self):
        """Sezon sezon galibiyet oranı (çubuk) ve lig sırası (çizgi)."""
        self.figur.clf()
        e = self.figur.add_subplot(111)
        grafigi_koyu_yap(e)
        maclar = basarimlar.maclar(self.durum)
        if not maclar:
            e.text(0.5, 0.5, "Henüz maç yok", ha="center", va="center", color=SOLUK_YAZI, transform=e.transAxes)
            self.tuval.draw_idle()
            return
        sezonlar = sorted({m["sezon"] for m in maclar})
        oranlar = []
        for s in sezonlar:
            liste = [m for m in maclar if m["sezon"] == s]
            oranlar.append(100 * sum(1 for m in liste if m["sonuc"] == "G") / len(liste))
        etiketler = [f"{s}-{str(s + 1)[2:]}" for s in sezonlar]
        e.bar(range(len(sezonlar)), oranlar, color=GRAFIK_RENKLERI[0], width=0.55, label="Galibiyet oranı %")
        for i, oran in enumerate(oranlar):
            e.text(i, oran + 1.5, f"%{oran:.0f}", ha="center", color="#dddddd", fontsize=9)
        e.set_xticks(range(len(sezonlar)))
        e.set_xticklabels(etiketler)
        e.set_ylim(0, 110)
        e.set_ylabel("Galibiyet oranı %", fontsize=9)
        siralar = {k["sezon"]: k.get("sira") for k in self.durum["menajer"].get("kariyer", []) if k.get("sira")}
        if siralar:
            e2 = e.twinx()
            xs = [i for i, s in enumerate(sezonlar) if s in siralar]
            e2.plot(xs, [siralar[sezonlar[i]] for i in xs], color=ALTIN, marker="o", linewidth=2, label="Lig sırası")
            for i in xs:
                e2.text(i, siralar[sezonlar[i]] - 0.6, f"{siralar[sezonlar[i]]}.", color=ALTIN, ha="center", fontsize=9)
            e2.set_ylim(21, 0)
            e2.set_ylabel("Lig sırası", fontsize=9, color=ALTIN)
            e2.tick_params(colors=ALTIN, labelsize=8)
            for kenar in e2.spines.values():
                kenar.set_visible(False)
        self.figur.subplots_adjust(left=0.07, right=0.93, top=0.95, bottom=0.12)
        self.tuval.draw_idle()

    def cizelgeyi_doldur(self):
        ic = self.cizelge_alani.ic
        temizle(ic)
        olaylar = basarimlar.zaman_cizelgesi(self.durum)
        if not olaylar:
            yazi_etiketi(ic, "Kariyerinizdeki önemli olaylar (kupalar, başarımlar, kulüp değişiklikleri) burada "
                             "toplanır.", 10, renk=SOLUK_YAZI, zemin=ARKA_PLAN).pack(anchor="w", pady=10)
        for zaman, simge, metin in olaylar:
            satir = tk.Frame(ic, background=ARKA_PLAN)
            satir.pack(fill="x", pady=2)
            yazi_etiketi(satir, zaman[:7], 9, renk=SOLUK_YAZI, zemin=ARKA_PLAN, width=9).pack(side="left")
            tk.Frame(satir, background=VURGU, width=3).pack(side="left", fill="y", padx=(4, 10))
            yazi_etiketi(satir, simge, 13, zemin=ARKA_PLAN).pack(side="left")
            yazi_etiketi(satir, metin, 10, zemin=ARKA_PLAN, anchor="w").pack(side="left", padx=8)
