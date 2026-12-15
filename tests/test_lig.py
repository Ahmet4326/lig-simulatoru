"""Fikstür ve puan tablosu testleri."""

import unittest

from oyun.lig import fikstur_olustur, bos_tablo, tabloyu_guncelle, tabloyu_sirala


def sonuc(ev, dep, ev_gol, dep_gol):
    return {"ev": ev, "dep": dep, "ev_gol": ev_gol, "dep_gol": dep_gol}


class FiksturTesti(unittest.TestCase):
    def test_her_takim_herkesle_iki_kez_oynar(self):
        takimlar = [f"T{i}" for i in range(18)]
        fikstur = fikstur_olustur(takimlar)
        self.assertEqual(len(fikstur), 34)
        eslesmeler = [(ev, dep) for hafta in fikstur for ev, dep in hafta]
        self.assertEqual(len(eslesmeler), 18 * 17)
        self.assertEqual(len(set(eslesmeler)), 18 * 17)      # her (ev, dep) çifti bir kez

    def test_bir_takim_haftada_bir_mac_oynar(self):
        takimlar = [f"T{i}" for i in range(20)]
        for hafta in fikstur_olustur(takimlar):
            oynayanlar = [t for mac in hafta for t in mac]
            self.assertEqual(len(oynayanlar), len(set(oynayanlar)))

    def test_tek_sayida_takimda_bay_gecilir(self):
        takimlar = [f"T{i}" for i in range(5)]
        fikstur = fikstur_olustur(takimlar)
        gercek_maclar = [m for hafta in fikstur for m in hafta if "BAY" not in m]
        self.assertEqual(len(gercek_maclar), 5 * 4)


class PuanTablosuTesti(unittest.TestCase):
    def test_puanlar_ve_averaj(self):
        tablo = bos_tablo(["A", "B", "C"])
        tabloyu_guncelle(tablo, sonuc("A", "B", 2, 0))
        tabloyu_guncelle(tablo, sonuc("B", "C", 1, 1))
        tabloyu_guncelle(tablo, sonuc("C", "A", 3, 1))
        self.assertEqual(tablo["A"]["P"], 3)
        self.assertEqual(tablo["B"]["P"], 1)
        self.assertEqual(tablo["C"]["P"], 4)
        self.assertEqual(tablo["A"]["AG"], 3)
        self.assertEqual(tablo["A"]["YG"], 3)
        sira = [takim for takim, satir in tabloyu_sirala(tablo)]
        self.assertEqual(sira, ["C", "A", "B"])

    def test_esit_puanda_ikili_averaj(self):
        # A ile B eşit puanlı. Aralarındaki iki maçta B daha çok gol attı (2-1),
        # genel averajı ise A daha iyi. Süper Lig kuralı: önce ikili averaj.
        tablo = bos_tablo(["A", "B", "C"])
        maclar = [sonuc("A", "B", 1, 0), sonuc("B", "A", 2, 0), sonuc("A", "C", 5, 0), sonuc("B", "C", 1, 0)]
        for mac in maclar:
            tabloyu_guncelle(tablo, mac)
        self.assertEqual(tablo["A"]["P"], tablo["B"]["P"])
        genel = [takim for takim, satir in tabloyu_sirala(tablo)]
        ikili = [takim for takim, satir in tabloyu_sirala(tablo, [maclar])]
        self.assertEqual(genel[:2], ["A", "B"])
        self.assertEqual(ikili[:2], ["B", "A"])


if __name__ == "__main__":
    unittest.main()
