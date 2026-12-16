"""Kiralık oyuncular ve gelişmiş transfer (taksit, sonraki satıştan pay, maaş pazarlığı) testleri."""

import os
import random
import unittest

from oyun import sezon, transfer, kiralik, sozlesme
from oyun.oyuncu import piyasa_degeri

VERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "veri")


def sezonu_tamamla(durum):
    from oyun.kariyer import kulube_gec
    while durum["asama"] != "sezon_bitti":
        sezon.sezonu_bitir(durum)
        if durum["asama"] != "sezon_bitti" and durum["menajer"]["takim"] is None:
            kulube_gec(durum, durum["is_teklifleri"][0])


def yedek_bul(durum, benim, en_az_guc=60):
    """Başka kulüpte yedek, kiralık olmayan, maaşı düşük bir oyuncu."""
    for oyuncu in sorted(durum["oyuncular"].values(), key=lambda o: o["id"]):
        if (oyuncu["takim"] != benim and not oyuncu.get("kiralik") and oyuncu["guc"] >= en_az_guc
                and durum["takimlar"][oyuncu["takim"]].get("lig")
                and oyuncu["guc"] <= durum["takimlar"][benim]["guc"]
                and transfer.takimdaki_onemi(durum, oyuncu) == "yedek"):
            return oyuncu
    return None


class KiralikTesti(unittest.TestCase):
    def setUp(self):
        random.seed(7)
        self.durum = sezon.yeni_oyun(VERI, "Test", "Galatasaray")
        self.durum["asama"] = "sezon_bitti"      # transfer dönemi açık
        self.benim = "Galatasaray"
        self.durum["takimlar"][self.benim]["butce"] = 500
        self.durum["takimlar"][self.benim]["maas_butcesi"] = 999

    def test_kiralik_al_maas_bolunur_ve_sezon_sonu_doner(self):
        d = self.durum
        oyuncu = yedek_bul(d, self.benim)
        sahip = oyuncu["takim"]
        once_benim, once_sahip = sozlesme.toplam_maas(d, self.benim), sozlesme.toplam_maas(d, sahip)
        basarili, mesaj = kiralik.kiralik_teklifi(d, oyuncu["id"], 0.5, ucret=0.5)
        self.assertTrue(basarili, mesaj)
        self.assertEqual(oyuncu["takim"], self.benim)
        self.assertEqual(oyuncu["kiralik"]["sahip"], sahip)
        self.assertAlmostEqual(sozlesme.toplam_maas(d, self.benim) - once_benim, oyuncu["maas"] * 0.5, places=6)
        self.assertAlmostEqual(once_sahip - sozlesme.toplam_maas(d, sahip), oyuncu["maas"] * 0.5, places=6)
        # Kiralık oyuncu satılamaz, ona teklif yapılamaz
        self.assertFalse(transfer.oyuncu_sat(d, oyuncu["id"], sahip, 1)[0])
        # Kiralık bu sezon (yazın yapıldığı için gelecek sezon) sonunda biter
        d["sezon"] = oyuncu["kiralik"]["bitis"]
        satirlar = kiralik.kiralik_donusleri(d)
        self.assertEqual(oyuncu["takim"], sahip)
        self.assertNotIn("kiralik", oyuncu)
        self.assertTrue(any(oyuncu["ad"] in s for s in satirlar))

    def test_zorunlu_opsiyon_taksitle_satin_alir(self):
        d = self.durum
        oyuncu = yedek_bul(d, self.benim)
        sahip = oyuncu["takim"]
        opsiyon = round(piyasa_degeri(oyuncu) * 2, 1)
        basarili, mesaj = kiralik.kiralik_teklifi(d, oyuncu["id"], 1.0, opsiyon=opsiyon, zorunlu=True)
        self.assertTrue(basarili, mesaj)
        d["sezon"] = oyuncu["kiralik"]["bitis"]
        d["asama"] = "sezon_bitti"
        kiralik.kiralik_donusleri(d)
        self.assertEqual(oyuncu["takim"], self.benim)
        self.assertNotIn("kiralik", oyuncu)
        taksit = d["taksitler"][-1]
        self.assertEqual((taksit["borclu"], taksit["alacakli"], taksit["tutar"]), (self.benim, sahip, opsiyon))
        butce = d["takimlar"][self.benim]["butce"]
        d["sezon"] = taksit["vade"]
        transfer.taksitleri_ode(d)
        self.assertAlmostEqual(d["takimlar"][self.benim]["butce"], butce - opsiyon, places=2)
        self.assertFalse(d["taksitler"])

    def test_opsiyonu_kullanma(self):
        d = self.durum
        oyuncu = yedek_bul(d, self.benim)
        opsiyon = round(piyasa_degeri(oyuncu) * 2, 1)
        self.assertTrue(kiralik.kiralik_teklifi(d, oyuncu["id"], 1.0, opsiyon=opsiyon)[0])
        butce = d["takimlar"][self.benim]["butce"]
        basarili, mesaj = kiralik.opsiyonu_kullan(d, oyuncu["id"])
        self.assertTrue(basarili, mesaj)
        self.assertNotIn("kiralik", oyuncu)
        self.assertNotIn(oyuncu["id"], d["kiraliklar"])
        self.assertAlmostEqual(d["takimlar"][self.benim]["butce"], butce - opsiyon, places=2)

    def test_yildiz_kiralanamaz(self):
        d = self.durum
        yildiz = max((o for o in d["oyuncular"].values() if o["takim"] == "Fenerbahçe"), key=lambda o: o["guc"])
        self.assertFalse(kiralik.kiralik_teklifi(d, yildiz["id"], 1.0, ucret=5)[0])

    def test_kiraliga_gonder(self):
        d = self.durum
        kadro = sorted((d["oyuncular"][i] for i in d["kadrolar"][self.benim]), key=lambda o: o["guc"])
        for oyuncu in kadro:
            talepler = kiralik.kiralik_talepleri(d, oyuncu["id"])
            if talepler:
                break
        self.assertTrue(talepler)
        basarili, mesaj = kiralik.kiraliga_gonder(d, oyuncu["id"], talepler[0]["takim"])
        self.assertTrue(basarili, mesaj)
        gelenler, gidenler = kiralik.kiraliklarim(d)
        self.assertIn(oyuncu, gidenler)
        self.assertNotIn(oyuncu["id"], d["kadrolar"][self.benim])

    def test_yapay_zeka_kiralamalari(self):
        kayitlar = kiralik.yapay_zeka_kiralamalari(self.durum, 10)
        self.assertGreater(len(kayitlar), 0)
        for kayit in kayitlar:
            oyuncu = self.durum["oyuncular"][kayit["id"]]
            self.assertEqual(oyuncu["kiralik"]["sahip"], kayit["Eski kulüp"])
            self.assertNotEqual(self.benim, kayit["Yeni kulüp"])


class GelismisTransferTesti(unittest.TestCase):
    def setUp(self):
        random.seed(11)
        self.durum = sezon.yeni_oyun(VERI, "Test", "Galatasaray")
        self.ilk_asama = self.durum["asama"]
        self.durum["asama"] = "sezon_bitti"
        self.benim = "Galatasaray"
        self.durum["takimlar"][self.benim]["butce"] = 500
        self.durum["takimlar"][self.benim]["maas_butcesi"] = 999

    def test_taksitli_alim_ve_satis_payi(self):
        d = self.durum
        oyuncu = yedek_bul(d, self.benim)
        satici = oyuncu["takim"]
        bedel = round(piyasa_degeri(oyuncu) * 3, 1)
        butce = d["takimlar"][self.benim]["butce"]
        basarili, mesaj = transfer.teklif_yap(d, oyuncu["id"], bedel, pesin=0.5, satis_payi=0.2)
        self.assertTrue(basarili, mesaj)
        ucret = transfer.menajer_ucreti(oyuncu, bedel)
        self.assertAlmostEqual(d["takimlar"][self.benim]["butce"], butce - round(bedel * 0.5, 2) - ucret, places=2)
        self.assertAlmostEqual(d["taksitler"][-1]["tutar"], round(bedel - round(bedel * 0.5, 2), 2), places=2)
        self.assertEqual(oyuncu["satis_payi"], {"takim": satici, "oran": 0.2})
        # Oyuncu sonra satılınca eski kulüp payını alır
        alici = next(t for t in d["takimlar"] if t not in (self.benim, satici) and d["takimlar"][t].get("lig"))
        satici_butce = d["takimlar"][satici]["butce"]
        transfer.transfer_yap(d, oyuncu["id"], alici, 10.0)
        self.assertAlmostEqual(d["takimlar"][satici]["butce"], satici_butce + 2.0, places=2)
        self.assertNotIn("satis_payi", oyuncu)

    def test_maas_pazarligi(self):
        d = self.durum
        oyuncu = yedek_bul(d, self.benim)
        talep = sozlesme.maas_talebi(d, oyuncu, self.benim)
        bedel = round(piyasa_degeri(oyuncu) * 3, 1)
        basarili, mesaj = transfer.teklif_yap(d, oyuncu["id"], bedel, maas=talep * 0.5)
        self.assertFalse(basarili)
        self.assertIn("maaş", mesaj)
        basarili, mesaj = transfer.teklif_yap(d, oyuncu["id"], bedel, maas=talep, yil=4)
        self.assertTrue(basarili, mesaj)
        self.assertEqual(oyuncu["sozlesme"], d["sezon"] + 1 + 4 - 1)

    def test_serbest_kalma_bedeli_kabul_ettirir(self):
        d = self.durum
        for oyuncu in sorted(d["oyuncular"].values(), key=lambda o: o["id"]):
            if (oyuncu["takim"] != self.benim and transfer.takimdaki_onemi(d, oyuncu) == "yildiz"
                    and transfer.serbest_kalma_bedeli(d, oyuncu)
                    and oyuncu["guc"] <= d["takimlar"][self.benim]["guc"] + 3
                    and transfer.serbest_kalma_bedeli(d, oyuncu) < 200):
                break
        bedel = transfer.serbest_kalma_bedeli(d, oyuncu)
        basarili, mesaj = transfer.teklif_yap(d, oyuncu["id"], bedel)
        self.assertTrue(basarili, mesaj)
        self.assertIn("serbest kalma", mesaj)

    def test_sezon_gecisinde_kiralik_ve_taksit(self):
        d = self.durum
        d["asama"] = self.ilk_asama
        sezonu_tamamla(d)
        self.assertTrue(d.get("kiraliklar"))     # yapay zekâ Ocak'ta kiralık yaptı
        basarili, mesaj = sezon.yeni_sezon_baslat(d)
        self.assertTrue(basarili, mesaj)
        for oyuncu_id in d["kiraliklar"]:
            oyuncu = d["oyuncular"][oyuncu_id]
            self.assertGreaterEqual(oyuncu["kiralik"]["bitis"], d["sezon"])
            self.assertIn(oyuncu_id, d["kadrolar"][oyuncu["takim"]])
        for takim, kadro in d["kadrolar"].items():
            self.assertEqual(len(kadro), len(set(kadro)))


if __name__ == "__main__":
    unittest.main()
