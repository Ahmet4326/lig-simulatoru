# =============================================================================
# arayuz/sayfalar/gecmis.py
# Biten sezonların kayıtları: lig şampiyonları ve krallar, Avrupa kupası
# şampiyonları, bireysel ödüller ve futbolu bırakan oyuncular.
# =============================================================================

from tkinter import ttk

from oyun import istatistik
from oyun.ligler_veri import KUPALAR, KUPA_SIRASI
from oyun.ulusal_kupa import ULUSAL_KUPALAR
from arayuz.bilesenler import Tablo, sayfa_basligi
from arayuz.sayfalar import Sayfa
from arayuz.sayfalar.puan_durumu import lig_secici

ODUL_SUTUNLARI = ("Sezon", "Altın Top", "Yılın genç oyuncusu", "Altın Ayakkabı")


class GecmisSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Geçmiş", "Biten sezonların şampiyonları, kralları ve ödülleri")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Lig şampiyonları")
        araclar = ttk.Frame(sekme)
        araclar.pack(fill="x", pady=(0, 8))
        self.lig, self.lig_kodlari = lig_secici(araclar, self.yenile)
        self.lig.pack(side="left")
        self.ligler = Tablo(sekme, ("Sezon", "Şampiyon", "İkinci", "Gol Kralı", "Asist Kralı", "Düşenler"),
                            {"Şampiyon": 170, "İkinci": 170, "Gol Kralı": 200, "Asist Kralı": 200, "Düşenler": 260},
                            yukseklik=18, rozet_sutunu="Şampiyon", bos_yazi="İlk sezon bitince burada görünecek")
        self.ligler.sutun_genisligi("Sezon", 80)
        self.ligler.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Avrupa kupaları")
        sutunlar = ("Sezon",) + tuple(KUPALAR[kod]["ad"] for kod in KUPA_SIRASI)
        self.avrupa = Tablo(sekme, sutunlar, {ad: 240 for ad in sutunlar[1:]}, yukseklik=18,
                            bos_yazi="İlk sezon bitince burada görünecek")
        self.avrupa.sutun_genisligi("Sezon", 80)
        self.avrupa.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Ulusal kupalar")
        sutunlar = ("Sezon",) + tuple(ULUSAL_KUPALAR.values())
        self.ulusal = Tablo(sekme, sutunlar, {ad: 150 for ad in sutunlar[1:]}, yukseklik=18,
                            bos_yazi="İlk sezon bitince burada görünecek")
        self.ulusal.sutun_genisligi("Sezon", 80)
        self.ulusal.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Bireysel ödüller")
        self.oduller = Tablo(sekme, ODUL_SUTUNLARI, {ad: 300 for ad in ODUL_SUTUNLARI[1:]}, yukseklik=18,
                             bos_yazi="İlk sezon bitince burada görünecek")
        self.oduller.sutun_genisligi("Sezon", 80)
        self.oduller.pack(fill="both", expand=True)

        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Futbolu bırakanlar")
        self.emekliler = Tablo(sekme, ("Sezon", "Oyuncu", "Takım", "Mevki", "Yaş", "En yüksek reyting",
                                       "Sezon sayısı", "Maç", "Gol", "Asist", "Kupa", "Yerine gelen"),
                               {"Oyuncu": 170, "Takım": 150, "Yerine gelen": 230}, yukseklik=18,
                               rozet_sutunu="Takım", bos_yazi="Henüz futbolu bırakan oyuncu yok")
        self.emekliler.sutun_genisligi("En yüksek reyting", 110)
        self.emekliler.sutun_genisligi("Sezon sayısı", 90)
        self.emekliler.pack(fill="both", expand=True)

    def yenile(self):
        kod = self.lig_kodlari[self.lig.get()]
        self.ligler.doldur(istatistik.gecmis_satirlari(self.durum, kod))
        self.avrupa.doldur(istatistik.avrupa_gecmisi_satirlari(self.durum))
        self.ulusal.doldur(istatistik.ulusal_gecmisi_satirlari(self.durum))
        self.oduller.doldur(istatistik.odul_gecmisi_satirlari(self.durum))
        self.emekliler.doldur(istatistik.emekli_satirlari(self.durum, 70)[:500])
