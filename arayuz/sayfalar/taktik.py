# =============================================================================
# arayuz/sayfalar/taktik.py
# Taktik tahtası (kariyer modu):
#   - Dikey sahada ilk 11: oyuncuları fareyle sürükleyip istediğiniz yere koyun.
#     Oyuncu kendi mevkisi dışındaki bölgedeyse turuncu görünür ve takım güç kaybeder.
#   - Bir oyuncuya tıklayıp sağdaki yedeklerden birine çift tıklayınca yer değiştirirler.
#   - Diziliş hazır kalıpları, oyun anlayışı ve takım talimatları (pres, tempo...).
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun.mac_motoru import oynayabilecekler
from oyun.moral import form_yazisi
from oyun.oyuncu import ilk_onbir_sec
from oyun.taktik import (TALIMATLAR, ACIKLAMALAR, VARSAYILAN_TALIMATLAR, yerlesim, bolge, mevki_disi_oyuncular,
                         taktik_etkisi)
from oyun.veriler import DIZILIS_YAZILARI, MENTALITELER, MEVKI_ADLARI
from arayuz import saha
from arayuz.bilesenler import Tablo, sayfa_basligi, yazi_etiketi
from arayuz.sayfalar import Sayfa
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, UYARI_RENGI, BASARI_RENGI, KALIN_YAZI_TIPI, YAZI_TIPI
from arayuz.yuzler import yuz_resmi

SAHA_YESILI = "#1d4a2a"
SERIT = "#215532"
CIZGI = "#6f9c7a"
BOLGE_YAZILARI = {"KL": "Kaleci", "DF": "Defans", "OS": "Orta saha", "FV": "Hücum"}


def dizilis_yazisi(dizilis):
    return "-".join(str(sayi) for sayi in dizilis)


class TaktikSayfasi(Sayfa):
    def kur(self):
        ust, self.alt_yazi = sayfa_basligi(self, "Taktik",
                                           "Oyuncuları sahada sürükleyin · oyuncuya tıklayıp sağdaki yedeğe çift "
                                           "tıklayarak değiştirin")
        araclar = ttk.Frame(self)
        araclar.pack(fill="x", pady=(0, 8))
        ttk.Label(araclar, text="Diziliş").pack(side="left")
        self.dizilis = ttk.Combobox(araclar, values=list(DIZILIS_YAZILARI), state="readonly", width=8)
        self.dizilis.pack(side="left", padx=(6, 18))
        self.dizilis.bind("<<ComboboxSelected>>", lambda olay: self.dizilis_degisti())
        ttk.Label(araclar, text="Oyun anlayışı").pack(side="left")
        self.mentalite = tk.StringVar(value="Dengeli")
        for ad in MENTALITELER:
            ttk.Radiobutton(araclar, text=ad, value=ad, variable=self.mentalite, style="Toggle.TButton",
                            command=self.mentalite_degisti).pack(side="left", padx=2)
        ttk.Button(araclar, text="Yerleşimi sıfırla", command=self.yerlesimi_sifirla).pack(side="right")
        ttk.Button(araclar, text="En iyi 11", command=self.en_iyi_onbir).pack(side="right", padx=6)

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)
        self.tuval = tk.Canvas(govde, width=560, background="#1c1c1c", highlightthickness=0)
        self.tuval.pack(side="left", fill="y")
        self.tuval.bind("<Configure>", lambda olay: self.ciz())
        self.tuval.tag_bind("oyuncu", "<ButtonPress-1>", self.surukle_basla)
        self.tuval.tag_bind("oyuncu", "<B1-Motion>", self.surukle)
        self.tuval.tag_bind("oyuncu", "<ButtonRelease-1>", self.surukle_bitir)

        sag = ttk.Frame(govde)
        sag.pack(side="left", fill="both", expand=True, padx=(16, 0))
        yazi_etiketi(sag, "TAKIM TALİMATLARI", 8, True, renk="#7a7a7a", zemin="#1c1c1c").pack(anchor="w")
        self.talimat_degiskenleri = {}
        self.talimat_aciklamalari = {}
        for anahtar, (ad, secenekler) in TALIMATLAR.items():
            satir = tk.Frame(sag, background=KART_RENGI)
            satir.pack(fill="x", pady=3)
            yazi_etiketi(satir, ad, 10, True, width=13, anchor="w").pack(side="left", padx=(10, 4), pady=6)
            degisken = tk.StringVar(value=VARSAYILAN_TALIMATLAR[anahtar])
            self.talimat_degiskenleri[anahtar] = degisken
            for secenek in secenekler:
                ttk.Radiobutton(satir, text=secenek, value=secenek, variable=degisken, style="Toggle.TButton",
                                command=lambda a=anahtar: self.talimat_degisti(a)).pack(side="left", padx=2)
            aciklama = yazi_etiketi(satir, "", 9, renk=SOLUK_YAZI, anchor="w")
            aciklama.pack(side="left", padx=10, fill="x", expand=True)
            self.talimat_aciklamalari[anahtar] = aciklama
        self.etki_yazisi = yazi_etiketi(sag, "", 10, True, renk=ALTIN, zemin="#1c1c1c", justify="left")
        self.etki_yazisi.pack(anchor="w", pady=(6, 10))

        yazi_etiketi(sag, "YEDEKLER (çift tıkla: seçili oyuncuyla değiştir)", 8, True, renk="#7a7a7a",
                     zemin="#1c1c1c").pack(anchor="w")
        self.yedekler = Tablo(sag, ("Oyuncu", "Mvk", "Yaş", "Reyting", "Form", "Durum"), {"Oyuncu": 200}, yukseklik=9,
                              resim=lambda satir: yuz_resmi(self.durum["oyuncular"][satir["id"]], self.durum, 30),
                              cift_tik=self.yedekle_degistir)
        self.yedekler.pack(fill="both", expand=True)
        self.uyari = yazi_etiketi(sag, "", 10, renk=UYARI_RENGI, zemin="#1c1c1c", wraplength=560, justify="left")
        self.uyari.pack(anchor="w", pady=(6, 0))

        self.secili = None          # seçili (tıklanan) oyuncunun kimliği
        self.surukleme = None
        self.konumlar = {}          # {oyuncu_id: (x, y)} 0-100

    # -------------------------------------------------------- veri

    def taktik(self):
        return self.durum["taktik"]

    def onbir(self):
        uygunlar = oynayabilecekler(self.durum, self.benim)
        return ilk_onbir_sec(uygunlar, tuple(self.durum["dizilisler"][self.benim]), self.taktik().get("ilk11"))

    def yenile(self):
        if self.benim is None:
            self.alt_yazi.configure(text="Şu anda bir kulübü yönetmiyorsunuz.")
            return
        taktik = self.taktik()
        taktik.setdefault("talimatlar", dict(VARSAYILAN_TALIMATLAR))
        taktik.setdefault("yerlesim", {})
        self.dizilis.set(dizilis_yazisi(self.durum["dizilisler"][self.benim]))
        self.mentalite.set(taktik.get("mentalite", "Dengeli"))
        for anahtar, degisken in self.talimat_degiskenleri.items():
            degisken.set(taktik["talimatlar"].get(anahtar, VARSAYILAN_TALIMATLAR[anahtar]))
            self.talimat_aciklamalari[anahtar].configure(text=ACIKLAMALAR[(anahtar, degisken.get())])
        self.etkiyi_yaz()
        self.onbir_listesi = self.onbir()
        self.konumlar = yerlesim(self.durum, self.benim, self.onbir_listesi)
        icerdekiler = {o["id"] for o in self.onbir_listesi}
        yedekler = []
        for oyuncu_id in self.durum["kadrolar"][self.benim]:
            if oyuncu_id in icerdekiler:
                continue
            o = self.durum["oyuncular"][oyuncu_id]
            durum_yazisi = "Sakat" if o.get("sakat") else ("Cezalı" if o.get("ceza") else "")
            yedekler.append({"Oyuncu": o["ad"], "Mvk": o["mevki"], "Yaş": o["yas"], "Reyting": o["guc"],
                             "Form": form_yazisi(o.get("form", 0)), "Durum": durum_yazisi, "id": oyuncu_id})
        yedekler.sort(key=lambda s: -s["Reyting"])
        self.yedekler.doldur(yedekler, etiketler=lambda s: ("kotu",) if s["Durum"] else ())
        self.ciz()

    def etkiyi_yaz(self):
        etki = taktik_etkisi(self.durum, self.benim)
        self.etki_yazisi.configure(
            text=f"Talimatların etkisi:  gol şansınız %{(etki['kendi'] - 1) * 100:+.0f}  ·  rakibin gol şansı "
                 f"%{(etki['rakip'] - 1) * 100:+.0f}  ·  kart %{(etki['kart'] - 1) * 100:+.0f}  ·  topa sahip olma "
                 f"{etki['topla']:+d}")

    # -------------------------------------------------------- çizim

    def ekran(self, x, y):
        """Saha noktası (x: 0 kendi kalesi -> 100 rakip kalesi, y: 0 sol -> 100 sağ) -> tuval koordinatı.
        Saha dikey: kendi kalemiz altta."""
        g, h = self.tuval.winfo_width(), self.tuval.winfo_height()
        kenar = 24
        return kenar + y / 100 * (g - 2 * kenar), h - kenar - x / 100 * (h - 2 * kenar)

    def sahadan(self, sx, sy):
        g, h = self.tuval.winfo_width(), self.tuval.winfo_height()
        kenar = 24
        y = (sx - kenar) / (g - 2 * kenar) * 100
        x = (h - kenar - sy) / (h - 2 * kenar) * 100
        return max(2, min(98, x)), max(3, min(97, y))

    def ciz(self):
        t = self.tuval
        t.delete("all")
        if self.benim is None or not self.konumlar:
            return
        x0, y0 = self.ekran(0, 0)
        x1, y1 = self.ekran(100, 100)
        sol, sag_, alt, ust = x0, x1, y0, y1
        t.create_rectangle(sol, ust, sag_, alt, fill=SAHA_YESILI, outline="")
        for i in range(0, 10, 2):
            a, b = self.ekran(i * 10, 0)[1], self.ekran(i * 10 + 10, 0)[1]
            t.create_rectangle(sol, b, sag_, a, fill=SERIT, outline="")
        # bölge isimleri
        for x_bas, x_son, mevki in ((0, 14, "KL"), (14, 38, "DF"), (38, 64, "OS"), (64, 100, "FV")):
            ya = self.ekran(x_son, 0)[1]
            t.create_line(sol, ya, sag_, ya, fill="#2c6a3e", dash=(4, 4))
            t.create_text(sag_ - 6, self.ekran((x_bas + x_son) / 2, 0)[1], text=BOLGE_YAZILARI[mevki], anchor="e",
                          fill="#4f8a60", font=(YAZI_TIPI, 9))
        t.create_rectangle(sol, ust, sag_, alt, outline=CIZGI, width=2)
        orta = self.ekran(50, 50)
        t.create_line(sol, orta[1], sag_, orta[1], fill=CIZGI, width=2)
        r = (sag_ - sol) * 0.13
        t.create_oval(orta[0] - r, orta[1] - r, orta[0] + r, orta[1] + r, outline=CIZGI, width=2)
        for x_kale, yon in ((0, 1), (100, -1)):
            a = self.ekran(x_kale, 21)
            b = self.ekran(x_kale + yon * 16, 79)
            t.create_rectangle(a[0], a[1], b[0], b[1], outline=CIZGI, width=2)
            a = self.ekran(x_kale, 37)
            b = self.ekran(x_kale + yon * 6, 63)
            t.create_rectangle(a[0], a[1], b[0], b[1], outline=CIZGI, width=2)

        mevki_disi = {o["id"] for o in mevki_disi_oyuncular(self.durum, self.benim, self.onbir_listesi)}
        ana, ikinci = saha.takim_renkleri(self.durum, self.benim)
        for oyuncu in self.onbir_listesi:
            x, y = self.konumlar[oyuncu["id"]]
            sx, sy = self.ekran(x, y)
            etiket = ("oyuncu", "o_" + oyuncu["id"])
            kenar = ALTIN if oyuncu["id"] == self.secili else (UYARI_RENGI if oyuncu["id"] in mevki_disi else ikinci)
            t.create_oval(sx - 25, sy - 25, sx + 25, sy + 25, fill=ana, outline=kenar, width=4, tags=etiket)
            t.create_image(sx, sy - 1, image=yuz_resmi(oyuncu, self.durum, 42), tags=etiket)
            t.create_rectangle(sx - 58, sy + 26, sx + 58, sy + 44, fill="#0d1a12", outline="", tags=etiket)
            t.create_text(sx, sy + 35, text=f"{oyuncu['forma_no']} {saha.kisa_ad(oyuncu['ad'])}", fill="white",
                          font=(KALIN_YAZI_TIPI, 9), tags=etiket)
            t.create_text(sx + 27, sy - 22, text=str(oyuncu["guc"]), fill="white", font=(KALIN_YAZI_TIPI, 9),
                          tags=etiket)
            t.create_text(sx - 27, sy - 22, text=oyuncu["mevki"], fill="#cfe8d5", font=(KALIN_YAZI_TIPI, 8),
                          tags=etiket)
        if mevki_disi:
            adlar = ", ".join(f"{self.durum['oyuncular'][i]['ad']} ({MEVKI_ADLARI[self.durum['oyuncular'][i]['mevki']]})"
                              for i in mevki_disi)
            self.uyari.configure(text=f"Mevkisi dışında oynayanlar: {adlar}. Takımınız güç kaybeder.",
                                 foreground=UYARI_RENGI)
        else:
            self.uyari.configure(text="Bütün oyuncular kendi mevkilerinde.", foreground=BASARI_RENGI)

    # -------------------------------------------------------- sürükle-bırak

    def oyuncu_bul(self, olay):
        for etiket in self.tuval.gettags(self.tuval.find_withtag("current")):
            if etiket.startswith("o_"):
                return etiket[2:]
        return None

    def surukle_basla(self, olay):
        oyuncu_id = self.oyuncu_bul(olay)
        if oyuncu_id:
            self.surukleme = (oyuncu_id, olay.x, olay.y)
            self.secili = oyuncu_id

    def surukle(self, olay):
        if not self.surukleme:
            return
        oyuncu_id, onceki_x, onceki_y = self.surukleme
        self.tuval.move("o_" + oyuncu_id, olay.x - onceki_x, olay.y - onceki_y)
        self.surukleme = (oyuncu_id, olay.x, olay.y)

    def surukle_bitir(self, olay):
        if not self.surukleme:
            return
        oyuncu_id = self.surukleme[0]
        self.surukleme = None
        x, y = self.sahadan(olay.x, olay.y)
        self.konumlar[oyuncu_id] = (round(x, 1), round(y, 1))
        self.yerlesimi_kaydet()
        self.ciz()
        oyuncu = self.durum["oyuncular"][oyuncu_id]
        self.uyg.bildirim(True, f"{oyuncu['ad']} · {BOLGE_YAZILARI[bolge(x)]} bölgesine yerleştirildi.")

    def yerlesimi_kaydet(self):
        """Ekrandaki 11'i ve yerleşimi menajerin tercihi olarak kaydeder."""
        self.taktik()["yerlesim"] = {oyuncu_id: list(konum) for oyuncu_id, konum in self.konumlar.items()}
        self.taktik()["ilk11"] = [o["id"] for o in self.onbir_listesi]
        self.uyg.kaydedilmedi = True

    # -------------------------------------------------------- işlemler

    def yedekle_degistir(self, satir):
        if self.secili is None or self.secili not in self.konumlar:
            self.uyg.bildirim(False, "Önce sahadaki oyunculardan birine tıklayın, sonra yedeğe çift tıklayın.")
            return
        cikan, giren = self.secili, satir["id"]
        konum = self.konumlar.pop(cikan)
        self.konumlar[giren] = konum
        self.onbir_listesi = [self.durum["oyuncular"][giren] if o["id"] == cikan else o for o in self.onbir_listesi]
        self.secili = giren
        self.yerlesimi_kaydet()
        self.uyg.bildirim(True, f"{satir['Oyuncu']} ilk 11'e girdi, {self.durum['oyuncular'][cikan]['ad']} yedeğe çıktı.")
        self.yenile()

    def dizilis_degisti(self):
        self.durum["dizilisler"][self.benim] = list(DIZILIS_YAZILARI[self.dizilis.get()])
        self.taktik()["yerlesim"] = {}
        hoca = self.durum["hocalar"].get(self.benim)
        if hoca is not None:
            hoca["dizilis"] = self.dizilis.get()
        self.uyg.kaydedilmedi = True
        self.yenile()

    def mentalite_degisti(self):
        self.taktik()["mentalite"] = self.mentalite.get()
        self.uyg.kaydedilmedi = True

    def talimat_degisti(self, anahtar):
        secim = self.talimat_degiskenleri[anahtar].get()
        self.taktik().setdefault("talimatlar", {})[anahtar] = secim
        self.talimat_aciklamalari[anahtar].configure(text=ACIKLAMALAR[(anahtar, secim)])
        self.etkiyi_yaz()
        self.uyg.kaydedilmedi = True

    def yerlesimi_sifirla(self):
        self.taktik()["yerlesim"] = {}
        self.uyg.kaydedilmedi = True
        self.yenile()

    def en_iyi_onbir(self):
        self.taktik()["ilk11"] = []
        self.taktik()["yerlesim"] = {}
        self.uyg.kaydedilmedi = True
        self.yenile()
        self.uyg.bildirim(True, "Yardımcı antrenör en iyi 11'i seçti.")
