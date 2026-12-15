# =============================================================================
# arayuz/mac_oncesi.py
# Maç öncesi ekranı: menajerin her maçından önce açılır.
#   - iki takımın kimliği, lig sırası, son 5 maç, moral
#   - hücum / savunma / orta saha / moral karşılaştırma çubukları
#   - rakibin tehlikeli oyuncuları ve tahmini oyun anlayışı
#   - bizim muhtemel 11'imiz (sakat ve cezalılar ayrıca)
#   - diziliş ve oyun anlayışı seçimi
# Menajer "Maça çık" (canlı) ya da "Hızlı sonuç" seçer.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun.mac_motoru import takim_gucleri, oynayabilecekler, takim_etkisi
from oyun.moral import takim_morali, moral_yazisi, form_yazisi
from oyun.oyuncu import ilk_onbir_sec
from oyun.takvim import tarih_yazisi
from oyun.veriler import DIZILIS_YAZILARI, MENTALITELER, MEVKILER
from arayuz import saha
from arayuz.bilesenler import yazi_etiketi, rozet_resmi, form_rozetleri, temizle
from arayuz.mac_detay import yeni_pencere
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, HATA_RENGI, KALIN_YAZI_TIPI, CIZGI_RENGI


def dizilis_yazisi(dizilis):
    return "-".join(str(sayi) for sayi in dizilis)


class MacOncesi:
    """Maç öncesi penceresi. secim(karar) ile "canli", "hizli" ya da None (vazgeç) döner."""

    def __init__(self, uyg, bilgi, secim):
        self.uyg = uyg
        self.durum = uyg.durum
        self.bilgi = bilgi
        self.secim = secim
        self.benim = uyg.benim
        self.taraf = "ev" if bilgi["ev"] == self.benim else "dep"
        self.rakip = bilgi["dep"] if self.taraf == "ev" else bilgi["ev"]
        self.karar = None

        self.pencere = yeni_pencere(uyg.pencere, "Maç öncesi", "1180x800")
        self.pencere.protocol("WM_DELETE_WINDOW", self.vazgec)
        self.pencere.grab_set()
        zemin = ttk.Frame(self.pencere, padding=14)
        zemin.pack(fill="both", expand=True)
        self.ust_kart(zemin)

        govde = ttk.Frame(zemin)
        govde.pack(fill="both", expand=True, pady=(12, 0))
        govde.columnconfigure(0, weight=1, uniform="m")
        govde.columnconfigure(1, weight=1, uniform="m")
        govde.rowconfigure(0, weight=1)
        self.sol = tk.Frame(govde, background=KART_RENGI)
        self.sol.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.sag = tk.Frame(govde, background=KART_RENGI)
        self.sag.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        alt = ttk.Frame(zemin)
        alt.pack(fill="x", pady=(12, 0))
        ttk.Label(alt, text="Diziliş").pack(side="left")
        self.dizilis = ttk.Combobox(alt, values=list(DIZILIS_YAZILARI), state="readonly", width=8)
        self.dizilis.set(dizilis_yazisi(self.durum["dizilisler"][self.benim]))
        self.dizilis.pack(side="left", padx=(6, 18))
        self.dizilis.bind("<<ComboboxSelected>>", lambda olay: self.ayar_degisti())
        ttk.Label(alt, text="Oyun anlayışı").pack(side="left")
        self.mentalite = tk.StringVar(value=self.durum["taktik"].get("mentalite", "Dengeli"))
        for ad in MENTALITELER:
            ttk.Radiobutton(alt, text=ad, value=ad, variable=self.mentalite,
                            command=self.ayar_degisti).pack(side="left", padx=4)
        ttk.Button(alt, text="Maça çık  ▶", style="Buyuk.Accent.TButton", command=lambda: self.bitir("canli")).pack(
            side="right")
        ttk.Button(alt, text="Hızlı sonuç", command=lambda: self.bitir("hizli")).pack(side="right", padx=8)
        ttk.Button(alt, text="Kadroyu düzenle", command=self.kadroya_git).pack(side="right")
        self.pencere.bind("<Return>", lambda olay: self.bitir("canli"))
        self.yenile()

    # -------------------------------------------------------- üst kart

    def ust_kart(self, ust):
        kart = tk.Frame(ust, background=KART_RENGI)
        kart.pack(fill="x")
        kart.columnconfigure(2, weight=1)
        bilgi = self.bilgi
        for taraf, logo_sutunu, yazi_sutunu, hiza in (("ev", 0, 1, "w"), ("dep", 4, 3, "e")):
            takim = bilgi[taraf]
            tk.Label(kart, image=rozet_resmi(takim, 64), background=KART_RENGI).grid(
                row=0, column=logo_sutunu, rowspan=3, padx=16, pady=12)
            renk = ALTIN if takim == self.benim else "white"
            yazi_etiketi(kart, takim, 16, True, renk=renk).grid(row=0, column=yazi_sutunu, sticky=hiza + "s")
            sira = istatistik.takim_sirasi(self.durum, takim)
            alt = istatistik.takim_ligi_adi(self.durum, takim)
            if sira and self.durum["ligler"][self.durum["takimlar"][takim]["lig"]]["hafta"]:
                alt += f" · {sira[0]}. sıra"
            yazi_etiketi(kart, alt, 9, renk=SOLUK_YAZI).grid(row=1, column=yazi_sutunu, sticky=hiza)
            harfler = [m["Sonuç"] for m in istatistik.takim_son_maclari(self.durum, takim, 5)][::-1]
            form_rozetleri(kart, harfler).grid(row=2, column=yazi_sutunu, sticky=hiza + "n", pady=(4, 0))
        yazi_etiketi(kart, "VS", 24, True, renk=SOLUK_YAZI).grid(row=0, column=2, rowspan=2)
        yer = "Tarafsız saha" if bilgi["tarafsiz"] else ("İç saha" if self.taraf == "ev" else "Deplasman")
        yazi_etiketi(kart, f"{bilgi['etiket']}\n{tarih_yazisi(bilgi['tarih'])} · {yer}", 9, renk=SOLUK_YAZI,
                     justify="center").grid(row=2, column=2)

    # -------------------------------------------------------- içerik

    def onbir(self, takim):
        uygunlar = oynayabilecekler(self.durum, takim, self.bilgi["ceza_anahtari"])
        tercih = self.durum["taktik"].get("ilk11") if takim == self.benim else None
        return ilk_onbir_sec(uygunlar, tuple(self.durum["dizilisler"][takim]), tercih)

    def yenile(self):
        temizle(self.sol)
        temizle(self.sag)
        benim_onbir, rakip_onbir = self.onbir(self.benim), self.onbir(self.rakip)
        self.karsilastirma(self.sol, benim_onbir, rakip_onbir)
        self.rakip_analizi(self.sol)
        self.muhtemel_onbir(self.sag, benim_onbir)

    def karsilastirma(self, ust, benim_onbir, rakip_onbir):
        yazi_etiketi(ust, "GÜÇ KARŞILAŞTIRMASI", 8, True, renk="#7a7a7a").pack(anchor="w", padx=16, pady=(14, 6))
        b_h, b_s, b_o = takim_gucleri(benim_onbir)
        r_h, r_s, r_o = takim_gucleri(rakip_onbir)
        b_e, r_e = takim_etkisi(self.durum, self.benim), takim_etkisi(self.durum, self.rakip)
        satirlar = (("Hücum", b_h + b_e, r_h + r_e), ("Orta saha", b_o, r_o), ("Savunma", b_s + b_e, r_s + r_e),
                    ("Moral", takim_morali(self.durum, self.benim), takim_morali(self.durum, self.rakip)))
        benim_renk = saha.takim_vurgusu(self.durum, self.benim)
        rakip_renk = saha.takim_vurgusu(self.durum, self.rakip)
        if saha.renk_farki(benim_renk, rakip_renk) < 90:
            rakip_renk = saha.DEP_RENGI
        for ad, benim, rakip in satirlar:
            satir = tk.Frame(ust, background=KART_RENGI)
            satir.pack(fill="x", padx=16, pady=3)
            yazi_etiketi(satir, f"{benim:.0f}", 10, True, width=4).pack(side="left")
            tuval = tk.Canvas(satir, height=16, background=KART_RENGI, highlightthickness=0)
            tuval.pack(side="left", fill="x", expand=True, padx=6)
            yazi_etiketi(satir, f"{rakip:.0f}", 10, True, width=4).pack(side="right")
            tuval.bind("<Configure>", lambda olay, t=tuval, b=benim, r=rakip, a=ad: self.cubuk_ciz(
                t, b, r, a, benim_renk, rakip_renk))
        tahmini = "Kazanma şansınız yüksek" if b_h + b_s - r_h - r_s > 6 else (
            "Zorlu bir maç" if r_h + r_s - b_h - b_s > 6 else "Dengeli bir maç")
        yazi_etiketi(ust, tahmini, 11, True, renk=ALTIN).pack(anchor="w", padx=16, pady=(8, 0))

    def cubuk_ciz(self, tuval, benim, rakip, ad, benim_renk, rakip_renk):
        tuval.delete("all")
        genislik = tuval.winfo_width()
        oran = benim / max(1, benim + rakip)
        orta = genislik * oran
        tuval.create_rectangle(0, 3, orta - 1, 15, fill=benim_renk, width=0)
        tuval.create_rectangle(orta + 1, 3, genislik, 15, fill=rakip_renk, width=0)
        tuval.create_text(genislik / 2, 9, text=ad, fill="white", font=(KALIN_YAZI_TIPI, 8))

    def rakip_analizi(self, ust):
        tk.Frame(ust, background=CIZGI_RENGI, height=1).pack(fill="x", padx=16, pady=12)
        yazi_etiketi(ust, f"RAKİP ANALİZİ · {self.rakip.upper()}", 8, True, renk="#7a7a7a").pack(anchor="w", padx=16)
        hoca = self.durum["hocalar"].get(self.rakip, {})
        fark = self.durum["takimlar"][self.rakip]["guc"] - self.durum["takimlar"][self.benim]["guc"]
        beklenen = "hücuma çıkması" if fark >= 6 else ("kapanması" if fark <= -6 else "dengeli oynaması")
        yazi_etiketi(ust, f"Teknik direktör: {hoca.get('ad', '-')} · {dizilis_yazisi(self.durum['dizilisler'][self.rakip])}"
                          f"\nRakibin {beklenen} bekleniyor · moral: "
                          f"{moral_yazisi(takim_morali(self.durum, self.rakip)).lower()}", 10, renk="#d0d0d0",
                     justify="left").pack(anchor="w", padx=16, pady=(4, 8))
        yazi_etiketi(ust, "Tehlikeli oyuncular", 9, True, renk=SOLUK_YAZI).pack(anchor="w", padx=16)
        oyuncular = [self.durum["oyuncular"][i] for i in self.durum["kadrolar"][self.rakip]]
        tehlikeliler = sorted(oyuncular, key=lambda o: -(o["s"]["gol"] * 2 + o["s"]["asist"] + o["guc"] / 10
                                                         + o.get("form", 0)))[:4]
        for o in tehlikeliler:
            durum_yazisi = istatistik.durum_yazisi(o)
            satir = yazi_etiketi(ust, f"  {o['ad']}  ·  {o['mevki']} {o['guc']}  ·  {o['s']['gol']} gol, "
                                      f"{o['s']['asist']} asist  {form_yazisi(o.get('form', 0))}"
                                      + (f"  ({durum_yazisi})" if durum_yazisi else ""),
                                 10, renk=HATA_RENGI if durum_yazisi else "#e0e0e0", cursor="hand2")
            satir.pack(anchor="w", padx=16, pady=1)
            satir.bind("<Button-1>", lambda olay, i=o["id"]: self.uyg.oyuncu_ac(i))

    def muhtemel_onbir(self, ust, onbir):
        yazi_etiketi(ust, f"MUHTEMEL 11 · {dizilis_yazisi(self.durum['dizilisler'][self.benim])}", 8, True,
                     renk="#7a7a7a").pack(anchor="w", padx=16, pady=(14, 6))
        sira = {m: i for i, m in enumerate(MEVKILER)}
        tercih = set(self.durum["taktik"].get("ilk11", []))
        for o in sorted(onbir, key=lambda o: (sira[o["mevki"]], -o["guc"])):
            satir = tk.Frame(ust, background=KART_RENGI)
            satir.pack(fill="x", padx=16, pady=1)
            yazi_etiketi(satir, str(o["forma_no"]), 10, True, renk=SOLUK_YAZI, width=3, anchor="e").pack(side="left")
            yazi_etiketi(satir, o["mevki"], 9, renk=SOLUK_YAZI, width=4).pack(side="left")
            yazi_etiketi(satir, ("★ " if o["id"] in tercih else "") + o["ad"], 10,
                         renk=ALTIN if o["id"] in tercih else "#e8e8e8", anchor="w").pack(side="left")
            yazi_etiketi(satir, f"{o['guc']}  {form_yazisi(o.get('form', 0))}", 10, True).pack(side="right")
        eksikler = [self.durum["oyuncular"][i] for i in self.durum["kadrolar"][self.benim]
                    if self.durum["oyuncular"][i].get("sakat", 0) > 0
                    or self.durum["oyuncular"][i].get(self.bilgi["ceza_anahtari"], 0) > 0]
        if eksikler:
            tk.Frame(ust, background=CIZGI_RENGI, height=1).pack(fill="x", padx=16, pady=10)
            yazi_etiketi(ust, "Oynayamayacaklar: " + ", ".join(
                f"{o['ad']} ({'sakat' if o.get('sakat', 0) else 'cezalı'})" for o in eksikler), 9, renk=HATA_RENGI,
                wraplength=520, justify="left").pack(anchor="w", padx=16)
        yazi_etiketi(ust, f"Takım morali: {moral_yazisi(takim_morali(self.durum, self.benim))}", 10, True,
                     renk=ALTIN).pack(anchor="w", padx=16, pady=(10, 0))

    # -------------------------------------------------------- kararlar

    def ayar_degisti(self):
        self.durum["dizilisler"][self.benim] = list(DIZILIS_YAZILARI[self.dizilis.get()])
        self.durum["taktik"]["mentalite"] = self.mentalite.get()
        hoca = self.durum["hocalar"].get(self.benim)
        if hoca is not None:
            hoca["dizilis"] = self.dizilis.get()
        self.uyg.kaydedilmedi = True
        self.yenile()

    def kadroya_git(self):
        self.bitir(None)
        self.uyg.sayfa_ac("kadro")
        self.uyg.bildirim(True, "Kadronuzu düzenledikten sonra 'Devam' ile maça dönün.")

    def vazgec(self):
        self.bitir(None)

    def bitir(self, karar):
        self.pencere.grab_release()
        self.pencere.destroy()
        self.secim(karar)
