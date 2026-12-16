# =============================================================================
# oyun/canli_mac.py
# Menajerin maçını dakika dakika oynatan motor. Normal maç motoru (mac_motoru.py)
# maçı tek seferde hesaplar; burada her dakika ayrı oynanır, böylece menajer maç
# sırasında oyuncu değiştirebilir ve oyun anlayışını değiştirebilir.
#
# Her dakika:
#   - her takımın bir atak yapma olasılığı var (maç başına ~10 atak)
#   - atak, takımın o anki sahadaki 11'ine göre hesaplanan olasılıkla gole döner
#   - kart ve sakatlık olabilir; kırmızı kart gören takım eksik kalır
# Yapay zekâ takımı da değişiklik yapar ve skora göre oyun anlayışını değiştirir.
# Maç bitince sonuç, normal maç motorunun döndürdüğü sözlükle aynı biçimde verilir.
# =============================================================================

import random

from oyun.mac_motoru import (ATAK_SAYISI, UZATMA_ATAK_SAYISI, TEMEL_GOL_OLASILIGI, EV_SAHIBI_AVANTAJI,
                             GOL_AGIRLIGI, ASIST_AGIRLIGI, KART_AGIRLIGI, SAKATLIK_OLASILIGI, SAKATLIK_SURELERI,
                             takim_gucleri, takim_etkisi, mentalite_sec, oynayabilecekler, yedekleri_sec,
                             agirlikli_sec, takim_istatistigi_uret, oyuncu_puanlari_hesapla, mac_adamini_bul,
                             hoca_adi, dizilis_yazisi, penaltilari_at, menajerin_takimi)
from oyun.oyuncu import ilk_onbir_sec
from oyun.taktik import taktik_etkisi, yerlesim_cezasi
from oyun.veriler import MENTALITELER

DEGISIKLIK_HAKKI = 5
KART_DAKIKA_OLASILIGI = 1.9 / 90        # takım başına dakikada kart olasılığı


class CanliMac:
    """Dakika dakika oynanan maç.

    Parametreler:
        durum          : oyunun durumu
        ev, dep        : takımlar
        tarafsiz       : tarafsız saha (final)
        ceza_anahtari  : "ceza" (lig), "aceza" (Avrupa), "uceza" (ulusal kupa)
        uzatma_kurali  : fonksiyon(ev_gol, dep_gol) -> 90. dakikada uzatma gerekiyor mu
                         (tek maçlık elemede beraberlik, rövanşta toplam skor eşitliği)
    """

    def __init__(self, durum, ev, dep, tarafsiz=False, ceza_anahtari="ceza", uzatma_kurali=None):
        self.durum = durum
        self.takim = {"ev": ev, "dep": dep}
        self.tarafsiz = tarafsiz
        self.ceza_anahtari = ceza_anahtari
        self.uzatma_kurali = uzatma_kurali
        menajerin = menajerin_takimi(durum)
        self.menajer_tarafi = "ev" if ev == menajerin else ("dep" if dep == menajerin else None)
        tercih = durum.get("taktik", {}).get("ilk11")

        self.sahada, self.yedekler, self.ilk11, self.ilk_yedekler = {}, {}, {}, {}
        self.mentalite, self.gunluk = {}, {}
        for taraf in ("ev", "dep"):
            uygunlar = oynayabilecekler(durum, self.takim[taraf], ceza_anahtari)
            onbir = ilk_onbir_sec(uygunlar, durum["dizilisler"][self.takim[taraf]],
                                  tercih if taraf == self.menajer_tarafi else None)
            self.ilk11[taraf] = [o["id"] for o in onbir]
            self.sahada[taraf] = list(self.ilk11[taraf])
            self.ilk_yedekler[taraf] = yedekleri_sec(uygunlar, onbir)
            self.yedekler[taraf] = list(self.ilk_yedekler[taraf])
            rakip = self.takim["dep" if taraf == "ev" else "ev"]
            self.mentalite[taraf] = mentalite_sec(durum, self.takim[taraf], rakip)
            self.gunluk[taraf] = random.uniform(0.85, 1.15)          # o günkü form

        self.dakika = 0
        self.son_dakika = 90
        self.skor = {"ev": 0, "dep": 0}
        self.goller, self.kartlar, self.sakatliklar, self.degisiklikler = [], [], [], []
        self.sari_gorenler, self.atilanlar = set(), {}
        self.oyuna_girenler = {"ev": [], "dep": []}
        self.degisiklik_hakki = {"ev": DEGISIKLIK_HAKKI, "dep": DEGISIKLIK_HAKKI}
        self.olasilik_toplami = {"ev": 0.0, "dep": 0.0}
        self.atak = {"ev": 0, "dep": 0}
        self.korner_sayisi = {"ev": 0, "dep": 0}
        self.zorunlu_degisiklik = []        # menajerin sakatlanan oyuncuları (değiştirilmeli)
        self.penaltilar = None
        self.bitti = False
        self.ai_degisiklik_dakikalari = {t: sorted(random.sample(range(55, 86), 3)) for t in ("ev", "dep")}

    # -------------------------------------------------------- yardımcılar

    def oyuncu(self, oyuncu_id):
        return self.durum["oyuncular"][oyuncu_id]

    def rakip(self, taraf):
        return "dep" if taraf == "ev" else "ev"

    def sahadakiler(self, taraf):
        return [self.oyuncu(i) for i in self.sahada[taraf]]

    def gol_olasiligi(self, taraf):
        """Bu taraftan bir atağın gole dönme olasılığı (o anki sahadaki oyunculara göre)."""
        rakip = self.rakip(taraf)
        hucum, savunma, orta = takim_gucleri(self.sahadakiler(taraf))
        r_hucum, r_savunma, r_orta = takim_gucleri(self.sahadakiler(rakip))
        etki = takim_etkisi(self.durum, self.takim[taraf]) + \
            yerlesim_cezasi(self.durum, self.takim[taraf], self.sahadakiler(taraf))
        r_etki = takim_etkisi(self.durum, self.takim[rakip]) + \
            yerlesim_cezasi(self.durum, self.takim[rakip], self.sahadakiler(rakip))
        olasilik = TEMEL_GOL_OLASILIGI + ((hucum + etki) - (r_savunma + r_etki)) * 0.004
        if taraf == "ev" and not self.tarafsiz:
            olasilik += EV_SAHIBI_AVANTAJI
        olasilik *= self.gunluk[taraf] * 0.94        # dakika dakika hesapta gol ortalaması normal motorla aynı olsun
        kendi, _ = MENTALITELER[self.mentalite[taraf]]
        _, rakip_carpan = MENTALITELER[self.mentalite[rakip]]
        olasilik *= kendi * rakip_carpan
        olasilik *= taktik_etkisi(self.durum, self.takim[taraf])["kendi"] * \
            taktik_etkisi(self.durum, self.takim[rakip])["rakip"]
        # Eksik oyuncu: her eksik için gol şansı azalır, rakibinki artar
        olasilik *= 0.82 ** (11 - len(self.sahada[taraf])) * 1.15 ** (11 - len(self.sahada[rakip]))
        return max(0.02, min(0.4, olasilik))

    def topla_oynama(self):
        ev_orta = takim_gucleri(self.sahadakiler("ev"))[2]
        dep_orta = takim_gucleri(self.sahadakiler("dep"))[2]
        deger = 50 + round(ev_orta - dep_orta) + (0 if self.tarafsiz else 3)
        deger += taktik_etkisi(self.durum, self.takim["ev"])["topla"] - taktik_etkisi(self.durum, self.takim["dep"])["topla"]
        deger += {"Defansif": -4, "Dengeli": 0, "Hücum": 4}[self.mentalite["ev"]]
        deger -= {"Defansif": -4, "Dengeli": 0, "Hücum": 4}[self.mentalite["dep"]]
        deger += 2 * (len(self.sahada["ev"]) - len(self.sahada["dep"]))
        return max(25, min(75, deger))

    # -------------------------------------------------------- menajerin müdahaleleri

    def mentalite_degistir(self, taraf, mentalite):
        if mentalite in MENTALITELER and not self.bitti:
            self.mentalite[taraf] = mentalite
            return True
        return False

    def degisiklik(self, taraf, cikan_id, giren_id):
        """Oyuncu değişikliği. Döndürür: (başarılı mı, açıklama)"""
        if self.bitti:
            return False, "Maç bitti."
        if self.degisiklik_hakki[taraf] <= 0:
            return False, "Değişiklik hakkınız kalmadı."
        if cikan_id not in self.sahada[taraf]:
            return False, "Çıkan oyuncu sahada değil."
        if giren_id not in self.yedekler[taraf]:
            return False, "Giren oyuncu yedek kulübesinde değil."
        self.sahada[taraf][self.sahada[taraf].index(cikan_id)] = giren_id
        self.yedekler[taraf].remove(giren_id)
        self.oyuna_girenler[taraf].append(giren_id)
        self.degisiklik_hakki[taraf] -= 1
        if cikan_id in self.zorunlu_degisiklik:
            self.zorunlu_degisiklik.remove(cikan_id)
        cikan, giren = self.oyuncu(cikan_id), self.oyuncu(giren_id)
        self.degisiklikler.append([max(1, self.dakika), self.takim[taraf], cikan_id, cikan["ad"], giren_id, giren["ad"]])
        return True, f"{giren['ad']} oyuna girdi, {cikan['ad']} çıktı."

    def en_iyi_yedek(self, taraf, mevki):
        adaylar = [self.oyuncu(i) for i in self.yedekler[taraf]]
        if not adaylar:
            return None
        ayni = [o for o in adaylar if o["mevki"] == mevki]
        return max(ayni or [o for o in adaylar if o["mevki"] != "KL"] or adaylar, key=lambda o: o["guc"])

    def otomatik_degisiklik(self, taraf, cikan_id):
        yedek = self.en_iyi_yedek(taraf, self.oyuncu(cikan_id)["mevki"])
        if yedek is not None:
            return self.degisiklik(taraf, cikan_id, yedek["id"])
        return False, "Yedek yok."

    # -------------------------------------------------------- yapay zekâ

    def yapay_zeka(self, taraf):
        """Yapay zekâ takımının maç içi kararları: planlı değişiklikler ve skora göre oyun anlayışı."""
        if self.dakika in self.ai_degisiklik_dakikalari[taraf] and self.degisiklik_hakki[taraf] > 2:
            # En yorgun / en zayıf ya da sarı kartlı oyuncu çıkar
            adaylar = [o for o in self.sahadakiler(taraf) if o["mevki"] != "KL"]
            if adaylar:
                cikan = min(adaylar, key=lambda o: o["guc"] - (4 if o["id"] in self.sari_gorenler else 0)
                            + random.uniform(-3, 3))
                self.otomatik_degisiklik(taraf, cikan["id"])
        fark = self.skor[taraf] - self.skor[self.rakip(taraf)]
        if self.dakika >= 70 and fark < 0:
            self.mentalite[taraf] = "Hücum"
        elif self.dakika >= 78 and fark == 1:
            self.mentalite[taraf] = "Defansif"

    # -------------------------------------------------------- bir dakika

    def dakika_oyna(self):
        """Bir dakika oynatır. Döndürür: bu dakikadaki olayların listesi
        [(tür, taraf, açıklama), ...] - tür: "gol", "kart", "kirmizi", "sakatlik", "degisiklik", "bilgi"."""
        if self.bitti:
            return []
        # Menajerin sakatlanan oyuncusu hâlâ sahadaysa otomatik değiştirilir
        for oyuncu_id in list(self.zorunlu_degisiklik):
            if oyuncu_id in self.sahada[self.menajer_tarafi]:
                self.otomatik_degisiklik(self.menajer_tarafi, oyuncu_id)
            self.zorunlu_degisiklik = [i for i in self.zorunlu_degisiklik if i in self.sahada[self.menajer_tarafi]]
        self.dakika += 1
        olaylar = []
        uzatmada = self.dakika > 90
        atak_olasiligi = (UZATMA_ATAK_SAYISI / 30) if uzatmada else (ATAK_SAYISI / 90)

        for taraf in ("ev", "dep"):
            if taraf != self.menajer_tarafi:
                onceki = len(self.degisiklikler)
                self.yapay_zeka(taraf)
                for kayit in self.degisiklikler[onceki:]:
                    olaylar.append(("degisiklik", taraf, f"{kayit[5]} oyuna girdi, {kayit[3]} çıktı."))
            olasilik = self.gol_olasiligi(taraf)
            self.olasilik_toplami[taraf] += olasilik
            if random.random() < atak_olasiligi:
                self.atak[taraf] += 1
                if random.random() < olasilik:
                    olaylar.append(self.gol_at(taraf))
                else:
                    # Gol olmayan pozisyon: 3D görünümde şut olarak gösterilir
                    atan = agirlikli_sec(self.sahadakiler(taraf), GOL_AGIRLIGI)
                    sonuc = "kurtaris" if random.random() < 0.45 else "disari"
                    olaylar.append(("firsat", taraf, f"{atan['ad']}|{sonuc}|{atan['id']}"))
            # Duran toplar (3D görünümde canlandırılır): korner ve serbest vuruş
            if not any(o[0] in ("gol", "firsat") for o in olaylar):
                if random.random() < 0.055 * (0.6 + self.gol_olasiligi(taraf) * 3):
                    olaylar.append(("korner", taraf, ""))
                    self.korner_sayisi[taraf] += 1
                elif random.random() < 0.03:
                    olaylar.append(("serbest_vurus", taraf, ""))
            if not uzatmada and random.random() < KART_DAKIKA_OLASILIGI * taktik_etkisi(self.durum, self.takim[taraf])["kart"]:
                olay = self.kart_goster(taraf)
                if olay:
                    olaylar.append(olay)
            for oyuncu in self.sahadakiler(taraf):
                if random.random() < SAKATLIK_OLASILIGI / 90 and self.dakika < 115:
                    olaylar.append(self.sakatlan(taraf, oyuncu))
                    break

        if self.dakika == 45:
            olaylar.append(("bilgi", None, f"İlk yarı sona erdi. {self.skor['ev']} - {self.skor['dep']}"))
        if self.dakika >= self.son_dakika:
            olaylar += self.sure_bitti()
        return olaylar

    def gol_at(self, taraf):
        sahadakiler = self.sahadakiler(taraf)
        golcu = agirlikli_sec(sahadakiler, GOL_AGIRLIGI)
        asist_id = asist_adi = None
        if random.random() < 0.72:
            digerleri = [o for o in sahadakiler if o["id"] != golcu["id"]]
            if digerleri:
                asistci = agirlikli_sec(digerleri, ASIST_AGIRLIGI)
                asist_id, asist_adi = asistci["id"], asistci["ad"]
        self.skor[taraf] += 1
        self.goller.append([self.dakika, self.takim[taraf], golcu["id"], golcu["ad"], asist_id, asist_adi])
        aciklama = golcu["ad"] + (f" (asist: {asist_adi})" if asist_adi else "")
        return ("gol", taraf, aciklama)

    def kart_goster(self, taraf):
        sahadakiler = self.sahadakiler(taraf)
        if len(sahadakiler) <= 8:
            return None
        oyuncu = agirlikli_sec(sahadakiler, KART_AGIRLIGI)
        if random.random() < 0.04:
            tur = "Kırmızı"
        elif oyuncu["id"] in self.sari_gorenler:
            tur = "Kırmızı (2. sarı)"
        else:
            tur = "Sarı"
            self.sari_gorenler.add(oyuncu["id"])
        self.kartlar.append([self.dakika, self.takim[taraf], oyuncu["id"], oyuncu["ad"], tur])
        if tur == "Sarı":
            return ("kart", taraf, oyuncu["ad"])
        self.atilanlar[oyuncu["id"]] = self.dakika
        self.sahada[taraf].remove(oyuncu["id"])
        return ("kirmizi", taraf, oyuncu["ad"] + (" (ikinci sarı)" if tur != "Kırmızı" else ""))

    def sakatlan(self, taraf, oyuncu):
        hafta = random.choice(SAKATLIK_SURELERI)
        self.sakatliklar.append([self.dakika, self.takim[taraf], oyuncu["id"], oyuncu["ad"], hafta])
        if self.degisiklik_hakki[taraf] <= 0 or not self.yedekler[taraf]:
            self.sahada[taraf].remove(oyuncu["id"])         # değişiklik hakkı yoksa takım eksik kalır
        elif taraf == self.menajer_tarafi:
            self.zorunlu_degisiklik.append(oyuncu["id"])     # menajer seçsin; seçmezse otomatik
        else:
            self.otomatik_degisiklik(taraf, oyuncu["id"])
        return ("sakatlik", taraf, f"{oyuncu['ad']} sakatlandı ({hafta} hafta)")

    def sure_bitti(self):
        """Normal süre ya da uzatmalar bitti."""
        if self.son_dakika == 90 and self.uzatma_kurali and self.uzatma_kurali(self.skor["ev"], self.skor["dep"]):
            self.son_dakika = 120
            return [("bilgi", None, f"Normal süre bitti ({self.skor['ev']} - {self.skor['dep']}). Uzatmalar oynanacak!")]
        olaylar = []
        if self.son_dakika == 120 and self.uzatma_kurali(self.skor["ev"], self.skor["dep"]):
            sonuc = {}
            penaltilari_at(sonuc)
            self.penaltilar = sonuc["penaltilar"]
            olaylar.append(("bilgi", None, f"Penaltılar: {self.penaltilar[0]} - {self.penaltilar[1]}"))
        self.bitti = True
        olaylar.append(("bitti", None, f"Maç sona erdi: {self.skor['ev']} - {self.skor['dep']}"))
        return olaylar

    def sona_kadar_oyna(self):
        olaylar = []
        while not self.bitti:
            olaylar += self.dakika_oyna()
        return olaylar

    # -------------------------------------------------------- sonuç

    def sonuc(self):
        """Maçın kaydı (mac_motoru.mac_oyna ile aynı biçimde)."""
        ev, dep = self.takim["ev"], self.takim["dep"]
        oynayanlar = {t: [self.oyuncu(i) for i in self.ilk11[t] + self.oyuna_girenler[t]] for t in ("ev", "dep")}
        kartlar = sorted(self.kartlar)
        puanlar = oyuncu_puanlari_hesapla(oynayanlar["ev"], self.goller, kartlar, self.skor["ev"], self.skor["dep"])
        puanlar.update(oyuncu_puanlari_hesapla(oynayanlar["dep"], self.goller, kartlar, self.skor["dep"],
                                               self.skor["ev"]))
        topla = self.topla_oynama()
        sonuc = {
            "ev": ev, "dep": dep, "ev_gol": self.skor["ev"], "dep_gol": self.skor["dep"],
            "goller": sorted(self.goller), "kartlar": kartlar, "sakatliklar": sorted(self.sakatliklar),
            "istat": {"ev": takim_istatistigi_uret(self.olasilik_toplami["ev"] / max(1, self.dakika),
                                                   self.skor["ev"], topla, [k for k in kartlar if k[1] == ev]),
                      "dep": takim_istatistigi_uret(self.olasilik_toplami["dep"] / max(1, self.dakika),
                                                    self.skor["dep"], 100 - topla, [k for k in kartlar if k[1] == dep])},
            "ilk11": dict(self.ilk11), "yedekler": dict(self.ilk_yedekler),
            "oyuna_girenler": dict(self.oyuna_girenler), "degisiklikler": list(self.degisiklikler),
            "hocalar": {"ev": hoca_adi(self.durum, ev), "dep": hoca_adi(self.durum, dep)},
            "dizilis": {"ev": dizilis_yazisi(self.durum["dizilisler"][ev]),
                        "dep": dizilis_yazisi(self.durum["dizilisler"][dep])},
            "mentalite": dict(self.mentalite), "puanlar": puanlar, "mac_adami": mac_adamini_bul(puanlar),
            "tarafsiz": self.tarafsiz, "canli": True,
        }
        for taraf in ("ev", "dep"):
            sonuc["istat"][taraf]["korner"] = self.korner_sayisi[taraf]
        if self.son_dakika == 120:
            sonuc["uzatma"] = True
        if self.penaltilar:
            sonuc["penaltilar"] = self.penaltilar
        return sonuc
