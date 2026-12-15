# =============================================================================
# arayuz/sayfalar/fikstur.py
# Ligin hafta hafta fikstürü ve sonuçları. Oynanmış maça çift tıklayınca maç
# detayı açılır. Sağda seçilen haftanın özeti (gol sayısı, en farklı skor).
# =============================================================================

from tkinter import ttk

from oyun.ligler_veri import LIGLER
from oyun.takvim import tarih_yazisi
from arayuz.bilesenler import Tablo, sayfa_basligi
from arayuz.sayfalar import Sayfa
from arayuz.sayfalar.puan_durumu import lig_secici


class FiksturSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Fikstür")
        araclar = ttk.Frame(self)
        araclar.pack(fill="x", pady=(0, 10))
        self.lig, self.lig_kodlari = lig_secici(araclar, lambda: self.yenile(hafta_sifirla=True))
        self.lig.pack(side="left")
        self.ilk_acilis = True
        self.hafta = 0
        ttk.Button(araclar, text="◀", width=3, command=lambda: self.hafta_degistir(-1)).pack(side="left", padx=(24, 4))
        self.hafta_yazisi = ttk.Label(araclar, text="", style="Bilgi.TLabel", width=26, anchor="center")
        self.hafta_yazisi.pack(side="left")
        ttk.Button(araclar, text="▶", width=3, command=lambda: self.hafta_degistir(1)).pack(side="left", padx=4)
        ttk.Button(araclar, text="Bu hafta", command=lambda: self.yenile(hafta_sifirla=True)).pack(side="left", padx=8)
        self.bilgi = ttk.Label(araclar, text="", style="Soluk.TLabel")
        self.bilgi.pack(side="right")

        self.tablo = Tablo(self, ("Ev sahibi", "Skor", "Deplasman", "Maçın adamı"),
                           {"Ev sahibi": 240, "Deplasman": 240, "Maçın adamı": 220}, yukseklik=12,
                           siralanabilir=False, cift_tik=self.mac_secildi)
        self.tablo.sutun_genisligi("Skor", 90)
        self.tablo.agac.column("Ev sahibi", anchor="e")
        self.tablo.agac.heading("Ev sahibi", anchor="e")
        self.tablo.pack(fill="both", expand=True)
        ttk.Label(self, text="Oynanmış bir maça çift tıklayınca maç detayı açılır.", style="Soluk.TLabel").pack(
            anchor="w", pady=(8, 0))

    def goster(self, **ayarlar):
        if self.ilk_acilis:
            self.ilk_acilis = False
            takim = self.benim
            if takim and self.durum["takimlar"][takim]["lig"]:
                self.lig.set(LIGLER[self.durum["takimlar"][takim]["lig"]]["ad"])
            self.yenile(hafta_sifirla=True)
        else:
            self.yenile()

    def kod(self):
        return self.lig_kodlari[self.lig.get()]

    def hafta_degistir(self, fark):
        lig = self.durum["ligler"][self.kod()]
        self.hafta = max(0, min(len(lig["fikstur"]) - 1, self.hafta + fark))
        self.yenile()

    def haftanin_tarihi(self, kod, hafta):
        for gun in self.durum["takvim"]:
            if gun["ligler"].get(kod) == hafta:
                return gun["tarih"]
        return None

    def yenile(self, hafta_sifirla=False):
        kod = self.kod()
        lig = self.durum["ligler"][kod]
        if hafta_sifirla:
            # Son oynanan hafta (hiç oynanmadıysa ilk hafta)
            self.hafta = max(0, min(lig["hafta"], len(lig["fikstur"])) - 1) if lig["hafta"] else 0
        self.hafta = min(self.hafta, len(lig["fikstur"]) - 1)
        tarih = self.haftanin_tarihi(kod, self.hafta)
        self.hafta_yazisi.configure(text=f"{self.hafta + 1}. hafta / {len(lig['fikstur'])}")
        self.alt_yazi.configure(text=f"{lig['ad']} · " + (tarih_yazisi(tarih) if tarih else ""))
        oynandi = self.hafta < len(lig["sonuclar"])
        takim = self.benim
        satirlar = []
        if oynandi:
            maclar = lig["sonuclar"][self.hafta]
            for mac in maclar:
                adam = self.durum["oyuncular"].get(mac["mac_adami"])
                satirlar.append({"Ev sahibi": mac["ev"], "Skor": f"{mac['ev_gol']} - {mac['dep_gol']}",
                                 "Deplasman": mac["dep"], "Maçın adamı": adam["ad"] if adam else "", "mac": mac})
            goller = sum(m["ev_gol"] + m["dep_gol"] for m in maclar)
            self.bilgi.configure(text=f"{len(maclar)} maç · {goller} gol · maç başına {goller / max(1, len(maclar)):.2f}")
        else:
            for ev, dep in lig["fikstur"][self.hafta]:
                satirlar.append({"Ev sahibi": ev, "Skor": "-", "Deplasman": dep, "Maçın adamı": ""})
            self.bilgi.configure(text="Henüz oynanmadı")
        self.tablo.doldur(satirlar, etiketler=lambda s: ("benim",) if takim in (s["Ev sahibi"], s["Deplasman"]) else ())

    def mac_secildi(self, satir):
        if satir.get("mac"):
            self.uyg.mac_ac(satir["mac"])
