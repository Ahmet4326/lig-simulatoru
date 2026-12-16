# =============================================================================
# arayuz/sayfalar/scout.py
# Scout & Altyapı sayfası (kariyer modu):
#   Scout ağı  -> ağın seviyesi, yeni görev (lig, mevki, yaş), devam eden görevler
#   Raporlar   -> scoutların incelediği oyuncular (tahmini reyting ve potansiyel, yorum)
#   Altyapı    -> tesis seviyesi ve A takıma alınmayı bekleyen aday gençler
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import scout
from oyun.ligler_veri import LIGLER
from oyun.oyuncu import deger_yazisi
from oyun.veriler import MEVKI_ADLARI
from arayuz.bilesenler import Tablo, sayfa_basligi, yazi_etiketi, temizle
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, BASARI_RENGI, HATA_RENGI, VURGU, KALIN_YAZI_TIPI
from arayuz.yuzler import yuz_resmi

SEVIYE_ACIKLAMASI = {
    1: "Yerel ağ: raporlar kaba tahmin içerir, aynı anda 1 görev.",
    2: "Küçük ağ: raporlarda belirgin hata payı, 2 görev.",
    3: "Orta ağ: reytingler doğru, potansiyel tahmini ±1-2, 3 görev.",
    4: "Geniş ağ: neredeyse kesin raporlar, 4 görev, daha çok rapor.",
    5: "Avrupa çapında ağ: kesin raporlar, 5 görev, en çok rapor.",
}


def seviye_cubugu(ust, seviye, renk):
    cerceve = tk.Frame(ust, background=KART_RENGI)
    for i in range(1, 6):
        tk.Frame(cerceve, background=renk if i <= seviye else "#3a3a3a", width=26, height=10).pack(side="left", padx=2)
    return cerceve


class ScoutSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Scout & Altyapı")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True)
        self.ag_kur()
        self.raporlar_kur()
        self.altyapi_kur()
        self.defter.bind("<<NotebookTabChanged>>", lambda olay: self.yenile())

    # -------------------------------------------------------- scout ağı

    def ag_kur(self):
        sekme = ttk.Frame(self.defter, padding=12)
        self.defter.add(sekme, text="Scout ağı")
        self.ag_karti = tk.Frame(sekme, background=KART_RENGI)
        self.ag_karti.pack(fill="x")

        form = tk.Frame(sekme, background=KART_RENGI)
        form.pack(fill="x", pady=12)
        yazi_etiketi(form, "YENİ GÖREV", 8, True, renk="#7a7a7a").grid(row=0, column=0, sticky="w", padx=16, pady=(12, 6))
        self.bolgeler = {"Bütün Avrupa": None, **{lig["ad"]: kod for kod, lig in LIGLER.items()},
                         "Diğer Avrupa kulüpleri": "DIGER"}
        yazi_etiketi(form, "Bölge", 9).grid(row=1, column=0, sticky="w", padx=(16, 4))
        self.bolge = ttk.Combobox(form, values=list(self.bolgeler), state="readonly", width=24)
        self.bolge.current(0)
        self.bolge.grid(row=2, column=0, padx=(16, 12), pady=(0, 14))
        yazi_etiketi(form, "Mevki", 9).grid(row=1, column=1, sticky="w")
        self.mevki = ttk.Combobox(form, values=["Hepsi"] + list(MEVKI_ADLARI.values()), state="readonly", width=12)
        self.mevki.current(0)
        self.mevki.grid(row=2, column=1, padx=(0, 12), pady=(0, 14))
        yazi_etiketi(form, "En çok yaş", 9).grid(row=1, column=2, sticky="w")
        self.yas = ttk.Spinbox(form, from_=16, to=40, width=6)
        self.yas.set(23)
        self.yas.grid(row=2, column=2, padx=(0, 12), pady=(0, 14))
        yazi_etiketi(form, "En az reyting", 9).grid(row=1, column=3, sticky="w")
        self.reyting = ttk.Spinbox(form, from_=40, to=90, width=6)
        self.reyting.set(55)
        self.reyting.grid(row=2, column=3, padx=(0, 12), pady=(0, 14))
        ttk.Button(form, text="Görevi başlat", style="Accent.TButton", command=self.gorev_baslat).grid(
            row=2, column=4, padx=(0, 16), pady=(0, 14))
        self.form_mesaj = yazi_etiketi(form, "", 10, True)
        self.form_mesaj.grid(row=3, column=0, columnspan=5, sticky="w", padx=16, pady=(0, 10))

        yazi_etiketi(sekme, "DEVAM EDEN GÖREVLER", 8, True, renk="#7a7a7a", zemin="#1c1c1c").pack(anchor="w")
        self.gorevler = Tablo(sekme, ("No", "Bölge", "Mevki", "En çok yaş", "Bulunan", "Kalan gün"), {"Bölge": 220},
                              yukseklik=8, siralanabilir=False, bos_yazi="Devam eden görev yok")
        self.gorevler.pack(fill="both", expand=True, pady=(4, 6))
        ttk.Button(sekme, text="Seçili görevi iptal et", command=self.gorev_iptal).pack(anchor="w")

    def ag_kartini_doldur(self):
        temizle(self.ag_karti)
        bilgi = scout.scout_bilgisi(self.durum)
        sol = tk.Frame(self.ag_karti, background=KART_RENGI)
        sol.pack(side="left", padx=16, pady=12)
        yazi_etiketi(sol, "SCOUT AĞI", 8, True, renk="#7a7a7a").pack(anchor="w")
        yazi_etiketi(sol, f"Seviye {bilgi['seviye']}", 16, True).pack(anchor="w")
        seviye_cubugu(sol, bilgi["seviye"], VURGU).pack(anchor="w", pady=4)
        yazi_etiketi(sol, SEVIYE_ACIKLAMASI[bilgi["seviye"]], 9, renk=SOLUK_YAZI).pack(anchor="w")
        sag = tk.Frame(self.ag_karti, background=KART_RENGI)
        sag.pack(side="right", padx=16)
        if bilgi["seviye"] < scout.EN_YUKSEK_SEVIYE:
            maliyet = scout.SCOUT_MALIYETI[bilgi["seviye"] + 1]
            ttk.Button(sag, text=f"Ağı geliştir ({deger_yazisi(maliyet)})", style="Accent.TButton",
                       command=lambda: self.yukselt("scout")).pack()
        yazi_etiketi(sag, f"{len(bilgi['raporlar'])} oyuncu raporu", 9, renk=SOLUK_YAZI).pack(pady=(4, 0))

    def gorev_baslat(self):
        mevki = next((k for k, v in MEVKI_ADLARI.items() if v == self.mevki.get()), None)
        try:
            yas, reyting = int(self.yas.get()), int(self.reyting.get())
        except ValueError:
            self.form_mesaj.configure(text="Yaş ve reyting için sayı yazın.", foreground=HATA_RENGI)
            return
        basarili, mesaj = scout.gorev_ver(self.durum, self.bolgeler[self.bolge.get()], mevki, yas, reyting)
        self.form_mesaj.configure(text=mesaj, foreground=BASARI_RENGI if basarili else HATA_RENGI)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.yenile()

    def gorev_iptal(self):
        satir = self.gorevler.secili()
        if satir:
            scout.gorev_iptal(self.durum, satir["No"])
            self.uyg.kaydedilmedi = True
            self.yenile()

    # -------------------------------------------------------- raporlar

    def raporlar_kur(self):
        sekme = ttk.Frame(self.defter, padding=12)
        self.defter.add(sekme, text="Raporlar")
        araclar = ttk.Frame(sekme)
        araclar.pack(fill="x", pady=(0, 6))
        ttk.Label(araclar, text="Çift tık: oyuncu profili · 'Teklif yap' ile transfer sayfasında açılır.",
                  style="Soluk.TLabel").pack(side="left")
        ttk.Button(araclar, text="Teklif yap", style="Accent.TButton", command=self.teklife_git).pack(side="right")
        self.raporlar = Tablo(sekme, ("Tarih", "Oyuncu", "Takım", "Mvk", "Yaş", "Reyting", "Potansiyel", "Değer",
                                      "Yorum"), {"Oyuncu": 180, "Takım": 150, "Yorum": 210}, yukseklik=14,
                              resim=lambda s: yuz_resmi(self.durum["oyuncular"][s["id"]], self.durum, 30),
                              cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                              bos_yazi="Henüz rapor yok. Scout ağı sekmesinden görev verin.")
        self.raporlar.agac.tag_configure("yildiz", foreground=ALTIN)
        self.raporlar.pack(fill="both", expand=True)

    def raporlari_doldur(self):
        satirlar = []
        for oyuncu_id, rapor in scout.scout_bilgisi(self.durum)["raporlar"].items():
            oyuncu = self.durum["oyuncular"].get(oyuncu_id)
            if oyuncu is None:
                continue
            b = scout.bilinen(self.durum, oyuncu)
            satirlar.append({"Tarih": rapor["tarih"][8:10] + "." + rapor["tarih"][5:7] if rapor["tarih"] else "",
                             "Oyuncu": oyuncu["ad"], "Takım": oyuncu["takim"], "Mvk": oyuncu["mevki"],
                             "Yaş": oyuncu["yas"], "Reyting": b["guc"], "Potansiyel": b["pot"],
                             "Değer": deger_yazisi(rapor["deger"]), "Yorum": rapor["yorum"], "id": oyuncu_id,
                             "sira": rapor["tarih"]})
        satirlar.sort(key=lambda s: s["sira"], reverse=True)
        self.raporlar.doldur(satirlar, etiketler=lambda s: ("yildiz",) if s["Yorum"].startswith("Geleceğin") else ())

    def teklife_git(self):
        satir = self.raporlar.secili()
        if satir is None:
            self.uyg.bildirim(False, "Önce bir rapor seçin.")
            return
        self.uyg.sayfa_ac("transfer", oyuncu_id=satir["id"])

    # -------------------------------------------------------- altyapı

    def altyapi_kur(self):
        sekme = ttk.Frame(self.defter, padding=12)
        self.defter.add(sekme, text="Altyapı")
        self.altyapi_karti = tk.Frame(sekme, background=KART_RENGI)
        self.altyapi_karti.pack(fill="x")
        yazi_etiketi(sekme, "A TAKIMA ALINMAYI BEKLEYEN GENÇLER", 8, True, renk="#7a7a7a", zemin="#1c1c1c").pack(
            anchor="w", pady=(12, 4))
        self.adaylar = Tablo(sekme, ("Oyuncu", "Mvk", "Yaş", "Reyting", "Tahmini potansiyel"), {"Oyuncu": 220},
                             yukseklik=8, siralanabilir=False,
                             resim=lambda s: yuz_resmi(s["genc"], self.durum, 30),
                             bos_yazi="Bu sezon için bekleyen aday yok.\nYeni adaylar her sezon başında gelir.")
        self.adaylar.pack(fill="both", expand=True)
        dugmeler = ttk.Frame(sekme)
        dugmeler.pack(fill="x", pady=(8, 0))
        ttk.Button(dugmeler, text="A takıma al", style="Accent.TButton", command=self.adayi_al).pack(side="left")
        ttk.Button(dugmeler, text="Gönder", command=self.adayi_gonder).pack(side="left", padx=8)
        self.aday_mesaj = ttk.Label(dugmeler, text="")
        self.aday_mesaj.pack(side="left", padx=10)

    def altyapiyi_doldur(self):
        temizle(self.altyapi_karti)
        seviye = scout.altyapi_seviyesi(self.durum, self.benim)
        sol = tk.Frame(self.altyapi_karti, background=KART_RENGI)
        sol.pack(side="left", padx=16, pady=12)
        yazi_etiketi(sol, "ALTYAPI TESİSİ", 8, True, renk="#7a7a7a").pack(anchor="w")
        yazi_etiketi(sol, f"Seviye {seviye}", 16, True).pack(anchor="w")
        seviye_cubugu(sol, seviye, ALTIN).pack(anchor="w", pady=4)
        yazi_etiketi(sol, "İyi tesis daha yetenekli gençler çıkarır ve potansiyel tahmini daha doğru olur.", 9,
                     renk=SOLUK_YAZI).pack(anchor="w")
        if seviye < scout.EN_YUKSEK_SEVIYE:
            maliyet = scout.ALTYAPI_MALIYETI[seviye + 1]
            ttk.Button(self.altyapi_karti, text=f"Tesisi geliştir ({deger_yazisi(maliyet)})", style="Accent.TButton",
                       command=lambda: self.yukselt("altyapi")).pack(side="right", padx=16)
        satirlar = [{"Oyuncu": g["ad"], "Mvk": MEVKI_ADLARI[g["mevki"]], "Yaş": g["yas"], "Reyting": g["guc"],
                     "Tahmini potansiyel": scout.aday_potansiyel_yazisi(self.durum, g), "id": g["id"], "genc": g}
                    for g in self.durum.get("altyapi_adaylari", [])]
        self.adaylar.doldur(satirlar)

    def adayi_al(self):
        satir = self.adaylar.secili()
        if satir is None:
            return
        basarili, mesaj = scout.adayi_al(self.durum, satir["id"])
        self.aday_mesaj.configure(text=mesaj, foreground=BASARI_RENGI if basarili else HATA_RENGI)
        self.uyg.kaydedilmedi = True
        self.yenile()

    def adayi_gonder(self):
        satir = self.adaylar.secili()
        if satir is None:
            return
        scout.adayi_gonder(self.durum, satir["id"])
        self.aday_mesaj.configure(text=f"{satir['Oyuncu']} gönderildi.", foreground=SOLUK_YAZI)
        self.uyg.kaydedilmedi = True
        self.yenile()

    # -------------------------------------------------------- ortak

    def yukselt(self, tur):
        basarili, mesaj = scout.seviye_yukselt(self.durum, tur)
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.uyg.ust_cubugu_yenile()
        self.yenile()

    def yenile(self):
        if self.benim is None:
            self.alt_yazi.configure(text="Şu anda bir kulübü yönetmiyorsunuz.")
            return
        bilgi = scout.scout_bilgisi(self.durum)
        self.alt_yazi.configure(text=f"{self.benim} · scout ağı seviye {bilgi['seviye']} · altyapı seviye "
                                     f"{scout.altyapi_seviyesi(self.durum, self.benim)} · {len(bilgi['raporlar'])} rapor")
        secili = self.defter.index("current")
        if secili == 0:
            self.ag_kartini_doldur()
            self.gorevler.doldur([{"No": g["no"], "Bölge": "Tek oyuncu: " + self.durum["oyuncular"][g["oyuncu"]]["ad"]
                                   if g.get("oyuncu") and g["oyuncu"] in self.durum["oyuncular"] else
                                   next((ad for ad, kod in self.bolgeler.items() if kod == g["bolge"]), "Bütün Avrupa"),
                                   "Mevki": MEVKI_ADLARI.get(g["mevki"], "Hepsi"), "En çok yaş": g["en_cok_yas"],
                                   "Bulunan": g["bulunan"], "Kalan gün": g["kalan"]}
                                  for g in bilgi["gorevler"]])
        elif secili == 1:
            self.raporlari_doldur()
        else:
            self.altyapiyi_doldur()
