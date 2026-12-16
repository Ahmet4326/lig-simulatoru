"""Canlı maç motoru, ulusal kupalar, form/moral ve sözleşmeler için testler."""

import os
import random
import unittest

from oyun import sezon, sozlesme, moral
from oyun.canli_mac import CanliMac, DEGISIKLIK_HAKKI
from oyun.ulusal_kupa import TURLAR

def sezonu_tamamla(durum):
    """Sezonu sonuna kadar oynatır; menajer sezon ortasında kovulursa ilk iş teklifini kabul eder."""
    from oyun.kariyer import kulube_gec
    while durum["asama"] != "sezon_bitti":
        sezon.sezonu_bitir(durum)
        if durum["asama"] != "sezon_bitti" and durum["menajer"]["takim"] is None:
            kulube_gec(durum, durum["is_teklifleri"][0])


VERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "veri")


class CanliMacTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random.seed(21)
        cls.durum = sezon.yeni_oyun(VERI, "Test", "Beşiktaş")

    def test_mac_90_dakika_surer_ve_sonuc_tutarli(self):
        motor = CanliMac(self.durum, "Beşiktaş", "Konyaspor")
        motor.sona_kadar_oyna()
        sonuc = motor.sonuc()
        self.assertTrue(motor.bitti)
        self.assertEqual(motor.dakika, 90)
        self.assertEqual(sonuc["ev_gol"], sum(1 for g in sonuc["goller"] if g[1] == "Beşiktaş"))
        self.assertEqual(sonuc["dep_gol"], sum(1 for g in sonuc["goller"] if g[1] == "Konyaspor"))
        for taraf in ("ev", "dep"):
            for oyuncu_id in sonuc["ilk11"][taraf] + sonuc["oyuna_girenler"][taraf]:
                self.assertIn(oyuncu_id, sonuc["puanlar"])

    def test_degisiklik_kurallari(self):
        motor = CanliMac(self.durum, "Beşiktaş", "Konyaspor")
        taraf = motor.menajer_tarafi
        self.assertEqual(taraf, "ev")
        cikan, giren = motor.sahada[taraf][3], motor.yedekler[taraf][0]
        basarili, mesaj = motor.degisiklik(taraf, cikan, giren)
        self.assertTrue(basarili, mesaj)
        self.assertIn(giren, motor.sahada[taraf])
        self.assertNotIn(cikan, motor.sahada[taraf])
        self.assertFalse(motor.degisiklik(taraf, cikan, motor.yedekler[taraf][0])[0])   # çıkan tekrar çıkamaz
        while motor.degisiklik_hakki[taraf] > 0 and motor.yedekler[taraf]:
            motor.degisiklik(taraf, motor.sahada[taraf][-1], motor.yedekler[taraf][0])
        self.assertLessEqual(len(motor.oyuna_girenler[taraf]), DEGISIKLIK_HAKKI)

    def test_eleme_macinda_uzatma_ve_penalti(self):
        random.seed(3)
        for deneme in range(30):
            motor = CanliMac(self.durum, "Beşiktaş", "Konyaspor", uzatma_kurali=lambda e, d: e == d)
            motor.sona_kadar_oyna()
            sonuc = motor.sonuc()
            if sonuc.get("uzatma"):
                self.assertEqual(motor.dakika, 120)
                if sonuc["ev_gol"] == sonuc["dep_gol"]:
                    self.assertTrue(sonuc.get("penaltilar"))
                return
        self.fail("30 maçta hiç uzatma olmadı")

    def test_canli_sonuc_gune_islenir(self):
        durum = sezon.yeni_oyun(VERI, "Test", "Beşiktaş")
        while sezon.menajerin_gunluk_maci(durum) is None:
            sezon.gunu_oyna(durum)
        bilgi = sezon.menajerin_gunluk_maci(durum)
        sezon.gun_hazirla(durum)
        motor = CanliMac(durum, bilgi["ev"], bilgi["dep"], bilgi["tarafsiz"], bilgi["ceza_anahtari"],
                         bilgi["uzatma_kurali"])
        motor.sona_kadar_oyna()
        canli = motor.sonuc()
        durum["_hazir_mac"] = canli
        sonuclar, mesaj = sezon.gunu_oyna(durum)
        self.assertTrue(any(s is canli for s in sonuclar))
        self.assertNotIn("_hazir_mac", durum)


class UlusalKupaVeSozlesmeTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random.seed(8)
        cls.durum = sezon.yeni_oyun(VERI, "Test", "Samsunspor")
        sezonu_tamamla(cls.durum)

    def test_her_ulusal_kupanin_sampiyonu_var(self):
        for kod, kupa in self.durum["ulusal"].items():
            self.assertIsNotNone(kupa["sampiyon"], kod)
            self.assertEqual(len(kupa["turlar"]["final"]), 1)
            self.assertEqual(len(kupa["turlar"]["son16"]), 8)
            self.assertIn(kupa["sampiyon"], kupa["takimlar"])
            for tur in TURLAR:
                for e in kupa["turlar"].get(tur, []):
                    self.assertIn(e["kazanan"], (e["ev"], e["dep"]))

    def test_moral_ve_form_degisti(self):
        morallar = [b["moral"] for t, b in self.durum["takimlar"].items() if b["lig"]]
        self.assertGreater(max(morallar), 70)
        self.assertLess(min(morallar), 50)
        self.assertTrue(any(o["form"] != 0 for o in self.durum["oyuncular"].values()))
        self.assertEqual(moral.form_hesapla([6.4] * 5), 0)

    def test_sozlesmeler_ve_serbest_oyuncular(self):
        durum = self.durum
        if durum["menajer"]["takim"] is None:          # sezon sonunda kovulduysa yeni kulübe geç
            from oyun.kariyer import kulube_gec
            kulube_gec(durum, durum["is_teklifleri"][0])
        takim = durum["menajer"]["takim"]
        for oyuncu in durum["oyuncular"].values():
            self.assertIn("sozlesme", oyuncu)
            self.assertGreater(oyuncu["maas"], 0)
        bitenler = sozlesme.biten_sozlesmeler(durum, takim)
        basarili, mesaj = sezon.yeni_sezon_baslat(durum)
        self.assertTrue(basarili, mesaj)
        serbest_idler = {o["id"] for o in durum["serbest_oyuncular"]}
        for oyuncu in bitenler:
            # Menajerin uzatmadığı oyuncular serbest kalır (emekli olmadıysa)
            self.assertNotIn(oyuncu["id"], durum["kadrolar"][takim])
        self.assertTrue(serbest_idler)
        self.assertFalse(serbest_idler & set(durum["oyuncular"]))

    def test_maas_butcesi_siniri(self):
        durum = sezon.yeni_oyun(VERI, "Test", "Kocaelispor")
        takim = "Kocaelispor"
        oyuncu = durum["oyuncular"][durum["kadrolar"][takim][0]]
        cok_pahali = sozlesme.bos_maas(durum, takim) + oyuncu["maas"] + 50
        basarili, mesaj = sozlesme.sozlesme_uzat(durum, oyuncu["id"], 3, cok_pahali)
        self.assertFalse(basarili)
        self.assertIn("bütçe", mesaj)
        basarili, mesaj = sozlesme.sozlesme_uzat(durum, oyuncu["id"], 3, oyuncu["maas"] * 0.3)
        self.assertFalse(basarili)


if __name__ == "__main__":
    unittest.main()
