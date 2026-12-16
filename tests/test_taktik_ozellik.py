"""Taktik talimatları, yerleşim ve oyuncu özellikleri testleri."""

import os
import random
import unittest

from oyun import sezon
from oyun.mac_motoru import mac_oyna
from oyun.ozellikler import ozellikler, one_cikanlar
from oyun.taktik import (taktik_etkisi, varsayilan_konumlar, yerlesim, bolge, mevki_disi_oyuncular,
                         yerlesim_cezasi, VARSAYILAN_TALIMATLAR)

VERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "veri")


class TaktikTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random.seed(4)
        cls.durum = sezon.yeni_oyun(VERI, "Test", "Fenerbahçe")

    def test_varsayilan_talimatlar_etkisizdir(self):
        etki = taktik_etkisi(self.durum, "Fenerbahçe")
        self.assertEqual((etki["kendi"], etki["rakip"], etki["kart"], etki["topla"]), (1.0, 1.0, 1.0, 0))

    def test_talimatlar_sadece_menajerin_takimini_etkiler(self):
        self.durum["taktik"]["talimatlar"] = dict(VARSAYILAN_TALIMATLAR, pres="Yüksek", tempo="Hızlı")
        etki = taktik_etkisi(self.durum, "Fenerbahçe")
        self.assertGreater(etki["kart"], 1.0)
        self.assertGreater(etki["kendi"], 1.0)
        self.assertEqual(taktik_etkisi(self.durum, "Galatasaray")["kart"], 1.0)
        self.durum["taktik"]["talimatlar"] = dict(VARSAYILAN_TALIMATLAR)

    def test_hizli_tempo_daha_cok_gol_getirir(self):
        def ortalama(tempo):
            random.seed(1)
            self.durum["taktik"]["talimatlar"] = dict(VARSAYILAN_TALIMATLAR, tempo=tempo)
            goller = [sum((s := mac_oyna(self.durum, "Fenerbahçe", "Konyaspor"))[k] for k in ("ev_gol", "dep_gol"))
                      for i in range(400)]
            return sum(goller) / len(goller)
        yavas, hizli = ortalama("Yavaş"), ortalama("Hızlı")
        self.durum["taktik"]["talimatlar"] = dict(VARSAYILAN_TALIMATLAR)
        self.assertLess(yavas, hizli)

    def test_yerlesim_ve_mevki_disi_ceza(self):
        self.assertEqual(len(varsayilan_konumlar((4, 3, 3))), 11)
        kadro = [self.durum["oyuncular"][i] for i in self.durum["kadrolar"]["Fenerbahçe"]]
        kaleci = next(o for o in kadro if o["mevki"] == "KL")
        onbir = [kaleci] + [o for o in kadro if o["mevki"] != "KL"][:10]
        konumlar = yerlesim(self.durum, "Fenerbahçe", onbir)
        self.assertEqual(len(konumlar), 11)
        self.assertEqual(bolge(konumlar[kaleci["id"]][0]), "KL")
        self.assertEqual(yerlesim_cezasi(self.durum, "Fenerbahçe", onbir), 0)
        self.durum["taktik"]["yerlesim"] = {kaleci["id"]: [80, 50]}      # kaleciyi forvete koy
        self.assertEqual(len(mevki_disi_oyuncular(self.durum, "Fenerbahçe", onbir)), 1)
        self.assertLess(yerlesim_cezasi(self.durum, "Fenerbahçe", onbir), 0)
        self.durum["taktik"]["yerlesim"] = {}


class OzellikTesti(unittest.TestCase):
    def test_ozellikler_1_20_arasi_ve_sabit(self):
        oyuncu = {"ad": "Deneme Oyuncu", "guc": 82, "yas": 26, "mevki": "FV"}
        ilk = ozellikler(oyuncu)
        self.assertEqual(ilk, ozellikler(oyuncu))
        for degerler in ilk.values():
            for ad, deger in degerler:
                self.assertTrue(1 <= deger <= 20)
        self.assertEqual(len(one_cikanlar(oyuncu)), 3)

    def test_kalecinin_kalecilik_ozellikleri_var(self):
        kaleci = ozellikler({"ad": "Kaleci", "guc": 80, "yas": 28, "mevki": "KL"})
        self.assertIn("Kalecilik", kaleci)
        forvet = ozellikler({"ad": "Forvet", "guc": 80, "yas": 28, "mevki": "FV"})
        bitiricilik = dict(forvet["Teknik"])["Bitiricilik"]
        self.assertGreater(bitiricilik, dict(ozellikler({"ad": "Forvet", "guc": 80, "yas": 28,
                                                         "mevki": "DF"})["Teknik"])["Bitiricilik"])


if __name__ == "__main__":
    unittest.main()
