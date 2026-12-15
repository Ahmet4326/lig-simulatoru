# =============================================================================
# arayuz/sayfalar/puan_durumu.py
# Seçilen ligin puan tablosu: Avrupa kupası ve küme düşme bölgeleri renkli,
# altında renk açıklaması. Sağda ligin gol ve asist krallığı ile hafta hafta
# sıralama grafiği.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.ligler_veri import LIGLER
from arayuz import saha
from arayuz.bilesenler import (Tablo, sayfa_basligi, grafik_olustur, grafigi_koyu_yap, bolum_basligi, temizle,
                               yazi_etiketi)
from arayuz.sayfalar import Sayfa
from arayuz.tema import ARKA_PLAN, BOLGE_ISARET_RENKLERI, SOLUK_YAZI


def lig_secici(ust, komut, ilk=None):
    """Lig seçme kutusu. Döndürür: (kutu, {görünen ad: lig kodu})"""
    adlar = {lig["ad"]: kod for kod, lig in LIGLER.items()}
    kutu = ttk.Combobox(ust, values=list(adlar), state="readonly", width=24)
    kutu.set(LIGLER[ilk or "TR"]["ad"])
    kutu.bind("<<ComboboxSelected>>", lambda olay: komut())
    return kutu, adlar


class PuanDurumu(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Puan Durumu")
        araclar = ttk.Frame(self)
        araclar.pack(fill="x", pady=(0, 8))
        self.lig, self.lig_kodlari = lig_secici(araclar, self.yenile)
        self.lig.pack(side="left")
        self.ilk_acilis = True

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)
        govde.columnconfigure(0, weight=3)
        govde.columnconfigure(1, weight=2)
        govde.rowconfigure(0, weight=1)

        sol = ttk.Frame(govde)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.tablo = Tablo(sol, ("#", "Takım", "O", "G", "B", "M", "AG", "YG", "AV", "P", "Form"),
                           {"Takım": 220, "Form": 110}, yukseklik=21, rozet_sutunu="Takım",
                           cift_tik=lambda satir: self.uyg.takim_ac(satir["Takım"]))
        for sutun in ("#", "O", "G", "B", "M", "AG", "YG", "AV", "P"):
            self.tablo.sutun_genisligi(sutun, 44)
        self.tablo.pack(fill="both", expand=True)
        self.aciklama = tk.Frame(sol, background=ARKA_PLAN)
        self.aciklama.pack(fill="x", pady=(8, 0))

        sag = ttk.Frame(govde)
        sag.grid(row=0, column=1, sticky="nsew")
        bolum_basligi(sag, "Gol krallığı", pady=(0, 4))
        self.goller = Tablo(sag, ("Oyuncu", "Takım", "Gol", "Asist"), {"Oyuncu": 150, "Takım": 130}, yukseklik=6,
                            siralanabilir=False, cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                            bos_yazi="Henüz gol yok")
        self.goller.pack(fill="x")
        bolum_basligi(sag, "Asist krallığı")
        self.asistler = Tablo(sag, ("Oyuncu", "Takım", "Asist", "Gol"), {"Oyuncu": 150, "Takım": 130}, yukseklik=5,
                              siralanabilir=False, cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                              bos_yazi="Henüz asist yok")
        self.asistler.pack(fill="x")
        bolum_basligi(sag, "İlk 5'in hafta hafta sırası")
        alan = ttk.Frame(sag)
        alan.pack(fill="both", expand=True)
        self.figur, self.eksen, self.tuval = grafik_olustur(alan, 5, 2.6)
        self.figur.subplots_adjust(left=0.08, right=0.98, top=0.95, bottom=0.14)

    def goster(self, **ayarlar):
        if self.ilk_acilis:
            self.ilk_acilis = False
            takim = self.benim
            if takim and self.durum["takimlar"][takim]["lig"]:
                self.lig.set(LIGLER[self.durum["takimlar"][takim]["lig"]]["ad"])
        if ayarlar.get("lig"):
            self.lig.set(LIGLER[ayarlar["lig"]]["ad"])
        self.yenile()

    def yenile(self):
        kod = self.lig_kodlari[self.lig.get()]
        lig = self.durum["ligler"][kod]
        self.alt_yazi.configure(text=f"{LIGLER[kod]['ulke']} · {len(lig['takimlar'])} takım · "
                                     f"{lig['hafta']}/{len(lig['fikstur'])} hafta oynandı")
        takim = self.benim
        self.tablo.doldur(istatistik.puan_tablosu_satirlari(self.durum, kod), renk_sutunu="Durum",
                          etiketler=lambda s: ("benim",) if s["Takım"] == takim else ())
        temizle(self.aciklama)
        for bolge, yazi in istatistik.bolge_aciklamalari(kod):
            tk.Label(self.aciklama, text="■", foreground=BOLGE_ISARET_RENKLERI[bolge], background=ARKA_PLAN,
                     font=("Segoe UI", 12)).pack(side="left")
            yazi_etiketi(self.aciklama, yazi, 9, renk=SOLUK_YAZI, zemin=ARKA_PLAN).pack(side="left", padx=(2, 14))
        self.goller.doldur(istatistik.oyuncu_siralamasi(self.durum, "gol", lig=kod, ilk=10))
        self.asistler.doldur(istatistik.oyuncu_siralamasi(self.durum, "asist", lig=kod, ilk=10))
        self.grafigi_ciz(kod)

    def grafigi_ciz(self, kod):
        """Şu anki ilk 5 takımın her haftadan sonraki sırasını çizer."""
        e = self.eksen
        e.clear()
        grafigi_koyu_yap(e)
        lig = self.durum["ligler"][kod]
        gecmis = lig.get("sira_gecmisi", {})
        ilk5 = [satir["Takım"] for satir in istatistik.puan_tablosu_satirlari(self.durum, kod)[:5]]
        if lig["hafta"] < 2 or not gecmis:
            e.text(0.5, 0.5, "Grafik için en az 2 hafta oynanmalı", ha="center", va="center", color=SOLUK_YAZI,
                   transform=e.transAxes)
        else:
            for takim in ilk5:
                siralar = gecmis.get(takim, [])
                e.plot(range(1, len(siralar) + 1), siralar, color=saha.takim_vurgusu(self.durum, takim),
                       linewidth=2, label=takim)
            e.invert_yaxis()
            e.set_ylim(len(lig["takimlar"]) + 0.5, 0.5)
            e.legend(fontsize=7.5, facecolor="#262626", edgecolor="#333333", labelcolor="#dddddd",
                     loc="lower right")
            e.set_xlabel("Hafta", fontsize=8)
        self.tuval.draw_idle()
