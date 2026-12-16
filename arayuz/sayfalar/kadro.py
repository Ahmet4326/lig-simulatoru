# =============================================================================
# arayuz/sayfalar/kadro.py
# Kadro ve taktik (kariyer modu): diziliş, oyun anlayışı ve menajerin kendi
# seçtiği ilk 11. Sağda bir sonraki maçta sahaya çıkacak 11 sahada gösterilir.
# Tercih edilen 11'den sakat ya da cezalı olanların yerine maç motoru en iyi
# uygun oyuncuyu koyar.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from matplotlib.patches import Circle

from oyun import istatistik
from oyun.oyuncu import ilk_onbir_sec
from oyun.moral import moral_yazisi, takim_morali
from arayuz.yuzler import yuz_resmi
from oyun.sozlesme import toplam_maas, maas_butcesi, maas_talebi, maas_yazisi, sozlesme_uzat, bos_maas
from oyun.veriler import DIZILIS_YAZILARI, MENTALITELER, MEVKILER, MEVKI_ADLARI
from arayuz import saha
from arayuz.bilesenler import Tablo, sayfa_basligi, grafik_olustur, yazi_etiketi
from arayuz.sayfalar import Sayfa
from arayuz.tema import ARKA_PLAN, ALTIN

MENTALITE_ACIKLAMALARI = {
    "Defansif": "Daha az gol yersiniz ama daha az pozisyon bulursunuz.",
    "Dengeli": "Takımın doğal oyunu.",
    "Hücum": "Daha çok gol atarsınız ama arkada boşluk verirsiniz.",
}
# Önizleme sahasında mevkilerin kendi kalesinden uzaklığı (sahanın tamamı kullanılır)
ONIZLEME_UZAKLIGI = {"KL": 6, "DF": 28, "OS": 56, "FV": 86}


def dizilis_yazisi(dizilis):
    return "-".join(str(sayi) for sayi in dizilis)


class KadroSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Kadro")

        ayarlar = ttk.Frame(self)
        ayarlar.pack(fill="x", pady=(0, 10))
        ttk.Label(ayarlar, text="Diziliş").pack(side="left")
        self.dizilis = ttk.Combobox(ayarlar, values=list(DIZILIS_YAZILARI), state="readonly", width=8)
        self.dizilis.pack(side="left", padx=(8, 24))
        self.dizilis.bind("<<ComboboxSelected>>", lambda olay: self.dizilis_degisti())
        ttk.Label(ayarlar, text="Oyun anlayışı").pack(side="left")
        self.mentalite = tk.StringVar(value="Dengeli")
        for ad in MENTALITELER:
            ttk.Radiobutton(ayarlar, text=ad, value=ad, variable=self.mentalite,
                            command=self.mentalite_degisti).pack(side="left", padx=6)
        self.mentalite_aciklama = ttk.Label(ayarlar, text="", style="Soluk.TLabel")
        self.mentalite_aciklama.pack(side="left", padx=12)

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)
        govde.columnconfigure(0, weight=3)
        govde.columnconfigure(1, weight=2)
        govde.rowconfigure(0, weight=1)

        sol = ttk.Frame(govde)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        dugmeler = ttk.Frame(sol)
        dugmeler.pack(fill="x", pady=(0, 6))
        ttk.Button(dugmeler, text="★  İlk 11'e al / çıkar", style="Accent.TButton",
                   command=self.secileni_degistir).pack(side="left")
        ttk.Button(dugmeler, text="En iyi 11'i seç", command=self.en_iyileri_sec).pack(side="left", padx=6)
        ttk.Button(dugmeler, text="Seçimi temizle (otomatik)", command=self.temizle).pack(side="left")
        ttk.Button(dugmeler, text="Oyuncu profili", command=self.profil_ac).pack(side="right")
        ttk.Button(dugmeler, text="Sözleşme uzat…", command=self.sozlesme_penceresi).pack(side="right", padx=6)

        self.tablo = Tablo(sol, ("11", "No", "Oyuncu", "Mvk", "Yaş", "Reyting", "Pot.", "Form", "Değer", "Maaş",
                                 "Sözleşme", "Maç", "Gol", "Asist", "Ort. Puan", "Durum"),
                           {"Oyuncu": 180, "Durum": 90}, yukseklik=17,
                           resim=lambda satir: yuz_resmi(self.durum["oyuncular"][satir["id"]], self.durum, 30),
                           cift_tik=lambda satir: self.ilk11_degistir(satir["id"]))
        for sutun, genislik in (("11", 34), ("No", 40), ("Mvk", 44), ("Yaş", 44), ("Pot.", 46), ("Değer", 76),
                                ("Form", 46), ("Maaş", 80), ("Sözleşme", 70), ("Maç", 44), ("Gol", 44), ("Asist", 48)):
            self.tablo.sutun_genisligi(sutun, genislik)
        self.tablo.agac.tag_configure("secili11", foreground=ALTIN)
        self.tablo.agac.tag_configure("oynayamaz", foreground="#ff7b72")
        self.tablo.agac.tag_configure("bitiyor", foreground="#e8a33d")
        self.tablo.pack(fill="both", expand=True)
        ttk.Label(sol, text="Çift tık: oyuncuyu ilk 11'e al ya da çıkar. Tercih ettiğiniz 11'den sakat ya da "
                            "cezalı olanların yerine en iyi uygun oyuncu oynar.",
                  style="Soluk.TLabel").pack(anchor="w", pady=(6, 0))

        sag = ttk.Frame(govde)
        sag.grid(row=0, column=1, sticky="nsew")
        self.saha_basligi = yazi_etiketi(sag, "", 11, True, zemin=ARKA_PLAN)
        self.saha_basligi.pack(anchor="w")
        alan = ttk.Frame(sag)
        alan.pack(fill="both", expand=True, pady=(6, 0))
        self.figur, self.eksen, self.tuval = grafik_olustur(alan, 6.4, 4.4)
        self.figur.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
        self.uyari = ttk.Label(sag, text="", style="Soluk.TLabel", wraplength=420, justify="left")
        self.uyari.pack(anchor="w", pady=(6, 0))

    # -------------------------------------------------------- yardımcılar

    def oyuncular(self):
        return [self.durum["oyuncular"][oyuncu_id] for oyuncu_id in self.durum["kadrolar"][self.benim]]

    def tercih(self):
        return self.durum["taktik"].setdefault("ilk11", [])

    def sahaya_cikacaklar(self):
        """Bir sonraki lig maçında oynayacak 11 (tercih + otomatik tamamlama)."""
        uygunlar = [o for o in self.oyuncular() if o["sakat"] == 0 and o["ceza"] == 0]
        return ilk_onbir_sec(uygunlar, tuple(self.durum["dizilisler"][self.benim]), self.tercih())

    # -------------------------------------------------------- yenileme

    def yenile(self):
        takim = self.benim
        if takim is None:
            self.alt_yazi.configure(text="Şu anda bir kulübü yönetmiyorsunuz.")
            self.tablo.doldur([])
            return
        durum = self.durum
        dizilis = tuple(durum["dizilisler"][takim])
        self.dizilis.set(dizilis_yazisi(dizilis))
        self.mentalite.set(durum["taktik"].get("mentalite", "Dengeli"))
        self.mentalite_aciklama.configure(text=MENTALITE_ACIKLAMALARI[self.mentalite.get()])
        ozet = istatistik.kadro_ozeti(durum, takim)
        self.alt_yazi.configure(text=f"{takim} · {ozet['oyuncu_sayisi']} oyuncu · yaş ort. {ozet['yas_ortalamasi']} · "
                                     f"en iyi 11 {ozet['ilk11_reyting']} · kadro değeri {ozet['kadro_degeri']:.1f} M€ · "
                                     f"moral: {moral_yazisi(takim_morali(durum, takim)).lower()} · maaşlar "
                                     f"{toplam_maas(durum, takim):.2f} / {maas_butcesi(durum, takim):.2f} M€ "
                                     "(turuncu: sözleşmesi bu sezon bitiyor)")
        tercih = set(self.tercih())
        satirlar = istatistik.kadro_satirlari(durum, takim)
        sira = {mevki: i for i, mevki in enumerate(MEVKILER)}
        satirlar.sort(key=lambda s: (sira[s["Mvk"]], -s["Reyting"]))
        for satir in satirlar:
            satir["11"] = "★" if satir["id"] in tercih else ""

        def etiket(satir):
            if satir["Sözleşme"] <= durum["sezon"] + 1:
                return ("bitiyor",)
            if satir["Durum"]:
                return ("oynayamaz",)
            return ("secili11",) if satir["id"] in tercih else ()
        secim = self.tablo.secili()
        self.tablo.doldur(satirlar, etiketler=etiket)
        if secim is not None:
            for iid, satir in self.tablo.satirlar.items():
                if satir["id"] == secim["id"]:
                    self.tablo.agac.selection_set(iid)
                    self.tablo.agac.see(iid)
        self.sahayi_ciz()

    def sahayi_ciz(self):
        takim = self.benim
        onbir = self.sahaya_cikacaklar()
        dizilis = tuple(self.durum["dizilisler"][takim])
        ortalama = sum(o["guc"] for o in onbir) / max(1, len(onbir))
        self.saha_basligi.configure(text=f"Sıradaki maçın 11'i  ·  {dizilis_yazisi(dizilis)}  ·  "
                                         f"ortalama {ortalama:.1f}")
        ana, ikinci = saha.takim_renkleri(self.durum, takim)
        e = self.eksen
        e.clear()
        # Bütün saha tek takıma ayrılıyor: kaleci solda, forvetler sağda
        saha.sahayi_ciz(e)
        tercih = set(self.tercih())
        for mevki in MEVKILER:
            oyuncular = [o for o in onbir if o["mevki"] == mevki]
            x = ONIZLEME_UZAKLIGI[mevki]
            for i, oyuncu in enumerate(oyuncular):
                y = saha.SAHA_ENI * (i + 1) / (len(oyuncular) + 1)
                e.add_patch(Circle((x, y), 3.2, facecolor=ana, edgecolor=ikinci, linewidth=2.2, zorder=3))
                e.text(x, y, str(oyuncu["forma_no"]), ha="center", va="center", color=saha.numara_rengi(ana),
                       fontsize=8, fontweight="bold", zorder=4)
                e.text(x, y - 5.6, saha.kisa_ad(oyuncu["ad"]), ha="center", va="center", color="white", fontsize=7.5,
                       zorder=4, bbox={"boxstyle": "round,pad=0.2", "facecolor": "#0b1f12", "edgecolor": "none",
                                       "alpha": 0.65})
                e.text(x + 4.2, y + 3.0, str(oyuncu["guc"]), ha="center", va="center", color="white", fontsize=6.5,
                       fontweight="bold", zorder=5,
                       bbox={"boxstyle": "round,pad=0.25", "edgecolor": "none",
                             "facecolor": "#b8902a" if oyuncu["id"] in tercih else "#3a3a3a"})
        e.set_xlim(-2, saha.SAHA_BOYU + 2)
        e.set_ylim(-2, saha.SAHA_ENI + 2)
        e.set_aspect("equal")
        e.axis("off")
        self.tuval.draw_idle()

        # Uyarılar: tercih edilenlerden oynayamayanlar, diziliş ile uyuşmayan mevkiler
        uyarilar = []
        oynayamayanlar = [self.durum["oyuncular"][i]["ad"] for i in self.tercih()
                          if i in self.durum["oyuncular"] and (self.durum["oyuncular"][i]["sakat"] > 0
                                                              or self.durum["oyuncular"][i]["ceza"] > 0)]
        if oynayamayanlar:
            uyarilar.append("Oynayamayacak: " + ", ".join(oynayamayanlar) + ".")
        if tercih:
            gereken = {"KL": 1, "DF": dizilis[0], "OS": dizilis[1], "FV": dizilis[2]}
            for mevki in MEVKILER:
                sayi = sum(1 for i in tercih if self.durum["oyuncular"][i]["mevki"] == mevki)
                if sayi > gereken[mevki]:
                    uyarilar.append(f"Seçtiğiniz {sayi} {MEVKI_ADLARI[mevki].lower()} oyuncusu dizilişe sığmıyor; "
                                    f"diziliş {gereken[mevki]} istiyor.")
            if len(tercih) < 11:
                uyarilar.append(f"{11 - len(tercih)} yer otomatik dolduruluyor (altın rozetler sizin seçiminiz).")
        else:
            uyarilar.append("İlk 11 otomatik seçiliyor (yardımcı antrenör her maç formdaki en iyi oyuncuları seçer).")
        self.uyari.configure(text="\n".join(uyarilar))

    # -------------------------------------------------------- işlemler

    def dizilis_degisti(self):
        self.durum["dizilisler"][self.benim] = list(DIZILIS_YAZILARI[self.dizilis.get()])
        hoca = self.durum["hocalar"].get(self.benim)
        if hoca is not None:
            hoca["dizilis"] = self.dizilis.get()
        self.uyg.kaydedilmedi = True
        self.sahayi_ciz()
        self.uyg.bildirim(True, f"Diziliş {self.dizilis.get()} olarak ayarlandı.")

    def mentalite_degisti(self):
        self.durum["taktik"]["mentalite"] = self.mentalite.get()
        self.mentalite_aciklama.configure(text=MENTALITE_ACIKLAMALARI[self.mentalite.get()])
        self.uyg.kaydedilmedi = True
        self.uyg.bildirim(True, f"Oyun anlayışı: {self.mentalite.get()}.")

    def ilk11_degistir(self, oyuncu_id):
        tercih = self.tercih()
        if oyuncu_id in tercih:
            tercih.remove(oyuncu_id)
        elif len(tercih) >= 11:
            self.uyg.bildirim(False, "İlk 11'de zaten 11 oyuncu var. Önce birini çıkarın.")
            return
        else:
            tercih.append(oyuncu_id)
        self.uyg.kaydedilmedi = True
        self.yenile()

    def secileni_degistir(self):
        satir = self.tablo.secili()
        if satir is None:
            self.uyg.bildirim(False, "Önce tablodan bir oyuncu seçin.")
            return
        self.ilk11_degistir(satir["id"])

    def en_iyileri_sec(self):
        uygunlar = [o for o in self.oyuncular() if o["sakat"] == 0 and o["ceza"] == 0]
        # Şans payı olmadan: her mevkide reytingi en yüksekler
        dizilis = tuple(self.durum["dizilisler"][self.benim])
        gereken = {"KL": 1, "DF": dizilis[0], "OS": dizilis[1], "FV": dizilis[2]}
        onbir = []
        for mevki in MEVKILER:
            onbir += sorted([o for o in uygunlar if o["mevki"] == mevki], key=lambda o: -o["guc"])[:gereken[mevki]]
        self.durum["taktik"]["ilk11"] = [o["id"] for o in onbir]
        self.uyg.kaydedilmedi = True
        self.yenile()
        self.uyg.bildirim(True, "En yüksek reytingli 11 seçildi.")

    def temizle(self):
        self.durum["taktik"]["ilk11"] = []
        self.uyg.kaydedilmedi = True
        self.yenile()
        self.uyg.bildirim(True, "İlk 11 seçimi temizlendi; yardımcı antrenör her maç otomatik seçecek.")

    def profil_ac(self):
        satir = self.tablo.secili()
        if satir is not None:
            self.uyg.oyuncu_ac(satir["id"])

    # -------------------------------------------------------- sözleşme

    def sozlesme_penceresi(self):
        satir = self.tablo.secili()
        if satir is None:
            self.uyg.bildirim(False, "Önce tablodan bir oyuncu seçin.")
            return
        from arayuz.mac_detay import yeni_pencere
        from arayuz.tema import KART_RENGI, BASARI_RENGI, HATA_RENGI, SOLUK_YAZI
        oyuncu = self.durum["oyuncular"][satir["id"]]
        talep = maas_talebi(self.durum, oyuncu, self.benim, uzatma=True)
        pencere = yeni_pencere(self.uyg.pencere, "Sözleşme: " + oyuncu["ad"], "480x400")
        pencere.grab_set()
        ic = tk.Frame(pencere, background=KART_RENGI)
        ic.pack(fill="both", expand=True, padx=14, pady=14)
        yazi_etiketi(ic, oyuncu["ad"], 15, True).pack(anchor="w", padx=16, pady=(14, 0))
        yazi_etiketi(ic, f"{MEVKI_ADLARI[oyuncu['mevki']]} · {oyuncu['yas']} yaş · reyting {oyuncu['guc']}", 9,
                     renk=SOLUK_YAZI).pack(anchor="w", padx=16)
        bilgi = (f"Şu anki sözleşme: Haziran {oyuncu['sozlesme'] + 1} · {maas_yazisi(oyuncu.get('maas', 0))}\n"
                 f"Oyuncunun beklentisi: yaklaşık {maas_yazisi(talep)}\n"
                 f"Maaş bütçesinde boşta: {maas_yazisi(max(0, bos_maas(self.durum, self.benim)))}")
        yazi_etiketi(ic, bilgi, 10, justify="left").pack(anchor="w", padx=16, pady=12)
        form = tk.Frame(ic, background=KART_RENGI)
        form.pack(anchor="w", padx=16)
        yazi_etiketi(form, "Süre (yıl)", 9).grid(row=0, column=0, sticky="w")
        yil = ttk.Spinbox(form, from_=1, to=5, width=6)
        yil.set(3 if oyuncu["yas"] < 31 else 1)
        yil.grid(row=1, column=0, padx=(0, 16))
        yazi_etiketi(form, "Yıllık maaş (M€)", 9).grid(row=0, column=1, sticky="w")
        maas = ttk.Entry(form, width=12)
        maas.insert(0, f"{talep:.3f}")
        maas.grid(row=1, column=1)
        sonuc = yazi_etiketi(ic, "", 10, True, wraplength=420, justify="left")
        sonuc.pack(anchor="w", padx=16, pady=10)

        def teklif():
            try:
                yil_sayisi = int(yil.get())
                maas_degeri = float(maas.get().replace(",", "."))
            except ValueError:
                sonuc.configure(text="Süre ve maaş için sayı yazın.", foreground=HATA_RENGI)
                return
            basarili, mesaj = sozlesme_uzat(self.durum, oyuncu["id"], yil_sayisi, maas_degeri)
            sonuc.configure(text=mesaj, foreground=BASARI_RENGI if basarili else HATA_RENGI)
            if basarili:
                self.uyg.kaydedilmedi = True
                self.uyg.bildirim(True, mesaj)
                self.yenile()
        ttk.Button(ic, text="Teklif yap", style="Accent.TButton", command=teklif).pack(anchor="w", padx=16)
