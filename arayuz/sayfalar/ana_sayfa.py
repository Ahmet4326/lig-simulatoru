# =============================================================================
# arayuz/sayfalar/ana_sayfa.py
# Ana sayfa. Kariyer modunda kulübün özeti: sıra, hedef, yönetimin güveni,
# sıradaki ve son maçlar, lig tablosu ve son haberler.
# İzleyici modunda son oynanan günün maçları ve Süper Lig tablosu.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.kariyer import guven_yazisi
from oyun.moral import takim_morali, moral_yazisi
from oyun.kupa import takimin_kupasi
from oyun.ligler_veri import LIGLER, KUPALAR
from oyun.sezon import sezon_adi
from oyun.takvim import tarih_yazisi, kisa_tarih
from arayuz.bilesenler import (Tablo, kart_olustur, yazi_etiketi, rozet_resmi, form_rozetleri, bolum_basligi,
                               temizle)
from arayuz.sayfalar import Sayfa
from arayuz.tema import (KART_RENGI, SOLUK_YAZI, BASARI_RENGI, UYARI_RENGI, HATA_RENGI, HABER_RENKLERI,
                         ARKA_PLAN, VURGU)


class AnaSayfa(Sayfa):
    def kur(self):
        self.baslik = ttk.Label(self, text="", style="Baslik.TLabel")
        self.baslik.pack(anchor="w")
        self.alt_baslik = ttk.Label(self, text="", style="Soluk.TLabel")
        self.alt_baslik.pack(anchor="w", pady=(0, 12))

        self.kartlar_cercevesi = ttk.Frame(self)
        self.kartlar_cercevesi.pack(fill="x")
        self.kartlar = {}
        for anahtar, baslik in (("sira", "Lig sırası"), ("puan", "Puan · Averaj"), ("hedef", "Yönetimin hedefi"),
                                ("guven", "Yönetimin güveni"), ("moral", "Takım morali"), ("avrupa", "Kupalar")):
            self.kartlar[anahtar] = kart_olustur(self.kartlar_cercevesi, baslik)
        self.guven_cubugu = ttk.Progressbar(self.kartlar["guven"].master, maximum=100, length=140)
        self.guven_cubugu.pack(anchor="w", fill="x", pady=(4, 0))

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True, pady=(14, 0))
        govde.columnconfigure(0, weight=5, uniform="g")
        govde.columnconfigure(1, weight=4, uniform="g")
        govde.rowconfigure(0, weight=1)

        sol = ttk.Frame(govde)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.sol_ust_baslik = bolum_basligi(sol, "Sıradaki maçlar", pady=(0, 4))
        self.fikstur = Tablo(sol, ("Tarih", "Yarışma", "Yer", "Rakip"), {"Rakip": 220}, yukseklik=5,
                             rozet_sutunu="Rakip", siralanabilir=False, cift_tik=lambda s: self.uyg.takim_ac(s["Rakip"]),
                             bos_yazi="Sezonun kalan maçı yok")
        self.fikstur.pack(fill="x")
        self.sol_alt_baslik = bolum_basligi(sol, "Son maçlar")
        self.form = tk.Frame(sol, background=ARKA_PLAN)
        self.form.pack(anchor="w", pady=(0, 6))
        self.son_maclar = Tablo(sol, ("Tarih", "Yarışma", "Yer", "Rakip", "Skor", "Sonuç"), {"Rakip": 220},
                                yukseklik=8, rozet_sutunu="Rakip", siralanabilir=False,
                                cift_tik=lambda s: self.uyg.mac_ac(s["mac"]),
                                bos_yazi="Henüz maç oynanmadı.\nÜstteki 'Devam' düğmesiyle simülasyonu başlatın.")
        self.son_maclar.agac.tag_configure("G", foreground="#5fd38d")
        self.son_maclar.agac.tag_configure("M", foreground="#ff7b72")
        self.son_maclar.pack(fill="both", expand=True)

        sag = ttk.Frame(govde)
        sag.grid(row=0, column=1, sticky="nsew")
        self.tablo_basligi = bolum_basligi(sag, "Puan durumu", pady=(0, 4))
        self.lig_tablosu = Tablo(sag, ("#", "Takım", "O", "AV", "P"), {"Takım": 200}, yukseklik=9,
                                 rozet_sutunu="Takım", siralanabilir=False,
                                 cift_tik=lambda s: self.uyg.takim_ac(s["Takım"]))
        for sutun in ("#", "O", "AV", "P"):
            self.lig_tablosu.sutun_genisligi(sutun, 42)
        self.lig_tablosu.pack(fill="both", expand=True)
        bolum_basligi(sag, "Yapılacaklar")
        self.yapilacaklar = tk.Frame(sag, background=ARKA_PLAN)
        self.yapilacaklar.pack(fill="x")
        bolum_basligi(sag, "Son haberler")
        self.haberler = tk.Frame(sag, background=ARKA_PLAN)
        self.haberler.pack(fill="x")

    def yenile(self):
        durum = self.durum
        takim = self.benim
        if takim:
            self.kariyer_yenile(takim)
        else:
            self.izleyici_yenile()
        self.haberleri_doldur()
        self.yapilacaklari_doldur()

    # -------------------------------------------------------- kariyer modu

    def kariyer_yenile(self, takim):
        durum = self.durum
        menajer = durum["menajer"]
        kod = durum["takimlar"][takim]["lig"]
        lig = durum["ligler"][kod]
        self.baslik.configure(text=f"Hoş geldiniz, {menajer['ad']}", image=rozet_resmi(takim, 32), compound="left")
        hoca = durum["hocalar"].get(takim, {})
        self.alt_baslik.configure(text=f"{takim} · {LIGLER[kod]['ad']} · {sezon_adi(durum['sezon'])} · "
                                       f"Kariyer: {menajer['toplam']['g']}G {menajer['toplam']['b']}B "
                                       f"{menajer['toplam']['m']}M")
        self.kartlar_cercevesi.pack(fill="x")
        sira = istatistik.takim_sirasi(durum, takim)
        satir = lig["tablo"][takim]
        self.kartlar["sira"].configure(text=f"{sira[0]}. / {sira[1]}" if lig["hafta"] else "-")
        self.kartlar["puan"].configure(text=f"{satir['P']} P · {satir['AG'] - satir['YG']:+d}")
        hedef = menajer.get("hedef") or {}
        self.kartlar["hedef"].configure(text=hedef.get("yazi", "-").split(" (")[0])
        guven = menajer["guven"]
        renk = BASARI_RENGI if guven >= 60 else (UYARI_RENGI if guven >= 30 else HATA_RENGI)
        self.kartlar["guven"].configure(text=guven_yazisi(guven), foreground=renk)
        self.guven_cubugu["value"] = guven
        moral = takim_morali(durum, takim)
        self.kartlar["moral"].configure(text=f"{moral_yazisi(moral)} ({moral:.0f})",
                                        foreground=BASARI_RENGI if moral >= 70 else (UYARI_RENGI if moral >= 45
                                                                                    else HATA_RENGI))
        kupa = takimin_kupasi(durum, takim)
        parcalar = []
        if kupa:
            parcalar.append(f"{KUPALAR[kupa]['kisa']}: {durum['kupalar'][kupa]['ilerleme'][takim]}")
        ulusal = durum.get("ulusal", {}).get(kod)
        if ulusal and takim in ulusal["ilerleme"]:
            parcalar.append(f"Kupa: {ulusal['ilerleme'][takim]}")
        self.kartlar["avrupa"].configure(text=" · ".join(parcalar) or "-")

        self.sol_ust_baslik.configure(text="SIRADAKİ MAÇLAR")
        self.fikstur.pack(fill="x")
        self.fikstur.doldur(istatistik.takimin_fiksturu(durum, takim, 5))
        self.sol_alt_baslik.configure(text="SON MAÇLAR")
        son = istatistik.takim_son_maclari(durum, takim, 12)
        temizle(self.form)
        self.son_maclar.agac.heading("Rakip", text="Rakip")
        self.son_maclar.agac.heading("Sonuç", text="Sonuç")
        self.son_maclar.agac.column("Sonuç", width=60, anchor="center")
        form_rozetleri(self.form, [m["Sonuç"] for m in son[:5]][::-1], zemin=ARKA_PLAN).pack(anchor="w")
        self.son_maclar.doldur(son, etiketler=lambda s: (s["Sonuç"],))
        self.lig_tablosunu_doldur(kod, takim)

    # -------------------------------------------------------- izleyici modu

    def izleyici_yenile(self):
        durum = self.durum
        menajer = durum.get("menajer")
        if menajer:
            self.baslik.configure(text=f"{menajer['ad']} · kulüpsüz", image="")
            self.alt_baslik.configure(text="Kariyer sayfasından gelen iş tekliflerini değerlendirin.")
        else:
            self.baslik.configure(text="Avrupa futbolu", image="")
            self.alt_baslik.configure(text=f"İzleyici modu · {sezon_adi(durum['sezon'])} sezonu")
        self.kartlar_cercevesi.pack_forget()
        self.fikstur.pack_forget()
        son_gun = durum.get("son_gun")
        gruplar = istatistik.gunun_maclari(durum, son_gun["sira"]) if son_gun else []
        if gruplar:
            gun = durum["takvim"][son_gun["sira"]]
            self.sol_ust_baslik.configure(text="SON OYNANAN GÜN · " + tarih_yazisi(gun["tarih"]).upper())
        else:
            self.sol_ust_baslik.configure(text="HENÜZ MAÇ OYNANMADI")
        self.sol_alt_baslik.configure(text="")
        temizle(self.form)
        satirlar = []
        for baslik, maclar in gruplar:
            for mac in maclar:
                satirlar.append({"Tarih": kisa_tarih(mac["tarih"]), "Yarışma": baslik.split(" · ")[0],
                                 "Yer": "", "Rakip": mac["ev"],
                                 "Skor": f"{mac['ev_gol']} - {mac['dep_gol']}{istatistik.skor_eki(mac)}",
                                 "Sonuç": mac["dep"], "mac": mac})
        self.son_maclar.agac.heading("Rakip", text="Ev sahibi")
        self.son_maclar.agac.heading("Sonuç", text="Deplasman")
        self.son_maclar.agac.column("Sonuç", width=180, anchor="w")
        self.son_maclar.doldur(satirlar)
        self.lig_tablosunu_doldur("TR", None)

    def lig_tablosunu_doldur(self, kod, takim):
        self.tablo_basligi.configure(text=LIGLER[kod]["ad"].upper())
        self.lig_tablosu.doldur(istatistik.puan_tablosu_satirlari(self.durum, kod), renk_sutunu="Durum",
                                etiketler=lambda s: ("benim",) if s["Takım"] == takim else ())
        if takim:
            for iid, satir in self.lig_tablosu.satirlar.items():
                if satir["Takım"] == takim:
                    self.lig_tablosu.agac.see(iid)

    def yapilacaklari_doldur(self):
        """Menajeri bekleyen işler; tıklanınca ilgili sayfa açılır."""
        temizle(self.yapilacaklar)
        durum = self.durum
        takim = self.benim
        isler = []
        okunmamis = sum(1 for h in durum.get("haberler", []) if not h["okundu"])
        if okunmamis:
            isler.append(("✉", f"{okunmamis} okunmamış mesajınız var", "haberler"))
        if takim:
            from oyun.sezon import menajerin_gunluk_maci
            from oyun.sozlesme import biten_sozlesmeler
            from oyun.transfer import transfer_acik_mi
            bilgi = menajerin_gunluk_maci(durum)
            if bilgi:
                rakip = bilgi["dep"] if bilgi["ev"] == takim else bilgi["ev"]
                isler.append(("⚽", f"Bugün maç günü: {rakip}. Taktiğinizi kontrol edin, sonra 'Devam'a basın", "taktik"))
            bitenler = biten_sozlesmeler(durum, takim)
            if bitenler:
                isler.append(("✍", f"{len(bitenler)} oyuncunun sözleşmesi bu sezon bitiyor", "kadro"))
            if durum.get("gelen_teklifler"):
                isler.append(("⇄", f"Oyuncularınız için {len(durum['gelen_teklifler'])} teklif bekliyor", "transfer"))
            if transfer_acik_mi(durum):
                isler.append(("€", "Transfer dönemi açık: kadronuzu güçlendirin", "transfer"))
            eksikler = [i for i in durum["taktik"].get("ilk11", []) if durum["oyuncular"].get(i, {}).get("sakat")]
            if eksikler:
                isler.append(("✚", "İlk 11'inizde sakat oyuncu var", "taktik"))
        elif durum.get("is_teklifleri"):
            isler.append(("♜", "İş teklifleriniz var: yeni kulübünüzü seçin", "kariyer"))
        if durum["asama"] == "sezon_bitti":
            isler.append(("🏆", "Sezon bitti: özete bakın ve yeni sezona geçin", "sezon"))
        if not isler:
            yazi_etiketi(self.yapilacaklar, "Her şey yolunda. 'Devam' ile ilerleyin.", 10, renk=SOLUK_YAZI,
                         zemin=ARKA_PLAN).pack(anchor="w")
        for simge, metin, sayfa in isler[:6]:
            satir = tk.Frame(self.yapilacaklar, background=KART_RENGI, cursor="hand2")
            satir.pack(fill="x", pady=2)
            a = yazi_etiketi(satir, simge, 11, True, renk=VURGU, width=3)
            a.pack(side="left", padx=(6, 0), pady=5)
            b = yazi_etiketi(satir, metin, 10, anchor="w")
            b.pack(side="left", fill="x", expand=True)
            c = yazi_etiketi(satir, "›", 12, True, renk=SOLUK_YAZI)
            c.pack(side="right", padx=10)
            for parca in (satir, a, b, c):
                parca.bind("<Button-1>", lambda olay, s=sayfa: self.uyg.sayfa_ac(s))

    def haberleri_doldur(self):
        temizle(self.haberler)
        haberler = self.durum.get("haberler", [])[:5]
        for haber in haberler:
            satir = tk.Frame(self.haberler, background=KART_RENGI, cursor="hand2")
            satir.pack(fill="x", pady=2)
            tk.Frame(satir, background=HABER_RENKLERI.get(haber["tur"], "#555"), width=4).pack(side="left", fill="y")
            yazi = yazi_etiketi(satir, ("● " if not haber["okundu"] else "") + haber["baslik"], 10,
                                not haber["okundu"], anchor="w")
            yazi.pack(side="left", fill="x", expand=True, padx=10, pady=6)
            tarih = yazi_etiketi(satir, kisa_tarih(haber["tarih"]) if haber["tarih"] else "", 9, renk=SOLUK_YAZI)
            tarih.pack(side="right", padx=10)
            for parca in (satir, yazi, tarih):
                parca.bind("<Button-1>", lambda olay: self.uyg.sayfa_ac("haberler"))
        if not haberler:
            yazi_etiketi(self.haberler, "Haber yok", 10, renk=SOLUK_YAZI, zemin=ARKA_PLAN).pack(anchor="w")
