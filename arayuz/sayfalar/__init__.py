"""Ana penceredeki sayfalar. Her sayfa Sayfa sınıfından türer:
kur() bir kez ekranı oluşturur, yenile() oyunun güncel durumunu ekrana yazar."""

from tkinter import ttk


class Sayfa(ttk.Frame):
    """Bütün sayfaların ortak atası."""
    baslik = ""

    def __init__(self, ust, uyg):
        super().__init__(ust, padding=(22, 16, 22, 12))
        self.uyg = uyg
        self.kur()

    @property
    def durum(self):
        return self.uyg.durum

    @property
    def benim(self):
        """Menajerin kulübü (izleyici modunda ya da kovulduysa None)."""
        menajer = self.durum.get("menajer")
        return menajer.get("takim") if menajer else None

    def kur(self):
        pass

    def yenile(self):
        pass

    def goster(self, **ayarlar):
        """Sayfa açılırken çağrılır. ayarlar: başka sayfadan gelen istek (ör. takim="Ajax")"""
        self.yenile()
