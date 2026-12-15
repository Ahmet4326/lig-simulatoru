# =============================================================================
# arayuz/sayfalar/kariyer.py
# Menajerin kariyeri: profil (reyting, toplam maçlar, kupalar), yönetimin
# güveni ve sezon hedefi, iş teklifleri, kulüp kulüp kariyer geçmişi ve
# kulübün gelir-gider kayıtları.
# =============================================================================

import tkinter as tk
from tkinter import ttk, messagebox

from oyun.istatistik import finans_satirlari
from oyun.kariyer import guven_yazisi, kulube_gec
from oyun.ligler_veri import LIGLER
from oyun.oyuncu import deger_yazisi
from oyun.sezon import sezon_adi
from arayuz.bilesenler import Tablo, sayfa_basligi, yazi_etiketi, rozet_resmi, temizle, bolum_basligi
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, ARKA_PLAN, BASARI_RENGI, UYARI_RENGI, HATA_RENGI


class KariyerSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Kariyer")
        self.profil = tk.Frame(self, background=KART_RENGI)
        self.profil.pack(fill="x")

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True, pady=(12, 0))
        govde.columnconfigure(0, weight=1, uniform="k")
        govde.columnconfigure(1, weight=1, uniform="k")
        govde.rowconfigure(0, weight=1)

        sol = ttk.Frame(govde)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        bolum_basligi(sol, "İş teklifleri", pady=(0, 4))
        self.teklifler = tk.Frame(sol, background=ARKA_PLAN)
        self.teklifler.pack(fill="x")
        bolum_basligi(sol, "Kariyer geçmişi")
        self.gecmis = Tablo(sol, ("Sezon", "Kulüp", "Lig", "Sıra", "Hedef", "Sonuç"),
                            {"Kulüp": 160, "Lig": 120, "Hedef": 170}, yukseklik=10, rozet_sutunu="Kulüp",
                            bos_yazi="İlk sezonunuz devam ediyor")
        self.gecmis.sutun_genisligi("Sezon", 70)
        self.gecmis.pack(fill="both", expand=True)

        sag = ttk.Frame(govde)
        sag.grid(row=0, column=1, sticky="nsew")
        bolum_basligi(sag, "Kulübün gelir ve giderleri", pady=(0, 4))
        self.finans = Tablo(sag, ("Tarih", "Açıklama", "Miktar"), {"Açıklama": 320}, yukseklik=18,
                            siralanabilir=False, bos_yazi="Kayıt yok")
        self.finans.sutun_genisligi("Miktar", 90)
        self.finans.agac.tag_configure("arti", foreground="#5fd38d")
        self.finans.agac.tag_configure("eksi", foreground="#ff7b72")
        self.finans.pack(fill="both", expand=True)

    def yenile(self):
        durum = self.durum
        menajer = durum["menajer"]
        takim = menajer["takim"]
        self.alt_yazi.configure(text=f"{menajer['ad']} · " + (takim or "kulüpsüz"))
        self.profili_doldur(menajer, takim)
        self.teklifleri_doldur()
        satirlar = []
        for kayit in reversed(menajer["kariyer"]):
            satirlar.append({"Sezon": sezon_adi(kayit["sezon"]), "Kulüp": kayit["takim"], "Lig": kayit.get("lig", ""),
                             "Sıra": kayit.get("sira", ""), "Hedef": kayit.get("hedef", ""),
                             "Sonuç": kayit["sonuc"] + (" 🏆" * len(kayit.get("kupalar", [])))})
        self.gecmis.doldur(satirlar, etiketler=lambda s: ("kotu",) if s["Sonuç"].startswith("Kovuldu") else ())
        self.finans.doldur(finans_satirlari(durum),
                           etiketler=lambda s: ("arti",) if s["Miktar"].startswith("+") else ("eksi",))

    def profili_doldur(self, menajer, takim):
        temizle(self.profil)
        if takim:
            tk.Label(self.profil, image=rozet_resmi(takim, 64), background=KART_RENGI).pack(side="left", padx=18,
                                                                                            pady=14)
        kimlik = tk.Frame(self.profil, background=KART_RENGI)
        kimlik.pack(side="left", fill="y", pady=14, padx=(0 if takim else 18, 0))
        yazi_etiketi(kimlik, menajer["ad"], 20, True).pack(anchor="w")
        if takim:
            hedef = menajer.get("hedef") or {}
            yazi_etiketi(kimlik, f"{takim} teknik direktörü · Sezon hedefi: {hedef.get('yazi', '-')}", 10,
                         renk=SOLUK_YAZI).pack(anchor="w")
        else:
            yazi_etiketi(kimlik, "Şu anda kulüpsüz. Aşağıdaki iş tekliflerinden birini kabul edin.", 10,
                         renk=HATA_RENGI).pack(anchor="w")
        if menajer["kupalar"]:
            yazi_etiketi(kimlik, "🏆 " + " · ".join(menajer["kupalar"][-4:]), 9, renk=ALTIN, wraplength=640,
                         justify="left").pack(anchor="w", pady=(4, 0))

        kutular = tk.Frame(self.profil, background=KART_RENGI)
        kutular.pack(side="right", padx=18)
        toplam = menajer["toplam"]
        oran = f"%{100 * toplam['g'] / toplam['mac']:.0f}" if toplam["mac"] else "-"
        guven = menajer["guven"]
        renk = BASARI_RENGI if guven >= 60 else (UYARI_RENGI if guven >= 30 else HATA_RENGI)
        for baslik, deger, deger_rengi in (("Menajer reytingi", menajer["reyting"], "white"),
                                           ("Maç", toplam["mac"], "white"),
                                           ("G / B / M", f"{toplam['g']} / {toplam['b']} / {toplam['m']}", "white"),
                                           ("Galibiyet oranı", oran, "white"), ("Kupa", len(menajer["kupalar"]), ALTIN),
                                           ("Yönetim", guven_yazisi(guven) if takim else "-", renk)):
            kutu = tk.Frame(kutular, background=KART_RENGI)
            kutu.pack(side="left", padx=10)
            yazi_etiketi(kutu, baslik.upper(), 8, True, renk="#7a7a7a").pack(anchor="w")
            yazi_etiketi(kutu, str(deger), 14, True, renk=deger_rengi).pack(anchor="w")

    def teklifleri_doldur(self):
        temizle(self.teklifler)
        teklifler = self.durum.get("is_teklifleri", [])
        if not teklifler:
            yazi_etiketi(self.teklifler, "Şu anda iş teklifi yok. Başarılı sezonlar büyük kulüplerin dikkatini çeker.",
                         10, renk=SOLUK_YAZI, zemin=ARKA_PLAN, wraplength=560, justify="left").pack(anchor="w")
            return
        for takim in teklifler:
            bilgi = self.durum["takimlar"][takim]
            kart = tk.Frame(self.teklifler, background=KART_RENGI)
            kart.pack(fill="x", pady=3)
            tk.Label(kart, image=rozet_resmi(takim, 40), background=KART_RENGI).pack(side="left", padx=12, pady=10)
            yazilar = tk.Frame(kart, background=KART_RENGI)
            yazilar.pack(side="left", fill="y", pady=10)
            yazi_etiketi(yazilar, takim, 12, True).pack(anchor="w")
            lig = LIGLER[bilgi["lig"]]["ad"] if bilgi["lig"] else bilgi["ulke"]
            yazi_etiketi(yazilar, f"{lig} · güç {bilgi['guc']} · bütçe {deger_yazisi(bilgi['butce'])}", 9,
                         renk=SOLUK_YAZI).pack(anchor="w")
            ttk.Button(kart, text="Kabul et", style="Accent.TButton",
                       command=lambda t=takim: self.teklifi_kabul_et(t)).pack(side="right", padx=12)
            ttk.Button(kart, text="Kulübü incele", command=lambda t=takim: self.uyg.takim_ac(t)).pack(side="right")

    def teklifi_kabul_et(self, takim):
        menajer = self.durum["menajer"]
        if menajer["takim"] and not messagebox.askyesno(
                "İş teklifi", f"{menajer['takim']} kulübünden ayrılıp {takim} kulübüne geçmek istiyor musunuz?",
                parent=self):
            return
        kulube_gec(self.durum, takim)
        self.uyg.kaydedilmedi = True
        self.uyg.bildirim(True, f"{takim} kulübünün yeni teknik direktörü oldunuz!")
        self.uyg.ust_cubugu_yenile()
        self.uyg.sayfa_ac("ana")
