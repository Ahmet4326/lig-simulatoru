# =============================================================================
# arayuz/yollar.py
# Dosya yolları. Program .exe olarak çalışırken dosyalar geçici bir klasöre
# açılır (sys._MEIPASS); veri klasörünü doğru yerde bulmak için buna bakıyorum.
# Kayıtlar kullanıcının Belgeler klasöründe tutulur.
# =============================================================================

import os
import sys

if getattr(sys, "frozen", False):
    PROGRAM_KLASORU = sys._MEIPASS
else:
    PROGRAM_KLASORU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VERI_KLASORU = os.path.join(PROGRAM_KLASORU, "veri")
LOGO_KLASORU = os.path.join(VERI_KLASORU, "logolar")
LOGO_PNG = os.path.join(VERI_KLASORU, "logo.png")
LOGO_ICO = os.path.join(VERI_KLASORU, "logo.ico")

KAYIT_KLASORU = os.path.join(os.path.expanduser("~"), "Documents", "Lig Simülatörü")
OTOMATIK_KAYIT = os.path.join(KAYIT_KLASORU, "otomatik_kayit.json")


def kayit_klasorunu_hazirla():
    """Kayıt klasörü yoksa oluşturur. Döndürür: klasörün yolu (oluşturulamazsa program klasörü)"""
    try:
        os.makedirs(KAYIT_KLASORU, exist_ok=True)
        return KAYIT_KLASORU
    except OSError:
        return PROGRAM_KLASORU
