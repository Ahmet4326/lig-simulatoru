# =============================================================================
# arayuz/sayfalar/ulusal.py
# Ulusal kupalar (Türkiye Kupası, FA Cup, Copa del Rey...): turlar ve maçlar.
# Her tur tek maç; kura her tur yeniden çekilir.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.ligler_veri import LIGLER
from oyun.ulusal_kupa import ULUSAL_KUPALAR, TURLAR, TUR_ADLARI
from arayuz.bilesenler import sayfa_basligi, yazi_etiketi, rozet_resmi, temizle, KaydirilabilirCerceve
from arayuz.sayfalar import Sayfa
from arayuz.tema import ARKA_PLAN, KART_RENGI, KART_ACIK, SOLUK_YAZI, ALTIN


class UlusalSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Ulusal Kupalar")
        secici = ttk.Frame(self)
        secici.pack(fill="x", pady=(0, 10))
        self.kodlar = {f"{ad} ({LIGLER[kod]['ulke']})": kod for kod, ad in ULUSAL_KUPALAR.items()}
        self.kupa = ttk.Combobox(secici, values=list(self.kodlar), state="readonly", width=34)
        self.kupa.current(0)
        self.kupa.pack(side="left")
        self.kupa.bind("<<ComboboxSelected>>", lambda olay: self.yenile())
        self.sampiyon = yazi_etiketi(secici, "", 11, True, renk=ALTIN, zemin=ARKA_PLAN)
        self.sampiyon.pack(side="right")
        self.ilk_acilis = True
        self.alan = KaydirilabilirCerceve(self)
        self.alan.pack(fill="both", expand=True)

    def goster(self, **ayarlar):
        if self.ilk_acilis:
            self.ilk_acilis = False
            takim = self.benim
            kod = self.durum["takimlar"][takim]["lig"] if takim else None
            for yazi, k in self.kodlar.items():
                if k == kod:
                    self.kupa.set(yazi)
        self.yenile()

    def yenile(self):
        kod = self.kodlar[self.kupa.get()]
        kupa = self.durum.get("ulusal", {}).get(kod)
        ic = self.alan.ic
        temizle(ic)
        if kupa is None:
            self.alt_yazi.configure(text="Bu kupa yeni sezonla birlikte başlayacak.")
            self.sampiyon.configure(text="", image="")
            return
        takim = self.benim
        yazi = f"{len(kupa['takimlar'])} takım · tek maç eleme, final tarafsız sahada"
        if takim in kupa["takimlar"]:
            yazi += f" · {takim}: {kupa['ilerleme'][takim]}"
        self.alt_yazi.configure(text=yazi)
        if kupa["sampiyon"]:
            self.sampiyon.configure(text=f"🏆  Şampiyon: {kupa['sampiyon']}  ", image=rozet_resmi(kupa["sampiyon"], 24),
                                    compound="right")
        else:
            self.sampiyon.configure(text="", image="")

        turlar = [tur for tur in TURLAR if tur in kupa["turlar"]] or ["son16"]
        for sutun, tur in enumerate(TURLAR):
            ic.columnconfigure(sutun, weight=1, uniform="t")
            yazi_etiketi(ic, TUR_ADLARI[tur].upper(), 9, True, renk=SOLUK_YAZI, zemin=ARKA_PLAN).grid(
                row=0, column=sutun, sticky="w", padx=6, pady=(0, 6))
            sutun_cercevesi = tk.Frame(ic, background=ARKA_PLAN)
            sutun_cercevesi.grid(row=1, column=sutun, sticky="nsew", padx=6)
            eslesmeler = kupa["turlar"].get(tur, [])
            if not eslesmeler:
                bilgi = "Kura bekleniyor"
                if tur == "on_eleme" and tur not in turlar:
                    bilgi = "Bu kupada 1. tur yok"
                yazi_etiketi(sutun_cercevesi, bilgi, 9, renk="#5a5a5a", zemin=ARKA_PLAN).pack(anchor="w", pady=4)
            for e in eslesmeler:
                self.eslesme_karti(sutun_cercevesi, e).pack(fill="x", pady=(0, 8))
        if kupa.get("bay") and "on_eleme" in kupa["turlar"]:
            yazi_etiketi(ic, "Doğrudan son 16'dan başlayanlar: " + ", ".join(kupa["bay"]), 9, renk=SOLUK_YAZI,
                         zemin=ARKA_PLAN, wraplength=1100, justify="left").grid(row=2, column=0, columnspan=5,
                                                                                 sticky="w", padx=6, pady=12)

    def eslesme_karti(self, ust, e):
        kart = tk.Frame(ust, background=KART_RENGI, highlightthickness=1, highlightbackground="#333333")
        mac = e["mac"]
        for takim, gol_anahtari in ((e["ev"], "ev_gol"), (e["dep"], "dep_gol")):
            kazandi = e["kazanan"] == takim
            zemin = KART_ACIK if kazandi else KART_RENGI
            satir = tk.Frame(kart, background=zemin, cursor="hand2")
            satir.pack(fill="x")
            renk = ALTIN if takim == self.benim else ("white" if kazandi or not mac else "#7a7a7a")
            ad = yazi_etiketi(satir, " " + takim, 9, kazandi, renk=renk, zemin=zemin, image=rozet_resmi(takim, 16),
                              compound="left", anchor="w")
            ad.pack(side="left", padx=(6, 0), pady=3, fill="x", expand=True)
            yazi_etiketi(satir, str(mac[gol_anahtari]) if mac else "", 10, True, renk=renk, zemin=zemin).pack(
                side="right", padx=8)
            for parca in (satir, ad):
                parca.bind("<Double-1>", lambda olay, t=takim: self.uyg.takim_ac(t))
        if mac:
            ek = istatistik.skor_eki(mac).strip()
            etiket = yazi_etiketi(kart, (ek or "maç detayı") + "  ›", 8, renk=SOLUK_YAZI, cursor="hand2")
            etiket.pack(anchor="w", padx=8, pady=(0, 3))
            etiket.bind("<Button-1>", lambda olay: self.uyg.mac_ac(mac))
        return kart
