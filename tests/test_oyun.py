"""Oyunun bütününü deneyen testler: kurulum, takvim, Avrupa kupaları, transfer,
kariyer ve kaydetme/yükleme. Oyunu bir kez kurup sezonu bir kez oynatıyorum
(yaklaşık 1-2 saniye)."""

import os
import random
import tempfile
import unittest

from oyun import sezon, transfer
from oyun.kupa import ELEME_TURLARI
from oyun.ligler_veri import LIGLER, KUPA_SIRASI, KUPA_TAKIM_SAYISI
from oyun.oyuncu import piyasa_degeri
from oyun.takvim import transfer_donemi_mi

VERI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "veri")


class KurulumTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random.seed(7)
        cls.durum = sezon.yeni_oyun(VERI, "Test Menajer", "Göztepe")

    def test_butun_ligler_kuruldu(self):
        for kod, lig in LIGLER.items():
            self.assertEqual(len(self.durum["ligler"][kod]["takimlar"]), len(lig["takimlar"]))

    def test_kadrolar_mevki_sartini_saglar(self):
        from oyun.veriler import KADRO_EN_AZ
        for takim, kadro in self.durum["kadrolar"].items():
            for mevki, en_az in KADRO_EN_AZ.items():
                sayi = sum(1 for i in kadro if self.durum["oyuncular"][i]["mevki"] == mevki)
                self.assertGreaterEqual(sayi, en_az, f"{takim} {mevki}")

    def test_kupalarda_36_takim_var_ve_tekrar_yok(self):
        hepsi = []
        for kod in KUPA_SIRASI:
            takimlar = self.durum["kupalar"][kod]["takimlar"]
            self.assertEqual(len(takimlar), KUPA_TAKIM_SAYISI)
            hepsi += takimlar
        self.assertEqual(len(hepsi), len(set(hepsi)), "bir takım iki kupada olmamalı")

    def test_takvim_sirali_ve_transfer_donemleri(self):
        tarihler = [gun["tarih"] for gun in self.durum["takvim"]]
        self.assertEqual(tarihler, sorted(tarihler))
        self.assertTrue(transfer_donemi_mi("2026-08-15"))
        self.assertTrue(transfer_donemi_mi("2027-01-20"))
        self.assertFalse(transfer_donemi_mi("2026-10-10"))

    def test_menajer_kulube_gecti(self):
        self.assertEqual(self.durum["menajer"]["takim"], "Göztepe")
        self.assertTrue(self.durum["hocalar"]["Göztepe"].get("kullanici"))
        self.assertIsNotNone(self.durum["menajer"]["hedef"])


class SezonTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random.seed(11)
        cls.durum = sezon.yeni_oyun(VERI)          # izleyici modu
        cls.mesaj = sezon.sezonu_bitir(cls.durum)

    def test_butun_lig_maclari_oynandi(self):
        for kod, lig in self.durum["ligler"].items():
            n = len(lig["takimlar"])
            self.assertEqual(lig["hafta"], 2 * (n - 1), kod)
            for takim, satir in lig["tablo"].items():
                self.assertEqual(satir["O"], 2 * (n - 1))

    def test_kupalarin_sampiyonu_ve_agaci(self):
        for kod in KUPA_SIRASI:
            kupa = self.durum["kupalar"][kod]
            self.assertIsNotNone(kupa["sampiyon"], kod)
            self.assertEqual(len(kupa["turlar"]["playoff"]), 8)
            self.assertEqual(len(kupa["turlar"]["son16"]), 8)
            self.assertEqual(len(kupa["turlar"]["ceyrek"]), 4)
            self.assertEqual(len(kupa["turlar"]["yari"]), 2)
            self.assertEqual(len(kupa["turlar"]["final"]), 1)
            # Seri başları (ilk 8) play-off oynamadan son 16'da
            son16 = {t for e in kupa["turlar"]["son16"] for t in (e["ev1"], e["dep1"])}
            self.assertTrue(set(kupa["seribasi"]) <= son16)
            for asama in ELEME_TURLARI:
                for e in kupa["turlar"][asama]:
                    self.assertIn(e["kazanan"], (e["ev1"], e["dep1"]))

    def test_eleme_maclarinda_kazanan_toplam_skora_gore(self):
        kupa = self.durum["kupalar"]["SL"]
        for e in kupa["turlar"]["son16"]:
            ilk, rovans = e["maclar"]
            ev1 = ilk["ev_gol"] + rovans["dep_gol"]
            dep1 = ilk["dep_gol"] + rovans["ev_gol"]
            if ev1 != dep1:
                self.assertEqual(e["kazanan"], e["ev1"] if ev1 > dep1 else e["dep1"])
            else:
                self.assertTrue(rovans.get("penaltilar"))

    def test_sezon_sonu_ve_yeni_sezon(self):
        self.assertEqual(self.durum["asama"], "sezon_bitti")
        self.assertEqual(len(self.durum["gecmis"]["ligler"]["TR"]), 1)
        dusenler = self.durum["sezon_sonu"]["dusenler"]["TR"]
        basarili, mesaj = sezon.yeni_sezon_baslat(self.durum)
        self.assertTrue(basarili, mesaj)
        self.assertEqual(self.durum["sezon"], 2027)
        for takim in dusenler:
            self.assertNotIn(takim, self.durum["ligler"]["TR"]["takimlar"])
        self.assertEqual(len(self.durum["ligler"]["TR"]["takimlar"]), len(LIGLER["TR"]["takimlar"]))


class TransferTesti(unittest.TestCase):
    def setUp(self):
        random.seed(3)
        self.durum = sezon.yeni_oyun(VERI, "Test Menajer", "Trabzonspor")

    def test_iyi_teklif_kabul_edilir_ve_para_el_degistirir(self):
        durum = self.durum
        self.assertTrue(transfer.transfer_acik_mi(durum))        # sezon Ağustos'ta başlıyor
        durum["takimlar"]["Trabzonspor"]["butce"] = 500
        # Küçük bir kulübün yedek oyuncusu
        aday = next(o for o in durum["oyuncular"].values()
                    if o["takim"] == "Kocaelispor" and transfer.takimdaki_onemi(durum, o) == "yedek")
        satici_butce = durum["takimlar"]["Kocaelispor"]["butce"]
        bedel = round(piyasa_degeri(aday) * 2, 2)
        kabul, mesaj = transfer.teklif_yap(durum, aday["id"], bedel)
        self.assertTrue(kabul, mesaj)
        self.assertEqual(aday["takim"], "Trabzonspor")
        self.assertIn(aday["id"], durum["kadrolar"]["Trabzonspor"])
        self.assertNotIn(aday["id"], durum["kadrolar"]["Kocaelispor"])
        self.assertAlmostEqual(durum["takimlar"]["Kocaelispor"]["butce"], satici_butce + bedel, places=4)

    def test_dusuk_teklif_reddedilir(self):
        durum = self.durum
        durum["takimlar"]["Trabzonspor"]["butce"] = 500
        aday = next(o for o in durum["oyuncular"].values()
                    if o["takim"] == "Kocaelispor" and transfer.takimdaki_onemi(durum, o) == "yildiz")
        kabul, mesaj = transfer.teklif_yap(durum, aday["id"], round(piyasa_degeri(aday) * 0.3, 2))
        self.assertFalse(kabul)
        self.assertEqual(aday["takim"], "Kocaelispor")

    def test_ayni_gun_ayni_cevap(self):
        durum = self.durum
        aday = next(o for o in durum["oyuncular"].values() if o["takim"] == "Samsunspor")
        bedel = round(piyasa_degeri(aday) * 1.1, 2)
        durum["takimlar"]["Trabzonspor"]["butce"] = 0.0001     # bütçe yetmiyor: değişmeyen cevap
        self.assertEqual(transfer.teklif_yap(durum, aday["id"], bedel), transfer.teklif_yap(durum, aday["id"], bedel))
        self.assertEqual(transfer.satis_teklifleri(durum, durum["kadrolar"]["Trabzonspor"][0]),
                         transfer.satis_teklifleri(durum, durum["kadrolar"]["Trabzonspor"][0]))


class KayitTesti(unittest.TestCase):
    def test_kaydet_ve_yukle(self):
        random.seed(5)
        durum = sezon.yeni_oyun(VERI, "Test Menajer", "Beşiktaş")
        for i in range(6):
            sezon.gunu_oyna(durum)
        with tempfile.TemporaryDirectory() as klasor:
            dosya = os.path.join(klasor, "kayit.json")
            basarili, mesaj = sezon.kaydet(durum, dosya)
            self.assertTrue(basarili, mesaj)
            yuklenen, mesaj = sezon.yukle(dosya)
        self.assertIsNotNone(yuklenen, mesaj)
        self.assertEqual(yuklenen["takvim_sira"], durum["takvim_sira"])
        self.assertEqual(yuklenen["ligler"]["TR"]["tablo"], durum["ligler"]["TR"]["tablo"])
        self.assertEqual(len(yuklenen["oyuncular"]), len(durum["oyuncular"]))
        # Yüklenen oyun oynamaya devam edebilmeli
        sonuclar, mesaj = sezon.gunu_oyna(yuklenen)
        self.assertGreater(len(sonuclar), 0)

    def test_bozuk_kayit_reddedilir(self):
        yuklenen, mesaj = sezon.metinden_durum("{bu json değil")
        self.assertIsNone(yuklenen)
        yuklenen, mesaj = sezon.metinden_durum('{"surum": 1}')
        self.assertIsNone(yuklenen)


if __name__ == "__main__":
    unittest.main()
