# =============================================================================
# arayuz/sayfalar/avrupa.py
# Avrupa kupaları: Şampiyonlar Ligi, Avrupa Ligi, Konferans Ligi.
#   Lig aşaması -> 36 takımlı tablo (1-8 son 16, 9-24 play-off, 25-36 elenir)
#   Eleme turları -> play-off'tan finale kura ağacı
#   Maçlar      -> kupada oynanan bütün maçlar
#   Krallıklar  -> kupanın gol ve asist krallığı
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.kupa import kupa_maclari, ELEME_TURLARI
from oyun.ligler_veri import KUPALAR, KUPA_SIRASI
from oyun.takvim import ASAMA_ADLARI, kisa_tarih
from arayuz.bilesenler import Tablo, sayfa_basligi, yazi_etiketi, rozet_resmi, temizle, KaydirilabilirCerceve
from arayuz.sayfalar import Sayfa
from arayuz.tema import ARKA_PLAN, KART_RENGI, KART_ACIK, SOLUK_YAZI, BOLGE_ISARET_RENKLERI, ALTIN


class AvrupaSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Avrupa Kupaları")
        secici = ttk.Frame(self)
        secici.pack(fill="x", pady=(0, 10))
        self.kupa = tk.StringVar(value="SL")
        for kod in KUPA_SIRASI:
            ttk.Radiobutton(secici, text=KUPALAR[kod]["ad"], value=kod, variable=self.kupa, style="Toggle.TButton",
                            command=self.yenile).pack(side="left", padx=(0, 6))
        self.sampiyon = yazi_etiketi(secici, "", 11, True, renk=ALTIN, zemin=ARKA_PLAN)
        self.sampiyon.pack(side="right")
        self.ilk_acilis = True

        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True)

        # Lig aşaması
        sekme = ttk.Frame(self.defter, padding=8)
        self.defter.add(sekme, text="Lig aşaması")
        self.tablo = Tablo(sekme, ("#", "Takım", "Ülke", "O", "G", "B", "M", "AG", "YG", "AV", "P", "Form"),
                           {"Takım": 220, "Ülke": 110, "Form": 110}, yukseklik=20, rozet_sutunu="Takım",
                           cift_tik=lambda s: self.uyg.takim_ac(s["Takım"]))
        for sutun in ("#", "O", "G", "B", "M", "AG", "YG", "AV", "P"):
            self.tablo.sutun_genisligi(sutun, 42)
        self.tablo.pack(fill="both", expand=True)
        aciklama = tk.Frame(sekme, background=ARKA_PLAN)
        aciklama.pack(fill="x", pady=(8, 0))
        for bolge, yazi in (("Son16", "1-8: Son 16"), ("Playoff", "9-24: Play-off"), ("Elenme", "25-36: Elenir")):
            tk.Label(aciklama, text="■", foreground=BOLGE_ISARET_RENKLERI[bolge], background=ARKA_PLAN,
                     font=("Segoe UI", 12)).pack(side="left")
            yazi_etiketi(aciklama, yazi, 9, renk=SOLUK_YAZI, zemin=ARKA_PLAN).pack(side="left", padx=(2, 14))

        # Eleme turları
        sekme = ttk.Frame(self.defter, padding=8)
        self.defter.add(sekme, text="Eleme turları")
        self.agac_alani = KaydirilabilirCerceve(sekme)
        self.agac_alani.pack(fill="both", expand=True)

        # Maçlar
        sekme = ttk.Frame(self.defter, padding=8)
        self.defter.add(sekme, text="Maçlar")
        self.maclar = Tablo(sekme, ("Tarih", "Aşama", "Ev sahibi", "Skor", "Deplasman"),
                            {"Aşama": 200, "Ev sahibi": 200, "Deplasman": 200}, yukseklik=20,
                            cift_tik=lambda s: self.uyg.mac_ac(s["mac"]), bos_yazi="Henüz maç oynanmadı")
        self.maclar.sutun_genisligi("Skor", 140)
        self.maclar.sutun_genisligi("Tarih", 80)
        self.maclar.pack(fill="both", expand=True)

        # Krallıklar
        sekme = ttk.Frame(self.defter, padding=8)
        self.defter.add(sekme, text="Gol ve asist krallığı")
        sekme.columnconfigure(0, weight=1)
        sekme.columnconfigure(1, weight=1)
        sekme.rowconfigure(1, weight=1)
        ttk.Label(sekme, text="Gol krallığı", style="AltBaslik.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(sekme, text="Asist krallığı", style="AltBaslik.TLabel").grid(row=0, column=1, sticky="w", padx=(14, 0))
        self.goller = Tablo(sekme, ("Oyuncu", "Takım", "Maç", "Gol", "Asist"), {"Oyuncu": 170, "Takım": 150},
                            yukseklik=18, cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]), bos_yazi="Henüz gol yok")
        self.goller.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.asistler = Tablo(sekme, ("Oyuncu", "Takım", "Maç", "Asist", "Gol"), {"Oyuncu": 170, "Takım": 150},
                              yukseklik=18, cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                              bos_yazi="Henüz asist yok")
        self.asistler.grid(row=1, column=1, sticky="nsew", padx=(14, 0), pady=(6, 0))

    def goster(self, **ayarlar):
        if self.ilk_acilis:
            self.ilk_acilis = False
            takim = self.benim
            for kod, kupa in self.durum["kupalar"].items():
                if takim in kupa["takimlar"]:
                    self.kupa.set(kod)
        self.yenile()

    def yenile(self):
        kod = self.kupa.get()
        kupa = self.durum["kupalar"][kod]
        takim = self.benim
        if kupa["sampiyon"]:
            self.sampiyon.configure(text=f"🏆  Şampiyon: {kupa['sampiyon']}", image=rozet_resmi(kupa["sampiyon"], 24),
                                    compound="right")
        else:
            self.sampiyon.configure(text="", image="")
        asama = "Lig aşaması" if kupa["mac_gunu"] < len(kupa["fikstur"]) else "Eleme turları"
        yazi = f"{len(kupa['takimlar'])} takım · {asama} · lig aşamasında {kupa['mac_gunu']}/{len(kupa['fikstur'])} maç günü"
        if takim in kupa["takimlar"]:
            yazi += f" · {takim}: {kupa['ilerleme'][takim]}"
        self.alt_yazi.configure(text=yazi)
        self.tablo.doldur(istatistik.kupa_tablosu_satirlari(self.durum, kod), renk_sutunu="Durum",
                          etiketler=lambda s: ("benim",) if s["Takım"] == takim else ())
        self.kura_agaci_ciz(kupa)
        maclar = []
        for mac in reversed(kupa_maclari(kupa)):
            asama_yazisi = mac["etiket"].split(" · ", 1)[-1]
            maclar.append({"Tarih": kisa_tarih(mac["tarih"]), "Aşama": asama_yazisi, "Ev sahibi": mac["ev"],
                           "Skor": f"{mac['ev_gol']} - {mac['dep_gol']}{istatistik.skor_eki(mac)}",
                           "Deplasman": mac["dep"], "mac": mac})
        self.maclar.doldur(maclar, etiketler=lambda s: ("benim",) if takim in (s["Ev sahibi"], s["Deplasman"]) else ())
        self.goller.doldur(istatistik.oyuncu_siralamasi(self.durum, "gol", kupa=kod, ilk=25))
        self.asistler.doldur(istatistik.oyuncu_siralamasi(self.durum, "asist", kupa=kod, ilk=25))

    # -------------------------------------------------------- kura ağacı

    def kura_agaci_ciz(self, kupa):
        ic = self.agac_alani.ic
        temizle(ic)
        if not kupa["turlar"]:
            yazi_etiketi(ic, "Eleme turlarının kurası lig aşaması bitince çekilecek.\n"
                             "Lig aşamasını 1-8. sırada bitirenler doğrudan son 16'ya, 9-24. sırada bitirenler "
                             "play-off'a kalır.", 11, renk=SOLUK_YAZI, zemin=ARKA_PLAN, justify="left").pack(
                anchor="w", pady=20, padx=10)
            return
        for sutun, asama in enumerate(ELEME_TURLARI):
            ic.columnconfigure(sutun, weight=1, uniform="tur")
            yazi_etiketi(ic, ASAMA_ADLARI[asama].upper(), 9, True, renk=SOLUK_YAZI, zemin=ARKA_PLAN).grid(
                row=0, column=sutun, sticky="w", padx=6, pady=(0, 6))
            eslesmeler = kupa["turlar"].get(asama, [])
            sutun_cercevesi = tk.Frame(ic, background=ARKA_PLAN)
            sutun_cercevesi.grid(row=1, column=sutun, sticky="nsew", padx=6)
            if not eslesmeler:
                yazi_etiketi(sutun_cercevesi, "Kura bekleniyor", 9, renk="#5a5a5a", zemin=ARKA_PLAN).pack(
                    anchor="w", pady=4)
            # Sonraki turlarda kartlar ortalansın diye aralarına boşluk koyuyorum
            bosluk = {"playoff": 4, "son16": 4, "ceyrek": 40, "yari": 112, "final": 250}[asama]
            for i, e in enumerate(eslesmeler):
                self.eslesme_karti(sutun_cercevesi, kupa, e).pack(fill="x", pady=(bosluk if i == 0 or asama in
                                                                                ("playoff", "son16") else bosluk * 2, 0))

    def eslesme_karti(self, ust, kupa, e):
        kart = tk.Frame(ust, background=KART_RENGI, highlightthickness=1, highlightbackground="#333333")
        benim = self.benim
        bitti = e["kazanan"] is not None
        for sira, takim in enumerate((e["ev1"], e["dep1"])):
            kazandi = bitti and e["kazanan"] == takim
            zemin = KART_ACIK if kazandi else KART_RENGI
            satir = tk.Frame(kart, background=zemin, cursor="hand2")
            satir.pack(fill="x")
            renk = ALTIN if takim == benim else ("white" if kazandi or not bitti else "#7a7a7a")
            ad = yazi_etiketi(satir, " " + takim, 9, kazandi, renk=renk, zemin=zemin, image=rozet_resmi(takim, 16),
                              compound="left", anchor="w")
            ad.pack(side="left", padx=(6, 0), pady=3, fill="x", expand=True)
            toplam = ""
            if e["maclar"]:
                toplam = str(e["toplam"][sira])
            yazi_etiketi(satir, toplam, 10, True, renk=renk, zemin=zemin).pack(side="right", padx=8)
            for parca in (satir, ad):
                parca.bind("<Double-1>", lambda olay, t=takim: self.uyg.takim_ac(t))
        alt = tk.Frame(kart, background=KART_RENGI)
        alt.pack(fill="x")
        durum_yazisi = "" if not e["maclar"] else "  ".join(
            f"{m['ev_gol']}-{m['dep_gol']}" for m in e["maclar"])
        son = e["maclar"][-1] if e["maclar"] else None
        if son and son.get("penaltilar"):
            durum_yazisi += f"  (pen. {son['penaltilar'][0]}-{son['penaltilar'][1]})"
        elif son and son.get("uzatma"):
            durum_yazisi += "  (uz.)"
        if durum_yazisi:
            etiket = yazi_etiketi(alt, durum_yazisi, 8, renk=SOLUK_YAZI, cursor="hand2")
            etiket.pack(anchor="w", padx=8, pady=(0, 3))
            etiket.bind("<Button-1>", lambda olay: self.uyg.mac_ac(e["maclar"][-1]))
        return kart
