# =============================================================================
# arayuz/uygulama.py
# Ana pencere: üst çubuk (kulüp, tarih, bütçe, simülasyon düğmeleri), soldaki
# menü, ortadaki sayfa ve en alttaki durum çubuğu. Oyunun durumu (durum sözlüğü)
# bu sınıfta tutulur; sayfalar ona self.uyg.durum ile ulaşır.
# =============================================================================

import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from oyun import sezon
from oyun.istatistik import takim_sirasi, takim_ligi_adi
from oyun.kariyer import okunmamis_haber_sayisi
from oyun.oyuncu import deger_yazisi
from oyun.takvim import transfer_donemi_mi, tarih_yazisi
from arayuz import bilesenler
from arayuz.bilesenler import yazi_etiketi, rozet_resmi, logo_resmi
from arayuz.mac_detay import mac_detay_penceresi, CanliMacPenceresi
from arayuz.yardim import rehberi_ac, Ipucu
from arayuz.tema import (stilleri_ayarla, baslik_cubugunu_koyu_yap, YAN_PANEL, UST_CUBUK, YAZI,
                         SOLUK_YAZI, VURGU, BASARI_RENGI, HATA_RENGI, UYARI_RENGI, KALIN_YAZI_TIPI, YAZI_TIPI,
                         CIZGI_RENGI)
from arayuz.yollar import LOGO_ICO, OTOMATIK_KAYIT, kayit_klasorunu_hazirla

PROGRAM_ADI = "Lig Simülatörü"
SURUM = "2.0"

# Soldaki menü: (anahtar, görünen ad, simge, sadece kariyer modunda mı)
IPUCLARI = {"devam": "Bir gün ilerler (kısayol: Boşluk). Maçınız varsa önce maç öncesi ekranı açılır.",
            "sonraki": "Bir sonraki maçınızın gününe kadar ilerler ve maç öncesi ekranını açar.",
            "ay": "İçinde bulunulan ayın kalan günlerini hızlıca oynatır (maçlarınız canlı oynanmaz).",
            "sezon_bitir": "Sezonun kalan bütün maçlarını hızlıca oynatır."}
MENU_ACIKLAMALARI = {
    "ana": "Kulübünüzün özeti, sıradaki maçlar ve yapılacaklar",
    "haberler": "Maç sonuçları, yönetim mesajları, transfer teklifleri",
    "kadro": "Oyuncularınız: form, maaş, sözleşme; ilk 11 seçimi",
    "taktik": "Taktik tahtası: oyuncuları sahada sürükleyin, takım talimatlarını seçin",
    "scout": "Scout görevleri, oyuncu raporları, altyapı tesisi ve aday gençler",
    "transfer": "Oyuncu arama, teklif, satış, serbest oyuncular",
    "puan": "Liglerin puan tabloları",
    "fikstur": "Hafta hafta maçlar ve sonuçlar",
    "avrupa": "Şampiyonlar Ligi, Avrupa Ligi, Konferans Ligi",
    "ulusal": "Türkiye Kupası, FA Cup ve diğer ulusal kupalar",
    "milli": "Dünya sıralaması, milli takım kadroları, Dünya Kupası ve Avrupa Şampiyonası",
    "oyuncular": "Gol, asist, puan sıralamaları ve oyuncu arama",
    "kulupler": "Bütün kulüplerin kadroları ve istatistikleri",
    "sezon": "Sezonun istatistikleri ve ödülleri",
    "gecmis": "Biten sezonların şampiyonları ve ödülleri",
    "merkez": "Başarımlar, kariyer rekorları, tüm zamanların golcüleri ve kupaları",
    "kariyer": "Menajer profiliniz, iş teklifleri, gelir-gider",
}

MENU = (
    ("ana", "Ana Sayfa", "⌂", False),
    ("haberler", "Gelen Kutusu", "✉", False),
    ("kadro", "Kadro", "☰", True),
    ("taktik", "Taktik", "⚑", True),
    ("scout", "Scout & Altyapı", "◎", True),
    ("transfer", "Transfer", "⇄", True),
    ("puan", "Puan Durumu", "≡", False),
    ("fikstur", "Fikstür", "▦", False),
    ("avrupa", "Avrupa Kupaları", "★", False),
    ("ulusal", "Ulusal Kupalar", "♛", False),
    ("milli", "Milli Takımlar", "⚐", False),
    ("oyuncular", "Oyuncular", "☺", False),
    ("kulupler", "Kulüpler", "◈", False),
    ("sezon", "Sezon Özeti", "◔", False),
    ("gecmis", "Geçmiş", "⟲", False),
    ("merkez", "İstatistik Merkezi", "✪", False),
    ("kariyer", "Kariyer", "♜", True),
)


def sayfa_sinifi(anahtar):
    """Sayfanın sınıfını ilk açıldığında içe aktarır (program daha hızlı açılsın diye)."""
    if anahtar == "ana":
        from arayuz.sayfalar.ana_sayfa import AnaSayfa as sinif
    elif anahtar == "haberler":
        from arayuz.sayfalar.gelen_kutusu import GelenKutusu as sinif
    elif anahtar == "kadro":
        from arayuz.sayfalar.kadro import KadroSayfasi as sinif
    elif anahtar == "scout":
        from arayuz.sayfalar.scout import ScoutSayfasi as sinif
    elif anahtar == "taktik":
        from arayuz.sayfalar.taktik import TaktikSayfasi as sinif
    elif anahtar == "transfer":
        from arayuz.sayfalar.transfer import TransferSayfasi as sinif
    elif anahtar == "puan":
        from arayuz.sayfalar.puan_durumu import PuanDurumu as sinif
    elif anahtar == "fikstur":
        from arayuz.sayfalar.fikstur import FiksturSayfasi as sinif
    elif anahtar == "avrupa":
        from arayuz.sayfalar.avrupa import AvrupaSayfasi as sinif
    elif anahtar == "merkez":
        from arayuz.sayfalar.merkez import MerkezSayfasi as sinif
    elif anahtar == "milli":
        from arayuz.sayfalar.milli import MilliSayfasi as sinif
    elif anahtar == "ulusal":
        from arayuz.sayfalar.ulusal import UlusalSayfasi as sinif
    elif anahtar == "oyuncular":
        from arayuz.sayfalar.oyuncular import OyuncularSayfasi as sinif
    elif anahtar == "kulupler":
        from arayuz.sayfalar.kulupler import KuluplerSayfasi as sinif
    elif anahtar == "sezon":
        from arayuz.sayfalar.sezon_ozeti import SezonOzeti as sinif
    elif anahtar == "gecmis":
        from arayuz.sayfalar.gecmis import GecmisSayfasi as sinif
    else:
        from arayuz.sayfalar.kariyer import KariyerSayfasi as sinif
    return sinif


class Uygulama:
    def __init__(self, pencere):
        self.pencere = pencere
        self.durum = None
        self.kayit_dosyasi = None
        self.kaydedilmedi = False
        self.sayfalar = {}
        self.menu_dugmeleri = {}
        self.aktif_sayfa = None
        self.mesgul = False
        self.canli_izle = tk.BooleanVar(value=True)

        pencere.title(PROGRAM_ADI)
        pencere.geometry("1440x900")
        pencere.minsize(1200, 760)
        try:
            pencere.state("zoomed")
        except tk.TclError:
            pass
        stilleri_ayarla(pencere)
        try:
            pencere.iconbitmap(default=LOGO_ICO)
        except tk.TclError:
            pass
        baslik_cubugunu_koyu_yap(pencere)
        pencere.protocol("WM_DELETE_WINDOW", self.cikis)
        self.kok = None
        self.baslangic_ekrani()

    # -------------------------------------------------------- ekranlar

    def ekrani_temizle(self):
        if self.kok is not None:
            self.kok.destroy()
        self.kok = ttk.Frame(self.pencere)
        self.kok.pack(fill="both", expand=True)
        self.sayfalar = {}
        self.menu_dugmeleri = {}
        self.aktif_sayfa = None

    def baslangic_ekrani(self):
        from arayuz.baslangic import BaslangicEkrani
        self.durum = None
        bilesenler.AKTIF["durum"] = None
        self.ekrani_temizle()
        self.pencere.title(PROGRAM_ADI)
        BaslangicEkrani(self.kok, self).pack(fill="both", expand=True)

    def oyunu_ac(self, durum, dosya=None):
        """Yeni kurulan ya da yüklenen oyunu ana pencerede açar."""
        self.durum = durum
        self.kayit_dosyasi = dosya
        from oyun import stadyum
        from arayuz.yollar import VERI_KLASORU
        stadyum.yukle(VERI_KLASORU)
        self.kaydedilmedi = dosya is None
        bilesenler.AKTIF["durum"] = durum
        bilesenler.ROZETLER.clear()
        self.ekrani_temizle()
        self.ust_cubuk_kur()
        govde = ttk.Frame(self.kok)
        govde.pack(fill="both", expand=True)
        self.yan_menu_kur(govde)
        self.icerik = ttk.Frame(govde)
        self.icerik.pack(side="left", fill="both", expand=True)
        self.durum_cubugu_kur()
        self.pencere.bind("<space>", self.bosluk_tusu)
        self.pencere.bind("<Control-s>", lambda olay: self.kaydet())
        self.sayfa_ac("ana")
        self.ust_cubugu_yenile()
        if self.kariyer_modu and not durum.get("rehber_goruldu"):
            durum["rehber_goruldu"] = True
            self.pencere.after(500, lambda: rehberi_ac(self.pencere))
        if durum.get("uyarilar"):
            self.bildirim(False, "Veri dosyalarında uyarılar var: " + durum["uyarilar"][0])
        else:
            self.bildirim(True, "Hoş geldiniz! Simülasyonu ilerletmek için üstteki düğmeleri ya da Boşluk tuşunu "
                                "kullanın.")

    @property
    def kariyer_modu(self):
        return self.durum is not None and self.durum.get("menajer") is not None

    @property
    def benim(self):
        menajer = self.durum.get("menajer") if self.durum else None
        return menajer.get("takim") if menajer else None

    # -------------------------------------------------------- üst çubuk

    def ust_cubuk_kur(self):
        cubuk = tk.Frame(self.kok, background=UST_CUBUK, height=74)
        cubuk.pack(fill="x")
        cubuk.pack_propagate(False)
        tk.Frame(self.kok, background=CIZGI_RENGI, height=1).pack(fill="x")

        sol = tk.Frame(cubuk, background=UST_CUBUK)
        sol.pack(side="left", fill="y", padx=(16, 0))
        self.ust_rozet = tk.Label(sol, background=UST_CUBUK)
        self.ust_rozet.pack(side="left", padx=(0, 12))
        yazilar = tk.Frame(sol, background=UST_CUBUK)
        yazilar.pack(side="left", fill="y", pady=12)
        self.ust_baslik = yazi_etiketi(yazilar, "", 14, True, zemin=UST_CUBUK)
        self.ust_baslik.pack(anchor="w")
        self.ust_alt = yazi_etiketi(yazilar, "", 9, renk=SOLUK_YAZI, zemin=UST_CUBUK)
        self.ust_alt.pack(anchor="w")

        # Ortada tarih ve bütçe kutucukları
        orta = tk.Frame(cubuk, background=UST_CUBUK)
        orta.pack(side="left", fill="y", padx=40)
        self.ust_kutular = {}
        for anahtar, baslik in (("tarih", "TARİH"), ("butce", "BÜTÇE"), ("guven", "YÖNETİM")):
            kutu = tk.Frame(orta, background=UST_CUBUK)
            kutu.pack(side="left", padx=14, pady=14)
            yazi_etiketi(kutu, baslik, 8, True, renk="#7a7a7a", zemin=UST_CUBUK).pack(anchor="w")
            deger = yazi_etiketi(kutu, "", 11, True, zemin=UST_CUBUK)
            deger.pack(anchor="w")
            self.ust_kutular[anahtar] = (kutu, deger)

        # Sağda simülasyon düğmeleri ve oyun menüsü
        sag = tk.Frame(cubuk, background=UST_CUBUK)
        sag.pack(side="right", fill="y", padx=16)
        menu_dugmesi = ttk.Menubutton(sag, text="☰  Oyun")
        oyun_menusu = tk.Menu(menu_dugmesi, tearoff=False, background="#2b2b2b", foreground=YAZI,
                              activebackground="#2f60d8", activeforeground="white", font=(YAZI_TIPI, 10))
        oyun_menusu.add_command(label="Nasıl oynanır?", command=lambda: rehberi_ac(self.pencere))
        oyun_menusu.add_separator()
        oyun_menusu.add_command(label="Kaydet            Ctrl+S", command=self.kaydet)
        oyun_menusu.add_command(label="Farklı kaydet…", command=self.farkli_kaydet)
        oyun_menusu.add_command(label="Kayıt yükle…", command=self.yukle)
        oyun_menusu.add_separator()
        oyun_menusu.add_checkbutton(label="Maçlarımı canlı izle", variable=self.canli_izle)
        oyun_menusu.add_separator()
        oyun_menusu.add_command(label="Ana menüye dön", command=self.ana_menuye_don)
        oyun_menusu.add_command(label="Çıkış", command=self.cikis)
        menu_dugmesi["menu"] = oyun_menusu
        menu_dugmesi.pack(side="right", pady=20, padx=(10, 0))

        self.sim_dugmeleri = {}
        tanimlar = [("sezon_bitir", "Sezonu bitir", self.sezonu_bitir, False),
                    ("ay", "Ayı oyna", self.ayi_oyna, False)]
        if self.kariyer_modu:
            tanimlar.append(("sonraki", "Sonraki maçım", self.sonraki_mac, False))
        tanimlar.append(("devam", "Devam  ▸", self.devam, True))
        for anahtar, yazi, komut, vurgulu in tanimlar:
            dugme = ttk.Button(sag, text=yazi, command=komut, style="Accent.TButton" if vurgulu else "TButton")
            dugme.pack(side="right", pady=20, padx=3)
            self.sim_dugmeleri[anahtar] = dugme
            Ipucu(dugme, IPUCLARI[anahtar])
        self.yeni_sezon_dugmesi = ttk.Button(sag, text="Yeni sezona geç  ▸", style="Accent.TButton",
                                             command=self.yeni_sezon)

    def ust_cubugu_yenile(self):
        durum = self.durum
        takim = self.benim
        sezon_yazisi = sezon.sezon_adi(durum["sezon"]) + " sezonu"
        if self.kariyer_modu:
            menajer = durum["menajer"]
            if takim:
                self.ust_rozet.configure(image=rozet_resmi(takim, 44))
                self.ust_baslik.configure(text=takim)
                sira = takim_sirasi(durum, takim)
                sira_yazisi = f" · {sira[0]}. sırada" if sira and durum["ligler"][durum["takimlar"][takim]["lig"]]["hafta"] else ""
                self.ust_alt.configure(text=f"{menajer['ad']} · {takim_ligi_adi(durum, takim)}{sira_yazisi} · {sezon_yazisi}")
            else:
                self.ust_rozet.configure(image=logo_resmi_onbellek(44))
                self.ust_baslik.configure(text=menajer["ad"])
                self.ust_alt.configure(text=f"Kulüpsüz menajer · {sezon_yazisi}")
        else:
            self.ust_rozet.configure(image=logo_resmi_onbellek(44))
            self.ust_baslik.configure(text=PROGRAM_ADI)
            self.ust_alt.configure(text="İzleyici modu · " + sezon_yazisi)

        if durum["asama"] == "sezon_bitti":
            tarih = "Sezon tamamlandı"
        else:
            tarih = tarih_yazisi(durum["bugun"])
            if transfer_donemi_mi(durum["bugun"]):
                tarih += "  ·  transfer dönemi"
        self.ust_kutular["tarih"][1].configure(text=tarih)
        butce_kutusu, butce = self.ust_kutular["butce"]
        guven_kutusu, guven = self.ust_kutular["guven"]
        if takim:
            butce.configure(text=deger_yazisi(durum["takimlar"][takim]["butce"]))
            from oyun.kariyer import guven_yazisi
            deger = durum["menajer"]["guven"]
            renk = BASARI_RENGI if deger >= 60 else (UYARI_RENGI if deger >= 30 else HATA_RENGI)
            guven.configure(text=f"{guven_yazisi(deger)} ({deger:.0f})", foreground=renk)
            butce_kutusu.pack(side="left", padx=14, pady=14)
            guven_kutusu.pack(side="left", padx=14, pady=14)
        else:
            butce_kutusu.pack_forget()
            guven_kutusu.pack_forget()

        bitti = durum["asama"] == "sezon_bitti"
        for dugme in self.sim_dugmeleri.values():
            if bitti:
                dugme.pack_forget()
            elif not dugme.winfo_ismapped():
                dugme.pack(side="right", pady=20, padx=3)
        if bitti:
            self.yeni_sezon_dugmesi.pack(side="right", pady=20, padx=3)
        else:
            self.yeni_sezon_dugmesi.pack_forget()
        # Düğmeler yeniden dizilince sıraları bozulmasın
        if not bitti:
            for anahtar in ("sezon_bitir", "ay", "sonraki", "devam"):
                if anahtar in self.sim_dugmeleri:
                    self.sim_dugmeleri[anahtar].pack_forget()
                    self.sim_dugmeleri[anahtar].pack(side="right", pady=20, padx=3)

        okunmamis = okunmamis_haber_sayisi(durum)
        if "haberler" in self.menu_dugmeleri:
            self.menu_dugmeleri["haberler"][2].configure(text=str(okunmamis) if okunmamis else "")
        unvan = PROGRAM_ADI
        if self.kayit_dosyasi:
            unvan += " — " + os.path.basename(self.kayit_dosyasi)
        self.pencere.title(unvan + (" •" if self.kaydedilmedi else ""))

    # -------------------------------------------------------- yan menü

    def yan_menu_kur(self, ust):
        panel = tk.Frame(ust, background=YAN_PANEL, width=210)
        panel.pack(side="left", fill="y")
        panel.pack_propagate(False)
        tk.Frame(ust, background=CIZGI_RENGI, width=1).pack(side="left", fill="y")
        tk.Frame(panel, background=YAN_PANEL, height=10).pack(fill="x")
        for anahtar, ad, simge, sadece_kariyer in MENU:
            if sadece_kariyer and not self.kariyer_modu:
                continue
            satir = tk.Frame(panel, background=YAN_PANEL, cursor="hand2")
            satir.pack(fill="x")
            serit = tk.Frame(satir, background=YAN_PANEL, width=3)
            serit.pack(side="left", fill="y")
            simge_yazisi = tk.Label(satir, text=simge, width=3, background=YAN_PANEL, foreground=SOLUK_YAZI,
                                    font=(YAZI_TIPI, 12))
            simge_yazisi.pack(side="left", padx=(10, 2), pady=7)
            yazi = tk.Label(satir, text=ad, background=YAN_PANEL, foreground="#c8c8c8", font=(YAZI_TIPI, 10),
                            anchor="w")
            yazi.pack(side="left", fill="x", expand=True)
            rozet = tk.Label(satir, text="", background=YAN_PANEL, foreground="#0b1a2a", font=(KALIN_YAZI_TIPI, 8))
            rozet.pack(side="right", padx=12)
            parcalar = (satir, serit, rozet, simge_yazisi, yazi)
            self.menu_dugmeleri[anahtar] = parcalar
            Ipucu(satir, MENU_ACIKLAMALARI.get(anahtar, ad))
            for parca in (satir, simge_yazisi, yazi, rozet):
                parca.bind("<Button-1>", lambda olay, a=anahtar: self.sayfa_ac(a))
                parca.bind("<Enter>", lambda olay, a=anahtar: self.menu_vurgula(a, True))
                parca.bind("<Leave>", lambda olay, a=anahtar: self.menu_vurgula(a, False))

        alt = tk.Frame(panel, background=YAN_PANEL)
        alt.pack(side="bottom", fill="x", pady=12)
        yazi_etiketi(alt, f"{PROGRAM_ADI} {SURUM}", 8, renk="#5a5a5a", zemin=YAN_PANEL).pack()
        yazi_etiketi(alt, "Boşluk: devam · Ctrl+S: kaydet", 8, renk="#5a5a5a", zemin=YAN_PANEL).pack()

    def menu_vurgula(self, anahtar, uzerinde):
        if anahtar == self.aktif_sayfa:
            return
        zemin = "#1f1f1f" if uzerinde else YAN_PANEL
        satir, serit, rozet, simge, yazi = self.menu_dugmeleri[anahtar]
        for parca in (satir, simge, yazi):
            parca.configure(background=zemin)
        rozet.configure(background=VURGU if rozet.cget("text") else zemin)
        serit.configure(background=zemin)

    def menu_isaretle(self):
        for anahtar, (satir, serit, rozet, simge, yazi) in self.menu_dugmeleri.items():
            aktif = anahtar == self.aktif_sayfa
            zemin = "#242a33" if aktif else YAN_PANEL
            for parca in (satir, simge, yazi):
                parca.configure(background=zemin)
            serit.configure(background=VURGU if aktif else zemin)
            yazi.configure(foreground="white" if aktif else "#c8c8c8",
                           font=(KALIN_YAZI_TIPI if aktif else YAZI_TIPI, 10))
            simge.configure(foreground=VURGU if aktif else SOLUK_YAZI)
            rozet.configure(background=VURGU if rozet.cget("text") else zemin)

    # -------------------------------------------------------- sayfalar

    def sayfa_ac(self, anahtar, **ayarlar):
        """Sayfayı gösterir (ilk açılışta oluşturur) ve güncel bilgilerle doldurur."""
        if anahtar not in self.menu_dugmeleri:
            anahtar = "ana"
        if self.aktif_sayfa is not None and self.aktif_sayfa in self.sayfalar:
            self.sayfalar[self.aktif_sayfa].pack_forget()
        if anahtar not in self.sayfalar:
            self.pencere.configure(cursor="watch")
            self.pencere.update_idletasks()
            try:
                self.sayfalar[anahtar] = sayfa_sinifi(anahtar)(self.icerik, self)
            finally:
                self.pencere.configure(cursor="")
        self.aktif_sayfa = anahtar
        self.menu_isaretle()
        self.sayfalar[anahtar].pack(fill="both", expand=True)
        self.sayfalar[anahtar].goster(**ayarlar)

    def yenile(self):
        """Simülasyondan sonra üst çubuğu ve açık sayfayı günceller (diğerleri açılınca güncellenir)."""
        self.ust_cubugu_yenile()
        if self.aktif_sayfa in self.sayfalar:
            self.sayfalar[self.aktif_sayfa].yenile()
        self.menu_isaretle()

    def takim_ac(self, takim):
        self.sayfa_ac("kulupler", takim=takim)

    def oyuncu_ac(self, oyuncu_id):
        from arayuz.oyuncu_profili import oyuncu_profili_penceresi
        if oyuncu_id in self.durum["oyuncular"]:
            oyuncu_profili_penceresi(self, oyuncu_id)

    def mac_ac(self, sonuc):
        mac_detay_penceresi(self.pencere, self.durum, sonuc, self.oyuncu_ac)

    # -------------------------------------------------------- durum çubuğu ve bildirimler

    def durum_cubugu_kur(self):
        tk.Frame(self.kok, background=CIZGI_RENGI, height=1).pack(fill="x", side="bottom")
        cubuk = tk.Frame(self.kok, background=UST_CUBUK, height=30)
        cubuk.pack(fill="x", side="bottom")
        self.bildirim_isareti = tk.Label(cubuk, text="●", background=UST_CUBUK, foreground=BASARI_RENGI,
                                         font=(YAZI_TIPI, 10))
        self.bildirim_isareti.pack(side="left", padx=(14, 6), pady=4)
        self.bildirim_yazisi = tk.Label(cubuk, text="", background=UST_CUBUK, foreground="#d0d0d0",
                                        font=(YAZI_TIPI, 9), anchor="w")
        self.bildirim_yazisi.pack(side="left", fill="x", expand=True)

    def bildirim(self, basarili, metin, renk=None):
        renk = renk or (BASARI_RENGI if basarili else HATA_RENGI)
        self.bildirim_isareti.configure(foreground=renk)
        self.bildirim_yazisi.configure(text=metin.replace("\n", "  "))

    # -------------------------------------------------------- simülasyon

    def islem_yap(self, fonksiyon):
        """Simülasyon düğmelerinin ortak işi: düğmeleri kapat, fonksiyonu çalıştır,
        sonucu bildir, ekranı yenile. Fonksiyon (başarılı mı, mesaj, menajerin maçı) döndürür."""
        if self.mesgul:
            return
        self.mesgul = True
        for dugme in list(self.sim_dugmeleri.values()) + [self.yeni_sezon_dugmesi]:
            dugme.state(["disabled"])
        self.bildirim(True, "Simüle ediliyor…", VURGU)
        self.pencere.configure(cursor="watch")
        self.pencere.update()
        macim = None
        onceki_basarimlar = set(self.durum.get("basarimlar", {}))
        try:
            basarili, mesaj, macim = fonksiyon()
            yeni_basarimlar = set(self.durum.get("basarimlar", {})) - onceki_basarimlar
            if yeni_basarimlar:
                from oyun.basarimlar import TANIMLAR
                mesaj += "   ·   🏆 Başarım açıldı: " + ", ".join(TANIMLAR[a][0] for a in yeni_basarimlar)
            if basarili:
                self.kaydedilmedi = True
            self.bildirim(basarili, mesaj)
            self.yenile()
            self.pencere.update()
        finally:
            self.pencere.configure(cursor="")
            for dugme in list(self.sim_dugmeleri.values()) + [self.yeni_sezon_dugmesi]:
                dugme.state(["!disabled"])
            self.mesgul = False
        if macim is not None and self.canli_izle.get():
            self.mac_ac(macim)
        if self.durum["asama"] == "sezon_bitti" and basarili and self.durum.get("sezon_sonu"):
            self.otomatik_kaydet()
            if self.aktif_sayfa != "sezon":
                self.sayfa_ac("sezon")

    def ilerleme(self):
        """Uzun simülasyonlarda tarihi güncel gösterir."""
        self.ust_kutular["tarih"][1].configure(text=tarih_yazisi(self.durum["bugun"]))
        self.pencere.update_idletasks()

    def menajerin_maci(self, sonuclar):
        takim = self.benim
        if takim is None:
            return None
        return next((mac for mac in sonuclar if takim in (mac["ev"], mac["dep"])), None)

    def kulup_gerekli(self):
        if self.kariyer_modu and self.benim is None:
            self.bildirim(False, "Devam etmeden önce Kariyer sayfasından yeni kulübünüzü seçin.")
            self.sayfa_ac("kariyer")
            return True
        return False

    def devam(self):
        if self.kulup_gerekli() or self.durum["asama"] != "sezon" or self.mesgul:
            return
        bilgi = sezon.menajerin_gunluk_maci(self.durum)
        if bilgi is not None:
            self.mac_gunu(bilgi)
            return

        def calistir():
            sonuclar, mesaj = sezon.gunu_oyna(self.durum)
            return True, mesaj, None
        self.islem_yap(calistir)

    def sonraki_mac(self):
        """Menajerin bir sonraki maçının gününe kadar ilerler, sonra maç öncesi ekranını açar."""
        if self.kulup_gerekli() or self.durum["asama"] != "sezon" or self.mesgul:
            return
        if sezon.menajerin_gunluk_maci(self.durum) is None:
            def calistir():
                sonuclar, toplam, mesaj = sezon.gunleri_oyna(
                    self.durum, lambda s: sezon.menajerin_gunluk_maci(self.durum) is not None, self.ilerleme)
                return True, mesaj, None
            self.islem_yap(calistir)
        bilgi = sezon.menajerin_gunluk_maci(self.durum)
        if bilgi is not None:
            self.mac_gunu(bilgi)

    def mac_gunu(self, bilgi):
        """Menajerin maç günü: canlı izleme açıksa maç öncesi ekranı, kapalıysa hızlı sonuç."""
        if not self.canli_izle.get():
            self.gunu_bitir(None, goster=True)
            return
        from arayuz.mac_oncesi import MacOncesi
        self.mesgul = True

        def secildi(karar):
            self.mesgul = False
            if karar == "canli":
                self.canli_mac_oyna(bilgi)
            elif karar == "hizli":
                self.gunu_bitir(None, goster=True)
        MacOncesi(self, bilgi, secildi)

    def canli_mac_oyna(self, bilgi):
        from oyun.canli_mac import CanliMac as CanliMotor
        sezon.gun_hazirla(self.durum)
        motor = CanliMotor(self.durum, bilgi["ev"], bilgi["dep"], bilgi["tarafsiz"], bilgi["ceza_anahtari"],
                           bilgi["uzatma_kurali"])
        self.mesgul = True

        def bitti(sonuc):
            self.mesgul = False
            self.gunu_bitir(sonuc)
        CanliMacPenceresi(self, motor, bilgi["etiket"], bitti)

    def gunu_bitir(self, hazir_sonuc, goster=False):
        """Günün bütün maçlarını oynatır; menajerin maçı canlı oynandıysa onun sonucu kullanılır."""
        def calistir():
            if hazir_sonuc is not None:
                self.durum["_hazir_mac"] = hazir_sonuc
            sonuclar, mesaj = sezon.gunu_oyna(self.durum)
            macim = self.menajerin_maci(sonuclar)
            if macim is not None:
                from oyun.istatistik import skor_metni, skor_eki
                mesaj = f"{macim.get('etiket', '')}: {skor_metni(macim)}{skor_eki(macim)}"
            return True, mesaj, macim if goster else None
        self.islem_yap(calistir)
    def ayi_oyna(self):
        if self.kulup_gerekli() or self.durum["asama"] != "sezon":
            return
        self.islem_yap(lambda: (True, sezon.ayi_oyna(self.durum, self.ilerleme), None))

    def sezonu_bitir(self):
        if self.kulup_gerekli() or self.durum["asama"] != "sezon":
            return
        if not messagebox.askyesno("Sezonu bitir", "Sezonun kalan bütün maçları oynatılsın mı?", parent=self.pencere):
            return
        self.islem_yap(lambda: (True, sezon.sezonu_bitir(self.durum, self.ilerleme), None))

    def yeni_sezon(self):
        if self.kulup_gerekli():
            return

        def calistir():
            basarili, mesaj = sezon.yeni_sezon_baslat(self.durum)
            return basarili, mesaj, None
        self.islem_yap(calistir)
        if self.durum["asama"] == "sezon":
            self.sayfa_ac("ana")

    def bosluk_tusu(self, olay):
        # Yazı kutusundayken boşluk tuşu simülasyonu ilerletmesin
        if isinstance(olay.widget, (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox, ttk.Spinbox)):
            return
        if self.durum["asama"] == "sezon":
            self.devam()

    # -------------------------------------------------------- kaydet / yükle

    def kaydet(self):
        if self.kayit_dosyasi is None:
            return self.farkli_kaydet()
        basarili, mesaj = sezon.kaydet(self.durum, self.kayit_dosyasi)
        if basarili:
            self.kaydedilmedi = False
        self.bildirim(basarili, mesaj)
        self.ust_cubugu_yenile()
        return basarili

    def farkli_kaydet(self):
        klasor = kayit_klasorunu_hazirla()
        ad = "kariyer" if self.kariyer_modu else "lig"
        if self.kariyer_modu:
            ad = self.durum["menajer"]["ad"].replace(" ", "_")
        dosya = filedialog.asksaveasfilename(parent=self.pencere, title="Oyunu kaydet", defaultextension=".json",
                                             initialdir=klasor, initialfile=f"{ad}_{self.durum['sezon']}.json",
                                             filetypes=[("Kayıt dosyası", "*.json")])
        if not dosya:
            return False
        self.kayit_dosyasi = dosya
        return self.kaydet()

    def otomatik_kaydet(self):
        """Sezon sonlarında oyunu sessizce otomatik kayıt dosyasına yazar."""
        kayit_klasorunu_hazirla()
        basarili, mesaj = sezon.kaydet(self.durum, OTOMATIK_KAYIT)
        if basarili:
            self.bildirim(True, self.bildirim_yazisi.cget("text") + "  ·  Otomatik kaydedildi.")

    def kayit_dosyasini_ac(self, dosya):
        self.pencere.configure(cursor="watch")
        self.pencere.update()
        try:
            yuklenen, mesaj = sezon.yukle(dosya)
        finally:
            self.pencere.configure(cursor="")
        if yuklenen is None:
            messagebox.showerror("Kayıt yüklenemedi", mesaj, parent=self.pencere)
            return False
        self.oyunu_ac(yuklenen, None if dosya == OTOMATIK_KAYIT else dosya)
        self.kaydedilmedi = False
        self.bildirim(True, mesaj)
        self.ust_cubugu_yenile()
        return True

    def yukle(self):
        if not self.kaydetmeyi_sor():
            return
        dosya = filedialog.askopenfilename(parent=self.pencere, title="Kayıt yükle",
                                           initialdir=kayit_klasorunu_hazirla(),
                                           filetypes=[("Kayıt dosyası", "*.json")])
        if dosya:
            self.kayit_dosyasini_ac(dosya)

    def kaydetmeyi_sor(self):
        """Kaydedilmemiş değişiklik varsa sorar. Döndürür: devam edilebilir mi"""
        if self.durum is None or not self.kaydedilmedi:
            return True
        cevap = messagebox.askyesnocancel("Kaydedilmemiş oyun", "Oyundaki son değişiklikler kaydedilsin mi?",
                                          parent=self.pencere)
        if cevap is None:
            return False
        if cevap:
            return self.kaydet()
        return True

    def ana_menuye_don(self):
        if self.kaydetmeyi_sor():
            self.pencere.unbind("<space>")
            self.baslangic_ekrani()

    def cikis(self):
        if self.kaydetmeyi_sor():
            self.pencere.destroy()


LOGO_ONBELLEK = {}


def logo_resmi_onbellek(boyut):
    if boyut not in LOGO_ONBELLEK:
        LOGO_ONBELLEK[boyut] = logo_resmi(boyut)
    return LOGO_ONBELLEK[boyut] or ""
