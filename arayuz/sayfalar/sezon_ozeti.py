# =============================================================================
# arayuz/sayfalar/sezon_ozeti.py
# Sezon özeti: sezon bittiyse bütün şampiyonlar ve bireysel ödüller; seçilen
# ligin sezon istatistikleri (gol ortalaması, sonuç dağılımı, en farklı ve en
# gollü maç), sezonun yıldızları ve teknik direktör değişiklikleri.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.ligler_veri import LIGLER, KUPALAR
from oyun.sezon import sezon_adi
from arayuz.bilesenler import (Tablo, sayfa_basligi, kart_olustur, grafik_olustur, grafigi_koyu_yap, yazi_etiketi,
                               rozet_resmi, temizle, bolum_basligi, KaydirilabilirCerceve)
from arayuz.sayfalar import Sayfa
from arayuz.sayfalar.puan_durumu import lig_secici
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, ARKA_PLAN, GRAFIK_RENKLERI


class SezonOzeti(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Sezon Özeti")
        self.kaydirma = KaydirilabilirCerceve(self)
        self.kaydirma.pack(fill="both", expand=True)
        ic = self.kaydirma.ic

        self.sezon_sonu = tk.Frame(ic, background=ARKA_PLAN)
        self.sezon_sonu.pack(fill="x")

        araclar = tk.Frame(ic, background=ARKA_PLAN)
        araclar.pack(fill="x", pady=(6, 10))
        self.lig, self.lig_kodlari = lig_secici(araclar, self.yenile)
        self.lig.pack(side="left")
        self.ilk_acilis = True

        kartlar = tk.Frame(ic, background=ARKA_PLAN)
        kartlar.pack(fill="x")
        self.kartlar = {}
        for anahtar, baslik in (("mac", "Oynanan maç"), ("gol", "Toplam gol"), ("ort", "Maç başına gol"),
                                ("ev", "Ev sahibi kazandı"), ("ber", "Berabere"), ("dep", "Deplasman kazandı")):
            self.kartlar[anahtar] = kart_olustur(kartlar, baslik)

        govde = tk.Frame(ic, background=ARKA_PLAN)
        govde.pack(fill="both", expand=True, pady=(12, 0))
        govde.columnconfigure(0, weight=1, uniform="s")
        govde.columnconfigure(1, weight=1, uniform="s")
        sol = tk.Frame(govde, background=ARKA_PLAN)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        bolum_basligi(sol, "Sezonun yıldızları", pady=(0, 4))
        self.oduller = tk.Frame(sol, background=ARKA_PLAN)
        self.oduller.pack(fill="x")
        bolum_basligi(sol, "Öne çıkan maçlar")
        self.maclar = tk.Frame(sol, background=ARKA_PLAN)
        self.maclar.pack(fill="x")
        sag = tk.Frame(govde, background=ARKA_PLAN)
        sag.grid(row=0, column=1, sticky="nsew")
        bolum_basligi(sag, "Maçlardaki gol sayısı", pady=(0, 4))
        alan = tk.Frame(sag, background=ARKA_PLAN, height=260)
        alan.pack(fill="x")
        alan.pack_propagate(False)
        self.figur, self.eksen, self.tuval = grafik_olustur(alan, 5, 2.6)
        self.figur.subplots_adjust(left=0.08, right=0.98, top=0.95, bottom=0.16)

        bolum_basligi(ic, "Teknik direktör değişiklikleri")
        self.hocalar = Tablo(ic, ("Ne zaman", "Takım", "Ayrılan", "Sebep", "Yerine gelen"),
                             {"Takım": 170, "Ayrılan": 170, "Sebep": 260, "Yerine gelen": 170}, yukseklik=7,
                             rozet_sutunu="Takım", bos_yazi="Bu sezon bu ligde hoca değişikliği olmadı")
        self.hocalar.sutun_genisligi("Ne zaman", 110)
        self.hocalar.pack(fill="x", pady=(0, 10))

    def goster(self, **ayarlar):
        if self.ilk_acilis:
            self.ilk_acilis = False
            takim = self.benim
            if takim and self.durum["takimlar"][takim]["lig"]:
                self.lig.set(LIGLER[self.durum["takimlar"][takim]["lig"]]["ad"])
        self.yenile()
        self.kaydirma.basa_don()

    def yenile(self):
        durum = self.durum
        kod = self.lig_kodlari[self.lig.get()]
        self.alt_yazi.configure(text=f"{sezon_adi(durum['sezon'])} · {LIGLER[kod]['ad']}")
        self.sezon_sonu_doldur()
        ozet = istatistik.sezon_ozeti(durum, kod)
        degerler = {"mac": ozet.get("mac_sayisi", "-"), "gol": ozet.get("toplam_gol", "-"),
                    "ort": ozet.get("mac_basi_gol", "-"),
                    "ev": f"%{ozet['ev_galibiyet_yuzde']}" if ozet else "-",
                    "ber": f"%{ozet['beraberlik_yuzde']}" if ozet else "-",
                    "dep": f"%{ozet['dep_galibiyet_yuzde']}" if ozet else "-"}
        for anahtar, deger in degerler.items():
            self.kartlar[anahtar].configure(text=str(deger))

        temizle(self.oduller)
        for baslik, ad, takim, deger in istatistik.sezon_odulleri(durum, kod):
            satir = tk.Frame(self.oduller, background=KART_RENGI)
            satir.pack(fill="x", pady=2)
            yazi_etiketi(satir, baslik, 9, True, renk=SOLUK_YAZI, width=16, anchor="w").pack(side="left", padx=(12, 0),
                                                                                           pady=8)
            yazi_etiketi(satir, " " + ad, 11, True, image=rozet_resmi(takim, 20), compound="left").pack(side="left")
            yazi_etiketi(satir, deger, 10, renk=ALTIN).pack(side="right", padx=12)
        if not ozet:
            yazi_etiketi(self.oduller, "Sezon başlayınca dolacak.", 10, renk=SOLUK_YAZI, zemin=ARKA_PLAN).pack(anchor="w")

        temizle(self.maclar)
        if ozet:
            for baslik, mac in (("En farklı skor", ozet["en_farkli_mac"]), ("En gollü maç", ozet["en_gollu_mac"])):
                satir = tk.Frame(self.maclar, background=KART_RENGI, cursor="hand2")
                satir.pack(fill="x", pady=2)
                a = yazi_etiketi(satir, baslik, 9, True, renk=SOLUK_YAZI, width=16, anchor="w")
                a.pack(side="left", padx=(12, 0), pady=8)
                b = yazi_etiketi(satir, istatistik.skor_metni(mac), 11, True)
                b.pack(side="left")
                c = yazi_etiketi(satir, mac.get("etiket", "").split(" · ")[-1], 9, renk=SOLUK_YAZI)
                c.pack(side="right", padx=12)
                for parca in (satir, a, b, c):
                    parca.bind("<Button-1>", lambda olay, m=mac: self.uyg.mac_ac(m))
        self.grafik_ciz(ozet)
        self.hocalar.doldur(istatistik.hoca_degisikligi_satirlari(durum, kod))

    def grafik_ciz(self, ozet):
        e = self.eksen
        e.clear()
        grafigi_koyu_yap(e)
        dagilim = ozet.get("gol_dagilimi", {}) if ozet else {}
        if dagilim:
            e.bar(list(dagilim), list(dagilim.values()), color=GRAFIK_RENKLERI[0], width=0.7)
            e.set_xticks(list(dagilim))
            e.set_xlabel("Maçtaki toplam gol", fontsize=8)
        else:
            e.text(0.5, 0.5, "Henüz maç yok", ha="center", va="center", color=SOLUK_YAZI, transform=e.transAxes)
        self.tuval.draw_idle()

    def sezon_sonu_doldur(self):
        """Sezon bittiyse en üstte bütün şampiyonları ve ödülleri gösterir."""
        temizle(self.sezon_sonu)
        rapor = self.durum.get("sezon_sonu")
        if not rapor:
            return
        kutu = tk.Frame(self.sezon_sonu, background="#1d1a10", highlightthickness=1, highlightbackground="#6b5a1e")
        kutu.pack(fill="x", pady=(0, 10))
        ust = tk.Frame(kutu, background="#1d1a10")
        ust.pack(fill="x", padx=16, pady=(12, 4))
        yazi_etiketi(ust, f"🏆  {sezon_adi(self.durum['sezon'])} SEZONU TAMAMLANDI", 13, True, renk=ALTIN,
                     zemin="#1d1a10").pack(side="left")
        ttk.Button(ust, text="Yeni sezona geç  ▸", style="Accent.TButton", command=self.uyg.yeni_sezon).pack(
            side="right")
        if rapor.get("menajer"):
            yazi_etiketi(kutu, "Yönetimin değerlendirmesi: " + rapor["menajer"], 10, renk="#e8e0c0", zemin="#1d1a10",
                         wraplength=1100, justify="left").pack(anchor="w", padx=16)
        izgara = tk.Frame(kutu, background="#1d1a10")
        izgara.pack(fill="x", padx=16, pady=(8, 12))
        kayitlar = [(LIGLER[kod]["ad"], sira[0]) for kod, sira in rapor["siralamalar"].items()]
        kayitlar += [(KUPALAR[kod]["ad"], bilgi["sampiyon"]) for kod, bilgi in rapor["kupalar"].items()]
        kayitlar += [(kupa["ad"], kupa["sampiyon"]) for kupa in self.durum.get("ulusal", {}).values() if kupa["sampiyon"]]
        kayitlar += [(odul["baslik"], odul["ad"] + " · " + odul["takim"]) for odul in rapor["oduller"]]
        for i, (baslik, deger) in enumerate(kayitlar):
            hucre = tk.Frame(izgara, background="#1d1a10")
            hucre.grid(row=i // 4, column=i % 4, sticky="w", padx=(0, 24), pady=3)
            izgara.columnconfigure(i % 4, weight=1)
            yazi_etiketi(hucre, baslik.upper(), 8, True, renk="#9a8a5a", zemin="#1d1a10").pack(anchor="w")
            takim = deger.split(" · ")[-1] if deger else None
            resim = rozet_resmi(takim, 18) if takim in self.durum["takimlar"] else ""
            yazi_etiketi(hucre, " " + (deger or "-"), 10, True, zemin="#1d1a10", image=resim,
                         compound="left").pack(anchor="w")
