# =============================================================================
# arayuz/sayfalar/kulupler.py
# Kulüp sayfası: kulübün kimlik kartı (lig, sıra, hoca, bütçe, kadro değeri),
# kadrosu, son maçları, fikstürü, lig ortalamasıyla karşılaştırmalı
# istatistikleri ve transferleri. Kulüp lig/kulüp kutularından ya da aramayla seçilir.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.hoca import hoca_karnesi
from oyun.kupa import takimin_kupasi
from oyun.ligler_veri import LIGLER, KUPALAR
from oyun import scout
from oyun.moral import takim_morali, moral_yazisi
from arayuz.yuzler import yuz_resmi
from oyun.oyuncu import deger_yazisi
from oyun.sozlesme import toplam_maas
from oyun.veriler import MEVKILER
from arayuz import saha
from arayuz.bilesenler import (Tablo, yazi_etiketi, rozet_resmi, grafik_olustur, form_rozetleri, temizle,
                               oneri_listesi_bagla)
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, ARKA_PLAN

DIGER = "Diğer kulüpler"


class KuluplerSayfasi(Sayfa):
    def kur(self):
        self.takim = None
        secim = ttk.Frame(self)
        secim.pack(fill="x", pady=(0, 10))
        ttk.Label(secim, text="Lig").pack(side="left")
        self.lig_adlari = {lig["ad"]: kod for kod, lig in LIGLER.items()}
        self.lig_adlari[DIGER] = None
        self.lig = ttk.Combobox(secim, values=list(self.lig_adlari), state="readonly", width=22)
        self.lig.pack(side="left", padx=(6, 14))
        self.lig.bind("<<ComboboxSelected>>", lambda olay: self.lig_secildi())
        ttk.Label(secim, text="Kulüp").pack(side="left")
        self.kulup = ttk.Combobox(secim, state="readonly", width=28)
        self.kulup.pack(side="left", padx=(6, 14))
        self.kulup.bind("<<ComboboxSelected>>", lambda olay: self.takimi_goster(self.kulup.get()))
        ttk.Label(secim, text="Ara").pack(side="left")
        self.arama = ttk.Entry(secim, width=24)
        self.arama.pack(side="left", padx=6)
        oneri_listesi_bagla(self.arama, lambda yazi: [(t, t) for t in istatistik.takim_ara(self.durum, yazi, 8)],
                            self.takimi_goster)

        self.kart = tk.Frame(self, background=KART_RENGI)
        self.kart.pack(fill="x")

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True, pady=(10, 0))
        govde.columnconfigure(0, weight=3)
        govde.columnconfigure(1, weight=2)
        govde.rowconfigure(0, weight=1)
        self.kadro = Tablo(govde, ("No", "Oyuncu", "Mvk", "Yaş", "Reyting", "Değer", "Maç", "Gol", "Asist",
                                   "Ort. Puan", "Avr. Maç", "Durum"),
                           {"Oyuncu": 180, "Durum": 90}, yukseklik=14,
                           resim=lambda satir: yuz_resmi(self.durum["oyuncular"][satir["id"]], self.durum, 30),
                           cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]))
        for sutun, genislik in (("No", 40), ("Mvk", 44), ("Yaş", 44), ("Değer", 76)):
            self.kadro.sutun_genisligi(sutun, genislik)
        self.kadro.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        self.defter = ttk.Notebook(govde)
        self.defter.grid(row=0, column=1, sticky="nsew")
        sekme = ttk.Frame(self.defter, padding=6)
        self.defter.add(sekme, text="Maçlar")
        self.form = tk.Frame(sekme, background=ARKA_PLAN)
        self.form.pack(anchor="w", pady=(0, 6))
        self.son_maclar = Tablo(sekme, ("Tarih", "Yarışma", "Rakip", "Skor", "Sonuç"), {"Rakip": 160}, yukseklik=8,
                                rozet_sutunu="Rakip", siralanabilir=False, cift_tik=lambda s: self.uyg.mac_ac(s["mac"]),
                                bos_yazi="Henüz maç yok")
        self.son_maclar.agac.tag_configure("G", foreground="#5fd38d")
        self.son_maclar.agac.tag_configure("M", foreground="#ff7b72")
        self.son_maclar.pack(fill="both", expand=True)
        ttk.Label(sekme, text="Sıradaki maçlar", style="AltBaslik.TLabel").pack(anchor="w", pady=(8, 4))
        self.fikstur = Tablo(sekme, ("Tarih", "Yarışma", "Rakip", "Yer"), {"Rakip": 160}, yukseklik=5,
                             rozet_sutunu="Rakip", siralanabilir=False, bos_yazi="Sezonun kalan maçı yok",
                             cift_tik=lambda s: self.takimi_goster(s["Rakip"]))
        self.fikstur.pack(fill="x")

        sekme = ttk.Frame(self.defter, padding=6)
        self.defter.add(sekme, text="İstatistikler")
        self.figur, self.eksen, self.tuval = grafik_olustur(sekme, 5, 5)
        self.figur.subplots_adjust(left=0.02, right=0.98, top=0.95, bottom=0.03)

        sekme = ttk.Frame(self.defter, padding=6)
        self.defter.add(sekme, text="Transferler")
        self.transferler = Tablo(sekme, ("Tarih", "Oyuncu", "Eski kulüp", "Yeni kulüp", "Bedel"),
                                 {"Oyuncu": 140, "Eski kulüp": 120, "Yeni kulüp": 120}, yukseklik=16,
                                 cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]), bos_yazi="Bu sezon transfer yok")
        self.transferler.pack(fill="both", expand=True)
        self.defter.bind("<<NotebookTabChanged>>", lambda olay: self.istatistik_ciz())

    def goster(self, **ayarlar):
        takim = ayarlar.get("takim") or self.takim or self.benim
        if takim is None:
            takim = istatistik.puan_tablosu_satirlari(self.durum, "TR")[0]["Takım"]
        self.takimi_goster(takim)

    def yenile(self):
        if self.takim is not None:
            self.takimi_goster(self.takim)

    def lig_secildi(self):
        kod = self.lig_adlari[self.lig.get()]
        takimlar = self.lig_takimlari(kod)
        self.kulup.configure(values=takimlar)
        if takimlar:
            self.takimi_goster(takimlar[0])

    def lig_takimlari(self, kod):
        if kod is not None:
            return sorted(self.durum["ligler"][kod]["takimlar"])
        return sorted(t for t, b in self.durum["takimlar"].items() if b["lig"] is None)

    def takimi_goster(self, takim):
        if takim not in self.durum["takimlar"]:
            return
        self.takim = takim
        bilgi = self.durum["takimlar"][takim]
        lig_adi = LIGLER[bilgi["lig"]]["ad"] if bilgi["lig"] else DIGER
        self.lig.set(lig_adi)
        self.kulup.configure(values=self.lig_takimlari(bilgi["lig"]))
        self.kulup.set(takim)
        self.kimlik_kartini_doldur(takim)

        satirlar = istatistik.kadro_satirlari(self.durum, takim)
        sira = {mevki: i for i, mevki in enumerate(MEVKILER)}
        satirlar.sort(key=lambda s: (sira[s["Mvk"]], -s["Reyting"]))
        for satir in satirlar:          # başka kulübün oyuncularının reytingi scout raporu olmadan tahminidir
            satir["Reyting"] = scout.bilinen(self.durum, self.durum["oyuncular"][satir["id"]])["guc"]
        self.kadro.doldur(satirlar, etiketler=lambda s: ("kotu",) if s["Durum"] else ())

        son = istatistik.takim_son_maclari(self.durum, takim, 15)
        temizle(self.form)
        form_rozetleri(self.form, [m["Sonuç"] for m in son[:5]][::-1], zemin=ARKA_PLAN).pack(anchor="w")
        self.son_maclar.doldur(son, etiketler=lambda s: (s["Sonuç"],))
        self.fikstur.doldur(istatistik.takimin_fiksturu(self.durum, takim, 6))
        self.transferler.doldur(istatistik.transfer_satirlari(self.durum, True, takim))
        self.istatistik_ciz()

    def kimlik_kartini_doldur(self, takim):
        durum = self.durum
        bilgi = durum["takimlar"][takim]
        temizle(self.kart)
        tk.Label(self.kart, image=rozet_resmi(takim, 72), background=KART_RENGI).pack(side="left", padx=18, pady=14)
        kimlik = tk.Frame(self.kart, background=KART_RENGI)
        kimlik.pack(side="left", fill="y", pady=14)
        yazi_etiketi(kimlik, takim, 20, True, renk=saha.takim_vurgusu(durum, takim)).pack(anchor="w")
        alt = istatistik.takim_ligi_adi(durum, takim)
        sira = istatistik.takim_sirasi(durum, takim)
        if sira and durum["ligler"][bilgi["lig"]]["hafta"]:
            alt += f" · {sira[0]}. sıra ({durum['ligler'][bilgi['lig']]['tablo'][takim]['P']} puan)"
        kupa = takimin_kupasi(durum, takim)
        if kupa:
            alt += f" · {KUPALAR[kupa]['kisa']}: {durum['kupalar'][kupa]['ilerleme'][takim]}"
        yazi_etiketi(kimlik, alt, 10, renk=SOLUK_YAZI).pack(anchor="w")
        hoca = durum["hocalar"].get(takim)
        if hoca:
            hoca_yazisi = f"Teknik direktör: {hoca['ad']} ({hoca.get('uyruk', '')}, reyting {hoca['reyting']})"
            if hoca.get("kullanici"):
                hoca_yazisi = f"Teknik direktör: {hoca['ad']} (siz)"
            yazi_etiketi(kimlik, hoca_yazisi, 10, renk=ALTIN if hoca.get("kullanici") else "#cfcfcf").pack(
                anchor="w", pady=(4, 0))
            karne = hoca_karnesi(hoca)
            if karne:
                yazi_etiketi(kimlik, karne, 9, renk=SOLUK_YAZI).pack(anchor="w")

        ozet = istatistik.kadro_ozeti(durum, takim)
        kutular = tk.Frame(self.kart, background=KART_RENGI)
        kutular.pack(side="right", padx=18)
        for baslik, deger in (("Kulüp gücü", bilgi["guc"]), ("En iyi 11", ozet["ilk11_reyting"]),
                              ("Kadro değeri", deger_yazisi(ozet["kadro_degeri"])),
                              ("Bütçe", deger_yazisi(bilgi["butce"])),
                              ("Maaşlar", f"{toplam_maas(durum, takim):.1f} M€"),
                              ("Moral", moral_yazisi(takim_morali(durum, takim))), ("Yaş ort.", ozet["yas_ortalamasi"]),
                              ("Oyuncu / yabancı", f"{ozet['oyuncu_sayisi']} / {ozet['yabanci']}")):
            kutu = tk.Frame(kutular, background=KART_RENGI)
            kutu.pack(side="left", padx=10)
            yazi_etiketi(kutu, baslik.upper(), 8, True, renk="#7a7a7a").pack(anchor="w")
            yazi_etiketi(kutu, str(deger), 14, True).pack(anchor="w")

    def istatistik_ciz(self):
        if self.takim is None or self.defter.index("current") != 1:
            return
        saha.takim_istatistik_ciz(self.eksen, self.durum, self.takim,
                                  istatistik.takim_karsilastirma_satirlari(self.durum, self.takim))
        self.tuval.draw_idle()
