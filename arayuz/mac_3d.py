# =============================================================================
# arayuz/mac_3d.py
# Canlı maçın 3D görünümü (tkinter tuvalinde perspektif çizim).
#
# Kamera, televizyon yayınındaki gibi sahanın yan tarafında ve yüksekte durur,
# topu yatay olarak takip eder. Her nokta (x, y, z) şöyle ekrana düşürülür:
#     ekran_x = orta + (x - kamera_x) * odak / derinlik
#     ekran_y = ufuk + (kamera_yuksekligi - z) * odak / derinlik
# (derinlik = noktanın kameraya uzaklığı). Uzaktaki oyuncular küçük, yakındakiler büyük görünür.
#
# Maç motoru her dakikanın olaylarını verir (gol, şut, korner, serbest vuruş, kart...).
# Bu dosya o dakikayı kısa bir animasyona çevirir:
#   - topa sahip olan takım paslaşır, savunmadaki en yakın iki oyuncu pres yapar
#   - atakta ofsayt çizgisi görünür, top ceza sahasına taşınır ve şut çekilir
#   - kornerde top köşe bayrağından ceza sahasına ortalanır, serbest vuruşta baraj kurulur
#   - golden sonra pozisyon yavaş çekimde tekrar gösterilir
# Maç boyunca ısı haritası ve pas ağı için oyuncu konumları ve paslar kaydedilir.
# =============================================================================

import math
import random
import tkinter as tk
from collections import deque

from oyun import stadyum
from oyun.taktik import yerlesim
from arayuz import saha
from arayuz.tema import KALIN_YAZI_TIPI, YAZI_TIPI

BOY, EN = 105.0, 68.0                  # saha (metre)
KAMERA_Y, KAMERA_Z = -19.0, 15.0       # kamera yan çizginin 19 m dışında, 15 m yükseklikte
KARE_MS = 40                           # 25 kare/saniye
OYUNCU_HIZI = 11.0                     # m/s (animasyon zamanında)
FIGUR = 1.6                            # oyuncular okunaklı olsun diye gerçeğinden büyük çizilir
TEKRAR_KARE = 140                      # tekrar için saklanan en fazla kare (bir maç dakikası + gol sonrası)
ISI_EN, ISI_BOY = 14, 21               # ısı haritası ızgarası (5 m'lik kareler)
CIM1, CIM2 = "#2f7a3d", "#2a6e37"
CIZGI = "#d7e8d9"
TEN = ("#f1cfb6", "#e0ac86", "#c98e66", "#8d5a3b", "#5e3a22")


class Oyuncu3D:
    def __init__(self, oyuncu, taraf, temel, renk, kenar):
        self.id = oyuncu["id"]
        self.no = oyuncu["forma_no"]
        self.ad = saha.kisa_ad(oyuncu["ad"])
        self.mevki = oyuncu["mevki"]
        self.taraf = taraf
        self.temel = temel                     # dizilişteki yeri (metre)
        self.x, self.y = temel
        self.renk = renk
        self.kenar = kenar
        self.ten = TEN[sum(map(ord, oyuncu["ad"])) % len(TEN)]
        self.sac = ("#1b1410", "#3d2a1c", "#6b4a2b", "#c9a15a", "#8c3b1f")[sum(map(ord, oyuncu["ad"][::-1])) % 5]
        self.hiz = 0.0          # son karedeki hızı (koşu animasyonu için)
        self.faz = random.uniform(0, 6.28)
        self.dalis = 0.0        # kalecinin uçuşunun bittiği zaman
        self.dalis_yon = 1


class Mac3D(tk.Canvas):
    """Canlı maçın 3D sahnesi. dakika(olaylar, sure_ms) her maç dakikası için çağrılır."""

    def __init__(self, ust, durum, motor, seyirci=None, **ayarlar):
        super().__init__(ust, background="#10161c", highlightthickness=0, **ayarlar)
        self.durum = durum
        self.motor = motor
        renkler = saha.mac_renkleri(durum, motor.takim["ev"], motor.takim["dep"])
        self.renkler = {t: (renkler[t]["forma"], renkler[t]["kenar"]) for t in ("ev", "dep")}
        self.stadyum_adi, kapasite = stadyum.stadyum(motor.takim["ev"])
        if motor.tarafsiz:
            self.stadyum_adi = "Tarafsız saha"
        self.seyirci = seyirci or stadyum.seyirci(durum, {"ev": motor.takim["ev"], "dep": motor.takim["dep"],
                                                          "tarafsiz": motor.tarafsiz, "tarih": durum.get("bugun", "")})
        rng = random.Random(motor.takim["ev"])
        self.tribun = [(rng.random(), rng.random(), rng.random() < 0.7) for i in range(260)]
        self.oyuncular = {}
        self.top = [BOY / 2, EN / 2, 0.0]
        self.top_hareket = None                 # (başlangıç, bitiş, zaman_bas, süre, yükseklik)
        self.sahip = None                       # topu süren oyuncunun kimliği
        self.zaman = 0.0                        # animasyon saati (ms)
        self.plan = []                          # [(zaman, işlem, süre), ...]
        self.kamera_x = BOY / 2
        self.yazi = None                        # (metin, renk, bitiş zamanı)
        self.hucum_eden = None
        self.ofsayt = False                     # atak sırasında ofsayt çizgisi görünsün mü
        self.ozel_hedef = {}                    # duran toplarda oyuncuların gideceği yerler
        self.kayit = deque(maxlen=TEKRAR_KARE)  # tekrar için son karelerin görüntüsü
        self.tekrar = None                      # oynatılan tekrar kareleri
        self.tekrar_sira = 0
        self.gol_bekliyor = False
        self.gol_karesi = None                  # tekrarın biteceği kare (gol anı)
        self.sevinc = None                      # (golcü kimliği, kale x) gol sevinci
        self.calisiyor = True
        hakem = {"id": "hakem", "forma_no": "", "ad": "Hakem", "mevki": "HK"}
        self.hakem = Oyuncu3D(hakem, "hakem", (BOY / 2, EN / 2 - 8), "#111111", "#f2c12e")
        self.tabela_yazilari = (motor.takim["ev"].upper(), "LİG SİMÜLATÖRÜ", self.stadyum_adi.upper(), "FAIR PLAY")
        # Maç analizi: ısı haritası, pas ağı, ortalama konumlar
        self.isi = {t: [[0] * ISI_EN for i in range(ISI_BOY)] for t in ("ev", "dep")}
        self.paslar = {"ev": {}, "dep": {}}
        self.konum_toplam = {}
        self.kare_sayaci = 0
        self.kadro_esitle()
        self.bind("<Configure>", lambda olay: self.ciz())
        self.after(KARE_MS, self.kare)

    # -------------------------------------------------------- kadrolar

    def metre(self, taraf, x, y):
        """Taktik koordinatı (0-100, x rakip kaleye doğru) -> saha metresi. Ev sahibi sağa hücum eder."""
        if taraf == "ev":
            return x * BOY / 100 * 0.96 + 2, y * EN / 100
        return BOY - (x * BOY / 100 * 0.96 + 2), EN - y * EN / 100

    def kadro_esitle(self):
        """Sahadaki oyuncuları motorla eşitler (değişiklik ve kırmızı kartlardan sonra)."""
        yeni = {}
        for taraf in ("ev", "dep"):
            onbir = [self.durum["oyuncular"][i] for i in self.motor.sahada[taraf]]
            noktalar = yerlesim(self.durum, self.motor.takim[taraf], onbir)
            for oyuncu in onbir:
                temel = self.metre(taraf, *noktalar[oyuncu["id"]])
                if oyuncu["id"] in self.oyuncular:
                    o = self.oyuncular[oyuncu["id"]]
                    o.temel = temel
                else:
                    o = Oyuncu3D(oyuncu, taraf, temel, *self.renkler[taraf])
                    if self.oyuncular:      # sonradan giren oyuncu kenar çizgisinden gelir
                        o.x, o.y = BOY / 2, -1
                yeni[oyuncu["id"]] = o
        self.oyuncular = yeni
        if self.sahip not in self.oyuncular:
            self.sahip = None

    def takim(self, taraf):
        return [o for o in self.oyuncular.values() if o.taraf == taraf]

    def hucum_yonu(self, taraf):
        return 1 if taraf == "ev" else -1

    def mesgul(self):
        """Gol tekrarı oynarken pencere maçı ilerletmesin."""
        return self.tekrar is not None or self.gol_bekliyor

    # -------------------------------------------------------- bir dakikanın planı

    def dakika(self, olaylar, sure_ms):
        """Motorun bu dakikadaki olaylarını sure_ms uzunluğunda bir animasyona çevirir."""
        self.kadro_esitle()
        if not self.gol_bekliyor:
            self.kayit.clear()          # tekrar sadece bu dakikanın pozisyonunu gösterir
        self.plan = []
        self.ozel_hedef = {}
        self.ofsayt = False
        bas = self.zaman
        firsat = next((olay for olay in olaylar if olay[0] in ("gol", "firsat")), None)
        duran = next((olay for olay in olaylar if olay[0] in ("korner", "serbest_vurus")), None)
        if firsat:
            taraf = firsat[1]
        elif duran:
            taraf = duran[1]
        else:
            taraf = "ev" if random.random() < self.motor.topla_oynama() / 100 else "dep"
        self.hucum_eden = taraf
        yon = self.hucum_yonu(taraf)
        takim = self.takim(taraf)
        if not takim:
            return
        orta_sahalar = [o for o in takim if o.mevki in ("OS", "DF")] or takim
        forvetler = [o for o in takim if o.mevki in ("FV", "OS")] or takim
        kale_x = BOY if taraf == "ev" else 0

        adimlar = []
        if firsat:
            sutcu_id = self.motor.goller[-1][2] if firsat[0] == "gol" and self.motor.goller else \
                (firsat[2].split("|")[2] if firsat[0] == "firsat" else None)
            sutcu = self.oyuncular.get(sutcu_id) or random.choice(forvetler)
            sonuc = "gol" if firsat[0] == "gol" else firsat[2].split("|")[1]
            if random.random() < 0.22:
                # Pozisyon kornerden gelir
                adimlar += self.korner_adimlari(taraf, takim, kale_x, sutcu)
                adimlar.append(("sut", sutcu, sonuc))
            else:
                self.ofsayt = True
                adimlar.append(("pas", random.choice(orta_sahalar), None))
                adimlar.append(("pas", random.choice(forvetler), (BOY / 2 + yon * random.uniform(20, 30),
                                                                   random.uniform(18, 50))))
                adimlar.append(("pas", sutcu, (BOY / 2 + yon * random.uniform(33, 40), random.uniform(24, 44))))
                adimlar.append(("sut", sutcu, sonuc))
        elif duran and duran[0] == "korner":
            hedef = random.choice(forvetler)
            adimlar += self.korner_adimlari(taraf, takim, kale_x, hedef)
            adimlar.append(("uzaklastir", None, None))
        elif duran:
            adimlar += self.serbest_vurus_adimlari(taraf, takim, kale_x)
        else:
            for i in range(random.randint(3, 4)):
                adimlar.append(("pas", random.choice(takim), None))

        dilim = sure_ms * 0.88 / len(adimlar)
        for i, adim in enumerate(adimlar):
            self.plan.append((bas + i * dilim, adim, dilim))

        # Kart, sakatlık, değişiklik yazıları
        for tur, taraf_, aciklama in olaylar:
            takim_adi = self.motor.takim[taraf_] if taraf_ else ""
            if tur == "kart":
                self.plan.append((bas + sure_ms * 0.3, ("yazi", f"■  {aciklama} sarı kart", "#f2c12e"), 1600))
            elif tur == "kirmizi":
                self.plan.append((bas + sure_ms * 0.3, ("yazi", f"■  {aciklama} kırmızı kart!", "#ff5b5b"), 2200))
            elif tur == "sakatlik":
                self.plan.append((bas + sure_ms * 0.4, ("yazi", f"✚  {aciklama}", "#ff9a8a"), 2000))
            elif tur == "degisiklik":
                self.plan.append((bas + sure_ms * 0.5, ("yazi", f"⇄  {takim_adi}: {aciklama}", "#8fb8de"), 2000))
            elif tur == "bilgi" and self.motor.dakika in (45, 90):
                self.plan.append((bas, ("yazi", aciklama, "#ffd36a"), 2500))
        self.plan.sort(key=lambda kayit: kayit[0])

    def korner_adimlari(self, taraf, takim, kale_x, hedef):
        """Korner: atan oyuncu köşe bayrağına gider, oyuncular ceza sahasına dolar, orta yapılır."""
        yon = self.hucum_yonu(taraf)
        kose = (kale_x - yon * 0.5, random.choice((0.5, EN - 0.5)))
        adaylar = [o for o in takim if o.mevki != "KL" and o is not hedef] or takim
        atan = min(adaylar, key=lambda o: math.dist((o.x, o.y), kose))
        for o in self.oyuncular.values():
            if o.mevki == "KL" or o is atan:
                continue
            if o.taraf == taraf and o.mevki == "DF" and random.random() < 0.5:
                continue                     # bazı defansçılar geride kalır
            self.ozel_hedef[o.id] = (kale_x - yon * random.uniform(5, 15), random.uniform(EN / 2 - 12, EN / 2 + 12))
        self.ozel_hedef[atan.id] = kose
        nokta = (kale_x - yon * random.uniform(6, 10), random.uniform(EN / 2 - 6, EN / 2 + 6))
        self.ozel_hedef[hedef.id] = nokta
        return [("duran_top", atan, kose, "KORNER"), ("orta", hedef, nokta)]

    def serbest_vurus_adimlari(self, taraf, takim, kale_x):
        """Serbest vuruş: top kaleye 22-30 m uzağa konur, savunma baraj kurar, şut çekilir."""
        yon = self.hucum_yonu(taraf)
        nokta = (kale_x - yon * random.uniform(22, 30), random.uniform(EN / 2 - 14, EN / 2 + 14))
        kullanan = max((o for o in takim if o.mevki != "KL"), key=lambda o: (o.mevki == "OS", o.no))
        self.ozel_hedef[kullanan.id] = (nokta[0] - yon * 1.0, nokta[1])
        savunanlar = sorted((o for o in self.oyuncular.values() if o.taraf != taraf and o.mevki != "KL"),
                            key=lambda o: math.dist((o.x, o.y), nokta))[:4]
        # Baraj: topla kale arasındaki doğruda, 9.15 m uzakta
        dx, dy = kale_x - nokta[0], EN / 2 - nokta[1]
        uzunluk = math.hypot(dx, dy)
        bx, by = nokta[0] + dx / uzunluk * 9.15, nokta[1] + dy / uzunluk * 9.15
        for i, o in enumerate(savunanlar):
            self.ozel_hedef[o.id] = (bx, by - 1.5 + i * 1.0)
        sonuc = "kurtaris" if random.random() < 0.55 else "disari"
        return [("duran_top", kullanan, nokta, "SERBEST VURUŞ"), ("bekle", None, None), ("sut", kullanan, sonuc)]

    def islem_yap(self, islem, sure):
        tur = islem[0]
        if tur == "pas":
            alan, hedef = islem[1], islem[2]
            if hedef is None:
                hedef = (alan.x + self.hucum_yonu(alan.taraf) * random.uniform(2, 8), alan.y + random.uniform(-5, 5))
            nokta = (max(1, min(BOY - 1, hedef[0])), max(1, min(EN - 1, hedef[1])))
            mesafe = math.dist(self.top[:2], nokta)
            self.top_at(nokta, sure * 0.8, yukseklik=min(6, mesafe / 8) if mesafe > 22 else 0.3)
            self.pas_kaydet(alan)
            self.ozel_hedef[alan.id] = nokta
            self.sahip = alan.id
        elif tur == "duran_top":
            kullanan, nokta, baslik = islem[1], islem[2], islem[3]
            self.top_hareket = None
            self.top = [nokta[0], nokta[1], 0.0]
            kullanan.x, kullanan.y = nokta[0] - self.hucum_yonu(kullanan.taraf) * 0.8, nokta[1]
            self.sahip = None
            self.yazi = (baslik, "#ffd36a", self.zaman + sure * 0.9)
        elif tur == "orta":
            hedef, nokta = islem[1], islem[2]
            self.top_at(nokta, sure * 0.75, yukseklik=7.5, son_z=2.2)
            self.sahip = hedef.id
        elif tur == "uzaklastir":
            savunan = min((o for o in self.oyuncular.values() if o.taraf != self.hucum_eden and o.mevki != "KL"),
                          key=lambda o: math.dist((o.x, o.y), self.top[:2]), default=None)
            nokta = (BOY / 2 + random.uniform(-12, 12), random.uniform(10, EN - 10))
            self.top_at(nokta, sure * 0.8, yukseklik=9)
            self.sahip = savunan.id if savunan else None
            self.yazi = ("Savunma uzaklaştırdı", "#c9c9c9", self.zaman + 1200)
            self.ozel_hedef = {}
        elif tur == "sut":
            self.sut_cek(islem[1], islem[2], sure)
        elif tur == "yazi":
            self.yazi = (islem[1], islem[2], self.zaman + sure)

    def sut_cek(self, sutcu, sonuc, sure):
        kale_x = BOY if sutcu.taraf == "ev" else 0
        if sonuc == "gol":
            nokta = (kale_x + (1.2 if kale_x else -1.2), random.uniform(30.8, 37.2))
            self.top_at(nokta, sure * 0.5, yukseklik=random.uniform(0.6, 2.0), son_z=random.uniform(0.3, 1.8))
            self.yazi = ("GOOOL!  " + sutcu.ad, "#ffffff", self.zaman + 2600)
            self.gol_bekliyor = True
            self.sevinc = (sutcu.id, kale_x)
        elif sonuc == "kurtaris":
            kaleci = next((o for o in self.oyuncular.values() if o.mevki == "KL" and o.taraf != sutcu.taraf), None)
            nokta = (kaleci.x, kaleci.y + random.choice((-2.2, 2.2))) if kaleci else (kale_x, EN / 2)
            self.top_at(nokta, sure * 0.5, yukseklik=1.2)
            if kaleci:                       # kaleci topa doğru uçar
                kaleci.dalis = self.zaman + sure * 0.5 + 500
                kaleci.dalis_yon = 1 if nokta[1] > kaleci.y else -1
            self.yazi = (f"Kurtarış!  ({sutcu.ad} şut)", "#9fd3ff", self.zaman + 1500)
            if kaleci:
                self.sahip = kaleci.id
        else:
            nokta = (kale_x + (2.5 if kale_x else -2.5),
                     random.choice((random.uniform(22, 29), random.uniform(39, 46))))
            self.top_at(nokta, sure * 0.5, yukseklik=3.0)
            self.yazi = (f"Az farkla dışarı  ({sutcu.ad})", "#c9c9c9", self.zaman + 1500)
        if sonuc != "kurtaris":
            self.sahip = None
        self.ofsayt = False

    def pas_kaydet(self, alan):
        """Pas ağı için: aynı takımda topu veren -> alan sayılır."""
        veren = self.oyuncular.get(self.sahip)
        if veren is not None and veren.taraf == alan.taraf and veren is not alan:
            anahtar = f"{veren.id}|{alan.id}"
            self.paslar[alan.taraf][anahtar] = self.paslar[alan.taraf].get(anahtar, 0) + 1

    def top_at(self, nokta, sure, yukseklik=0.3, son_z=0.0):
        self.top_hareket = (tuple(self.top), (nokta[0], nokta[1], son_z), self.zaman, max(120, sure), yukseklik)

    def santra(self):
        """Gol sonrası top orta noktaya döner, oyuncular yerlerine."""
        self.top = [BOY / 2, EN / 2, 0.0]
        self.top_hareket = None
        self.sahip = None
        self.ozel_hedef = {}
        for o in self.oyuncular.values():
            o.x, o.y = o.temel[0] + (-3 if o.taraf == "ev" else 3), o.temel[1]
        self.sevinc = None
        self.gol_karesi = None

    # -------------------------------------------------------- kare döngüsü

    def kare(self):
        if not self.calisiyor or not self.winfo_exists():
            return
        if self.tekrar is not None:
            self.tekrar_karesi()
        else:
            self.zaman += KARE_MS
            while self.plan and self.plan[0][0] <= self.zaman:
                zaman, islem, sure = self.plan.pop(0)
                self.islem_yap(islem, sure)
            self.top_guncelle()
            self.oyunculari_guncelle()
            self.kayit.append((tuple(self.top), {o.id: (o.x, o.y) for o in self.oyuncular.values()}))
            self.analiz_kaydet()
            self.ciz()
        self.after(KARE_MS, self.kare)

    def tekrar_karesi(self):
        """Gol tekrarı: kaydedilen kareler yarı hızda gösterilir."""
        sira = self.tekrar_sira // 2
        if sira >= len(self.tekrar):
            self.tekrar = None
            self.gol_bekliyor = False
            self.santra()
            self.ciz()
            return
        top, konumlar = self.tekrar[sira]
        gercek = (list(self.top), {o.id: (o.x, o.y) for o in self.oyuncular.values()})
        self.top = list(top)
        for oyuncu_id, (x, y) in konumlar.items():
            if oyuncu_id in self.oyuncular:
                self.oyuncular[oyuncu_id].x, self.oyuncular[oyuncu_id].y = x, y
        self.ciz(tekrar=True)
        self.top = gercek[0]
        for oyuncu_id, (x, y) in gercek[1].items():
            self.oyuncular[oyuncu_id].x, self.oyuncular[oyuncu_id].y = x, y
        self.tekrar_sira += 1

    def top_guncelle(self):
        if self.top_hareket is None:
            sahip = self.oyuncular.get(self.sahip)
            if sahip:
                yon = self.hucum_yonu(sahip.taraf)
                self.top = [sahip.x + yon * 0.6, sahip.y, 0.1]
            return
        bas, son, zaman_bas, sure, yukseklik = self.top_hareket
        oran = min(1.0, (self.zaman - zaman_bas) / sure)
        # Yerden giden top sürtünmeyle yavaşlar; havadaki top düz gider
        yatay = 1 - (1 - oran) ** 2 if yukseklik <= 0.6 else oran
        self.top[0] = bas[0] + (son[0] - bas[0]) * yatay
        self.top[1] = bas[1] + (son[1] - bas[1]) * yatay
        self.top[2] = bas[2] + (son[2] - bas[2]) * oran + 4 * yukseklik * oran * (1 - oran)
        if oran >= 1:
            self.top_hareket = None
            if self.gol_bekliyor and (self.top[0] <= 0 or self.top[0] >= BOY):
                self.gol_karesi = len(self.kayit)
                self.sevinci_baslat()
                self.after(2200, self.tekrari_baslat)
            elif yukseklik > 1.5 and not self.gol_bekliyor:
                # Havadan inen top bir kez seker
                dx, dy = son[0] - bas[0], son[1] - bas[1]
                uzunluk = max(0.1, math.hypot(dx, dy))
                hedef = (max(0.5, min(BOY - 0.5, son[0] + dx / uzunluk * 2.5)),
                         max(0.5, min(EN - 0.5, son[1] + dy / uzunluk * 2.5)))
                self.top_hareket = (tuple(self.top), (hedef[0], hedef[1], 0.0), self.zaman, 320, yukseklik * 0.18)

    def sevinci_baslat(self):
        """Golcü köşe bayrağına koşar, takım arkadaşları ona doğru gelir, rakipler yerine döner."""
        golcu_id, kale_x = self.sevinc
        golcu = self.oyuncular.get(golcu_id)
        if golcu is None:
            return
        kose = (kale_x - (4 if kale_x else -4), 3 if golcu.y < EN / 2 else EN - 3)
        self.ozel_hedef = {golcu.id: kose}
        for o in self.oyuncular.values():
            if o.taraf == golcu.taraf and o.mevki != "KL" and o is not golcu:
                self.ozel_hedef[o.id] = (kose[0] - (kale_x and 1 or -1) * random.uniform(2, 7),
                                         kose[1] + random.uniform(-5, 5) * (1 if kose[1] < EN / 2 else -1))
            elif o.taraf != golcu.taraf:
                self.ozel_hedef[o.id] = o.temel

    def tekrari_baslat(self):
        if self.calisiyor and self.gol_bekliyor and self.tekrar is None:
            kareler = list(self.kayit)
            son = min(len(kareler), (self.gol_karesi or len(kareler)) + 10)
            self.tekrar = kareler[:son]
            self.tekrar_sira = 0

    def oyunculari_guncelle(self):
        tx, ty = self.top[0], self.top[1]
        adim = OYUNCU_HIZI * KARE_MS / 1000
        savunanlar = sorted((o for o in self.oyuncular.values() if o.taraf != self.hucum_eden and o.mevki != "KL"),
                            key=lambda o: math.dist((o.x, o.y), (tx, ty)))
        presciler = {o.id for o in savunanlar[:2]} if not self.ozel_hedef or self.ofsayt else set()
        # Savunma hattı: her takımın defansçıları aynı hizada durur
        hatlar = {}
        for taraf in ("ev", "dep"):
            defanslar = [o for o in self.oyuncular.values() if o.taraf == taraf and o.mevki == "DF"]
            if defanslar:
                yon = self.hucum_yonu(taraf)
                ileri = 7 if taraf == self.hucum_eden else -6
                hatlar[taraf] = sum(o.temel[0] for o in defanslar) / len(defanslar) + yon * ileri + (tx - BOY / 2) * 0.38
        for o in self.oyuncular.values():
            yon = self.hucum_yonu(o.taraf)
            if o.id in self.ozel_hedef:
                hedef = self.ozel_hedef[o.id]
            elif o.id == self.sahip and self.top_hareket is None:
                hedef = (o.x + yon * 0.25, o.y)          # topla ilerler
            elif o.mevki == "KL":
                kale_x = 2 if o.taraf == "ev" else BOY - 2
                yakin = abs(tx - kale_x) < 35
                hedef = (kale_x + yon * (3 if yakin else 0), EN / 2 + (ty - EN / 2) * 0.15)
            elif o.id in presciler:
                hedef = (tx, ty)                          # topa en yakın iki savunmacı pres yapar
            else:
                ileri = 7 if o.taraf == self.hucum_eden else -6
                hedef = (o.temel[0] + yon * ileri + (tx - BOY / 2) * 0.38, o.temel[1] + (ty - EN / 2) * 0.22)
                if o.mevki == "DF" and o.taraf in hatlar:
                    hedef = (hatlar[o.taraf], hedef[1])
                rakip = "dep" if o.taraf == "ev" else "ev"
                if self.ofsayt and o.taraf == self.hucum_eden and o.mevki == "FV" and rakip in hatlar:
                    # Forvet ofsayta düşmeden savunma hattının hemen önünde bekler
                    hedef = (hatlar[rakip] - yon * 0.8, hedef[1])
            self.yuru(o, hedef, adim * (0.75 if o.id in presciler else 1.0))
        # Hakem oyunun çaprazında, topa 15 m uzakta durur
        yon = self.hucum_yonu(self.hucum_eden) if self.hucum_eden else 1
        self.yuru(self.hakem, (max(5, min(BOY - 5, tx - yon * 10)), max(4, min(EN - 4, ty + 11))), adim * 0.9)

    def yuru(self, o, hedef, hiz):
        """Oyuncuyu hedefine doğru en fazla 'hiz' metre götürür; koşu animasyonunun fazını ilerletir."""
        dx, dy = hedef[0] - o.x, hedef[1] - o.y
        mesafe = math.hypot(dx, dy)
        once = (o.x, o.y)
        if mesafe > 0.05:
            k = min(1.0, hiz / mesafe)
            o.x += dx * k
            o.y += dy * k
        o.x = max(-1, min(BOY + 1, o.x))
        o.y = max(-1.5, min(EN + 1, o.y))
        o.hiz = math.dist(once, (o.x, o.y))
        o.faz += o.hiz * 1.9

    def analiz_kaydet(self):
        """Her 5 karede bir oyuncu konumlarını ısı haritasına ve ortalamaya ekler."""
        self.kare_sayaci += 1
        if self.kare_sayaci % 5:
            return
        for o in self.oyuncular.values():
            satir = max(0, min(ISI_BOY - 1, int(o.x / 5)))
            sutun = max(0, min(ISI_EN - 1, int(o.y / 5)))
            self.isi[o.taraf][satir][sutun] += 1
            toplam = self.konum_toplam.setdefault(o.id, [0.0, 0.0, 0])
            toplam[0] += o.x
            toplam[1] += o.y
            toplam[2] += 1

    def analiz(self):
        """Maç sonu analizi (maç kaydına eklenir): ısı haritası, pas ağı, ortalama konumlar."""
        return {"isi": self.isi,
                "paslar": {t: [[*k.split("|"), n] for k, n in p.items()] for t, p in self.paslar.items()},
                "konumlar": {i: [round(t[0] / t[2], 1), round(t[1] / t[2], 1)] for i, t in self.konum_toplam.items()
                             if t[2]},
                "stadyum": self.stadyum_adi, "seyirci": self.seyirci}

    # -------------------------------------------------------- çizim

    def izdusum(self, x, y, z=0.0):
        """Saha noktasını ekrana düşürür. Döndürür: (ekran_x, ekran_y, ölçek px/m)"""
        g, h = self.winfo_width(), self.winfo_height()
        derinlik = y - KAMERA_Y
        odak = h * 0.74 / (KAMERA_Z * (1 / (0 - KAMERA_Y) - 1 / (EN + 4 - KAMERA_Y)))
        ufuk = h * 0.96 - KAMERA_Z * odak / (0 - KAMERA_Y)
        olcek = odak / derinlik
        return g / 2 + (x - self.kamera_x) * olcek, ufuk + (KAMERA_Z - z) * olcek, olcek

    def cokgen(self, noktalar, **ayarlar):
        duz = []
        for x, y in noktalar:
            sx, sy, olcek = self.izdusum(x, y)
            duz += [sx, sy]
        self.create_polygon(duz, **ayarlar)

    def cizgi(self, noktalar, z=0.0, **ayarlar):
        duz = []
        for x, y in noktalar:
            sx, sy, olcek = self.izdusum(x, y, z)
            duz += [sx, sy]
        self.create_line(duz, **ayarlar)

    def ciz(self, tekrar=False):
        if self.winfo_width() < 50:
            return
        g = self.winfo_width()
        onu = self.hucum_yonu(self.hucum_eden) * 7 if self.hucum_eden and not tekrar else 0
        hedef_x = max(16, min(BOY - 16, self.top[0] + onu))
        self.kamera_x += (hedef_x - self.kamera_x) * (0.25 if tekrar else 0.08)
        self.delete("all")
        h = self.winfo_height()
        self.create_rectangle(0, 0, g, h, fill="#141d24", outline="")
        self.tribun_ciz()
        self.panolar_ciz()
        self.cokgen([(-4, -4), (BOY + 4, -4), (BOY + 4, EN + 4), (-4, EN + 4)], fill=CIM2, outline="")
        serit = BOY / 14
        for i in range(0, 14, 2):
            self.cokgen([(i * serit, -4), ((i + 1) * serit, -4), ((i + 1) * serit, EN + 4), (i * serit, EN + 4)],
                        fill=CIM1, outline="")
        k = 2
        self.cizgi([(0, 0), (BOY, 0), (BOY, EN), (0, EN), (0, 0)], fill=CIZGI, width=k)
        self.cizgi([(BOY / 2, 0), (BOY / 2, EN)], fill=CIZGI, width=k)
        cember = [(BOY / 2 + 9.15 * math.cos(a / 24 * math.tau), EN / 2 + 9.15 * math.sin(a / 24 * math.tau))
                  for a in range(25)]
        self.cizgi(cember, fill=CIZGI, width=k)
        for kale_x, yon in ((0, 1), (BOY, -1)):
            self.cizgi([(kale_x, EN / 2 - 20.15), (kale_x + yon * 16.5, EN / 2 - 20.15),
                        (kale_x + yon * 16.5, EN / 2 + 20.15), (kale_x, EN / 2 + 20.15)], fill=CIZGI, width=k)
            self.cizgi([(kale_x, EN / 2 - 9.15), (kale_x + yon * 5.5, EN / 2 - 9.15),
                        (kale_x + yon * 5.5, EN / 2 + 9.15), (kale_x, EN / 2 + 9.15)], fill=CIZGI, width=k)
            for kose_y in (0, EN):       # köşe bayrakları
                p1, p2 = self.izdusum(kale_x, kose_y, 0), self.izdusum(kale_x, kose_y, 1.5)
                self.create_line(p1[0], p1[1], p2[0], p2[1], fill="#dddddd", width=1)
                self.create_polygon(p2[0], p2[1], p2[0] + 6 * yon, p2[1] + 3, p2[0], p2[1] + 6, fill="#ffcc33")
        if self.ofsayt and not tekrar:
            self.ofsayt_cizgisi()

        # Kaleler, oyuncular ve top derinliğe göre (uzaktan yakına) çizilir
        nesneler = [("kale", 0), ("kale", BOY)]
        nesneler += [("oyuncu", o) for o in self.oyuncular.values()] + [("oyuncu", self.hakem)]
        nesneler.append(("top",))

        def derinlik(n):
            if n[0] == "oyuncu":
                return n[1].y
            if n[0] == "top":
                return self.top[1]
            return EN / 2 + 3.66

        for n in sorted(nesneler, key=derinlik, reverse=True):
            if n[0] == "kale":
                self.kale_ciz(n[1])
            elif n[0] == "oyuncu":
                self.oyuncu_ciz(n[1])
            else:
                self.top_ciz()
        self.yazilari_ciz(tekrar)

    def tribun_ciz(self):
        """Arka tribün: ev sahibi renklerinde seyirci noktaları."""
        g = self.winfo_width()
        sx, sy, o = self.izdusum(0, EN + 4)
        self.create_rectangle(0, 0, g, sy, fill="#1b2630", outline="")
        ana, ikinci = self.renkler["ev"]
        ust = max(0, sy - 70)
        for x, y, ev_mi in self.tribun:
            px, py = x * g, ust + y * (sy - ust - 6)
            renk = (ana if x < 0.5 else ikinci) if ev_mi else "#55606b"
            self.create_rectangle(px, py, px + 3, py + 3, fill=renk, outline="")
        self.create_rectangle(0, sy - 8, g, sy, fill="#0f1418", outline="")

    def panolar_ciz(self):
        """Uzak yan çizginin arkasındaki LED reklam panoları."""
        ana, ikinci = self.renkler["ev"]
        parca = BOY / 6
        for i in range(-1, 7):
            x1, x2 = i * parca, (i + 1) * parca - 0.4
            a, b = self.izdusum(x1, EN + 3.2, 0), self.izdusum(x2, EN + 3.2, 0)
            c, d = self.izdusum(x2, EN + 3.2, 1.0), self.izdusum(x1, EN + 3.2, 1.0)
            renk = ("#0b2742", ana, "#1a1a1a", ikinci)[i % 4]
            self.create_polygon(a[0], a[1], b[0], b[1], c[0], c[1], d[0], d[1], fill=renk, outline="#000000")
            yazi_rengi = saha.numara_rengi(renk) if renk.startswith("#") and len(renk) == 7 else "white"
            self.create_text((a[0] + b[0]) / 2, (a[1] + d[1]) / 2, text=self.tabela_yazilari[i % 4],
                             fill=yazi_rengi, font=(KALIN_YAZI_TIPI, max(6, int(a[2] * 0.55))))

    def ofsayt_cizgisi(self):
        """Savunmanın sondan ikinci oyuncusunun hizasında kesikli ofsayt çizgisi."""
        savunan = "dep" if self.hucum_eden == "ev" else "ev"
        xler = sorted((o.x for o in self.oyuncular.values() if o.taraf == savunan), reverse=(savunan == "dep"))
        if len(xler) >= 2:
            self.cizgi([(xler[1], 0), (xler[1], EN)], fill="#ffd36a", width=2, dash=(6, 4))

    def kale_ciz(self, x):
        derin = -2 if x == 0 else 2
        a, b = EN / 2 - 3.66, EN / 2 + 3.66
        for yy in (a, b):
            p1 = self.izdusum(x, yy, 0)
            p2 = self.izdusum(x, yy, 2.44)
            self.create_line(p1[0], p1[1], p2[0], p2[1], fill="white", width=max(2, p1[2] * 0.12))
        u1 = self.izdusum(x, a, 2.44)
        u2 = self.izdusum(x, b, 2.44)
        self.create_line(u1[0], u1[1], u2[0], u2[1], fill="white", width=max(2, u1[2] * 0.12))
        for yy in (a, b):                # file
            p = self.izdusum(x, yy, 2.44)
            q = self.izdusum(x + derin, yy, 0)
            self.create_line(p[0], p[1], q[0], q[1], fill="#9aa8a0", width=1)
        q1, q2 = self.izdusum(x + derin, a, 0), self.izdusum(x + derin, b, 0)
        self.create_line(q1[0], q1[1], q2[0], q2[1], fill="#9aa8a0", width=1)
        # File ağı: arka yüzeyde dikey ve yatay ipler
        for i in range(1, 8):
            yy = a + (b - a) * i / 8
            p, q = self.izdusum(x + derin * 0.5, yy, 2.2), self.izdusum(x + derin, yy, 0)
            self.create_line(p[0], p[1], q[0], q[1], fill="#7f8c85", width=1)
        for z in (0.6, 1.2, 1.8):
            k = 1 - z / 2.44
            p, q = self.izdusum(x + derin * k, a, z), self.izdusum(x + derin * k, b, z)
            self.create_line(p[0], p[1], q[0], q[1], fill="#7f8c85", width=1)

    def oyuncu_ciz(self, o):
        """Oyuncuyu koşu animasyonuyla çizer: bacaklar ve kollar fazla birlikte sallanır."""
        ayak = self.izdusum(o.x, o.y, 0)
        olcek = ayak[2]
        if ayak[0] < -40 or ayak[0] > self.winfo_width() + 40:
            return
        en = max(4, 0.62 * olcek * FIGUR)
        sx = ayak[0]
        self.create_oval(sx - en * 0.9, ayak[1] - en * 0.25, sx + en * 0.9, ayak[1] + en * 0.25,
                         fill="#1d4d27", outline="")
        if o.dalis > self.zaman:
            # Kaleci yatay uçuşta
            govde_y = self.izdusum(o.x, o.y, 0.6)[1]
            uzun = en * 2.6
            x1 = sx if o.dalis_yon > 0 else sx - uzun
            self.create_rectangle(x1, govde_y - en * 0.4, x1 + uzun, govde_y + en * 0.4, fill=o.renk, outline=o.kenar)
            bas_x = x1 + uzun if o.dalis_yon > 0 else x1
            self.create_oval(bas_x - en * 0.35, govde_y - en * 0.35, bas_x + en * 0.35, govde_y + en * 0.35,
                             fill=o.ten, outline="")
            return
        kalca = self.izdusum(o.x, o.y, 0.95 * FIGUR)[1]
        diz = self.izdusum(o.x, o.y, 0.5 * FIGUR)[1]
        omuz = self.izdusum(o.x, o.y, 1.45 * FIGUR)[1]
        bas = self.izdusum(o.x, o.y, 1.7 * FIGUR)[1]
        hareket = min(1.0, o.hiz / (OYUNCU_HIZI * KARE_MS / 1000) * 1.3)
        salinim = math.sin(o.faz) * en * 0.55 * hareket
        kalin = max(2, en * 0.32)
        sort_rengi = "#1b1b1b" if o.renk != "#1b1b1b" else "#eeeeee"
        if o.taraf == "hakem":
            sort_rengi = "#111111"
        for yon in (1, -1):              # bacaklar: uyluk (şort rengi) ve baldır (çorap rengi)
            diz_x = sx + yon * salinim * 0.5
            ayak_x = sx + yon * salinim
            self.create_line(sx + yon * en * 0.18, kalca, diz_x + yon * en * 0.15, diz, fill=sort_rengi, width=kalin)
            self.create_line(diz_x + yon * en * 0.15, diz, ayak_x + yon * en * 0.1, ayak[1], fill=o.kenar, width=kalin)
            self.create_oval(ayak_x + yon * en * 0.1 - kalin * 0.6, ayak[1] - kalin * 0.4,
                             ayak_x + yon * en * 0.1 + kalin * 0.6, ayak[1] + kalin * 0.3, fill="#111111", outline="")
        self.create_rectangle(sx - en * 0.5, kalca - en * 0.45, sx + en * 0.5, kalca + en * 0.05, fill=sort_rengi,
                              outline="")
        self.create_rectangle(sx - en * 0.55, omuz, sx + en * 0.55, kalca - en * 0.35, fill=o.renk, outline=o.kenar)
        dirsek_y = (omuz + kalca) / 2
        for yon in (1, -1):              # kollar bacakların tersine sallanır
            el_x = sx + yon * en * 0.62 - yon * salinim * 0.4
            self.create_line(sx + yon * en * 0.55, omuz + kalin * 0.3, el_x, dirsek_y + en * 0.25, fill=o.renk,
                             width=max(2, kalin * 0.8))
            self.create_oval(el_x - kalin * 0.35, dirsek_y + en * 0.25 - kalin * 0.35, el_x + kalin * 0.35,
                             dirsek_y + en * 0.25 + kalin * 0.35, fill=o.ten, outline="")
        r = max(2, en * 0.32)
        self.create_oval(sx - r, bas - r, sx + r, bas + r, fill=o.ten, outline="")
        self.create_arc(sx - r, bas - r, sx + r, bas + r, start=10, extent=160, fill=o.sac, outline="")
        if olcek * FIGUR > 9 and o.no != "":
            self.create_text(sx, (omuz + kalca) / 2 - en * 0.15, text=str(o.no), fill=saha.numara_rengi(o.renk),
                             font=(KALIN_YAZI_TIPI, max(6, int(olcek * 0.35))))
        if (o.id == self.sahip or olcek * FIGUR > 16) and o.taraf != "hakem":
            self.create_text(sx, bas - r - 7, text=o.ad, fill="white", font=(YAZI_TIPI, 8))

    def top_ciz(self):
        x, y, z = self.top
        golge = self.izdusum(x, y, 0)
        top = self.izdusum(x, y, z + 0.11)
        r = max(3, 0.3 * top[2])
        self.create_oval(golge[0] - r, golge[1] - r * 0.35, golge[0] + r, golge[1] + r * 0.35, fill="#1d4d27",
                         outline="")
        self.create_oval(top[0] - r, top[1] - r, top[0] + r, top[1] + r, fill="white", outline="#333333")

    def yazilari_ciz(self, tekrar=False):
        g = self.winfo_width()
        m = self.motor
        skor = f"{m.takim['ev']}  {m.skor['ev']} - {m.skor['dep']}  {m.takim['dep']}    {m.dakika}'"
        self.create_rectangle(10, 10, 20 + len(skor) * 7.2, 36, fill="#0d1318", outline="#2f3b45")
        self.create_text(16, 23, text=skor, anchor="w", fill="white", font=(KALIN_YAZI_TIPI, 10))
        self.create_text(16, 46, text=f"{self.stadyum_adi}  ·  {self.seyirci:,} seyirci".replace(",", "."),
                         anchor="w", fill="#9aa8b4", font=(YAZI_TIPI, 8))
        if tekrar:
            self.create_rectangle(g - 120, 10, g - 10, 38, fill="#b8202a", outline="")
            self.create_text(g - 65, 24, text="▶ TEKRAR", fill="white", font=(KALIN_YAZI_TIPI, 11))
            return
        if self.yazi and self.zaman <= self.yazi[2]:
            metin, renk, son = self.yazi
            buyuk = metin.startswith("GOOOL")
            boyut = 26 if buyuk else 13
            y = 72 if buyuk else 60
            genislik = len(metin) * boyut * 0.72 + 36
            self.create_rectangle(g / 2 - genislik / 2, y - boyut, g / 2 + genislik / 2, y + boyut,
                                  fill="#0d1318", outline=renk, width=2)
            self.create_text(g / 2, y, text=metin, fill=renk, font=(KALIN_YAZI_TIPI, boyut))

    def durdur(self):
        self.calisiyor = False
