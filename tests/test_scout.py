"""Scout ağı, bilinmeyen değerler ve altyapı adayları testleri."""

import os
import random
import unittest

from oyun import scout, sezon

VERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "veri")


class ScoutTesti(unittest.TestCase):
    def setUp(self):
        random.seed(12)
        self.durum = sezon.yeni_oyun(VERI, "Test", "Trabzonspor")

    def test_kendi_oyuncusu_kesin_digerleri_aralik(self):
        d = self.durum
        benim = d["oyuncular"][d["kadrolar"]["Trabzonspor"][0]]
        self.assertTrue(scout.bilinen(d, benim)["kesin"])
        yabanci = next(o for o in d["oyuncular"].values() if o["takim"] != "Trabzonspor" and o["guc"] < 80)
        b = scout.bilinen(d, yabanci)
        self.assertIn("-", b["guc"])
        alt, ust = map(int, b["guc"].split("-"))
        self.assertTrue(alt <= yabanci["guc"] <= ust)
        self.assertEqual(b["pot"], "?")
        self.assertEqual(b, scout.bilinen(d, yabanci))          # her seferinde aynı aralık

    def test_gorev_rapor_getirir(self):
        d = self.durum
        basarili, mesaj = scout.gorev_ver(d, "ENG", "FV", 23, 50)
        self.assertTrue(basarili, mesaj)
        for gun in range(scout.RAPOR_ARALIGI + 1):
            sezon.gunu_oyna(d)
        raporlar = d["scout"]["raporlar"]
        self.assertTrue(raporlar)
        for oyuncu_id in raporlar:
            o = d["oyuncular"][oyuncu_id]
            self.assertEqual(o["mevki"], "FV")
            self.assertLessEqual(o["yas"], 23 + 1)
            self.assertEqual(d["takimlar"][o["takim"]]["lig"], "ENG")
            self.assertNotEqual(scout.bilinen(d, o)["pot"], "?")

    def test_gorev_siniri_ve_tek_oyuncu_izleme(self):
        d = self.durum
        for i in range(d["scout"]["seviye"]):
            self.assertTrue(scout.gorev_ver(d, None)[0])
        self.assertFalse(scout.gorev_ver(d, None)[0])
        hedef = next(o for o in d["oyuncular"].values() if o["takim"] == "Fenerbahçe")
        self.assertTrue(scout.oyuncu_izle(d, hedef["id"])[0])
        sezon.gunu_oyna(d)
        sezon.gunu_oyna(d)
        self.assertIn(hedef["id"], d["scout"]["raporlar"])

    def test_seviye_yukseltme_butceden_duser(self):
        d = self.durum
        butce = d["takimlar"]["Trabzonspor"]["butce"]
        basarili, mesaj = scout.seviye_yukselt(d, "altyapi")
        self.assertTrue(basarili, mesaj)
        self.assertLess(d["takimlar"]["Trabzonspor"]["butce"], butce)

    def test_altyapi_adaylari(self):
        d = self.durum
        adaylar = d["altyapi_adaylari"]
        self.assertGreaterEqual(len(adaylar), 3)
        kadro = len(d["kadrolar"]["Trabzonspor"])
        basarili, mesaj = scout.adayi_al(d, adaylar[0]["id"])
        self.assertTrue(basarili, mesaj)
        self.assertEqual(len(d["kadrolar"]["Trabzonspor"]), kadro + 1)
        yeni = d["oyuncular"][d["kadrolar"]["Trabzonspor"][-1]]
        self.assertTrue(yeni["altyapi"])
        self.assertIn("sozlesme", yeni)

    def test_iyi_tesis_daha_yetenekli_genc(self):
        from oyun.oyuncu import altyapi_oyuncusu_uret
        random.seed(3)
        kotu = [altyapi_oyuncusu_uret("X", "OS", 75, set(), set(), tesis=1)["potansiyel"] for i in range(300)]
        random.seed(3)
        iyi = [altyapi_oyuncusu_uret("X", "OS", 75, set(), set(), tesis=5)["potansiyel"] for i in range(300)]
        self.assertGreater(sum(iyi) / 300, sum(kotu) / 300 + 3)


if __name__ == "__main__":
    unittest.main()
