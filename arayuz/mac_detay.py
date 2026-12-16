# =============================================================================
# arayuz/mac_detay.py
#   mac_detay_penceresi() -> bir maçın detayı: kadrolar (saha), istatistikler,
#                            olaylar ve oyuncu puanları sekmeleri
#   CanliMac              -> menajerin maçını dakika dakika "canlı" izletir.
#                            Maç motoru sonucu önceden hesaplar; bu pencere olayları
#                            sırayla gösterir (tkinter'in after() zamanlayıcısıyla).
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun import stadyum
from oyun.mac_motoru import hoca_adi
from arayuz import saha
from arayuz.bilesenler import (yazi_etiketi, rozet_resmi, grafik_olustur, Tablo, puan_etiketi)
from arayuz.tema import (ARKA_PLAN, KART_RENGI, SOLUK_YAZI, CIZGI_RENGI, VURGU, ALTIN, baslik_cubugunu_koyu_yap,
                         KALIN_YAZI_TIPI, YAZI_TIPI)


def mac_alt_yazisi(sonuc, durum=None):
    """Skorun altındaki yazı: yarışma, aşama, (varsa) uzatma / penaltı / toplam skor, stadyum ve seyirci."""
    yazi = sonuc.get("etiket", "") + istatistik.skor_eki(sonuc)
    if durum is not None and sonuc["ev"] in durum["takimlar"] and sonuc["dep"] in durum["takimlar"]:
        ad = "Tarafsız saha" if sonuc.get("tarafsiz") else stadyum.stadyum(sonuc["ev"])[0]
        seyirci = (sonuc.get("analiz") or {}).get("seyirci") or stadyum.seyirci(durum, sonuc)
        yazi += f"\n{ad} · {seyirci:,} seyirci".replace(",", ".")
    return yazi


def skorbord_yap(ust, durum, sonuc, ev_gol=None, dep_gol=None):
    """Maçın üst kısmı: iki yanda logo, takım adı, diziliş ve hoca; ortada skor.
    Döndürür: skor etiketi (canlı maçta güncellemek için) ve alt yazı etiketi"""
    kart = tk.Frame(ust, background=KART_RENGI)
    kart.pack(fill="x")
    kart.columnconfigure(2, weight=1)
    hocalar = sonuc.get("hocalar", {"ev": "", "dep": ""})
    mentalite = sonuc.get("mentalite", {})

    for taraf, logo_sutunu, yazi_sutunu, hiza in (("ev", 0, 1, "w"), ("dep", 4, 3, "e")):
        tk.Label(kart, image=rozet_resmi(sonuc[taraf], 56), background=KART_RENGI).grid(
            row=0, column=logo_sutunu, rowspan=2, padx=16, pady=10)
        yazi_etiketi(kart, sonuc[taraf], 15, True).grid(row=0, column=yazi_sutunu, sticky=hiza + "s")
        alt_yazi = sonuc["dizilis"][taraf]
        if mentalite.get(taraf):
            alt_yazi += " · " + mentalite[taraf]
        if hocalar.get(taraf):
            alt_yazi += "   ·   TD " + hocalar[taraf]
        yazi_etiketi(kart, alt_yazi, 9, renk=SOLUK_YAZI).grid(row=1, column=yazi_sutunu, sticky=hiza + "n")

    ev_gol = sonuc["ev_gol"] if ev_gol is None else ev_gol
    dep_gol = sonuc["dep_gol"] if dep_gol is None else dep_gol
    skor = yazi_etiketi(kart, f"{ev_gol}  -  {dep_gol}", 26, True, renk="white")
    skor.grid(row=0, column=2, sticky="s")
    alt = yazi_etiketi(kart, mac_alt_yazisi(sonuc, durum), 9, renk=SOLUK_YAZI, justify="center")
    alt.grid(row=1, column=2, sticky="n")
    return skor, alt


def takim_kulubesi_yap(ust, durum, sonuc, taraf, renk):
    """Sahanın yanındaki panel: teknik direktör ve yedek oyuncular."""
    panel = tk.Frame(ust, background=KART_RENGI, width=210)
    panel.pack_propagate(False)
    icerik = tk.Frame(panel, background=KART_RENGI)
    icerik.pack(fill="both", expand=True, padx=14, pady=12)

    yazi_etiketi(icerik, "TEKNİK DİREKTÖR", 8, True, renk=SOLUK_YAZI).pack(anchor="w")
    yazi_etiketi(icerik, sonuc.get("hocalar", {}).get(taraf, "") or "-", 11, True).pack(anchor="w", pady=(2, 10))
    tk.Frame(icerik, height=1, background=CIZGI_RENGI).pack(fill="x", pady=(0, 10))

    yazi_etiketi(icerik, "YEDEKLER", 8, True, renk=SOLUK_YAZI).pack(anchor="w", pady=(0, 4))
    yedekler = sonuc.get("yedekler", {}).get(taraf, [])
    if len(yedekler) == 0:
        yazi_etiketi(icerik, "Kayıt yok", 9, renk=SOLUK_YAZI).pack(anchor="w")
    for oyuncu_id in yedekler:
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is None:
            continue        # o zamandan beri emekli olmuş
        satir = tk.Frame(icerik, background=KART_RENGI)
        satir.pack(fill="x", pady=1)
        yazi_etiketi(satir, str(oyuncu["forma_no"]), 10, True, renk=renk, width=3, anchor="e").pack(side="left")
        yazi_etiketi(satir, saha.kisa_ad(oyuncu["ad"]), anchor="w").pack(side="left", padx=(8, 0))
        yazi_etiketi(satir, oyuncu["mevki"], 8, renk=SOLUK_YAZI).pack(side="right")
    return panel


def cizim_sekmesi_ekle(defter, baslik, cizim, genislik=8.0, yukseklik=5.6, kenar=90):
    """Ortalanmış tek bir grafik olan sekme ekler. cizim: eksen alan fonksiyon"""
    sekme = ttk.Frame(defter, padding=8)
    defter.add(sekme, text=baslik)
    alan = tk.Frame(sekme, background=ARKA_PLAN)
    alan.pack(fill="both", expand=True, padx=kenar, pady=(6, 0))
    figur, eksen, tuval = grafik_olustur(alan, genislik, yukseklik)
    figur.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
    cizim(eksen)
    tuval.draw()
    return sekme


def oyuncu_puan_tablosu(ust, durum, sonuc, taraf, oyuncu_ac=None):
    """Bir takımın ilk 11'ini maç puanlarıyla tabloda gösterir. Maçın adamı ★ ile işaretli."""
    cerceve = ttk.Frame(ust)
    renk = saha.mac_renkleri(durum, sonuc["ev"], sonuc["dep"])[taraf]["vurgu"]
    yazi_etiketi(cerceve, "  " + sonuc[taraf] + "  ·  " + sonuc["dizilis"][taraf], 11, True, renk=renk,
                 zemin=ARKA_PLAN, image=rozet_resmi(sonuc[taraf], 20), compound="left").pack(anchor="w", pady=(0, 6))
    tablo = Tablo(cerceve, ("No", "Oyuncu", "Mvk", "Reyting", "Puan"), {"Oyuncu": 190}, yukseklik=11,
                  cift_tik=(lambda satir: oyuncu_ac(satir["id"])) if oyuncu_ac else None)
    tablo.sutun_genisligi("No", 40)
    tablo.pack(fill="both", expand=True)
    satirlar = []
    for satir in istatistik.oyuncu_puan_satirlari(durum, sonuc, taraf):
        satir = dict(satir, Mvk=satir["Mevki"])
        if satir["id"] == sonuc["mac_adami"]:
            satir["Oyuncu"] = "★ " + satir["Oyuncu"]
        satirlar.append(satir)
    tablo.doldur(satirlar, etiketler=lambda s: puan_etiketi(s["Puan"]))
    return cerceve


def mac_detay_alani(ust, durum, sonuc, oyuncu_ac=None):
    """Maç detayını sekmelerle gösterir: Kadrolar (saha), İstatistikler, Olaylar, Oyuncular."""
    skorbord_yap(ust, durum, sonuc)
    defter = ttk.Notebook(ust)
    defter.pack(fill="both", expand=True, pady=(8, 0))

    sekme = ttk.Frame(defter, padding=8)
    defter.add(sekme, text="Kadrolar")
    renkler = saha.mac_renkleri(durum, sonuc["ev"], sonuc["dep"])
    takim_kulubesi_yap(sekme, durum, sonuc, "ev", renkler["ev"]["vurgu"]).pack(side="left", fill="y")
    takim_kulubesi_yap(sekme, durum, sonuc, "dep", renkler["dep"]["vurgu"]).pack(side="right", fill="y")
    orta = ttk.Frame(sekme)
    orta.pack(side="left", fill="both", expand=True, padx=8)
    figur, eksen, tuval = grafik_olustur(orta, 6.4, 4.3)
    figur.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    saha.saha_ciz(eksen, durum, sonuc)
    tuval.draw()

    cizim_sekmesi_ekle(defter, "İstatistikler", lambda e: saha.istatistik_ciz(e, durum, sonuc))
    cizim_sekmesi_ekle(defter, "Olaylar", lambda e: saha.olaylar_ciz(e, durum, sonuc))

    if sonuc.get("analiz"):
        sekme = ttk.Frame(defter, padding=8)
        defter.add(sekme, text="Isı haritası & pas ağı")
        figur, eksen, tuval = grafik_olustur(sekme, 10, 4.6)
        figur.clf()
        for i, taraf in enumerate(("ev", "dep")):
            saha.analiz_ciz(figur.add_subplot(1, 2, i + 1), durum, sonuc, taraf)
        figur.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.02, wspace=0.04)
        tuval.draw()

    oyuncular = ttk.Frame(defter, padding=10)
    defter.add(oyuncular, text="Oyuncular")
    oyuncu_puan_tablosu(oyuncular, durum, sonuc, "ev", oyuncu_ac).pack(side="left", fill="both", expand=True,
                                                                        padx=(0, 8))
    oyuncu_puan_tablosu(oyuncular, durum, sonuc, "dep", oyuncu_ac).pack(side="left", fill="both", expand=True,
                                                                         padx=(8, 0))
    return defter


def yeni_pencere(ana, baslik, boyut="1120x780"):
    pencere = tk.Toplevel(ana)
    pencere.title(baslik)
    pencere.geometry(boyut)
    pencere.configure(background=ARKA_PLAN)
    pencere.transient(ana)
    baslik_cubugunu_koyu_yap(pencere)
    pencere.bind("<Escape>", lambda olay: pencere.destroy())
    return pencere


def mac_detay_penceresi(ana, durum, sonuc, oyuncu_ac=None):
    """Maç detayını yeni bir pencerede gösterir."""
    pencere = yeni_pencere(ana, istatistik.skor_metni(sonuc))
    zemin = ttk.Frame(pencere, padding=12)
    zemin.pack(fill="both", expand=True)
    mac_detay_alani(zemin, durum, sonuc, oyuncu_ac)
    return pencere


# ------------------------------------------------------------ canlı maç

HIZLAR = {"Yavaş": 2600, "Normal": 1300, "Hızlı": 450}    # bir maç dakikasının kaç milisaniye süreceği
OLAY_RENKLERI = {"kart_sari": "#f2c12e", "kart_kirmizi": "#e03131"}


class CanliMacPenceresi:
    """Menajerin maçını dakika dakika oynatan pencere (oyun/canli_mac.py motoruyla).
    Maç sırasında oyuncu değiştirilebilir ve oyun anlayışı değiştirilebilir.
    Devre arasında, sakatlıkta ve kırmızı kartta maç kendiliğinden durur.
    Maç bitince bitince(sonuc) çağrılır."""

    def __init__(self, uyg, motor, etiket, bitince):
        self.uyg = uyg
        self.durum = uyg.durum
        self.motor = motor
        self.bitince = bitince
        self.taraf = motor.menajer_tarafi or "ev"
        self.zamanlayici = None
        self.duraklatildi = True
        self.hiz = tk.StringVar(value="Normal")
        self.mentalite = tk.StringVar(value=motor.mentalite[self.taraf])
        self.bitti_bildirildi = False

        self.pencere = yeni_pencere(uyg.pencere, f"Canlı: {motor.takim['ev']} - {motor.takim['dep']}", "1420x940")
        self.pencere.protocol("WM_DELETE_WINDOW", self.kapat)
        self.pencere.grab_set()
        zemin = ttk.Frame(self.pencere, padding=12)
        zemin.pack(fill="both", expand=True)
        gecici = {"ev": motor.takim["ev"], "dep": motor.takim["dep"], "ev_gol": 0, "dep_gol": 0,
                  "hocalar": {t: hoca_adi(self.durum, motor.takim[t]) for t in ("ev", "dep")},
                  "dizilis": {t: "-".join(map(str, self.durum["dizilisler"][motor.takim[t]])) for t in ("ev", "dep")},
                  "mentalite": dict(motor.mentalite), "etiket": etiket, "tarafsiz": motor.tarafsiz,
                  "tarih": self.durum.get("bugun", ""),
                  "tur": {"aceza": "avrupa", "uceza": "ulusal"}.get(motor.ceza_anahtari, "lig")}
        self.skor, self.alt = skorbord_yap(zemin, self.durum, gecici, 0, 0)

        kontrol = ttk.Frame(zemin)
        kontrol.pack(fill="x", pady=(10, 6))
        self.dakika_yazisi = yazi_etiketi(kontrol, "0'", 20, True, renk=VURGU, zemin=ARKA_PLAN, width=4)
        self.dakika_yazisi.pack(side="left")
        self.ilerleme = ttk.Progressbar(kontrol, maximum=90, mode="determinate")
        self.ilerleme.pack(side="left", fill="x", expand=True, padx=14)
        for ad in HIZLAR:
            ttk.Radiobutton(kontrol, text=ad, value=ad, variable=self.hiz, style="Toggle.TButton").pack(side="left",
                                                                                                         padx=2)
        self.oynat_dugmesi = ttk.Button(kontrol, text="▶  Başlat", style="Accent.TButton", width=12,
                                        command=self.oynat_duraklat)
        self.oynat_dugmesi.pack(side="left", padx=(10, 4))
        self.atla_dugmesi = ttk.Button(kontrol, text="Sona atla", command=self.sona_atla)
        self.atla_dugmesi.pack(side="left")

        govde = ttk.Frame(zemin)
        govde.pack(fill="both", expand=True)
        sol_sutun = ttk.Frame(govde)
        sol_sutun.pack(side="left", fill="both", expand=True)
        from arayuz.mac_3d import Mac3D
        self.sahne = Mac3D(sol_sutun, self.durum, motor, seyirci=stadyum.seyirci(self.durum, gecici), height=540)
        self.sahne.pack(fill="x")
        self.akis = tk.Text(sol_sutun, background=KART_RENGI, foreground="#e0e0e0", relief="flat", wrap="word",
                            font=(YAZI_TIPI, 11), padx=16, pady=10, cursor="arrow", height=8)
        self.akis.pack(fill="both", expand=True, pady=(8, 0))
        renkler = saha.mac_renkleri(self.durum, motor.takim["ev"], motor.takim["dep"])
        self.akis.tag_configure("dakika", foreground=SOLUK_YAZI, font=(KALIN_YAZI_TIPI, 10))
        self.akis.tag_configure("gol_ev", foreground=renkler["ev"]["vurgu"], font=(KALIN_YAZI_TIPI, 12))
        self.akis.tag_configure("gol_dep", foreground=renkler["dep"]["vurgu"], font=(KALIN_YAZI_TIPI, 12))
        self.akis.tag_configure("bilgi", foreground=ALTIN, font=(KALIN_YAZI_TIPI, 10))
        self.akis.tag_configure("normal", foreground="#d0d0d0")
        self.akis.tag_configure("degisiklik", foreground="#8fb8de")
        for etiket_adi, renk in OLAY_RENKLERI.items():
            self.akis.tag_configure(etiket_adi, foreground=renk, font=(KALIN_YAZI_TIPI, 12))
        self.akis.configure(state="disabled")

        panel = tk.Frame(govde, background=KART_RENGI, width=380)
        panel.pack(side="left", fill="y", padx=(10, 0))
        panel.pack_propagate(False)
        ic = tk.Frame(panel, background=KART_RENGI)
        ic.pack(fill="both", expand=True, padx=14, pady=12)
        yazi_etiketi(ic, "OYUN ANLAYIŞI", 8, True, renk="#7a7a7a").pack(anchor="w")
        satir = tk.Frame(ic, background=KART_RENGI)
        satir.pack(fill="x", pady=(4, 10))
        for ad in ("Defansif", "Dengeli", "Hücum"):
            ttk.Radiobutton(satir, text=ad, value=ad, variable=self.mentalite, style="Toggle.TButton",
                            command=self.mentalite_degisti).pack(side="left", padx=(0, 4), fill="x", expand=True)
        self.saha_basligi = yazi_etiketi(ic, "SAHADAKİLER", 8, True, renk="#7a7a7a")
        self.saha_basligi.pack(anchor="w")
        self.sahadakiler = tk.Listbox(ic, height=11, background="#1e1e1e", foreground="#e0e0e0", relief="flat",
                                      selectbackground="#2f60d8", font=(YAZI_TIPI, 10), activestyle="none",
                                      exportselection=False, highlightthickness=0)
        self.sahadakiler.pack(fill="x", pady=(2, 8))
        yazi_etiketi(ic, "YEDEKLER", 8, True, renk="#7a7a7a").pack(anchor="w")
        self.yedekler = tk.Listbox(ic, height=7, background="#1e1e1e", foreground="#e0e0e0", relief="flat",
                                   selectbackground="#2f60d8", font=(YAZI_TIPI, 10), activestyle="none",
                                   exportselection=False, highlightthickness=0)
        self.yedekler.pack(fill="x", pady=(2, 8))
        self.degistir_dugmesi = ttk.Button(ic, text="⇄  Oyuncu değiştir", style="Accent.TButton",
                                           command=self.degistir)
        self.degistir_dugmesi.pack(fill="x")
        self.hak_yazisi = yazi_etiketi(ic, "", 9, renk=SOLUK_YAZI)
        self.hak_yazisi.pack(anchor="w", pady=(4, 0))
        self.bilgi_yazisi = yazi_etiketi(ic, "Kadronuzu kontrol edin ve maçı başlatın.", 10, True, renk=ALTIN,
                                         wraplength=340, justify="left")
        self.bilgi_yazisi.pack(anchor="w", pady=(10, 0))

        alt = ttk.Frame(zemin)
        alt.pack(fill="x", pady=(10, 0))
        self.devam_dugmesi = ttk.Button(alt, text="Devam et  ▸", style="Accent.TButton", command=self.kapat,
                                        state="disabled")
        self.devam_dugmesi.pack(side="right")
        self.detay_dugmesi = ttk.Button(alt, text="Maç detayı", command=self.detay_ac, state="disabled")
        self.detay_dugmesi.pack(side="right", padx=8)

        self.listeleri_yenile()
        self.yaz("0'", f"{motor.takim['ev']} - {motor.takim['dep']} maçı birazdan başlıyor.", "bilgi")
        self.pencere.bind("<space>", lambda olay: self.oynat_duraklat())

    # -------------------------------------------------------- listeler

    def oyuncu_satiri(self, oyuncu_id):
        o = self.durum["oyuncular"][oyuncu_id]
        isaret = ""
        if oyuncu_id in self.motor.sari_gorenler:
            isaret += "  ■"
        if oyuncu_id in self.motor.zorunlu_degisiklik:
            isaret += "  ✚ SAKAT"
        return f"{o['forma_no']:>3}  {o['mevki']}  {o['ad']}  ({o['guc']}){isaret}"

    def listeleri_yenile(self):
        t = self.taraf
        self.sahadakiler.delete(0, "end")
        sira = {"KL": 0, "DF": 1, "OS": 2, "FV": 3}
        self.saha_listesi = sorted(self.motor.sahada[t], key=lambda i: sira[self.durum["oyuncular"][i]["mevki"]])
        for i, oyuncu_id in enumerate(self.saha_listesi):
            self.sahadakiler.insert("end", self.oyuncu_satiri(oyuncu_id))
            if oyuncu_id in self.motor.zorunlu_degisiklik:
                self.sahadakiler.itemconfigure(i, foreground="#ff7b72")
            elif oyuncu_id in self.motor.sari_gorenler:
                self.sahadakiler.itemconfigure(i, foreground="#f2c12e")
        self.yedekler.delete(0, "end")
        self.yedek_listesi = list(self.motor.yedekler[t])
        for oyuncu_id in self.yedek_listesi:
            self.yedekler.insert("end", self.oyuncu_satiri(oyuncu_id))
        self.saha_basligi.configure(text=f"SAHADAKİLER ({len(self.motor.sahada[t])})")
        self.hak_yazisi.configure(text=f"Kalan değişiklik hakkı: {self.motor.degisiklik_hakki[t]}")

    # -------------------------------------------------------- akış

    def yaz(self, dakika, metin, etiket="normal", simge=None, simge_etiketi=None):
        self.akis.configure(state="normal")
        self.akis.insert("end", f"{dakika:>5}   ", "dakika")
        if simge:
            self.akis.insert("end", simge + "  ", simge_etiketi or etiket)
        self.akis.insert("end", metin + "\n", etiket)
        self.akis.see("end")
        self.akis.configure(state="disabled")

    def olaylari_goster(self, olaylar):
        dakika = f"{self.motor.dakika}'"
        dur = False
        for tur, taraf, aciklama in olaylar:
            takim = self.motor.takim[taraf] if taraf else ""
            if tur == "gol":
                self.yaz(dakika, f"GOOOL! {takim}: {aciklama}   [{self.motor.skor['ev']}-{self.motor.skor['dep']}]",
                         "gol_" + taraf, "⚽")
            elif tur == "kart":
                self.yaz(dakika, f"{aciklama} ({takim}) sarı kart gördü.", "normal", "■", "kart_sari")
            elif tur == "kirmizi":
                self.yaz(dakika, f"{aciklama} ({takim}) kırmızı kartla oyundan atıldı!", "normal", "■", "kart_kirmizi")
                if taraf == self.taraf:
                    dur = True
                    self.bilgi_yazisi.configure(text="Bir oyuncunuz atıldı. Taktiğinizi gözden geçirin.")
            elif tur == "sakatlik":
                self.yaz(dakika, f"{aciklama} · {takim}", "normal", "✚")
                if taraf == self.taraf and self.motor.zorunlu_degisiklik:
                    dur = True
                    self.bilgi_yazisi.configure(text="Oyuncunuz sakatlandı! Yerine girecek oyuncuyu seçin "
                                                     "(seçmezseniz en uygun yedek girer).")
            elif tur == "degisiklik":
                self.yaz(dakika, f"Oyuncu değişikliği ({takim}): {aciklama}", "degisiklik", "⇄")
            elif tur == "firsat":
                atan, sonuc, _ = aciklama.split("|")
                self.yaz(dakika, f"{atan} ({takim}) şut çekti: " +
                         ("kaleci kurtardı." if sonuc == "kurtaris" else "top az farkla dışarı gitti."), "normal", "◎")
            elif tur == "bilgi":
                self.yaz(dakika, aciklama, "bilgi")
                if self.motor.dakika in (45, 90) and not self.motor.bitti:
                    dur = True
                    self.bilgi_yazisi.configure(text="Devre arası. Değişiklik yapabilir, oyun anlayışını "
                                                     "değiştirebilirsiniz." if self.motor.dakika == 45 else
                                                "Uzatmalara gidiliyor. Son değişikliklerinizi yapın.")
            elif tur == "bitti":
                self.yaz("MS", aciklama, "bilgi")
        self.skor.configure(text=f"{self.motor.skor['ev']}  -  {self.motor.skor['dep']}")
        self.dakika_yazisi.configure(text=f"{self.motor.dakika}'")
        self.ilerleme.configure(maximum=self.motor.son_dakika)
        self.ilerleme["value"] = self.motor.dakika
        if self.motor.bitti:
            self.maci_bitir()
        elif dur:
            self.duraklat()
        self.listeleri_yenile()

    # -------------------------------------------------------- oynatma

    def oynat_duraklat(self):
        if self.motor.bitti:
            return
        if self.duraklatildi:
            self.duraklatildi = False
            self.oynat_dugmesi.configure(text="❚❚  Duraklat")
            self.bilgi_yazisi.configure(text="")
            self.zamanlayici = self.pencere.after(50, self.ilerle)
        else:
            self.duraklat()

    def duraklat(self):
        self.duraklatildi = True
        if self.zamanlayici is not None:
            self.pencere.after_cancel(self.zamanlayici)
            self.zamanlayici = None
        self.oynat_dugmesi.configure(text="▶  Devam")

    def ilerle(self):
        self.zamanlayici = None
        if self.duraklatildi or self.motor.bitti:
            return
        if self.sahne.mesgul():          # gol tekrarı gösterilirken maç bekler
            self.zamanlayici = self.pencere.after(150, self.ilerle)
            return
        olaylar = self.motor.dakika_oyna()
        self.sahne.dakika(olaylar, HIZLAR[self.hiz.get()])
        self.olaylari_goster(olaylar)
        if not self.duraklatildi and not self.motor.bitti:
            self.zamanlayici = self.pencere.after(HIZLAR[self.hiz.get()], self.ilerle)

    def sona_atla(self):
        self.duraklat()
        self.olaylari_goster(self.motor.sona_kadar_oyna())

    def maci_bitir(self):
        if self.bitti_bildirildi:
            return
        self.bitti_bildirildi = True
        self.duraklat()
        self.sonuc = self.sonucu_al()
        if self.sonuc.get("penaltilar"):
            p = self.sonuc["penaltilar"]
            self.yaz("PEN", f"Penaltılarda kazanan: {self.sonuc['ev'] if p[0] > p[1] else self.sonuc['dep']}", "bilgi")
        adam = self.durum["oyuncular"].get(self.sonuc["mac_adami"])
        if adam:
            self.yaz("★", f"Maçın adamı: {adam['ad']} ({adam['takim']}) · {self.sonuc['puanlar'][adam['id']]}", "bilgi")
        for dugme in (self.oynat_dugmesi, self.atla_dugmesi, self.degistir_dugmesi):
            dugme.state(["disabled"])
        self.devam_dugmesi.state(["!disabled"])
        self.detay_dugmesi.state(["!disabled"])
        self.bilgi_yazisi.configure(text="Maç bitti. 'Devam et' ile günün diğer maçları oynanır.")
        self.devam_dugmesi.focus_set()

    # -------------------------------------------------------- müdahaleler

    def mentalite_degisti(self):
        if self.motor.mentalite_degistir(self.taraf, self.mentalite.get()):
            self.yaz(f"{self.motor.dakika}'", f"Oyun anlayışı: {self.mentalite.get()}", "degisiklik", "⚙")

    def degistir(self):
        cikan = self.sahadakiler.curselection()
        giren = self.yedekler.curselection()
        if not cikan or not giren:
            self.bilgi_yazisi.configure(text="Önce sahadan çıkacak oyuncuyu, sonra yedeklerden gireni seçin.")
            return
        basarili, mesaj = self.motor.degisiklik(self.taraf, self.saha_listesi[cikan[0]], self.yedek_listesi[giren[0]])
        if basarili:
            self.yaz(f"{max(1, self.motor.dakika)}'", f"Oyuncu değişikliği: {mesaj}", "degisiklik", "⇄")
        self.bilgi_yazisi.configure(text=mesaj if not basarili else "")
        self.listeleri_yenile()

    def sonucu_al(self):
        """Motorun sonucu + 3D sahnenin kaydettiği ısı haritası ve pas ağı."""
        sonuc = self.motor.sonuc()
        sonuc["analiz"] = self.sahne.analiz()
        return sonuc

    def detay_ac(self):
        mac_detay_penceresi(self.pencere, self.durum, self.sonuc, self.uyg.oyuncu_ac)

    def kapat(self):
        """Pencere kapanınca maç bitmediyse sonuna kadar oynatılır, sonra sonuç bildirilir."""
        self.duraklat()
        if not self.motor.bitti:
            self.motor.sona_kadar_oyna()
            self.sonuc = self.sonucu_al()
        elif not hasattr(self, "sonuc"):
            self.sonuc = self.sonucu_al()
        self.sahne.durdur()
        self.pencere.grab_release()
        self.pencere.destroy()
        self.bitince(self.sonuc)
