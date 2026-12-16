# =============================================================================
# arayuz/bilesenler.py
# Bütün sayfalarda kullanılan ekran parçaları:
#   Tablo              -> sıralanabilir, rozetli, çift tıklanabilir tablo (Treeview)
#   rozet_resmi()      -> kulüp logosu ya da kulüp renklerinde yuvarlak rozet
#   kart_olustur()     -> başlık + büyük değer kutucuğu
#   grafik_olustur()   -> koyu zeminli matplotlib alanı
#   KaydirilabilirCerceve, oneri_listesi_bagla() ve küçük yardımcılar
# =============================================================================

import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from arayuz import saha
from arayuz.tema import (ARKA_PLAN, KART_RENGI, YAZI, SOLUK_YAZI, VURGU, CIFT_SATIR, CIZGI_RENGI, BOLGE_RENKLERI,
                         SONUC_RENKLERI, YAZI_TIPI, KALIN_YAZI_TIPI)
from arayuz.yollar import LOGO_PNG

# Rozet çizerken kulüp renklerini okumak için oyunun güncel durumu (uygulama ayarlar)
AKTIF = {"durum": None}


# ------------------------------------------------------------ küçük yardımcılar

def buyuk_harf(metin):
    """Türkçeye uygun büyük harf: Python'un upper() fonksiyonu i harfini I yapıyor, İ olmalı."""
    return metin.replace("i", "İ").upper()


def yazi_etiketi(ust, metin="", boyut=10, kalin=False, renk=YAZI, zemin=KART_RENGI, **ayarlar):
    """Belirli zeminde bir yazı (tk.Label). kalin=True ise yarı kalın yazı tipi kullanılır."""
    yazi_tipi = (KALIN_YAZI_TIPI if kalin else YAZI_TIPI, boyut)
    return tk.Label(ust, text=metin, background=zemin, foreground=renk, font=yazi_tipi, **ayarlar)


def temizle(cerceve):
    """Çerçevenin içindeki bütün öğeleri siler (yeniden doldurmadan önce)."""
    for eski in cerceve.winfo_children():
        eski.destroy()


def ayrac(ust, zemin=CIZGI_RENGI, dikey=False):
    cizgi = tk.Frame(ust, background=zemin, width=1 if dikey else 0, height=0 if dikey else 1)
    return cizgi


def sayfa_basligi(ust, baslik, alt_baslik=""):
    """Sayfanın en üstündeki büyük başlık ve altındaki soluk açıklama."""
    cerceve = ttk.Frame(ust)
    cerceve.pack(fill="x", pady=(0, 12))
    ttk.Label(cerceve, text=baslik, style="Baslik.TLabel").pack(anchor="w")
    alt = ttk.Label(cerceve, text=alt_baslik, style="Soluk.TLabel")
    alt.pack(anchor="w")
    return cerceve, alt


def bolum_basligi(ust, metin, zemin=ARKA_PLAN, **pack):
    """Küçük, büyük harfli bölüm başlığı."""
    etiket = yazi_etiketi(ust, buyuk_harf(metin), 8, True, renk="#7a7a7a", zemin=zemin)
    etiket.pack(anchor="w", **(pack or {"pady": (12, 4)}))
    return etiket


def puan_etiketi(puan):
    """Maç puanına göre satır rengi: iyi oynayan yeşil, kötü oynayan kırmızı."""
    if puan >= 7.5:
        return ("iyi",)
    elif puan <= 5.9:
        return ("kotu",)
    return ()


def form_rozetleri(ust, harfler, zemin=KART_RENGI, boyut=9):
    """G / B / M harflerini renkli küçük kutucuklar halinde dizer."""
    cerceve = tk.Frame(ust, background=zemin)
    for harf in harfler:
        tk.Label(cerceve, text=harf, width=2, background=SONUC_RENKLERI.get(harf, "#444"), foreground="white",
                 font=(KALIN_YAZI_TIPI, boyut)).pack(side="left", padx=1)
    return cerceve


# ------------------------------------------------------------ resimler

ROZETLER = {}       # (takım, boyut) -> resim; her rozet bir kez çizilir


def logo_resmi(boyut):
    """Programın logosu (veri/logo.png). Dosya yoksa None döndürür."""
    try:
        from PIL import Image, ImageTk
        resim = Image.open(LOGO_PNG).convert("RGBA").resize((boyut, boyut), Image.LANCZOS)
        return ImageTk.PhotoImage(resim)
    except (ImportError, OSError):
        return None


def rozet_resmi(takim, boyut=20):
    """Takımın logosu (veri/logolar klasöründen), boyut x boyut kareye ortalanmış olarak.
    Logosu yoksa kulüp renklerinde yuvarlak bir rozet çizilir: sol yarısı ana renk, sağ yarısı
    ikinci renk, ortasında kulübün baş harfi (pürüzsüz görünsün diye 4 kat büyük çizip küçültüyorum)."""
    anahtar = (takim, boyut)
    if anahtar in ROZETLER:
        return ROZETLER[anahtar]
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageTk
    except ImportError:
        return ""
    logo = saha.logo_dosyasi(takim)
    if logo is not None:
        try:
            resim = Image.open(logo).convert("RGBA")
            resim.thumbnail((boyut, boyut), Image.LANCZOS)
            kare = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
            kare.alpha_composite(resim, ((boyut - resim.width) // 2, (boyut - resim.height) // 2))
            ROZETLER[anahtar] = ImageTk.PhotoImage(kare)
            return ROZETLER[anahtar]
        except OSError:
            pass
    durum = AKTIF["durum"]
    ana, ikinci = saha.takim_renkleri(durum, takim) if durum else ("#555555", "#999999")
    buyuk = boyut * 4
    resim = Image.new("RGBA", (buyuk, buyuk), (0, 0, 0, 0))
    cizim = ImageDraw.Draw(resim)
    kutu = (4, 4, buyuk - 5, buyuk - 5)
    cizim.pieslice(kutu, 90, 270, fill=ana)
    cizim.pieslice(kutu, 270, 90, fill=ikinci)
    cizim.ellipse(kutu, outline="#0d0d0d", width=max(3, boyut // 5))
    if boyut >= 28:
        # Büyük rozetlerde kulübün baş harfi ortada
        try:
            yazi_tipi = ImageFont.truetype("seguisb.ttf", int(buyuk * 0.42))
        except OSError:
            yazi_tipi = ImageFont.load_default()
        harf = takim.replace("FC ", "").replace("AC ", "").replace("1. ", "")[:1]
        cizim.text((buyuk / 2, buyuk / 2), harf, fill="white", font=yazi_tipi, anchor="mm",
                   stroke_width=max(2, buyuk // 40), stroke_fill="#111111")
    ROZETLER[anahtar] = ImageTk.PhotoImage(resim.resize((boyut, boyut), Image.LANCZOS))
    return ROZETLER[anahtar]


# ------------------------------------------------------------ tablo

def sayiya_cevir(deger):
    """Sıralama için: '12.5 M€' -> 12.5, '+3' -> 3, 'Yeni' -> metin olarak kalır."""
    if isinstance(deger, (int, float)):
        return (0, deger)
    metin = str(deger).replace("M€", "").replace("B€", "").replace("%", "").strip()
    try:
        sayi = float(metin.replace(",", "."))
        if "B€" in str(deger):
            sayi /= 1000
        return (0, sayi)
    except ValueError:
        return (1, str(deger))


class Tablo(ttk.Frame):
    """Kaydırma çubuklu, başlığına tıklanınca sıralanan tablo.

    Parametreler:
        sutunlar     : gösterilecek sütun adları (satır sözlüklerinin anahtarları)
        genislikler  : {sütun: genişlik}; genişliği verilen sütunlar sola yaslanır
        rozet_sutunu : verilirse (ör. "Takım") her satırın başında o takımın rozeti görünür
        cift_tik     : bir satıra çift tıklanınca satır sözlüğüyle çağrılan fonksiyon
        secildi      : bir satır seçilince satır sözlüğüyle çağrılan fonksiyon
    """

    def __init__(self, ust, sutunlar, genislikler=None, yukseklik=15, rozet_sutunu=None, cift_tik=None,
                 secildi=None, bos_yazi="", siralanabilir=True, basliklar=None, resim=None):
        super().__init__(ust)
        genislikler = genislikler or {}
        basliklar = basliklar or {}
        self.sutunlar = list(sutunlar)
        self.rozet_sutunu = rozet_sutunu
        self.resim = resim              # satır başındaki resmi veren fonksiyon (ör. oyuncu yüzü)
        self.satirlar = {}
        self.son_satirlar = []
        self.son_ayarlar = {}
        self.siralama = None            # (sütun, ters mi)
        self.cift_tik = cift_tik
        self.secildi = secildi
        if resim is not None:
            stil = ttk.Style()
            stil.configure("Yuz.Treeview", rowheight=34)
            stil.layout("Yuz.Treeview.Item", stil.layout("Duz.Treeview.Item"))
            self.agac = ttk.Treeview(self, columns=self.sutunlar, show="tree headings", height=yukseklik,
                                     style="Yuz.Treeview")
            self.agac.column("#0", width=42, minwidth=42, stretch=False, anchor="center")
        elif rozet_sutunu is None:
            self.agac = ttk.Treeview(self, columns=self.sutunlar, show="headings", height=yukseklik)
        else:
            self.agac = ttk.Treeview(self, columns=self.sutunlar, show="tree headings", height=yukseklik,
                                     style="Duz.Treeview")
            self.agac.column("#0", width=34, minwidth=34, stretch=False, anchor="center")
        for sutun in self.sutunlar:
            komut = (lambda s=sutun: self.sirala(s)) if siralanabilir else ""
            self.agac.heading(sutun, text=basliklar.get(sutun, sutun), command=komut)
            self.agac.column(sutun, width=genislikler.get(sutun, 60), minwidth=30,
                             anchor="w" if sutun in genislikler else "center",
                             stretch=sutun in genislikler)
        self.agac.tag_configure("cift", background=CIFT_SATIR)
        self.agac.tag_configure("iyi", foreground="#5fd38d")
        self.agac.tag_configure("kotu", foreground="#ff7b72")
        self.agac.tag_configure("soluk", foreground="#7a7a7a")
        self.agac.tag_configure("benim", background="#1f3550", foreground="#ffffff")
        self.agac.tag_configure("kalin", font=(KALIN_YAZI_TIPI, 10))
        for bolge_adi, renk in BOLGE_RENKLERI.items():
            self.agac.tag_configure(bolge_adi, background=renk)
        kaydirma = ttk.Scrollbar(self, orient="vertical", command=self.agac.yview)
        self.agac.configure(yscrollcommand=kaydirma.set)
        self.agac.pack(side="left", fill="both", expand=True)
        kaydirma.pack(side="right", fill="y")
        self.bos_etiket = tk.Label(self.agac, text=bos_yazi, background=ARKA_PLAN, foreground=SOLUK_YAZI,
                                   font=(YAZI_TIPI, 10), justify="center")
        self.agac.bind("<Double-1>", self._cift_tiklandi)
        self.agac.bind("<Return>", self._cift_tiklandi)
        self.agac.bind("<<TreeviewSelect>>", self._secildi)

    def sutun_genisligi(self, sutun, genislik):
        self.agac.column(sutun, width=genislik)

    def doldur(self, satirlar, renk_sutunu=None, etiketler=None):
        """Tabloyu temizler ve sözlük listesindeki satırları ekler.
        renk_sutunu verilirse satır o sütundaki değere göre (ör. "Düşme") renklendirilir;
        etiketler verilirse her satır için ek etiket döndüren fonksiyondur (ör. menajerin takımı)."""
        self.son_satirlar = list(satirlar)
        self.son_ayarlar = {"renk_sutunu": renk_sutunu, "etiketler": etiketler}
        satirlar = list(self.son_satirlar)
        if self.siralama is not None:
            sutun, ters = self.siralama
            satirlar.sort(key=lambda s: sayiya_cevir(s.get(sutun, "")), reverse=ters)
        self.agac.delete(*self.agac.get_children())
        self.satirlar = {}
        if len(satirlar) == 0 and self.bos_etiket.cget("text"):
            self.bos_etiket.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.bos_etiket.place_forget()
        durum = AKTIF["durum"]
        for sira, satir in enumerate(satirlar):
            degerler = [satir.get(sutun, "") for sutun in self.sutunlar]
            tags = []
            if renk_sutunu is not None and satir.get(renk_sutunu, "") != "":
                tags.append(satir[renk_sutunu])
            elif sira % 2 == 1:
                tags.append("cift")
            if etiketler is not None:
                tags += list(etiketler(satir))
            ayar = {"values": degerler, "tags": tags}
            if self.resim is not None:
                ayar["image"] = self.resim(satir)
            elif self.rozet_sutunu is not None and durum and satir.get(self.rozet_sutunu, "") in durum["takimlar"]:
                ayar["image"] = rozet_resmi(satir[self.rozet_sutunu])
            iid = self.agac.insert("", "end", **ayar)
            self.satirlar[iid] = satir

    def sirala(self, sutun):
        """Başlığa tıklanınca o sütuna göre sıralar; ikinci tıklamada ters çevirir, üçüncüde eski hale döner."""
        if self.siralama is None or self.siralama[0] != sutun:
            self.siralama = (sutun, True)
        elif self.siralama[1]:
            self.siralama = (sutun, False)
        else:
            self.siralama = None
        for s in self.sutunlar:
            yazi = self.agac.heading(s, "text").rstrip(" ▲▼")
            if self.siralama and s == sutun:
                yazi += " ▼" if self.siralama[1] else " ▲"
            self.agac.heading(s, text=yazi)
        self.doldur(self.son_satirlar, **self.son_ayarlar)

    def secili(self):
        secim = self.agac.selection()
        return self.satirlar.get(secim[0]) if secim else None

    def _cift_tiklandi(self, olay):
        if olay.type == tk.EventType.ButtonPress and self.agac.identify_region(olay.x, olay.y) == "heading":
            return
        satir = self.secili()
        if satir is not None and self.cift_tik is not None:
            self.cift_tik(satir)

    def _secildi(self, olay):
        satir = self.secili()
        if satir is not None and self.secildi is not None:
            self.secildi(satir)


# ------------------------------------------------------------ kartlar ve grafikler

def kart_olustur(ust, baslik, yan=True):
    """Üstte küçük başlık, altta büyük değer olan bir özet kartı oluşturur.
    Döndürür: değeri sonradan değiştirmek için değer etiketi"""
    kart = ttk.Frame(ust, style="Kart.TFrame", padding=(14, 8))
    if yan:
        kart.pack(side="left", fill="x", expand=True, padx=(0, 8))
    ttk.Label(kart, text=baslik, style="KartBaslik.TLabel").pack(anchor="w")
    deger = ttk.Label(kart, text="-", style="KartDeger.TLabel")
    deger.pack(anchor="w")
    return deger


def grafik_olustur(ust, genislik=6, yukseklik=3):
    """Pencerenin içine yerleşen koyu zeminli bir matplotlib grafik alanı oluşturur.
    Döndürür: (figür, eksen, tuval)"""
    figur = Figure(figsize=(genislik, yukseklik), dpi=100, facecolor=ARKA_PLAN)
    eksen = figur.add_subplot(111)
    tuval = FigureCanvasTkAgg(figur, master=ust)
    tuval.get_tk_widget().configure(background=ARKA_PLAN, highlightthickness=0)
    tuval.get_tk_widget().pack(fill="both", expand=True)
    return figur, eksen, tuval


def grafigi_koyu_yap(eksen):
    """Grafiği koyu temaya uydurur: zemin, yazı ve çizgi renkleri."""
    eksen.set_facecolor(ARKA_PLAN)
    eksen.spines["top"].set_visible(False)
    eksen.spines["right"].set_visible(False)
    eksen.spines["left"].set_color(CIZGI_RENGI)
    eksen.spines["bottom"].set_color(CIZGI_RENGI)
    eksen.tick_params(colors=SOLUK_YAZI, labelsize=9)
    eksen.xaxis.label.set_color(SOLUK_YAZI)
    eksen.yaxis.label.set_color(SOLUK_YAZI)
    eksen.grid(axis="y", color=CIZGI_RENGI, linewidth=0.8)
    eksen.set_axisbelow(True)


class KaydirilabilirCerceve(ttk.Frame):
    """İçeriği pencereye sığmayınca dikey kaydırılabilen çerçeve. İçerik .ic çerçevesine konur."""

    def __init__(self, ust, zemin=ARKA_PLAN):
        super().__init__(ust)
        self.tuval = tk.Canvas(self, background=zemin, highlightthickness=0, borderwidth=0)
        self.kaydirma = ttk.Scrollbar(self, orient="vertical", command=self.tuval.yview)
        self.ic = tk.Frame(self.tuval, background=zemin)
        self.pencere_no = self.tuval.create_window((0, 0), window=self.ic, anchor="nw")
        self.tuval.configure(yscrollcommand=self.kaydirma.set)
        self.tuval.pack(side="left", fill="both", expand=True)
        self.kaydirma.pack(side="right", fill="y")
        self.ic.bind("<Configure>", lambda olay: self.tuval.configure(scrollregion=self.tuval.bbox("all")))
        self.tuval.bind("<Configure>", lambda olay: self.tuval.itemconfigure(self.pencere_no, width=olay.width))
        self.tuval.bind("<Enter>", lambda olay: self.tuval.bind_all("<MouseWheel>", self._tekerlek))
        self.tuval.bind("<Leave>", lambda olay: self.tuval.unbind_all("<MouseWheel>"))

    def _tekerlek(self, olay):
        if self.ic.winfo_height() > self.tuval.winfo_height():
            self.tuval.yview_scroll(int(-olay.delta / 120), "units")

    def basa_don(self):
        self.tuval.yview_moveto(0)


# ------------------------------------------------------------ arama önerileri

def oneri_listesi_bagla(giris, oneri_bul, secildi, enter_basildi=None, en_fazla=8):
    """Bir yazı kutusuna 'yazdıkça öneri gösterme' özelliği ekler.
    Kullanıcı her harf yazdığında kutunun altında bir öneri listesi açılır;
    öneri ok tuşları + Enter ile ya da tıklanarak seçilir.

    Parametreler:
        giris         : yazı kutusu (Entry ya da Combobox)
        oneri_bul     : yazılan metni alıp [(gösterilecek yazı, değer), ...] döndüren fonksiyon
        secildi       : bir öneri seçilince değeriyle çağrılan fonksiyon
        enter_basildi : öneri yokken Enter'a basılınca çağrılan fonksiyon (isteğe bağlı)
    """
    ana_pencere = giris.winfo_toplevel()
    liste = tk.Listbox(ana_pencere, activestyle="none", background=KART_RENGI, foreground=YAZI,
                       selectbackground="#2f5f8f", selectforeground="white", relief="flat",
                       borderwidth=0, highlightthickness=1, highlightbackground=VURGU,
                       highlightcolor=VURGU, font=(YAZI_TIPI, 10))
    degerler = []

    def gizle(olay=None):
        liste.place_forget()

    def sec(sira):
        if 0 <= sira < len(degerler):
            deger = degerler[sira]
            gizle()
            giris.focus_set()
            secildi(deger)

    def yazildi(olay):
        if olay.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        oneriler = oneri_bul(giris.get())
        liste.delete(0, "end")
        degerler.clear()
        if len(oneriler) == 0:
            gizle()
            return
        for yazi, deger in oneriler[:en_fazla]:
            liste.insert("end", "  " + yazi)
            degerler.append(deger)
        liste.configure(height=len(degerler))
        genislik = max(giris.winfo_width(), 320)
        x = giris.winfo_rootx() - ana_pencere.winfo_rootx()
        y = giris.winfo_rooty() - ana_pencere.winfo_rooty() + giris.winfo_height() + 2
        x = min(x, ana_pencere.winfo_width() - genislik - 4)
        liste.place(x=x, y=y, width=genislik)
        liste.lift()

    def asagi_ok(olay):
        if liste.winfo_ismapped() and len(degerler) > 0:
            liste.focus_set()
            liste.selection_clear(0, "end")
            liste.selection_set(0)
            liste.activate(0)
            return "break"
        return None

    def kutuda_enter(olay):
        if liste.winfo_ismapped() and len(degerler) > 0:
            sec(0)
        elif enter_basildi is not None:
            enter_basildi()

    def listede_enter(olay):
        secili = liste.curselection()
        if len(secili) > 0:
            sec(secili[0])

    def listede_escape(olay):
        gizle()
        giris.focus_set()

    def odak_gitti(olay):
        def kontrol_et():
            if ana_pencere.focus_get() is not liste:
                gizle()
        giris.after(200, kontrol_et)

    def baska_yere_tiklandi(olay):
        if olay.widget is not liste and olay.widget is not giris:
            gizle()

    ana_pencere.bind("<Button-1>", baska_yere_tiklandi, add="+")
    giris.bind("<KeyRelease>", yazildi)
    giris.bind("<Down>", asagi_ok)
    giris.bind("<Return>", kutuda_enter)
    giris.bind("<Escape>", gizle)
    giris.bind("<FocusOut>", odak_gitti)
    liste.bind("<ButtonRelease-1>", lambda olay: sec(liste.nearest(olay.y)))
    liste.bind("<Return>", listede_enter)
    liste.bind("<Escape>", listede_escape)
    liste.bind("<FocusOut>", odak_gitti)
