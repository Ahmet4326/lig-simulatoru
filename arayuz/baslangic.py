# =============================================================================
# arayuz/baslangic.py
# Açılış ekranı: yeni kariyer, izleyici modu, kayıt yükleme.
# Yeni kariyerde menajer adı yazılır, lig ve kulüp seçilir; seçilen kulübün
# gücü, yönetimin beklentisi ve transfer bütçesi önceden gösterilir.
# =============================================================================

import os
import tkinter as tk
from tkinter import ttk, messagebox

from oyun.finans import baslangic_butcesi
from oyun.ligler_veri import LIGLER, KUPALAR
from oyun.oyuncu import deger_yazisi
from oyun.sezon import yeni_oyun, sezon_adi
from oyun.veriler import BASLANGIC_SEZONU
from arayuz import bilesenler
from arayuz.bilesenler import yazi_etiketi, rozet_resmi, logo_resmi, Tablo
from arayuz.tema import KART_RENGI, SOLUK_YAZI, VURGU, CIZGI_RENGI, HATA_RENGI
from arayuz.yollar import VERI_KLASORU, OTOMATIK_KAYIT


def beklenti_yazisi(kod, sira):
    """Kulübün ligdeki güç sırasına göre yönetimin kabaca beklentisi."""
    lig = LIGLER[kod]
    n = len(lig["takimlar"])
    if sira == 1:
        return "Şampiyonluk"
    for kupa, (ilk, son) in lig["avrupa"].items():
        if sira <= son:
            return KUPALAR[kupa]["ad"]
    if sira <= n // 2:
        return "Üst yarı"
    if sira > n - lig["dusme"] - 2:
        return "Ligde kalmak"
    return "Orta sıralar"


class BaslangicEkrani(ttk.Frame):
    def __init__(self, ust, uyg):
        super().__init__(ust)
        self.uyg = uyg
        self.logo = logo_resmi(150)
        # Rozetler çizilirken kulüp renkleri bilinsin diye geçici bir renk tablosu
        renkler = {}
        for lig in LIGLER.values():
            for ad, guc, r1, r2 in lig["takimlar"]:
                renkler[ad] = {"renk": [r1, r2]}
        bilesenler.AKTIF["durum"] = {"takimlar": renkler}

        sol = tk.Frame(self, background="#141414", width=430)
        sol.pack(side="left", fill="y")
        sol.pack_propagate(False)
        tk.Frame(self, background=CIZGI_RENGI, width=1).pack(side="left", fill="y")
        self.sag = ttk.Frame(self, padding=(40, 30))
        self.sag.pack(side="left", fill="both", expand=True)

        ic = tk.Frame(sol, background="#141414")
        ic.pack(fill="both", expand=True, padx=40, pady=50)
        if self.logo:
            tk.Label(ic, image=self.logo, background="#141414").pack(anchor="w")
        yazi_etiketi(ic, "Lig Simülatörü", 28, True, zemin="#141414").pack(anchor="w", pady=(18, 0))
        yazi_etiketi(ic, "Avrupa futbolu menajerlik oyunu", 12, renk=SOLUK_YAZI, zemin="#141414").pack(anchor="w")
        tk.Frame(ic, background=CIZGI_RENGI, height=1).pack(fill="x", pady=24)

        ttk.Button(ic, text="Yeni kariyer", style="Buyuk.Accent.TButton",
                   command=self.kariyer_formu).pack(fill="x", pady=4)
        ttk.Button(ic, text="İzleyici modu", command=self.izleyici_formu).pack(fill="x", pady=4, ipady=4)
        ttk.Button(ic, text="Kayıt yükle…", command=self.uyg.yukle).pack(fill="x", pady=4, ipady=4)
        if os.path.exists(OTOMATIK_KAYIT):
            ttk.Button(ic, text="Otomatik kaydı aç", command=lambda: self.uyg.kayit_dosyasini_ac(OTOMATIK_KAYIT)
                       ).pack(fill="x", pady=4, ipady=4)
        ttk.Button(ic, text="Çıkış", command=self.uyg.cikis).pack(fill="x", pady=(24, 4), ipady=4)

        bilgi = (f"{len(LIGLER)} lig · {sum(len(l['takimlar']) for l in LIGLER.values())} kulüp · "
                 f"{len(KUPALAR)} Avrupa kupası")
        yazi_etiketi(ic, bilgi, 9, renk="#6a6a6a", zemin="#141414").pack(side="bottom", anchor="w")

        self.tanitim()

    def temizle(self):
        for eski in self.sag.winfo_children():
            eski.destroy()

    def tanitim(self):
        """Sağ tarafta oyunun kısa tanıtımı."""
        self.temizle()
        ttk.Label(self.sag, text=f"{sezon_adi(BASLANGIC_SEZONU)} sezonu başlıyor", style="Baslik.TLabel").pack(anchor="w")
        ttk.Label(self.sag, text="Bir kulübün başına geçin ya da bütün Avrupa'yı izleyin.",
                  style="Soluk.TLabel").pack(anchor="w", pady=(0, 20))
        ozellikler = (
            ("8 lig, 150+ kulüp", "Süper Lig, Premier Lig, La Liga, Serie A, Bundesliga, Ligue 1, Liga Portugal ve "
                                  "Eredivisie; küme düşme ve yükselme."),
            ("Avrupa kupaları", "Şampiyonlar Ligi, Avrupa Ligi ve Konferans Ligi: 36 takımlı lig aşaması, play-off, "
                                "rövanşlı eleme turları, uzatma ve penaltılar, tek maç final."),
            ("Kariyer modu", "Yönetimin hedefleri ve güveni, kovulma ve iş teklifleri, gelen kutusu."),
            ("Taktik ve kadro", "Diziliş, oyun anlayışı ve kendi ilk 11'iniz; sakatlıklar ve cezalar."),
            ("Transfer piyasası", "Ağustos ve Ocak dönemleri, piyasa değerleri, pazarlık, gelen teklifler, "
                                  "yapay zekâ kulüplerin transferleri."),
            ("Uzun kariyer", "Oyuncu gelişimi, emeklilik, altyapı, Altın Top ve sezonlar boyu geçmiş kayıtları."),
        )
        izgara = ttk.Frame(self.sag)
        izgara.pack(fill="x")
        for i, (baslik, metin) in enumerate(ozellikler):
            kart = tk.Frame(izgara, background=KART_RENGI)
            kart.grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0, 12), pady=(0, 12))
            yazi_etiketi(kart, baslik, 12, True, renk=VURGU).pack(anchor="w", padx=18, pady=(14, 2))
            yazi_etiketi(kart, metin, 10, renk="#cfcfcf", wraplength=560, justify="left").pack(anchor="w", padx=18,
                                                                                               pady=(0, 14))
        izgara.columnconfigure(0, weight=1, uniform="a")
        izgara.columnconfigure(1, weight=1, uniform="a")

    # -------------------------------------------------------- yeni kariyer

    def kariyer_formu(self):
        self.temizle()
        ttk.Label(self.sag, text="Yeni kariyer", style="Baslik.TLabel").pack(anchor="w")
        ttk.Label(self.sag, text="Menajer adınızı yazın, ligi ve kulübünüzü seçin.",
                  style="Soluk.TLabel").pack(anchor="w", pady=(0, 16))

        ust = ttk.Frame(self.sag)
        ust.pack(fill="x")
        ttk.Label(ust, text="Menajer adı").grid(row=0, column=0, sticky="w")
        self.ad = ttk.Entry(ust, width=30)
        self.ad.grid(row=1, column=0, sticky="w", padx=(0, 20), pady=(4, 0))
        self.ad.insert(0, "")
        self.ad.focus_set()
        ttk.Label(ust, text="Lig").grid(row=0, column=1, sticky="w")
        self.lig_adlari = {f"{lig['ad']} ({lig['ulke']})": kod for kod, lig in LIGLER.items()}
        self.lig = ttk.Combobox(ust, values=list(self.lig_adlari), state="readonly", width=34)
        self.lig.current(0)
        self.lig.grid(row=1, column=1, sticky="w", pady=(4, 0))
        self.lig.bind("<<ComboboxSelected>>", lambda olay: self.kulupleri_doldur())

        govde = ttk.Frame(self.sag)
        govde.pack(fill="both", expand=True, pady=(16, 0))
        self.tablo = Tablo(govde, ("Takım", "Güç", "Beklenti", "Bütçe"), {"Takım": 240, "Beklenti": 170},
                           yukseklik=18, rozet_sutunu="Takım", secildi=self.kulup_secildi,
                           cift_tik=lambda satir: self.kariyere_basla())
        self.tablo.pack(side="left", fill="both", expand=True)

        self.onizleme = tk.Frame(govde, background=KART_RENGI, width=330)
        self.onizleme.pack(side="left", fill="y", padx=(16, 0))
        self.onizleme.pack_propagate(False)

        alt = ttk.Frame(self.sag)
        alt.pack(fill="x", pady=(14, 0))
        self.hata = ttk.Label(alt, text="", style="Hata.TLabel")
        self.hata.pack(side="left")
        ttk.Button(alt, text="Kariyere başla  ▸", style="Buyuk.Accent.TButton",
                   command=self.kariyere_basla).pack(side="right")
        ttk.Button(alt, text="Geri", command=self.tanitim).pack(side="right", padx=8)
        self.kulupleri_doldur()

    def kulupleri_doldur(self):
        kod = self.lig_adlari[self.lig.get()]
        sirali = sorted(LIGLER[kod]["takimlar"], key=lambda t: -t[1])
        satirlar = [{"Takım": ad, "Güç": guc, "Beklenti": beklenti_yazisi(kod, sira),
                     "Bütçe": deger_yazisi(baslangic_butcesi(guc)), "kod": kod}
                    for sira, (ad, guc, r1, r2) in enumerate(sirali, start=1)]
        self.tablo.doldur(satirlar)
        ilk = self.tablo.agac.get_children()
        if ilk:
            self.tablo.agac.selection_set(ilk[len(ilk) // 2])
            self.tablo.agac.see(ilk[len(ilk) // 2])

    def kulup_secildi(self, satir):
        for eski in self.onizleme.winfo_children():
            eski.destroy()
        ic = tk.Frame(self.onizleme, background=KART_RENGI)
        ic.pack(fill="both", expand=True, padx=22, pady=22)
        tk.Label(ic, image=rozet_resmi(satir["Takım"], 96), background=KART_RENGI).pack(pady=(6, 10))
        yazi_etiketi(ic, satir["Takım"], 16, True, wraplength=280).pack()
        yazi_etiketi(ic, LIGLER[satir["kod"]]["ad"], 10, renk=SOLUK_YAZI).pack(pady=(0, 16))
        for baslik, deger in (("Kulüp gücü", satir["Güç"]), ("Yönetimin beklentisi", satir["Beklenti"]),
                              ("Transfer bütçesi", satir["Bütçe"])):
            yazi_etiketi(ic, baslik.upper(), 8, True, renk="#7a7a7a").pack(anchor="w", pady=(8, 0))
            yazi_etiketi(ic, str(deger), 13, True).pack(anchor="w")
        zorluk = "Kolay" if satir["Güç"] >= 82 else ("Orta" if satir["Güç"] >= 74 else "Zor")
        yazi_etiketi(ic, "ZORLUK", 8, True, renk="#7a7a7a").pack(anchor="w", pady=(8, 0))
        yazi_etiketi(ic, zorluk, 13, True, renk={"Kolay": "#3fb36b", "Orta": "#f0b44c", "Zor": HATA_RENGI}[zorluk]
                     ).pack(anchor="w")

    def kariyere_basla(self):
        ad = " ".join(self.ad.get().split())
        satir = self.tablo.secili()
        if len(ad) < 2:
            self.hata.configure(text="Lütfen menajer adınızı yazın (en az 2 harf).")
            self.ad.focus_set()
            return
        if satir is None:
            self.hata.configure(text="Lütfen bir kulüp seçin.")
            return
        self.oyunu_kur(ad, satir["Takım"])

    # -------------------------------------------------------- izleyici modu

    def izleyici_formu(self):
        if messagebox.askyesno("İzleyici modu", "İzleyici modunda bir kulüp yönetmezsiniz; bütün ligleri ve "
                                               "Avrupa kupalarını izlersiniz. Başlansın mı?", parent=self):
            self.oyunu_kur(None, None)

    def oyunu_kur(self, menajer_adi, takim):
        self.uyg.pencere.configure(cursor="watch")
        self.uyg.pencere.update()
        try:
            durum = yeni_oyun(VERI_KLASORU, menajer_adi, takim)
        except OSError as hata:
            self.uyg.pencere.configure(cursor="")
            messagebox.showerror("Veri dosyası bulunamadı", str(hata), parent=self)
            return
        self.uyg.pencere.configure(cursor="")
        self.uyg.oyunu_ac(durum)
