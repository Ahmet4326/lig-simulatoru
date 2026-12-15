# =============================================================================
# arayuz/mac_detay.py
#   mac_detay_penceresi() -> bir maçın detayı: kadrolar (saha), istatistikler,
#                            olaylar ve oyuncu puanları sekmeleri
#   CanliMac              -> menajerin maçını dakika dakika "canlı" izletir.
#                            Maç motoru sonucu önceden hesaplar; bu pencere olayları
#                            sırayla gösterir (tkinter'in after() zamanlayıcısıyla).
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from arayuz import saha
from arayuz.bilesenler import (yazi_etiketi, rozet_resmi, grafik_olustur, Tablo, puan_etiketi)
from arayuz.tema import (ARKA_PLAN, KART_RENGI, SOLUK_YAZI, CIZGI_RENGI, VURGU, ALTIN, baslik_cubugunu_koyu_yap,
                         KALIN_YAZI_TIPI, YAZI_TIPI)


def mac_alt_yazisi(sonuc):
    """Skorun altındaki yazı: yarışma, aşama ve (varsa) uzatma / penaltı / toplam skor."""
    return sonuc.get("etiket", "") + istatistik.skor_eki(sonuc)


def skorbord_yap(ust, durum, sonuc, ev_gol=None, dep_gol=None):
    """Maçın üst kısmı: iki yanda logo, takım adı, diziliş ve hoca; ortada skor.
    Döndürür: skor etiketi (canlı maçta güncellemek için) ve alt yazı etiketi"""
    kart = tk.Frame(ust, background=KART_RENGI)
    kart.pack(fill="x")
    kart.columnconfigure(2, weight=1)
    hocalar = sonuc.get("hocalar", {"ev": "", "dep": ""})
    mentalite = sonuc.get("mentalite", {})

    for taraf, logo_sutunu, yazi_sutunu, hiza in (("ev", 0, 1, "w"), ("dep", 4, 3, "e")):
        tk.Label(kart, image=rozet_resmi(sonuc[taraf], 56), background=KART_RENGI).grid(
            row=0, column=logo_sutunu, rowspan=2, padx=16, pady=10)
        yazi_etiketi(kart, sonuc[taraf], 15, True).grid(row=0, column=yazi_sutunu, sticky=hiza + "s")
        alt_yazi = sonuc["dizilis"][taraf]
        if mentalite.get(taraf):
            alt_yazi += " · " + mentalite[taraf]
        if hocalar.get(taraf):
            alt_yazi += "   ·   TD " + hocalar[taraf]
        yazi_etiketi(kart, alt_yazi, 9, renk=SOLUK_YAZI).grid(row=1, column=yazi_sutunu, sticky=hiza + "n")

    ev_gol = sonuc["ev_gol"] if ev_gol is None else ev_gol
    dep_gol = sonuc["dep_gol"] if dep_gol is None else dep_gol
    skor = yazi_etiketi(kart, f"{ev_gol}  -  {dep_gol}", 26, True, renk="white")
    skor.grid(row=0, column=2, sticky="s")
    alt = yazi_etiketi(kart, mac_alt_yazisi(sonuc), 9, renk=SOLUK_YAZI)
    alt.grid(row=1, column=2, sticky="n")
    return skor, alt


def takim_kulubesi_yap(ust, durum, sonuc, taraf, renk):
    """Sahanın yanındaki panel: teknik direktör ve yedek oyuncular."""
    panel = tk.Frame(ust, background=KART_RENGI, width=210)
    panel.pack_propagate(False)
    icerik = tk.Frame(panel, background=KART_RENGI)
    icerik.pack(fill="both", expand=True, padx=14, pady=12)

    yazi_etiketi(icerik, "TEKNİK DİREKTÖR", 8, True, renk=SOLUK_YAZI).pack(anchor="w")
    yazi_etiketi(icerik, sonuc.get("hocalar", {}).get(taraf, "") or "-", 11, True).pack(anchor="w", pady=(2, 10))
    tk.Frame(icerik, height=1, background=CIZGI_RENGI).pack(fill="x", pady=(0, 10))

    yazi_etiketi(icerik, "YEDEKLER", 8, True, renk=SOLUK_YAZI).pack(anchor="w", pady=(0, 4))
    yedekler = sonuc.get("yedekler", {}).get(taraf, [])
    if len(yedekler) == 0:
        yazi_etiketi(icerik, "Kayıt yok", 9, renk=SOLUK_YAZI).pack(anchor="w")
    for oyuncu_id in yedekler:
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is None:
            continue        # o zamandan beri emekli olmuş
        satir = tk.Frame(icerik, background=KART_RENGI)
        satir.pack(fill="x", pady=1)
        yazi_etiketi(satir, str(oyuncu["forma_no"]), 10, True, renk=renk, width=3, anchor="e").pack(side="left")
        yazi_etiketi(satir, saha.kisa_ad(oyuncu["ad"]), anchor="w").pack(side="left", padx=(8, 0))
        yazi_etiketi(satir, oyuncu["mevki"], 8, renk=SOLUK_YAZI).pack(side="right")
    return panel


def cizim_sekmesi_ekle(defter, baslik, cizim, genislik=8.0, yukseklik=5.6, kenar=90):
    """Ortalanmış tek bir grafik olan sekme ekler. cizim: eksen alan fonksiyon"""
    sekme = ttk.Frame(defter, padding=8)
    defter.add(sekme, text=baslik)
    alan = tk.Frame(sekme, background=ARKA_PLAN)
    alan.pack(fill="both", expand=True, padx=kenar, pady=(6, 0))
    figur, eksen, tuval = grafik_olustur(alan, genislik, yukseklik)
    figur.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    cizim(eksen)
    tuval.draw()
    return sekme


def oyuncu_puan_tablosu(ust, durum, sonuc, taraf, oyuncu_ac=None):
    """Bir takımın ilk 11'ini maç puanlarıyla tabloda gösterir. Maçın adamı ★ ile işaretli."""
    cerceve = ttk.Frame(ust)
    renk = saha.mac_renkleri(durum, sonuc["ev"], sonuc["dep"])[taraf]["vurgu"]
    yazi_etiketi(cerceve, "  " + sonuc[taraf] + "  ·  " + sonuc["dizilis"][taraf], 11, True, renk=renk,
                 zemin=ARKA_PLAN, image=rozet_resmi(sonuc[taraf], 20), compound="left").pack(anchor="w", pady=(0, 6))
    tablo = Tablo(cerceve, ("No", "Oyuncu", "Mvk", "Reyting", "Puan"), {"Oyuncu": 190}, yukseklik=11,
                  cift_tik=(lambda satir: oyuncu_ac(satir["id"])) if oyuncu_ac else None)
    tablo.sutun_genisligi("No", 40)
    tablo.pack(fill="both", expand=True)
    satirlar = []
    for satir in istatistik.oyuncu_puan_satirlari(durum, sonuc, taraf):
        satir = dict(satir, Mvk=satir["Mevki"])
        if satir["id"] == sonuc["mac_adami"]:
            satir["Oyuncu"] = "★ " + satir["Oyuncu"]
        satirlar.append(satir)
    tablo.doldur(satirlar, etiketler=lambda s: puan_etiketi(s["Puan"]))
    return cerceve


def mac_detay_alani(ust, durum, sonuc, oyuncu_ac=None):
    """Maç detayını sekmelerle gösterir: Kadrolar (saha), İstatistikler, Olaylar, Oyuncular."""
    skorbord_yap(ust, durum, sonuc)
    defter = ttk.Notebook(ust)
    defter.pack(fill="both", expand=True, pady=(8, 0))

    sekme = ttk.Frame(defter, padding=8)
    defter.add(sekme, text="Kadrolar")
    renkler = saha.mac_renkleri(durum, sonuc["ev"], sonuc["dep"])
    takim_kulubesi_yap(sekme, durum, sonuc, "ev", renkler["ev"]["vurgu"]).pack(side="left", fill="y")
    takim_kulubesi_yap(sekme, durum, sonuc, "dep", renkler["dep"]["vurgu"]).pack(side="right", fill="y")
    orta = ttk.Frame(sekme)
    orta.pack(side="left", fill="both", expand=True, padx=8)
    figur, eksen, tuval = grafik_olustur(orta, 6.4, 4.3)
    figur.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    saha.saha_ciz(eksen, durum, sonuc)
    tuval.draw()

    cizim_sekmesi_ekle(defter, "İstatistikler", lambda e: saha.istatistik_ciz(e, durum, sonuc))
    cizim_sekmesi_ekle(defter, "Olaylar", lambda e: saha.olaylar_ciz(e, durum, sonuc))

    oyuncular = ttk.Frame(defter, padding=10)
    defter.add(oyuncular, text="Oyuncular")
    oyuncu_puan_tablosu(oyuncular, durum, sonuc, "ev", oyuncu_ac).pack(side="left", fill="both", expand=True,
                                                                        padx=(0, 8))
    oyuncu_puan_tablosu(oyuncular, durum, sonuc, "dep", oyuncu_ac).pack(side="left", fill="both", expand=True,
                                                                         padx=(8, 0))
    return defter


def yeni_pencere(ana, baslik, boyut="1120x780"):
    pencere = tk.Toplevel(ana)
    pencere.title(baslik)
    pencere.geometry(boyut)
    pencere.configure(background=ARKA_PLAN)
    pencere.transient(ana)
    baslik_cubugunu_koyu_yap(pencere)
    pencere.bind("<Escape>", lambda olay: pencere.destroy())
    return pencere


def mac_detay_penceresi(ana, durum, sonuc, oyuncu_ac=None):
    """Maç detayını yeni bir pencerede gösterir."""
    pencere = yeni_pencere(ana, istatistik.skor_metni(sonuc))
    zemin = ttk.Frame(pencere, padding=12)
    zemin.pack(fill="both", expand=True)
    mac_detay_alani(zemin, durum, sonuc, oyuncu_ac)
    return pencere


# ------------------------------------------------------------ canlı maç

OLAY_SIMGELERI = {"GOL": "⚽", "Sakatlık": "✚"}
HIZLAR = {"Yavaş": 140, "Normal": 70, "Hızlı": 25}      # bir dakikanın kaç milisaniye süreceği


class CanliMac:
    """Menajerin maçını canlı anlatım gibi gösteren pencere.
    Skor, dakika, ilerleme çubuğu ve olay akışı; bittiğinde maç detayına geçilebilir."""

    def __init__(self, ana, durum, sonuc, oyuncu_ac=None, bitince=None):
        self.ana = ana
        self.durum = durum
        self.sonuc = sonuc
        self.oyuncu_ac = oyuncu_ac
        self.bitince = bitince
        self.dakika = 0
        self.son_dakika = 120 if sonuc.get("uzatma") else 90
        self.ev_gol = self.dep_gol = 0
        self.olaylar = istatistik.mac_olaylari(sonuc)
        self.sira = 0
        self.hiz = tk.StringVar(value="Normal")
        self.zamanlayici = None

        self.pencere = yeni_pencere(ana, "Canlı: " + sonuc["ev"] + " - " + sonuc["dep"], "860x640")
        self.pencere.protocol("WM_DELETE_WINDOW", self.kapat)
        zemin = ttk.Frame(self.pencere, padding=12)
        zemin.pack(fill="both", expand=True)
        self.skor, self.alt = skorbord_yap(zemin, durum, sonuc, 0, 0)

        orta = tk.Frame(zemin, background=ARKA_PLAN)
        orta.pack(fill="x", pady=(10, 6))
        self.dakika_yazisi = yazi_etiketi(orta, "0'", 20, True, renk=VURGU, zemin=ARKA_PLAN)
        self.dakika_yazisi.pack(side="left")
        self.ilerleme = ttk.Progressbar(orta, maximum=self.son_dakika, mode="determinate")
        self.ilerleme.pack(side="left", fill="x", expand=True, padx=14)
        for ad in HIZLAR:
            ttk.Radiobutton(orta, text=ad, value=ad, variable=self.hiz, style="Toggle.TButton").pack(side="left", padx=2)
        self.atla_dugmesi = ttk.Button(orta, text="Sona atla", command=self.sona_atla)
        self.atla_dugmesi.pack(side="left", padx=(8, 0))

        renkler = saha.mac_renkleri(durum, sonuc["ev"], sonuc["dep"])
        self.akis = tk.Text(zemin, background=KART_RENGI, foreground="#e0e0e0", relief="flat", wrap="word",
                            font=(YAZI_TIPI, 11), padx=16, pady=12, height=18, cursor="arrow")
        self.akis.pack(fill="both", expand=True)
        self.akis.tag_configure("dakika", foreground=SOLUK_YAZI, font=(KALIN_YAZI_TIPI, 10))
        self.akis.tag_configure("gol_ev", foreground=renkler["ev"]["vurgu"], font=(KALIN_YAZI_TIPI, 12))
        self.akis.tag_configure("gol_dep", foreground=renkler["dep"]["vurgu"], font=(KALIN_YAZI_TIPI, 12))
        self.akis.tag_configure("bilgi", foreground=ALTIN, font=(KALIN_YAZI_TIPI, 10))
        self.akis.tag_configure("normal", foreground="#d0d0d0")
        self.akis.tag_configure("kart_sari", foreground="#f2c12e", font=(KALIN_YAZI_TIPI, 12))
        self.akis.tag_configure("kart_kirmizi", foreground="#e03131", font=(KALIN_YAZI_TIPI, 12))
        self.akis.configure(state="disabled")

        self.alt_cubuk = ttk.Frame(zemin)
        self.alt_cubuk.pack(fill="x", pady=(10, 0))
        self.detay_dugmesi = ttk.Button(self.alt_cubuk, text="Maç detayı", style="Accent.TButton",
                                        command=self.detay_ac, state="disabled")
        self.detay_dugmesi.pack(side="right")
        ttk.Button(self.alt_cubuk, text="Kapat", command=self.kapat).pack(side="right", padx=8)

        self.yaz("0'", f"Hakemin düdüğüyle maç başladı! {sonuc['ev']} - {sonuc['dep']}", "bilgi")
        self.zamanlayici = self.pencere.after(400, self.ilerle)

    def yaz(self, dakika, metin, etiket="normal"):
        self.akis.configure(state="normal")
        self.akis.insert("end", f"{dakika:>5}   ", "dakika")
        self.akis.insert("end", metin + "\n", etiket)
        self.akis.see("end")
        self.akis.configure(state="disabled")

    def olaylari_yaz(self):
        """Şu ana kadarki dakikaya gelen bütün olayları akışa yazar."""
        while self.sira < len(self.olaylar) and self.olaylar[self.sira][0] <= self.dakika:
            dakika, tur, aciklama, takim = self.olaylar[self.sira]
            self.sira += 1
            taraf = "ev" if takim == self.sonuc["ev"] else "dep"
            simge = OLAY_SIMGELERI.get(tur, "")
            if tur.startswith("Kırmızı") or tur == "Sarı":
                # Kart emojileri tkinter'da çizilemiyor; renkli kare kullanıyorum
                self.akis.configure(state="normal")
                self.akis.insert("end", f"{dakika}'".rjust(5) + "   ", "dakika")
                self.akis.insert("end", "■  ", "kart_sari" if tur == "Sarı" else "kart_kirmizi")
                if tur == "Sarı":
                    metin = f"{aciklama} ({takim}) sarı kart gördü."
                elif tur == "Kırmızı":
                    metin = f"{aciklama} ({takim}) kırmızı kartla oyundan atıldı!"
                else:
                    metin = f"{aciklama} ({takim}) ikinci sarı karttan kırmızı kartla oyundan atıldı!"
                self.akis.insert("end", metin + "\n", "normal")
                self.akis.see("end")
                self.akis.configure(state="disabled")
                continue
            if tur == "GOL":
                if taraf == "ev":
                    self.ev_gol += 1
                else:
                    self.dep_gol += 1
                self.skor.configure(text=f"{self.ev_gol}  -  {self.dep_gol}")
                self.yaz(f"{dakika}'", f"{simge}  GOOOL! {takim}: {aciklama}   [{self.ev_gol}-{self.dep_gol}]",
                         "gol_" + taraf)
            else:
                self.yaz(f"{dakika}'", f"{simge}  {aciklama} ({takim}) sakatlandı ve oyuna devam edemiyor.")

    def ilerle(self):
        self.dakika += 1
        self.olaylari_yaz()
        self.dakika_yazisi.configure(text=f"{self.dakika}'")
        self.ilerleme["value"] = self.dakika
        if self.dakika == 45:
            self.yaz("45'", f"İlk yarı sona erdi.  {self.ev_gol} - {self.dep_gol}", "bilgi")
        elif self.dakika == 90 and self.son_dakika == 120:
            self.yaz("90'", f"Normal süre berabere bitti ({self.ev_gol} - {self.dep_gol}). Uzatmalar oynanacak!",
                     "bilgi")
        if self.dakika >= self.son_dakika:
            self.bitir()
            return
        self.zamanlayici = self.pencere.after(HIZLAR[self.hiz.get()], self.ilerle)

    def sona_atla(self):
        if self.zamanlayici is not None:
            self.pencere.after_cancel(self.zamanlayici)
        self.dakika = self.son_dakika
        self.olaylari_yaz()
        self.dakika_yazisi.configure(text=f"{self.dakika}'")
        self.ilerleme["value"] = self.dakika
        self.bitir()

    def bitir(self):
        self.zamanlayici = None
        sonuc = self.sonuc
        self.skor.configure(text=f"{sonuc['ev_gol']}  -  {sonuc['dep_gol']}")
        self.yaz("MS", f"Maç sona erdi: {istatistik.skor_metni(sonuc)}{istatistik.skor_eki(sonuc)}", "bilgi")
        if sonuc.get("penaltilar"):
            kazanan = sonuc["ev"] if sonuc["penaltilar"][0] > sonuc["penaltilar"][1] else sonuc["dep"]
            self.yaz("PEN", f"Penaltılar: {sonuc['penaltilar'][0]} - {sonuc['penaltilar'][1]} · "
                            f"Kazanan {kazanan}!", "bilgi")
        mac_adami = self.durum["oyuncular"].get(sonuc["mac_adami"])
        if mac_adami:
            self.yaz("★", f"Maçın adamı: {mac_adami['ad']} ({mac_adami['takim']}) · "
                          f"{sonuc['puanlar'][sonuc['mac_adami']]}", "bilgi")
        self.atla_dugmesi.state(["disabled"])
        self.detay_dugmesi.state(["!disabled"])
        self.detay_dugmesi.focus_set()

    def detay_ac(self):
        mac_detay_penceresi(self.ana, self.durum, self.sonuc, self.oyuncu_ac)

    def kapat(self):
        if self.zamanlayici is not None:
            self.pencere.after_cancel(self.zamanlayici)
            self.zamanlayici = None
        self.pencere.destroy()
        if self.bitince is not None:
            self.bitince()
