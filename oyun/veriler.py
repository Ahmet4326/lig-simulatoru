# =============================================================================
# oyun/veriler.py
# Oyunun sabit kuralları: mevkiler, dizilişler, puanlar, kadro sınırları,
# takvim adları. Lig ve takım listeleri ligler_veri.py, isim havuzları
# isimler.py dosyasındadır.
# =============================================================================

BASLANGIC_SEZONU = 2026            # 2026-27 sezonu
KAYIT_SURUMU = 2                   # kayıt dosyası biçimi; eski sürüm kayıtları açılmaz

# Mevkiler: Kaleci, Defans, Orta Saha, Forvet
MEVKILER = ("KL", "DF", "OS", "FV")
MEVKI_ADLARI = {"KL": "Kaleci", "DF": "Defans", "OS": "Orta Saha", "FV": "Forvet"}

# Her takımın kadrosunda her mevkiden en az kaç oyuncu olmalı.
# Eksik olursa program kendisi oyuncu üretip tamamlar.
KADRO_EN_AZ = {"KL": 2, "DF": 6, "OS": 6, "FV": 3}
# Kadrosu otomatik üretilen takımlarda her mevkideki oyuncu sayısı (toplam 23)
KADRO_HEDEF = {"KL": 3, "DF": 8, "OS": 8, "FV": 4}
KADRO_EN_FAZLA = 30                # bir kulübün kadrosunda en fazla kaç oyuncu olabilir

# Dizilişler: (defans, orta saha, forvet)
DIZILIS_YAZILARI = {"4-4-2": (4, 4, 2), "4-3-3": (4, 3, 3), "4-5-1": (4, 5, 1),
                    "3-5-2": (3, 5, 2), "5-3-2": (5, 3, 2), "3-4-3": (3, 4, 3)}
DIZILISLER = tuple(DIZILIS_YAZILARI.values())

# Oyun anlayışı: (kendi gol olasılığı çarpanı, rakibin gol olasılığı çarpanı)
MENTALITELER = {"Defansif": (0.82, 0.85), "Dengeli": (1.0, 1.0), "Hücum": (1.18, 1.15)}

PUAN_GALIBIYET = 3
PUAN_BERABERLIK = 1

# Altyapıdan gelen oyunculara gerçekteki gibi 40-99 arası boş bir forma numarası verilir
ALTYAPI_NUMARALARI = (40, 99)

# Reyting sınırları
EN_DUSUK_REYTING = 40
EN_YUKSEK_REYTING = 95

VARSAYILAN_RENKLER = ("#6b6b6b", "#bbbbbb")

# Veri dosyaları (veri/ klasöründe)
KADRO_DOSYASI = "kadrolar.csv"
HOCA_DOSYASI = "teknik_direktorler.csv"

# Tarih yazıları
AY_ADLARI = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
             "Eylül", "Ekim", "Kasım", "Aralık")
GUN_ADLARI = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")

# Kariyer modu
MENAJER_BASLANGIC_REYTINGI = 68
BASLANGIC_GUVENI = 60              # yönetimin menajere güveni (0-100)
KOVULMA_GUVENI = 12                # güven bu değerin altına inerse menajer kovulur
