# =============================================================================
# oyun/finans.py
# Kulüplerin transfer bütçeleri. Bütçeler milyon € cinsindendir.
# Menajerin kulübünün gelir/gider hareketleri ekranda gösterilmek üzere kaydedilir.
# =============================================================================

import math


def baslangic_butcesi(guc):
    """Kulübün sezon başındaki transfer bütçesi: güçlü kulübün parası çok olur.
    Örnek: 70 güç ~6.6 M€, 80 ~22 M€, 90 ~73 M€."""
    return round(2 * math.exp((guc - 60) * 0.12), 1)


def para_ekle(durum, takim, miktar, aciklama, tarih=None):
    """Kulübün bütçesine para ekler (miktar eksiyse harcama).
    Menajerin kulübüyse hareketi finans kaydına yazar."""
    bilgi = durum["takimlar"].get(takim)
    if bilgi is None:
        return
    bilgi["butce"] = round(bilgi["butce"] + miktar, 2)
    menajer = durum.get("menajer")
    if menajer is not None and menajer.get("takim") == takim and miktar != 0:
        durum.setdefault("finans", []).append({"tarih": tarih or durum.get("bugun", ""), "aciklama": aciklama,
                                                "miktar": round(miktar, 2)})


def lig_odulu(sira, takim_sayisi, guc):
    """Sezon sonunda ligdeki sıraya göre verilen yayın ve başarı geliri (milyon €).
    Büyük liglerin (güçlü kulüplerin) yayın geliri de büyüktür."""
    temel = 0.25 * math.exp((guc - 60) * 0.09)
    return round(temel * (1.6 - 0.9 * (sira - 1) / max(1, takim_sayisi - 1)) * 6, 1)
