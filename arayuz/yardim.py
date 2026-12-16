# =============================================================================
# arayuz/yardim.py
# "Nasıl oynanır?" rehberi (kariyer başında kendiliğinden açılır, Oyun menüsünden
# tekrar açılabilir) ve fare üzerine gelince açıklama gösteren ipuçları.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from arayuz.tema import KART_RENGI, SOLUK_YAZI, VURGU, ALTIN, KALIN_YAZI_TIPI, YAZI_TIPI

ADIMLAR = (
    ("1. Kulübünüzü tanıyın",
     "Ana Sayfa'da yönetimin sezon hedefini, güvenini ve sıradaki maçları görürsünüz. 'Yapılacaklar' listesi "
     "sizi bekleyen işleri gösterir; bir maddeye tıklayınca ilgili sayfa açılır."),
    ("2. Kadronuzu ve taktiğinizi kurun",
     "Kadro sayfasında oyuncularınızın yüzlerini, formunu, maaşını ve sözleşmesini görürsünüz; bir oyuncuya çift "
     "tıklayınca özellikleri (1-20) açılır. Taktik sayfasında oyuncuları sahada sürükleyin, dizilişi ve "
     "takım talimatlarını (pres, tempo, genişlik...) seçin. Oyuncuyu kendi mevkisi dışında oynatırsanız takım "
     "güç kaybeder."),
    ("3. Zamanı ilerletin",
     "Üstteki 'Devam' bir gün ilerletir (kısayol: Boşluk tuşu). 'Sonraki maçım' sizi doğrudan maç gününe götürür. "
     "'Ayı oyna' ve 'Sezonu bitir' hızlı simülasyon yapar."),
    ("4. Maçı yönetin",
     "Maç gününde önce maç öncesi ekranı açılır: rakibi inceleyin, taktiğinizi seçin ve 'Maça çık'a basın. "
     "Maç 3D olarak oynanır; sahnenin sağ üstündeki düğmelerden kamerayı (Otomatik, Geniş, Yakın, Taktik) seçebilirsiniz. "
     "Sağdaki panelden oyuncu değiştirebilir (5 hak), oyun anlayışını değiştirebilirsiniz. "
     "Devre arasında, sakatlıkta ve kırmızı kartta maç kendiliğinden durur."),
    ("5. Transfer ve sözleşmeler",
     "Transfer dönemleri Ağustos, Ocak ve sezon arasıdır. Transfer sayfasında oyuncu arayıp teklif yapın, serbest "
     "oyuncuları bonservissiz imzalayın. Maaş bütçenizi aşamazsınız. Sözleşmesi biten oyuncuları Kadro sayfasından "
     "uzatmazsanız sezon sonunda ayrılırlar. Teklifte ödemeyi taksitlendirebilir, sonraki satıştan pay verebilir, "
     "maaş ve süreyi belirleyebilirsiniz. 'Kirala' ile oyuncu kiralayın (maaş payı, ücret, satın alma opsiyonu); "
     "kendi oyuncularınızı 'Oyuncu sat' sekmesinden kiralık gönderin."),
    ("6. Sezonu tamamlayın",
     "Lig, Avrupa kupaları ve ulusal kupada başarı yönetimin güvenini artırır. Hedefin çok gerisinde kalırsanız "
     "kovulursunuz; başarılı olursanız büyük kulüplerden teklif gelir. Sezon bitince 'Yeni sezona geç' düğmesine basın."),
)


def rehberi_ac(ana):
    pencere = tk.Toplevel(ana)
    pencere.title("Nasıl oynanır?")
    pencere.geometry("760x700")
    pencere.configure(background="#1c1c1c")
    pencere.transient(ana)
    from arayuz.tema import baslik_cubugunu_koyu_yap
    baslik_cubugunu_koyu_yap(pencere)
    zemin = tk.Frame(pencere, background="#1c1c1c")
    zemin.pack(fill="both", expand=True, padx=20, pady=16)
    tk.Label(zemin, text="Nasıl oynanır?", background="#1c1c1c", foreground="white",
             font=(KALIN_YAZI_TIPI, 18)).pack(anchor="w")
    tk.Label(zemin, text="Bu rehberi Oyun menüsünden istediğiniz zaman tekrar açabilirsiniz.", background="#1c1c1c",
             foreground=SOLUK_YAZI, font=(YAZI_TIPI, 9)).pack(anchor="w", pady=(0, 10))
    for baslik, metin in ADIMLAR:
        kart = tk.Frame(zemin, background=KART_RENGI)
        kart.pack(fill="x", pady=4)
        tk.Frame(kart, background=VURGU, width=4).pack(side="left", fill="y")
        ic = tk.Frame(kart, background=KART_RENGI)
        ic.pack(side="left", fill="x", expand=True, padx=14, pady=8)
        tk.Label(ic, text=baslik, background=KART_RENGI, foreground=ALTIN, font=(KALIN_YAZI_TIPI, 11)).pack(anchor="w")
        tk.Label(ic, text=metin, background=KART_RENGI, foreground="#dddddd", font=(YAZI_TIPI, 10), wraplength=660,
                 justify="left").pack(anchor="w")
    ttk.Button(zemin, text="Anladım, başlayalım", style="Accent.TButton", command=pencere.destroy).pack(
        anchor="e", pady=(10, 0))
    pencere.bind("<Escape>", lambda olay: pencere.destroy())
    return pencere


class Ipucu:
    """Fare bir öğenin üzerinde yarım saniye durunca küçük bir açıklama kutusu gösterir."""

    def __init__(self, oge, metin):
        self.oge, self.metin = oge, metin
        self.kutu = None
        self.zamanlayici = None
        oge.bind("<Enter>", self.bekle, add="+")
        oge.bind("<Leave>", self.gizle, add="+")
        oge.bind("<ButtonPress>", self.gizle, add="+")

    def bekle(self, olay=None):
        self.zamanlayici = self.oge.after(500, self.goster)

    def goster(self):
        if self.kutu is not None:
            return
        x = self.oge.winfo_rootx() + 10
        y = self.oge.winfo_rooty() + self.oge.winfo_height() + 6
        self.kutu = tk.Toplevel(self.oge)
        self.kutu.wm_overrideredirect(True)
        self.kutu.attributes("-topmost", True)
        tk.Label(self.kutu, text=self.metin, background="#2b2f36", foreground="#eeeeee", font=(YAZI_TIPI, 9),
                 justify="left", wraplength=320, padx=10, pady=6, relief="flat", borderwidth=1).pack()
        self.kutu.update_idletasks()
        sag_sinir = self.oge.winfo_screenwidth() - self.kutu.winfo_width() - 8
        self.kutu.wm_geometry(f"+{min(x, sag_sinir)}+{y}")

    def gizle(self, olay=None):
        if self.zamanlayici is not None:
            self.oge.after_cancel(self.zamanlayici)
            self.zamanlayici = None
        if self.kutu is not None:
            self.kutu.destroy()
            self.kutu = None
