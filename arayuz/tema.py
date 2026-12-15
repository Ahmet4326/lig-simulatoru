# =============================================================================
# arayuz/tema.py
# Renkler, yazı tipleri ve ttk stilleri (koyu tema). Bütün ekranlar renkleri
# buradan alır; bir rengi değiştirmek için sadece bu dosyayı düzenlemek yeterli.
# =============================================================================

from tkinter import ttk

import sv_ttk

YAZI_TIPI = "Segoe UI"
KALIN_YAZI_TIPI = "Segoe UI Semibold"
SIMGE_YAZI_TIPI = "Segoe MDL2 Assets"      # Windows 10/11 simge yazı tipi

ARKA_PLAN = "#1c1c1c"       # pencerenin zemini (sv_ttk koyu temasıyla aynı)
YAN_PANEL = "#151515"       # soldaki menü
UST_CUBUK = "#202020"
KART_RENGI = "#262626"      # özet kartları ve yazı alanları
KART_ACIK = "#2f2f2f"
CIZGI_RENGI = "#333333"     # grafik kılavuz çizgileri ve ayraçlar
YAZI = "#ececec"
SOLUK_YAZI = "#9a9a9a"
COK_SOLUK = "#6a6a6a"
VURGU = "#57c8ff"           # temanın mavi vurgu rengi
VURGU_KOYU = "#1f4f6e"
HATA_RENGI = "#ff7b72"
BASARI_RENGI = "#3fb36b"
UYARI_RENGI = "#f0b44c"
CIFT_SATIR = "#222222"      # tablolarda bir açık bir koyu satır
ALTIN = "#d4af37"
MADALYA_RENKLERI = ("#d4af37", "#b8bfc6", "#cd7f32")     # altın, gümüş, bronz

# Puan tablolarında bölgelerin arka plan renkleri (koyu temaya uygun, göz yormayan tonlar)
BOLGE_RENKLERI = {"Şampiyon": "#1d3b28", "SL": "#1c2f45", "AL": "#3b2a17", "KL": "#173a36",
                  "Düşme": "#3d1f22", "Son16": "#1c2f45", "Playoff": "#2b2b38", "Elenme": "#2a1d1f"}
# Renk açıklamasındaki küçük kutucukların (daha belirgin) renkleri
BOLGE_ISARET_RENKLERI = {"Şampiyon": "#3fb36b", "SL": "#4b8fe0", "AL": "#e8772e", "KL": "#2fa86a",
                         "Düşme": "#d9534f", "Son16": "#4b8fe0", "Playoff": "#8a8fb0", "Elenme": "#7a4a4e"}
SONUC_RENKLERI = {"G": "#2e9e5b", "B": "#5a5a5a", "M": "#c9423f"}
GRAFIK_RENKLERI = ("#3987e5", "#e0703a", "#22b383")

# Haber türlerinin renkleri (gelen kutusunda sol şerit)
HABER_RENKLERI = {"genel": "#6a6a6a", "mac": "#57c8ff", "transfer": "#e8a33d", "yonetim": "#d9534f",
                  "kupa": "#4b8fe0", "odul": "#d4af37"}
HABER_TURLERI = {"genel": "Genel", "mac": "Maç", "transfer": "Transfer", "yonetim": "Yönetim", "kupa": "Avrupa",
                 "odul": "Ödül"}


def stilleri_ayarla(pencere):
    """Koyu temayı açar ve yazı tiplerini, satır yüksekliklerini ayarlar."""
    sv_ttk.set_theme("dark")
    stil = ttk.Style()
    # Temanın genel zemin ve yazı rengi (Tk 9'da tema bunu kendisi ayarlamıyor)
    stil.configure(".", background=ARKA_PLAN, foreground=YAZI)
    stil.configure("TFrame", background=ARKA_PLAN)
    stil.configure("TLabel", background=ARKA_PLAN, foreground=YAZI)
    pencere.configure(background=ARKA_PLAN)
    # Açılır listelerin (Combobox) içi de koyu olsun
    pencere.option_add("*TCombobox*Listbox.background", KART_RENGI)
    pencere.option_add("*TCombobox*Listbox.foreground", YAZI)
    pencere.option_add("*TCombobox*Listbox.selectBackground", "#2f60d8")
    pencere.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

    stil.configure("Treeview", rowheight=28, font=(YAZI_TIPI, 10))
    stil.configure("Treeview.Heading", font=(KALIN_YAZI_TIPI, 9), foreground=SOLUK_YAZI)
    stil.configure("TNotebook.Tab", padding=(12, 7), font=(YAZI_TIPI, 10))
    # Sekme başlıkları görünmeyen defter: sayfalar soldaki menüden değiştirilir
    stil.layout("Gizli.TNotebook.Tab", [])
    stil.configure("Gizli.TNotebook", borderwidth=0, background=ARKA_PLAN)
    # Bölüm başlıkları hep açık, satırların başında açma oku olmasın
    stil.layout("Duz.Treeview.Item", [("Treeitem.padding", {"sticky": "nswe", "children": [
        ("Treeitem.image", {"side": "left", "sticky": ""}), ("Treeitem.text", {"sticky": "nswe"})]})])
    stil.configure("TButton", font=(YAZI_TIPI, 10))
    # Mavi (vurgulu) düğmelerde beyaz yazı zor okunuyordu, koyu yazı kullanıyorum
    stil.configure("Accent.TButton", font=(KALIN_YAZI_TIPI, 10))
    stil.map("Accent.TButton", foreground=[("disabled", "#5a5a5a"), ("!disabled", "#0b1a2a")])
    stil.configure("Buyuk.Accent.TButton", font=(KALIN_YAZI_TIPI, 11), padding=(18, 8))
    stil.configure("Baslik.TLabel", font=(KALIN_YAZI_TIPI, 18), foreground=YAZI)
    stil.configure("AltBaslik.TLabel", font=(KALIN_YAZI_TIPI, 11), foreground=YAZI)
    stil.configure("Bolum.TLabel", font=(KALIN_YAZI_TIPI, 8), foreground="#7a7a7a")
    stil.configure("Soluk.TLabel", foreground=SOLUK_YAZI)
    stil.configure("Bilgi.TLabel", font=(KALIN_YAZI_TIPI, 11))
    stil.configure("Hata.TLabel", foreground=HATA_RENGI)
    # Özet kartları: zemini biraz daha açık kutucuklar
    stil.configure("Kart.TFrame", background=KART_RENGI)
    stil.configure("KartBaslik.TLabel", background=KART_RENGI, foreground=SOLUK_YAZI, font=(YAZI_TIPI, 9))
    stil.configure("KartDeger.TLabel", background=KART_RENGI, foreground=YAZI, font=(KALIN_YAZI_TIPI, 15))
    stil.configure("Kart.TCheckbutton", background=UST_CUBUK)
    stil.configure("TCheckbutton", font=(YAZI_TIPI, 10))
    stil.configure("Ust.TFrame", background=UST_CUBUK)
    stil.configure("Ust.TLabel", background=UST_CUBUK)
    stil.configure("Ust.TCheckbutton", background=UST_CUBUK)


def baslik_cubugunu_koyu_yap(bir_pencere):
    """Windows 10/11'de pencerenin üstündeki başlık çubuğunu da koyu yapar.
    (Windows değilse ya da desteklenmiyorsa hiçbir şey yapmaz.)"""
    try:
        import ctypes
        bir_pencere.update()
        pencere_kimligi = ctypes.windll.user32.GetParent(bir_pencere.winfo_id())
        koyu_mod = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(pencere_kimligi, 20, ctypes.byref(koyu_mod),
                                                   ctypes.sizeof(koyu_mod))
    except (ImportError, AttributeError, OSError):
        pass


def reyting_rengi(reyting):
    """Reyting rozetinin rengi: çok iyi yeşil, iyi mavi, orta sarı, düşük gri."""
    if reyting >= 85:
        return "#1f8f4e"
    if reyting >= 78:
        return "#2e9e5b"
    if reyting >= 70:
        return "#3a7bd5"
    if reyting >= 60:
        return "#b8902a"
    return "#6b6b6b"
