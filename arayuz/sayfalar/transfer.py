# =============================================================================
# arayuz/sayfalar/transfer.py
# Transfer (kariyer modu):
#   Piyasa          -> filtrelerle oyuncu arama ve teklif yapma
#   Oyuncu sat      -> kendi oyuncunuz için kulüplerden teklif toplama
#   Gelen teklifler -> yapay zekâ kulüplerin oyuncularınız için teklifleri
#   Kiralıklar      -> kiraladığınız ve kiraya verdiğiniz oyuncular, opsiyonlar, taksitler
#   Transferler     -> bu sezon (ya da bütün sezonlar) yapılan transferler
# Teklif panelinde satın alma (ödeme biçimi, sonraki satıştan pay, maaş, süre) ya da
# kiralama (maaş payı, ücret, satın alma opsiyonu) seçilir.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik, transfer, scout, kiralik
from oyun.ligler_veri import LIGLER
from oyun.oyuncu import piyasa_degeri, deger_yazisi
from oyun.takvim import kisa_tarih
from oyun.sozlesme import maas_talebi, maas_yazisi, bos_maas, maas_butcesi, toplam_maas, serbest_teklif
from oyun.veriler import MEVKI_ADLARI
from arayuz.bilesenler import Tablo, sayfa_basligi, yazi_etiketi, rozet_resmi, temizle
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, SOLUK_YAZI, BASARI_RENGI, HATA_RENGI, UYARI_RENGI, reyting_rengi

PIYASA_SUTUNLARI = ("Oyuncu", "Takım", "Mvk", "Uyruk", "Yaş", "Reyting", "Pot.", "Değer")


def bedeli_oku(metin):
    """Kullanıcının yazdığı bedeli milyon € olarak okur: '12,5' -> 12.5. Hatalıysa None."""
    try:
        return round(float(metin.replace("M€", "").replace(",", ".").strip()), 2)
    except ValueError:
        return None


class TransferSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Transfer")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True)
        self.piyasa_kur()
        self.serbest_kur()
        self.satis_kur()
        self.gelen_kur()
        self.kiralik_kur()
        self.gecmis_kur()
        self.defter.bind("<<NotebookTabChanged>>", lambda olay: self.yenile())

    # -------------------------------------------------------- piyasa

    def piyasa_kur(self):
        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Piyasa")
        filtre = ttk.Frame(sekme)
        filtre.pack(fill="x", pady=(0, 8))
        ttk.Label(filtre, text="Ara").grid(row=0, column=0, sticky="w")
        self.ara = ttk.Entry(filtre, width=22)
        self.ara.grid(row=1, column=0, padx=(0, 10))
        self.ara.bind("<Return>", lambda olay: self.piyasayi_doldur())
        ttk.Label(filtre, text="Mevki").grid(row=0, column=1, sticky="w")
        self.mevki = ttk.Combobox(filtre, values=["Hepsi"] + list(MEVKI_ADLARI.values()), state="readonly", width=11)
        self.mevki.current(0)
        self.mevki.grid(row=1, column=1, padx=(0, 10))
        ttk.Label(filtre, text="Lig").grid(row=0, column=2, sticky="w")
        self.lig_adlari = {"Hepsi": None, **{lig["ad"]: kod for kod, lig in LIGLER.items()}, "Diğer kulüpler": "DIGER"}
        self.lig = ttk.Combobox(filtre, values=list(self.lig_adlari), state="readonly", width=20)
        self.lig.current(0)
        self.lig.grid(row=1, column=2, padx=(0, 10))
        ttk.Label(filtre, text="En az reyting").grid(row=0, column=3, sticky="w")
        self.en_az = ttk.Spinbox(filtre, from_=40, to=95, width=6)
        self.en_az.set(65)
        self.en_az.grid(row=1, column=3, padx=(0, 10))
        ttk.Label(filtre, text="En çok yaş").grid(row=0, column=4, sticky="w")
        self.en_cok_yas = ttk.Spinbox(filtre, from_=16, to=40, width=6)
        self.en_cok_yas.set(32)
        self.en_cok_yas.grid(row=1, column=4, padx=(0, 10))
        self.butceye_uygun = tk.BooleanVar(value=True)
        ttk.Checkbutton(filtre, text="Bütçeme uygun", variable=self.butceye_uygun).grid(row=1, column=5, padx=(0, 10))
        ttk.Button(filtre, text="Ara", style="Accent.TButton", command=self.piyasayi_doldur).grid(row=1, column=6)
        for kutu in (self.mevki, self.lig):
            kutu.bind("<<ComboboxSelected>>", lambda olay: self.piyasayi_doldur())

        govde = ttk.Frame(sekme)
        govde.pack(fill="both", expand=True)
        self.piyasa = Tablo(govde, PIYASA_SUTUNLARI, {"Oyuncu": 180, "Takım": 170, "Uyruk": 100}, yukseklik=18,
                            rozet_sutunu="Takım", secildi=self.aday_secildi,
                            cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                            bos_yazi="Filtrelere uyan oyuncu yok")
        for sutun, genislik in (("Mvk", 44), ("Yaş", 44), ("Pot.", 46), ("Değer", 80)):
            self.piyasa.sutun_genisligi(sutun, genislik)
        self.piyasa.pack(side="left", fill="both", expand=True)

        self.teklif_paneli = tk.Frame(govde, background=KART_RENGI, width=320)
        self.teklif_paneli.pack(side="left", fill="y", padx=(12, 0))
        self.teklif_paneli.pack_propagate(False)
        self.secili_aday = None
        self.teklif_turu = tk.StringVar(value="satin")
        self.teklif_panelini_doldur()

    def piyasayi_doldur(self):
        if self.benim is None:
            self.piyasa.doldur([])
            return
        mevki = None
        for kod, ad in MEVKI_ADLARI.items():
            if ad == self.mevki.get():
                mevki = kod
        try:
            en_az, en_cok_yas = int(self.en_az.get()), int(self.en_cok_yas.get())
        except ValueError:
            self.uyg.bildirim(False, "Reyting ve yaş filtrelerine sayı yazın.")
            return
        en_cok_deger = self.durum["takimlar"][self.benim]["butce"] if self.butceye_uygun.get() else None
        satirlar = istatistik.piyasa_satirlari(self.durum, self.ara.get(), mevki, en_az, en_cok_yas, en_cok_deger,
                                               self.lig_adlari[self.lig.get()], ilk=200)
        for satir in satirlar:
            bilinen = scout.bilinen(self.durum, self.durum["oyuncular"][satir["id"]])
            satir["Reyting"], satir["Pot."] = bilinen["guc"], bilinen["pot"]
        self.piyasa.doldur(satirlar, etiketler=lambda s: ("soluk",) if s["Durum"] else ())

    def aday_secildi(self, satir):
        self.secili_aday = satir["id"]
        self.karsi_teklif = None
        self.teklif_panelini_doldur()

    def teklif_panelini_doldur(self, sonuc=None):
        temizle(self.teklif_paneli)
        ic = tk.Frame(self.teklif_paneli, background=KART_RENGI)
        ic.pack(fill="both", expand=True, padx=18, pady=16)
        oyuncu = self.durum["oyuncular"].get(self.secili_aday) if self.secili_aday else None
        if oyuncu is None:
            yazi_etiketi(ic, "Teklif yapmak için listeden\nbir oyuncu seçin.", 10, renk=SOLUK_YAZI,
                         justify="left").pack(anchor="w")
            return
        yazi_etiketi(ic, oyuncu["ad"], 14, True, wraplength=280, justify="left").pack(anchor="w")
        yazi_etiketi(ic, f"{MEVKI_ADLARI[oyuncu['mevki']]} · {oyuncu['yas']} yaş · {oyuncu.get('uyruk') or ''}", 9,
                     renk=SOLUK_YAZI).pack(anchor="w")
        yazi_etiketi(ic, " " + oyuncu["takim"], 10, image=rozet_resmi(oyuncu["takim"], 20), compound="left").pack(
            anchor="w", pady=(6, 10))
        bilgi = tk.Frame(ic, background=KART_RENGI)
        bilgi.pack(fill="x")
        bilinen = scout.bilinen(self.durum, oyuncu)
        for i, (baslik, deger, renk) in enumerate((("Reyting", bilinen["guc"], reyting_rengi(oyuncu["guc"])
                                                     if bilinen["rapor"] or "-" not in bilinen["guc"] else "#3a3a3a"),
                                                    ("Potansiyel", bilinen["pot"], "#3a3a3a"),
                                                    ("Değer", deger_yazisi(piyasa_degeri(oyuncu)), "#3a3a3a"))):
            kutu = tk.Frame(bilgi, background=renk)
            kutu.grid(row=0, column=i, sticky="nsew", padx=(0, 4))
            bilgi.columnconfigure(i, weight=1)
            yazi_etiketi(kutu, baslik, 8, renk="#dddddd", zemin=renk).pack(pady=(4, 0))
            yazi_etiketi(kutu, str(deger), 12, True, renk="white", zemin=renk).pack(pady=(0, 4))
        onem = {"yildiz": "Kulübünün yıldızı", "as": "İlk 11 oyuncusu", "yedek": "Yedek oyuncu"}[
            transfer.takimdaki_onemi(self.durum, oyuncu)]
        yazi_etiketi(ic, onem, 9, renk=SOLUK_YAZI).pack(anchor="w", pady=(8, 0))
        if bilinen["rapor"]:
            yazi_etiketi(ic, "Scout: " + bilinen["rapor"]["yorum"], 9, True, renk="#9fd3ff").pack(anchor="w")
        elif not scout.raporu_var(self.durum, oyuncu):
            ttk.Button(ic, text="Scout gönder (2 gün)", command=lambda: self.scout_gonder(oyuncu["id"])).pack(
                anchor="w", pady=(4, 0))
        if self.benim:
            talep = maas_talebi(self.durum, oyuncu, self.benim)
            sigar = talep <= bos_maas(self.durum, self.benim)
            yazi_etiketi(ic, f"Maaş talebi: {maas_yazisi(talep)}" + ("" if sigar else "  (bütçeyi aşıyor)"), 9,
                         renk=SOLUK_YAZI if sigar else HATA_RENGI).pack(anchor="w", pady=(2, 12))

        secim = tk.Frame(ic, background=KART_RENGI)
        secim.pack(fill="x", pady=(0, 6))
        for deger, yazi in (("satin", "Satın al"), ("kirala", "Kirala")):
            ttk.Radiobutton(secim, text=yazi, value=deger, variable=self.teklif_turu,
                            command=self.teklif_panelini_doldur).pack(side="left", padx=(0, 12))
        if self.teklif_turu.get() == "satin":
            self.satin_alma_alanlari(ic, oyuncu)
        else:
            self.kiralama_alanlari(ic, oyuncu)
        butce = self.durum["takimlar"][self.benim]["butce"] if self.benim else 0
        yazi_etiketi(ic, f"Bütçeniz: {deger_yazisi(butce)}", 9, renk=SOLUK_YAZI).pack(anchor="w")
        if not transfer.transfer_acik_mi(self.durum):
            yazi_etiketi(ic, "Transfer dönemi kapalı (Ağustos, Ocak ve sezon arası açık).", 9, renk=UYARI_RENGI,
                         wraplength=280, justify="left").pack(anchor="w", pady=(6, 0))
        if sonuc is not None:
            basarili, metin = sonuc
            yazi_etiketi(ic, metin, 10, True, renk=BASARI_RENGI if basarili else HATA_RENGI, wraplength=280,
                         justify="left").pack(anchor="w", pady=(12, 0))
        ttk.Button(ic, text="Oyuncu profili", command=lambda: self.uyg.oyuncu_ac(oyuncu["id"])).pack(
            side="bottom", fill="x")

    def alan(self, ic, baslik, genislik=10, deger=""):
        """Etiketli küçük giriş kutusu (iki sütunlu ızgarada)."""
        cerceve = tk.Frame(ic, background=KART_RENGI)
        yazi_etiketi(cerceve, baslik, 8, renk=SOLUK_YAZI).pack(anchor="w")
        kutu = ttk.Entry(cerceve, width=genislik)
        kutu.insert(0, deger)
        kutu.pack(anchor="w")
        return cerceve, kutu

    def satin_alma_alanlari(self, ic, oyuncu):
        izgara = tk.Frame(ic, background=KART_RENGI)
        izgara.pack(fill="x")
        cerceve, self.bedel = self.alan(izgara, "Bedel (M€)", 10, f"{piyasa_degeri(oyuncu):.1f}")
        cerceve.grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.bedel.bind("<Return>", lambda olay: self.teklif_yap())
        talep = maas_talebi(self.durum, oyuncu, self.benim) if self.benim else 0
        cerceve, self.maas = self.alan(izgara, "Maaş (M€/yıl)", 10, f"{talep:.3f}")
        cerceve.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        cerceve = tk.Frame(izgara, background=KART_RENGI)
        yazi_etiketi(cerceve, "Süre (yıl)", 8, renk=SOLUK_YAZI).pack(anchor="w")
        self.sure = ttk.Spinbox(cerceve, from_=1, to=5, width=6)
        self.sure.set(4 if oyuncu["yas"] <= 27 else 2)
        self.sure.pack(anchor="w")
        cerceve.grid(row=1, column=0, sticky="w", pady=(0, 4))
        cerceve = tk.Frame(izgara, background=KART_RENGI)
        yazi_etiketi(cerceve, "Satıştan pay (%)", 8, renk=SOLUK_YAZI).pack(anchor="w")
        self.satis_payi = ttk.Spinbox(cerceve, from_=0, to=30, increment=5, width=6)
        self.satis_payi.set(0)
        self.satis_payi.pack(anchor="w")
        cerceve.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        yazi_etiketi(ic, "Ödeme", 8, renk=SOLUK_YAZI).pack(anchor="w")
        self.odeme = ttk.Combobox(ic, values=list(transfer.ODEME_SECENEKLERI), state="readonly", width=30)
        self.odeme.current(0)
        self.odeme.pack(anchor="w", pady=(0, 6))
        ucret = transfer.menajer_ucreti(oyuncu, piyasa_degeri(oyuncu))
        notlar = [f"Menajer ücreti ≈ {deger_yazisi(ucret)}"]
        serbest = transfer.serbest_kalma_bedeli(self.durum, oyuncu)
        if serbest is not None:
            notlar.append(f"Serbest kalma bedeli: {deger_yazisi(serbest)} (bunu öderseniz kulüp hayır diyemez)")
        yazi_etiketi(ic, "\n".join(notlar), 8, renk=SOLUK_YAZI, wraplength=280, justify="left").pack(anchor="w")
        satir = tk.Frame(ic, background=KART_RENGI)
        satir.pack(fill="x", pady=(6, 6))
        ttk.Button(satir, text="Teklif yap", style="Accent.TButton", command=self.teklif_yap).pack(side="left")
        if getattr(self, "karsi_teklif", None):
            ttk.Button(satir, text=f"Karşı teklif: {deger_yazisi(self.karsi_teklif)}",
                       command=self.karsi_teklifi_yaz).pack(side="left", padx=8)

    def kiralama_alanlari(self, ic, oyuncu):
        if kiralik.kiralik_yazisi(oyuncu):
            yazi_etiketi(ic, "Bu oyuncu zaten kiralık oynuyor.", 9, renk=UYARI_RENGI).pack(anchor="w")
            return
        izgara = tk.Frame(ic, background=KART_RENGI)
        izgara.pack(fill="x")
        cerceve = tk.Frame(izgara, background=KART_RENGI)
        yazi_etiketi(cerceve, "Maaşın üstlendiğiniz payı", 8, renk=SOLUK_YAZI).pack(anchor="w")
        self.kiralik_pay = ttk.Combobox(cerceve, values=["%25", "%50", "%75", "%100"], state="readonly", width=8)
        self.kiralik_pay.current(3)
        self.kiralik_pay.pack(anchor="w")
        cerceve.grid(row=0, column=0, sticky="w", pady=(0, 4))
        cerceve, self.kiralik_ucret = self.alan(izgara, "Kiralama ücreti (M€)", 10,
                                                f"{piyasa_degeri(oyuncu) * 0.05:.2f}")
        cerceve.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        cerceve, self.kiralik_opsiyon = self.alan(izgara, "Satın alma opsiyonu (M€)", 10)
        cerceve.grid(row=1, column=0, sticky="w", pady=(0, 4))
        self.kiralik_zorunlu = tk.BooleanVar(value=False)
        ttk.Checkbutton(izgara, text="Zorunlu", variable=self.kiralik_zorunlu).grid(row=1, column=1, sticky="sw",
                                                                                   padx=(10, 0), pady=(0, 6))
        yazi_etiketi(ic, f"Yıllık maaşı {maas_yazisi(oyuncu.get('maas', 0))}. Opsiyonu boş bırakırsanız sezon sonunda "
                         "oyuncu kulübüne döner; zorunlu opsiyonda bedel gelecek yaz ödenir ve oyuncu sizde kalır.",
                     8, renk=SOLUK_YAZI, wraplength=280, justify="left").pack(anchor="w")
        ttk.Button(ic, text="Kiralık teklif et", style="Accent.TButton", command=self.kiralik_teklif_yap).pack(
            anchor="w", pady=(6, 6))

    def karsi_teklifi_yaz(self):
        self.bedel.delete(0, "end")
        self.bedel.insert(0, f"{self.karsi_teklif:.1f}")
        self.odeme.current(0)

    def kiralik_teklif_yap(self):
        try:
            pay = int(self.kiralik_pay.get().strip("%")) / 100
            ucret = bedeli_oku(self.kiralik_ucret.get() or "0")
            opsiyon_yazi = self.kiralik_opsiyon.get().strip()
            opsiyon = bedeli_oku(opsiyon_yazi) if opsiyon_yazi else None
        except ValueError:
            ucret = None
        if ucret is None or (self.kiralik_opsiyon.get().strip() and opsiyon is None):
            self.teklif_panelini_doldur((False, "Ücret ve opsiyon için sayı yazın (ör. 0,5)."))
            return
        basarili, mesaj = kiralik.kiralik_teklifi(self.durum, self.secili_aday, pay, ucret, opsiyon,
                                                  self.kiralik_zorunlu.get())
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.uyg.ust_cubugu_yenile()
            self.piyasayi_doldur()
        self.teklif_panelini_doldur((basarili, mesaj))

    def scout_gonder(self, oyuncu_id):
        basarili, mesaj = scout.oyuncu_izle(self.durum, oyuncu_id)
        self.uyg.bildirim(basarili, mesaj)
        self.uyg.kaydedilmedi = True

    def goster(self, **ayarlar):
        if ayarlar.get("oyuncu_id") in self.durum["oyuncular"]:
            self.defter.select(0)
            self.secili_aday = ayarlar["oyuncu_id"]
            self.yenile()
            self.teklif_panelini_doldur()
            return
        self.yenile()

    def teklif_yap(self):
        bedel = bedeli_oku(self.bedel.get())
        maas = bedeli_oku(self.maas.get())
        try:
            yil, pay = int(self.sure.get()), int(self.satis_payi.get()) / 100
        except ValueError:
            yil = None
        if bedel is None or maas is None or yil is None:
            self.teklif_panelini_doldur((False, "Bedel, maaş, süre ve pay için sayı yazın (ör. 12,5)."))
            return
        pesin = transfer.ODEME_SECENEKLERI[self.odeme.get()]
        basarili, mesaj = transfer.teklif_yap(self.durum, self.secili_aday, bedel, pesin=pesin, satis_payi=pay,
                                              maas=maas, yil=yil)
        self.karsi_teklif = None
        oyuncu = self.durum["oyuncular"].get(self.secili_aday)
        if not basarili and oyuncu is not None and ("teklifi reddetti" in mesaj or "görüşmeyi reddetti" in mesaj):
            self.karsi_teklif = transfer.istenen_bedel(self.durum, oyuncu)
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.uyg.ust_cubugu_yenile()
            self.piyasayi_doldur()
        self.teklif_panelini_doldur((basarili, mesaj))

    # -------------------------------------------------------- oyuncu satma

    def satis_kur(self):
        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Oyuncu sat")
        sol = ttk.Frame(sekme)
        sol.pack(side="left", fill="both", expand=True)
        ttk.Label(sol, text="Satmak istediğiniz oyuncuyu seçin, kulüplerden gelen teklifleri görün.",
                  style="Soluk.TLabel").pack(anchor="w", pady=(0, 6))
        self.kadrom = Tablo(sol, ("Oyuncu", "Mvk", "Yaş", "Reyting", "Pot.", "Değer", "Maç", "Gol"),
                            {"Oyuncu": 200}, yukseklik=18, secildi=self.satilacak_secildi,
                            cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]))
        self.kadrom.pack(fill="both", expand=True)
        sag = ttk.Frame(sekme)
        sag.pack(side="left", fill="both", padx=(14, 0))
        self.satis_basligi = ttk.Label(sag, text="Teklifler", style="AltBaslik.TLabel")
        self.satis_basligi.pack(anchor="w")
        self.satis_teklifleri = Tablo(sag, ("Kulüp", "Bedel"), {"Kulüp": 220}, yukseklik=6, rozet_sutunu="Kulüp",
                                      siralanabilir=False, bos_yazi="Bu oyuncuya teklif yapan\nkulüp yok")
        self.satis_teklifleri.sutun_genisligi("Bedel", 90)
        self.satis_teklifleri.pack(fill="x", pady=(6, 8))
        ttk.Button(sag, text="Seçili teklifi kabul et", style="Accent.TButton",
                   command=self.satisi_onayla).pack(fill="x")
        ttk.Label(sag, text="Kiralık talepleri", style="AltBaslik.TLabel").pack(anchor="w", pady=(16, 0))
        self.kiralik_talepleri = Tablo(sag, ("Kulüp", "Maaş payı", "Ücret", "Opsiyon"), {"Kulüp": 170}, yukseklik=4,
                                       rozet_sutunu="Kulüp", siralanabilir=False,
                                       bos_yazi="Bu oyuncuyu kiralamak\nisteyen kulüp yok")
        for sutun, genislik in (("Maaş payı", 70), ("Ücret", 70), ("Opsiyon", 110)):
            self.kiralik_talepleri.sutun_genisligi(sutun, genislik)
        self.kiralik_talepleri.pack(fill="x", pady=(6, 8))
        ttk.Button(sag, text="Seçili kulübe kiralık gönder", command=self.kiraliga_gonder).pack(fill="x")
        self.satis_mesaji = ttk.Label(sag, text="", wraplength=320, justify="left")
        self.satis_mesaji.pack(anchor="w", pady=(10, 0))
        self.satilacak = None

    def satilacak_secildi(self, satir):
        self.satilacak = satir["id"]
        oyuncu = self.durum["oyuncular"][satir["id"]]
        self.satis_basligi.configure(text=f"{oyuncu['ad']} için teklifler")
        teklifler = transfer.satis_teklifleri(self.durum, satir["id"])
        self.satis_teklifleri.doldur([{"Kulüp": t, "Bedel": deger_yazisi(b), "bedel": b} for t, b in teklifler])
        self.kiralik_talepleri.doldur([
            {"Kulüp": t["takim"], "Maaş payı": f"%{round(t['pay'] * 100)}", "Ücret": deger_yazisi(t["ucret"]),
             "Opsiyon": (deger_yazisi(t["opsiyon"]) + (" zorunlu" if t["zorunlu"] else "")) if t["opsiyon"] else "-"}
            for t in kiralik.kiralik_talepleri(self.durum, satir["id"])])
        self.satis_mesaji.configure(text=f"Piyasa değeri: {deger_yazisi(piyasa_degeri(oyuncu))}", foreground="#dddddd")

    def satisi_onayla(self):
        teklif = self.satis_teklifleri.secili()
        if teklif is None or self.satilacak is None:
            self.satis_mesaji.configure(text="Önce bir oyuncu ve bir teklif seçin.", foreground=HATA_RENGI)
            return
        basarili, mesaj = transfer.oyuncu_sat(self.durum, self.satilacak, teklif["Kulüp"], teklif["bedel"])
        self.satis_mesaji.configure(text=mesaj, foreground=BASARI_RENGI if basarili else HATA_RENGI)
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.satilacak = None
            self.satis_teklifleri.doldur([])
            self.uyg.ust_cubugu_yenile()
            self.kadromu_doldur()

    def kiraliga_gonder(self):
        talep = self.kiralik_talepleri.secili()
        if talep is None or self.satilacak is None:
            self.satis_mesaji.configure(text="Önce bir oyuncu ve bir kiralık talebi seçin.", foreground=HATA_RENGI)
            return
        basarili, mesaj = kiralik.kiraliga_gonder(self.durum, self.satilacak, talep["Kulüp"])
        self.satis_mesaji.configure(text=mesaj, foreground=BASARI_RENGI if basarili else HATA_RENGI)
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.satilacak = None
            self.satis_teklifleri.doldur([])
            self.kiralik_talepleri.doldur([])
            self.uyg.ust_cubugu_yenile()
            self.kadromu_doldur()

    def kadromu_doldur(self):
        if self.benim is None:
            self.kadrom.doldur([])
            return
        satirlar = istatistik.kadro_satirlari(self.durum, self.benim)
        satirlar.sort(key=lambda s: -s["Reyting"])
        self.kadrom.doldur(satirlar)

    # -------------------------------------------------------- gelen teklifler

    def gelen_kur(self):
        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Gelen teklifler")
        self.gelen_sekmesi = sekme
        ttk.Label(sekme, text="Transfer dönemlerinde diğer kulüpler oyuncularınız için teklif yapar. "
                              "Teklifler dönem kapanınca geçersiz olur.", style="Soluk.TLabel").pack(anchor="w",
                                                                                               pady=(0, 6))
        self.gelenler = Tablo(sekme, ("Tarih", "Oyuncu", "Reyting", "Kulüp", "Teklif", "Piyasa değeri"),
                              {"Oyuncu": 200, "Kulüp": 200}, yukseklik=12, rozet_sutunu="Kulüp",
                              bos_yazi="Bekleyen teklif yok")
        self.gelenler.pack(fill="both", expand=True)
        dugmeler = ttk.Frame(sekme)
        dugmeler.pack(fill="x", pady=(8, 0))
        ttk.Button(dugmeler, text="Kabul et", style="Accent.TButton",
                   command=lambda: self.gelen_yanitla(True)).pack(side="left")
        ttk.Button(dugmeler, text="Reddet", command=lambda: self.gelen_yanitla(False)).pack(side="left", padx=8)

    def gelenleri_doldur(self):
        satirlar = []
        for teklif in self.durum.get("gelen_teklifler", []):
            oyuncu = self.durum["oyuncular"].get(teklif["oyuncu_id"])
            if oyuncu is None:
                continue
            satirlar.append({"Tarih": kisa_tarih(teklif["tarih"]), "Oyuncu": oyuncu["ad"], "Reyting": oyuncu["guc"],
                             "Kulüp": teklif["takim"], "Teklif": deger_yazisi(teklif["bedel"]),
                             "Piyasa değeri": deger_yazisi(piyasa_degeri(oyuncu)), "no": teklif["no"]})
        self.gelenler.doldur(satirlar)
        self.defter.tab(self.gelen_sekmesi, text=f"Gelen teklifler ({len(satirlar)})" if satirlar else "Gelen teklifler")

    def gelen_yanitla(self, kabul):
        satir = self.gelenler.secili()
        if satir is None:
            self.uyg.bildirim(False, "Önce bir teklif seçin.")
            return
        basarili, mesaj = transfer.gelen_teklifi_yanitla(self.durum, satir["no"], kabul)
        self.uyg.bildirim(basarili, mesaj)
        self.uyg.kaydedilmedi = True
        self.uyg.ust_cubugu_yenile()
        self.gelenleri_doldur()

    # -------------------------------------------------------- kiralıklar ve taksitler

    def kiralik_kur(self):
        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Kiralıklar")
        ttk.Label(sekme, text="Kiraladığınız oyuncular", style="AltBaslik.TLabel").pack(anchor="w")
        sutunlar = ("Oyuncu", "Mvk", "Yaş", "Reyting", "Kulüp", "Maaş payı", "Opsiyon", "Maç", "Gol", "Ort. Puan")
        self.gelen_kiraliklar = Tablo(sekme, sutunlar, {"Oyuncu": 190, "Kulüp": 170, "Opsiyon": 130}, yukseklik=6,
                                      rozet_sutunu="Kulüp", cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                                      bos_yazi="Kiraladığınız oyuncu yok. Piyasa sekmesinde 'Kirala'yı seçin.")
        self.gelen_kiraliklar.pack(fill="x", pady=(4, 4))
        dugmeler = ttk.Frame(sekme)
        dugmeler.pack(fill="x")
        ttk.Button(dugmeler, text="Satın alma opsiyonunu kullan", style="Accent.TButton",
                   command=self.opsiyonu_kullan).pack(side="left")
        ttk.Label(sekme, text="Kiraya verdiğiniz oyuncular", style="AltBaslik.TLabel").pack(anchor="w", pady=(14, 0))
        self.giden_kiraliklar = Tablo(sekme, sutunlar, {"Oyuncu": 190, "Kulüp": 170, "Opsiyon": 130}, yukseklik=6,
                                      rozet_sutunu="Kulüp", cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]),
                                      bos_yazi="Kiraya verdiğiniz oyuncu yok. 'Oyuncu sat' sekmesinden gönderebilirsiniz.")
        self.giden_kiraliklar.pack(fill="x", pady=(4, 4))
        ttk.Label(sekme, text="Bekleyen taksitler (yeni sezon başlarken ödenir)", style="AltBaslik.TLabel").pack(
            anchor="w", pady=(14, 0))
        self.taksit_tablosu = Tablo(sekme, ("Açıklama", "Borçlu", "Alacaklı", "Tutar"),
                                    {"Açıklama": 260, "Borçlu": 170, "Alacaklı": 170}, yukseklik=4,
                                    bos_yazi="Bekleyen taksit yok")
        self.taksit_tablosu.pack(fill="both", expand=True, pady=(4, 0))

    def kiraliklari_doldur(self):
        gelenler, gidenler = kiralik.kiraliklarim(self.durum)

        def satir(oyuncu, kulup):
            k = oyuncu["kiralik"]
            a = oyuncu["s"]
            return {"Oyuncu": oyuncu["ad"], "Mvk": oyuncu["mevki"], "Yaş": oyuncu["yas"], "Reyting": oyuncu["guc"],
                    "Kulüp": kulup, "Maaş payı": f"%{round(k['pay'] * 100)}",
                    "Opsiyon": (deger_yazisi(k["opsiyon"]) + (" zorunlu" if k["zorunlu"] else "")) if k.get("opsiyon")
                    else "-", "Maç": a["mac"], "Gol": a["gol"], "Ort. Puan": istatistik.ortalama_puan(a),
                    "id": oyuncu["id"]}
        self.gelen_kiraliklar.doldur([satir(o, o["kiralik"]["sahip"]) for o in gelenler])
        self.giden_kiraliklar.doldur([satir(o, o["takim"]) for o in gidenler])
        self.taksit_tablosu.doldur([{"Açıklama": t["aciklama"], "Borçlu": t["borclu"], "Alacaklı": t["alacakli"],
                                     "Tutar": deger_yazisi(t["tutar"])} for t in self.durum.get("taksitler", [])
                                    if self.benim in (t["borclu"], t["alacakli"])])

    def opsiyonu_kullan(self):
        satir = self.gelen_kiraliklar.secili()
        if satir is None:
            self.uyg.bildirim(False, "Önce kiraladığınız bir oyuncu seçin.")
            return
        basarili, mesaj = kiralik.opsiyonu_kullan(self.durum, satir["id"])
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.uyg.ust_cubugu_yenile()
        self.kiraliklari_doldur()

    # -------------------------------------------------------- transfer geçmişi

    def gecmis_kur(self):
        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Transferler")
        araclar = ttk.Frame(sekme)
        araclar.pack(fill="x", pady=(0, 6))
        self.sadece_bu_sezon = tk.BooleanVar(value=True)
        self.sadece_benim = tk.BooleanVar(value=False)
        ttk.Checkbutton(araclar, text="Sadece bu sezon", variable=self.sadece_bu_sezon,
                        command=self.gecmisi_doldur).pack(side="left")
        ttk.Checkbutton(araclar, text="Sadece kulübüm", variable=self.sadece_benim,
                        command=self.gecmisi_doldur).pack(side="left", padx=12)
        self.gecmis_ozeti = ttk.Label(araclar, text="", style="Soluk.TLabel")
        self.gecmis_ozeti.pack(side="right")
        self.gecmis = Tablo(sekme, ("Tarih", "Oyuncu", "Mevki", "Yaş", "Reyting", "Eski kulüp", "Yeni kulüp",
                                    "Bedel", "Tür"), {"Oyuncu": 180, "Eski kulüp": 170, "Yeni kulüp": 170}, yukseklik=18,
                            cift_tik=lambda s: self.uyg.oyuncu_ac(s["id"]), bos_yazi="Henüz transfer yok")
        self.gecmis.pack(fill="both", expand=True)

    def gecmisi_doldur(self):
        takim = self.benim if self.sadece_benim.get() else None
        satirlar = istatistik.transfer_satirlari(self.durum, self.sadece_bu_sezon.get(), takim)
        toplam = sum(k["Bedel"] for k in self.durum.get("transferler", [])
                     if (not self.sadece_bu_sezon.get() or k["sezon"] == self.durum["sezon"])
                     and (takim is None or takim in (k["Eski kulüp"], k["Yeni kulüp"])))
        self.gecmis_ozeti.configure(text=f"{len(satirlar)} transfer · toplam {deger_yazisi(toplam)}")
        self.gecmis.doldur(satirlar[:600], etiketler=lambda s: ("benim",) if self.benim in (s["Eski kulüp"],
                                                                                          s["Yeni kulüp"]) else ())

    # -------------------------------------------------------- yenileme

    def yenile(self):
        if self.benim is None:
            self.alt_yazi.configure(text="Şu anda bir kulübü yönetmiyorsunuz.")
        else:
            acik = transfer.transfer_acik_mi(self.durum)
            self.alt_yazi.configure(
                text=f"{self.benim} · bütçe {deger_yazisi(self.durum['takimlar'][self.benim]['butce'])} · "
                     f"maaşlar {toplam_maas(self.durum, self.benim):.2f}/{maas_butcesi(self.durum, self.benim):.2f} M€ · "
                     f"kadro {len(self.durum['kadrolar'][self.benim])}/30 · "
                     + ("Transfer dönemi AÇIK" if acik else "Transfer dönemi kapalı (Ağustos, Ocak, sezon arası)"))
        secili = self.defter.index("current")
        if secili == 0:
            if not self.piyasa.son_satirlar:
                self.piyasayi_doldur()
            self.teklif_panelini_doldur()
        elif secili == 1:
            self.serbestleri_doldur()
        elif secili == 2:
            self.kadromu_doldur()
        elif secili == 3:
            self.gelenleri_doldur()
        elif secili == 4:
            self.kiraliklari_doldur()
        else:
            self.gecmisi_doldur()
        if secili != 3:
            self.gelenleri_doldur()

    # -------------------------------------------------------- serbest oyuncular

    def serbest_kur(self):
        sekme = ttk.Frame(self.defter, padding=10)
        self.defter.add(sekme, text="Serbest oyuncular")
        ttk.Label(sekme, text="Sözleşmesi biten ve kulübü olmayan oyuncular. Bonservis ödemeden, sadece maaşla "
                              "imzalayabilirsiniz (transfer dönemlerinde).", style="Soluk.TLabel").pack(anchor="w",
                                                                                                    pady=(0, 6))
        govde = ttk.Frame(sekme)
        govde.pack(fill="both", expand=True)
        self.serbestler = Tablo(govde, ("Oyuncu", "Mvk", "Yaş", "Reyting", "Pot.", "Uyruk", "Eski kulüp",
                                        "Maaş beklentisi"), {"Oyuncu": 190, "Eski kulüp": 150, "Uyruk": 100},
                                yukseklik=18, secildi=self.serbest_secildi,
                                bos_yazi="Şu anda serbest oyuncu yok.\nSözleşmesi biten oyuncular sezon sonunda burada olur.")
        self.serbestler.sutun_genisligi("Maaş beklentisi", 120)
        self.serbestler.pack(side="left", fill="both", expand=True)
        panel = tk.Frame(govde, background=KART_RENGI, width=300)
        panel.pack(side="left", fill="y", padx=(12, 0))
        panel.pack_propagate(False)
        ic = tk.Frame(panel, background=KART_RENGI)
        ic.pack(fill="both", expand=True, padx=16, pady=14)
        self.serbest_baslik = yazi_etiketi(ic, "Bir oyuncu seçin", 13, True, wraplength=260, justify="left")
        self.serbest_baslik.pack(anchor="w")
        yazi_etiketi(ic, "Süre (yıl)", 9, renk=SOLUK_YAZI).pack(anchor="w", pady=(12, 0))
        self.serbest_yil = ttk.Spinbox(ic, from_=1, to=5, width=6)
        self.serbest_yil.set(2)
        self.serbest_yil.pack(anchor="w")
        yazi_etiketi(ic, "Yıllık maaş (M€)", 9, renk=SOLUK_YAZI).pack(anchor="w", pady=(8, 0))
        self.serbest_maas = ttk.Entry(ic, width=12)
        self.serbest_maas.pack(anchor="w")
        ttk.Button(ic, text="Sözleşme teklif et", style="Accent.TButton", command=self.serbest_teklif_yap).pack(
            anchor="w", pady=10)
        self.serbest_mesaj = yazi_etiketi(ic, "", 10, True, wraplength=260, justify="left")
        self.serbest_mesaj.pack(anchor="w")
        self.secili_serbest = None

    def serbestleri_doldur(self):
        self.serbestler.doldur(istatistik.serbest_oyuncu_satirlari(self.durum)[:400])

    def serbest_secildi(self, satir):
        self.secili_serbest = satir["id"]
        self.serbest_baslik.configure(text=f"{satir['Oyuncu']}\n{satir['Mvk']} · {satir['Yaş']} yaş · {satir['Reyting']}")
        from oyun.sozlesme import serbest_oyuncu_bul
        oyuncu = serbest_oyuncu_bul(self.durum, satir["id"])
        if oyuncu and self.benim:
            self.serbest_maas.delete(0, "end")
            self.serbest_maas.insert(0, f"{maas_talebi(self.durum, oyuncu, self.benim):.3f}")
        self.serbest_mesaj.configure(text="")

    def serbest_teklif_yap(self):
        if self.secili_serbest is None:
            self.serbest_mesaj.configure(text="Önce bir oyuncu seçin.", foreground=HATA_RENGI)
            return
        try:
            yil, maas = int(self.serbest_yil.get()), float(self.serbest_maas.get().replace(",", "."))
        except ValueError:
            self.serbest_mesaj.configure(text="Süre ve maaş için sayı yazın.", foreground=HATA_RENGI)
            return
        basarili, mesaj = serbest_teklif(self.durum, self.secili_serbest, yil, maas)
        self.serbest_mesaj.configure(text=mesaj, foreground=BASARI_RENGI if basarili else HATA_RENGI)
        self.uyg.bildirim(basarili, mesaj)
        if basarili:
            self.uyg.kaydedilmedi = True
            self.secili_serbest = None
            self.serbestleri_doldur()
            self.uyg.ust_cubugu_yenile()
