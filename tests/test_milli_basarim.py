"""Milli takımlar, turnuvalar ve başarımlar testleri."""

import os
import random
import unittest

from oyun import basarimlar, milli, sezon

VERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "veri")


class MilliTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random.seed(6)
        cls.durum = sezon.yeni_oyun(VERI)

    def test_kadrolar_uyruga_gore(self):
        bilgi = milli.milli_bilgisi(self.durum)
        self.assertIn("Türkiye", bilgi["kadrolar"])
        for ulke, kadro in bilgi["kadrolar"].items():
            self.assertLessEqual(len(kadro), 23)
            for oyuncu_id in kadro:
                self.assertEqual(self.durum["oyuncular"][oyuncu_id]["uyruk"], ulke)
            self.assertGreaterEqual(sum(1 for i in kadro if self.durum["oyuncular"][i]["mevki"] == "KL"), 2)

    def test_takvimde_milli_aralar_var(self):
        milli_gunleri = [g for g in self.durum["takvim"] if g["tur"] == "milli"]
        self.assertEqual(len(milli_gunleri), 4)
        tarihler = [g["tarih"] for g in self.durum["takvim"]]
        self.assertEqual(tarihler, sorted(tarihler))

    def test_turnuva_yapisi(self):
        for tur, takim_sayisi in (("dk", 32), ("avrupa", 24)):
            kayit = milli.turnuva_oyna(self.durum, tur)
            katilan = {u for g in kayit["gruplar"].values() for u in g["tablo"]}
            self.assertEqual(len(katilan), min(takim_sayisi, len(katilan)))
            if tur == "avrupa":
                self.assertTrue(katilan <= milli.AVRUPA)
            self.assertEqual(len(kayit["eleme"]["Son 16"]), 8)
            self.assertEqual(len(kayit["eleme"]["Final"]), 1)
            self.assertIn(kayit["sampiyon"], katilan)
            self.assertEqual(milli.ulke_yolculugu(kayit, kayit["sampiyon"]), "Şampiyon")

    def test_turnuva_yillari(self):
        self.assertEqual(milli.turnuva_yili(2027), "avrupa")     # 2028 yazı
        self.assertEqual(milli.turnuva_yili(2029), "dk")         # 2030 yazı
        self.assertIsNone(milli.turnuva_yili(2026))

    def test_elo_kazanana_puan_verir(self):
        bilgi = {"elo": {"A": 1500, "B": 1500}}
        milli.elo_guncelle(bilgi, "A", "B", 2, 0)
        self.assertGreater(bilgi["elo"]["A"], 1500)
        self.assertLess(bilgi["elo"]["B"], 1500)


class BasarimTesti(unittest.TestCase):
    def test_basarimlar_acilir_ve_tekrar_acilmaz(self):
        random.seed(9)
        durum = sezon.yeni_oyun(VERI, "Test", "Galatasaray")
        while durum["asama"] == "sezon" and len(basarimlar.maclar(durum)) < 15:
            if durum["menajer"]["takim"] is None:
                break
            sezon.gunu_oyna(durum)
        self.assertGreaterEqual(len(basarimlar.maclar(durum)), 1)
        self.assertIn("ilk_galibiyet", durum.get("basarimlar", {}))
        haber_sayisi = len(durum["haberler"])
        self.assertEqual(basarimlar.kontrol_et(durum), [])
        self.assertEqual(len(durum["haberler"]), haber_sayisi)
        rekorlar = dict(basarimlar.menajer_rekorlari(durum))
        self.assertIn("En uzun yenilmezlik serisi", rekorlar)

    def test_seri_hesabi(self):
        liste = [{"sonuc": s} for s in "GGBMGGGBM"]
        self.assertEqual(basarimlar.en_uzun_seri(liste, lambda m: m["sonuc"] != "M"), 4)
        self.assertEqual(basarimlar.en_uzun_seri(liste, lambda m: m["sonuc"] == "G"), 3)


if __name__ == "__main__":
    unittest.main()
