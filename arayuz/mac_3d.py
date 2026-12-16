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
# Atmosfer: maç günü ve tarihine göre gece/gündüz ve hava (yağmur, kar); ışık yönüne göre
# oyuncu gölgeleri; üç boyutlu tribünlerde tezahürat yapan seyirci; yan hakemler, teknik
# direktörler ve yedek kulübeleri; vuruş, kafa, kayarak müdahale ve düşme hareketleri.
# Maç boyunca ısı haritası ve pas ağı için oyuncu konumları ve paslar kaydedilir.
#
# Görüntü arayuz/ressam.py ile çizilir: kenarlar yumuşatılır, yarı saydam gölge ve ışık kullanılır.
# Oyuncular eklemli figürlerdir (kalça-diz-ayak, omuz-dirsek-el); koşu döngüsünde dizler bükülür.
#
# Yayın rejisi: dört kamera (otomatik, geniş, yakın, taktik) sağ üstteki düğmelerden seçilir;
# otomatik kamera ceza sahasına yaklaşıldığında ve duran toplarda yakınlaşır. Sağ altta mini
# harita, skor tabelasının altında topla oynama çubuğu bulunur. Ceza sahasındaki faullerden
# penaltı, kurtarış ve aut sonrası kaleci degajı, yan hakemin ofsayt bayrağı, hakemin kart
# göstermesi, oyundan çıkan oyuncunun saha dışına yürümesi, şut izi ve gol konfetisi canlandırılır.
# =============================================================================

import datetime
import math
import random
import tkinter as tk
from collections import deque

from PIL import Image

from oyun import stadyum
from oyun.taktik import yerlesim
from arayuz import saha
from arayuz.ressam import PilTuval, acik, koyu, renk_karis, saydam
from arayuz.tema import KALIN_YAZI_TIPI, YAZI_TIPI

BOY, EN = 105.0, 68.0                  # saha (metre)
KAMERA_Y, KAMERA_Z = -19.0, 15.0       # kamera yan çizginin 19 m dışında, 15 m yükseklikte
KARE_MS = 40                           # 25 kare/saniye
OYUNCU_HIZI = 11.0                     # m/s (animasyon zamanında)
FIGUR = 1.6                            # oyuncular okunaklı olsun diye gerçeğinden büyük çizilir
TEKRAR_KARE = 140                      # tekrar için saklanan en fazla kare (bir maç dakikası + gol sonrası)
ISI_EN, ISI_BOY = 14, 21               # ısı haritası ızgarası (5 m'lik kareler)
TEN = ("#f1cfb6", "#e0ac86", "#c98e66", "#8d5a3b", "#5e3a22")
KALECI_RENKLERI = ("#d9e021", "#21b34b", "#ff7f27", "#8e44ad", "#14a6d9", "#e84393")
TRIBUN_ON, TRIBUN_ARKA = EN + 5, EN + 26     # ana tribünün alt ve üst sırası (y, metre)
# Kameralar: (ad, kamera y, kamera yüksekliği, yakınlaştırma)
KAMERALAR = (("Otomatik", KAMERA_Y, KAMERA_Z, None), ("Geniş", KAMERA_Y, KAMERA_Z, 1.0),
             ("Yakın", KAMERA_Y, KAMERA_Z, 1.75), ("Taktik", -150.0, 170.0, 1.0))
PENALTI_OLASILIGI = 0.08               # gol/fırsatların penaltıdan gelme olasılığı (görsel)
OFSAYT_OLASILIGI = 0.07                # olaysız dakikalarda ofsayt bayrağı kalkma olasılığı (görsel)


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
        self.vurus = 0.0        # topa vurma hareketinin bittiği zaman
        self.vurus_yon = 1
        self.zipla = (0.0, 0.0)  # kafa vuruşu için sıçrama (başlangıç, süre)
        self.kayma = 0.0        # kayarak müdahalenin bittiği zaman
        self.kayma_yon = 1
        self.dusme = 0.0        # faulden sonra yerde kaldığı süre
        self.yon = 1 if taraf != "dep" else -1      # yüzünün baktığı yön (x ekseninde)
        self.kart = None        # hakem: (kart rengi, bitiş zamanı) / yan hakem: bayrak kalkık (bitiş zamanı)
        self.bayrak = 0.0

    def yukseklik(self, zaman):
        """Sıçrarken ayaklarının yerden yüksekliği (metre)."""
        bas, sure = self.zipla
        if sure and bas <= zaman <= bas + sure:
            return 0.75 * math.sin(math.pi * (zaman - bas) / sure)
        return 0.0


class Mac3D(PilTuval, tk.Canvas):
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
        self.kamera = 0                         # KAMERALAR içindeki sıra
        self.yakinlik = 1.0                     # yumuşatılmış yakınlaştırma
        self.kamera_sy = None                   # yakın çekimde dikey takip (ekran y)
        self.sarsinti = 0.0                     # gol anında kamera sarsıntısının bittiği zaman
        self.konfeti = []                       # [x, y, hız, renk, salınım] ekran oranı
        self.top_izi = deque(maxlen=14)         # şutta topun arkasında kalan iz
        self.iz_bitis = 0.0
        self.cikanlar = []                      # kırmızı kart / değişiklikle çıkıp kenara yürüyenler
        self.hakem_hedef = None                 # kart gösterirken hakemin koşacağı yer
        self.kart_bekleyen = None
        self.son_faulcu = None
        self.p = None                           # bu karenin izdüşüm ayarları
        self.onbellek = {}                      # gökyüzü, parıltı, kenar karartması resimleri
        hakem = {"id": "hakem", "forma_no": "", "ad": "Hakem", "mevki": "HK"}
        self.hakem = Oyuncu3D(hakem, "hakem", (BOY / 2, EN / 2 - 8), "#111111", "#f2c12e")
        self.yan_hakemler = [Oyuncu3D({**hakem, "id": "yh1", "ad": "Yan Hakem"}, "hakem", (BOY * 0.75, EN + 0.9),
                                      "#111111", "#f2c12e"),
                             Oyuncu3D({**hakem, "id": "yh2", "ad": "Yan Hakem Iki"}, "hakem", (BOY * 0.25, -0.9),
                                      "#111111", "#f2c12e")]
        self.hocalar = [Oyuncu3D({"id": "td_" + t, "forma_no": "", "ad": motor.takim[t] + " TD", "mevki": "TD"}, "hoca",
                                 (BOY / 2 + (-9 if t == "ev" else 9), EN + 1.3), "#262b30", "#262b30")
                        for t in ("ev", "dep")]
        self.kaleci_renkleri = {}
        kullanilan = [self.renkler["ev"][0], self.renkler["dep"][0]]
        for taraf in ("ev", "dep"):
            renk = next((r for r in KALECI_RENKLERI if all(saha.renk_farki(r, k) > 140 for k in kullanilan)),
                        KALECI_RENKLERI[0])
            self.kaleci_renkleri[taraf] = renk
            kullanilan.append(renk)
        self.atmosfer_hazirla(durum)
        self.file = None                        # golde dalgalanan file: (kale x, zaman)
        self.top_donus = 0.0
        self.duran_kullanan = None
        self.tabela_yazilari = (motor.takim["ev"].upper(), "LİG SİMÜLATÖRÜ", self.stadyum_adi.upper(), "FAIR PLAY")
        # Maç analizi: ısı haritası, pas ağı, ortalama konumlar
        self.isi = {t: [[0] * ISI_EN for i in range(ISI_BOY)] for t in ("ev", "dep")}
        self.paslar = {"ev": {}, "dep": {}}
        self.konum_toplam = {}
        self.kare_sayaci = 0
        self.kadro_esitle()
        self.bind("<Configure>", lambda olay: self.ciz())
        self.bind("<Button-1>", self.tiklandi)
        self.after(KARE_MS, self.kare)

    def atmosfer_hazirla(self, durum):
        """Maçın saati ve havası: hafta içi (Avrupa / kupa) maçları akşam oynanır; kış aylarında
        yağmur ihtimali artar, en soğuk aylarda kar yağabilir."""
        rng = random.Random(f"{self.motor.takim['ev']}|{durum.get('bugun', '')}")
        try:
            tarih = datetime.date.fromisoformat(durum.get("bugun", ""))
        except ValueError:
            tarih = None
        hafta_ici = tarih is not None and tarih.weekday() < 4
        self.gece = hafta_ici or rng.random() < 0.45
        ay = tarih.month if tarih else 9
        sans = rng.random()
        if ay in (12, 1, 2) and sans < 0.08:
            self.hava = "kar"
        elif sans < (0.3 if ay in (10, 11, 12, 1, 2, 3) else 0.1):
            self.hava = "yagmur"
        else:
            self.hava = "acik"
        self.parcaciklar = [[rng.random(), rng.random(), rng.uniform(0.6, 1.4)] for i in range(130)]
        # Seyirci: ana tribün ve kale arkaları; deplasman taraftarı sağ köşede
        self.seyirciler = []
        for i in range(430):
            u, v = rng.uniform(-26, BOY + 26), rng.random()
            taraf = "dep" if u > BOY * 0.82 and not self.motor.tarafsiz else "ev"
            self.seyirciler.append(("ana", u, v, taraf, rng.random() < 0.72, rng.uniform(0, 6.28)))
        for uc in ("sol", "sag"):
            for i in range(110):
                self.seyirciler.append((uc, rng.uniform(-7, EN + 5), rng.random(), "ev", rng.random() < 0.72,
                                        rng.uniform(0, 6.28)))
        self.cosku = {"ev": 0.0, "dep": 0.0}     # taraftarların zıplama zamanı (gol sevinci)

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
                    renk, kenar = self.renkler[taraf]
                    if oyuncu["mevki"] == "KL":
                        renk, kenar = self.kaleci_renkleri[taraf], "#1a1a1a"
                    o = Oyuncu3D(oyuncu, taraf, temel, renk, kenar)
                    if self.oyuncular:      # sonradan giren oyuncu kenar çizgisinden gelir
                        o.x, o.y = BOY / 2, -1
                yeni[oyuncu["id"]] = o
        for oyuncu_id, o in self.oyuncular.items():
            if oyuncu_id not in yeni and o.dusme <= self.zaman:
                o.hiz = 0.0
                self.cikanlar.append(o)          # oyundan çıkan oyuncu kenara yürür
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
        self.hakem_hedef = None
        self.duran_kullanan = None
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
            if random.random() < PENALTI_OLASILIGI:
                # Ceza sahasında faul: penaltı
                adimlar.append(("pas", random.choice(orta_sahalar), None))
                adimlar.append(("pas", sutcu, (kale_x - yon * random.uniform(9, 14), random.uniform(26, 42))))
                adimlar.append(("penalti", sutcu))
                adimlar.append(("noktaya_koy", sutcu))
                adimlar.append(("sut", sutcu, sonuc))
            elif random.random() < 0.22:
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
            if sonuc != "gol":
                adimlar.append(("degaj", taraf, sonuc))
        elif duran and duran[0] == "korner":
            hedef = random.choice(forvetler)
            adimlar += self.korner_adimlari(taraf, takim, kale_x, hedef)
            adimlar.append(("uzaklastir", None, None))
        elif duran:
            adimlar += self.serbest_vurus_adimlari(taraf, takim, kale_x)
            adimlar.append(("degaj", taraf, adimlar[-1][2]))
        elif random.random() < OFSAYT_OLASILIGI and not any(olay[0] in ("kart", "kirmizi") for olay in olaylar):
            # Derin pas, forvet savunmanın arkasına geçmiş: yan hakem bayrağını kaldırır
            self.ofsayt = True
            adimlar.append(("pas", random.choice(orta_sahalar), None))
            kosan = random.choice(forvetler)
            adimlar.append(("pas", kosan, (BOY / 2 + yon * random.uniform(30, 38), random.uniform(15, 53))))
            adimlar.append(("ofsayt", kosan))
        else:
            for i in range(random.randint(3, 4)):
                adimlar.append(("pas", random.choice(takim), None))

        dilim = sure_ms * 0.88 / len(adimlar)
        for i, adim in enumerate(adimlar):
            self.plan.append((bas + i * dilim, adim, dilim))

        # Kart, sakatlık, değişiklik yazıları
        for tur, taraf_, aciklama in olaylar:
            takim_adi = self.motor.takim[taraf_] if taraf_ else ""
            if tur in ("kart", "kirmizi"):
                self.plan.append((bas + sure_ms * 0.3 - 900, ("faul", taraf_), 900))
            if tur in ("kart", "kirmizi"):
                renk = "#f2c12e" if tur == "kart" else "#ff3b3b"
                self.plan.append((bas + sure_ms * 0.3 - 100, ("kart_goster", renk), 2000))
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
            veren = self.oyuncular.get(self.sahip)
            if veren is not None:
                veren.vurus, veren.vurus_yon = self.zaman + 260, 1 if nokta[0] >= veren.x else -1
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
            self.duran_kullanan = kullanan
            self.yazi = (baslik, "#ffd36a", self.zaman + sure * 0.9)
        elif tur == "orta":
            hedef, nokta = islem[1], islem[2]
            self.top_at(nokta, sure * 0.75, yukseklik=7.5, son_z=2.2)
            if self.duran_kullanan is not None:
                self.duran_kullanan.vurus = self.zaman + 300
                self.duran_kullanan.vurus_yon = 1 if nokta[0] >= self.duran_kullanan.x else -1
            hedef.zipla = (self.zaman + sure * 0.75 - 300, 600)       # kafa vuruşu için sıçrar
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
        elif tur == "faul":
            self.faul(islem[1])
        elif tur == "penalti":
            self.penalti(islem[1])
        elif tur == "noktaya_koy":
            kullanan = islem[1]
            yon = self.hucum_yonu(kullanan.taraf)
            nokta = ((BOY if kullanan.taraf == "ev" else 0) - yon * 11, EN / 2)
            self.top_hareket = None
            self.top = [nokta[0], nokta[1], 0.0]
            kullanan.dusme = 0.0
            kullanan.x, kullanan.y = nokta[0] - yon * 1.6, nokta[1]
            self.sahip = None
        elif tur == "degaj":
            self.degaj(islem[1], islem[2], sure)
        elif tur == "ofsayt":
            self.ofsayt_bayragi(islem[1])
        elif tur == "kart_goster":
            self.kart_goster(islem[1], sure)
        elif tur == "yazi":
            self.yazi = (islem[1], islem[2], self.zaman + sure)

    def faul(self, faulcu_taraf):
        """Kart gören takımın oyuncusu topa en yakın rakibe kayarak girer, rakip yere düşer."""
        tx, ty = self.top[0], self.top[1]
        rakipler = [o for o in self.oyuncular.values() if o.taraf != faulcu_taraf and o.mevki != "KL"]
        faulculer = [o for o in self.oyuncular.values() if o.taraf == faulcu_taraf and o.mevki != "KL"]
        if not rakipler or not faulculer:
            return
        dusen = self.oyuncular.get(self.sahip)
        if dusen is None or dusen.taraf == faulcu_taraf or dusen.mevki == "KL":
            dusen = min(rakipler, key=lambda o: math.dist((o.x, o.y), (tx, ty)))
        faulcu = min(faulculer, key=lambda o: math.dist((o.x, o.y), (dusen.x, dusen.y)))
        faulcu.kayma_yon = 1 if dusen.x >= faulcu.x else -1
        faulcu.x, faulcu.y = dusen.x - faulcu.kayma_yon * 2.2, dusen.y + 0.4
        faulcu.kayma = self.zaman + 750
        dusen.dusme = self.zaman + 1500
        self.son_faulcu = faulcu
        self.hakem_hedef = (dusen.x + 2.0, dusen.y - 1.5)     # hakem düdüğü çalıp olay yerine koşar
        self.ozel_hedef[faulcu.id] = (dusen.x - faulcu.kayma_yon * 0.6, dusen.y + 0.4)
        self.ozel_hedef[dusen.id] = (dusen.x, dusen.y)
        self.top_hareket = None
        self.sahip = None

    def penalti(self, sutcu):
        """Ceza sahasında faul: savunmacı kayarak girer, hakem penaltı noktasını gösterir; top noktaya
        konur, oyuncular ceza sahası dışına çıkar, kaleci çizgisinde bekler."""
        rakip = "dep" if sutcu.taraf == "ev" else "ev"
        if self.top_hareket is not None:         # top ceza sahasındaki hedefine varmış olsun
            self.top = list(self.top_hareket[1])
            self.top_hareket = None
        sutcu.x, sutcu.y = self.top[0], self.top[1]
        self.sahip = sutcu.id
        self.faul(rakip)
        sutcu.dusme = self.zaman + 900
        yon = self.hucum_yonu(sutcu.taraf)
        kale_x = BOY if sutcu.taraf == "ev" else 0
        nokta = (kale_x - yon * 11, EN / 2)
        self.yazi = ("PENALTI!", "#ff6b4a", self.zaman + 1800)
        self.hakem_hedef = (nokta[0] - yon * 3, nokta[1] + 4)
        self.ozel_hedef = {sutcu.id: (nokta[0] - yon * 1.6, nokta[1])}
        yay_x = kale_x - yon * 18.5                  # ceza sahası çizgisinin hemen dışı
        digerleri = [o for o in self.oyuncular.values() if o is not sutcu and o.mevki != "KL"]
        for i, o in enumerate(sorted(digerleri, key=lambda o: o.y)):
            if abs(o.x - kale_x) < 30:
                self.ozel_hedef[o.id] = (yay_x - yon * random.uniform(0, 3),
                                         EN / 2 - 15 + 30 * i / max(1, len(digerleri) - 1))
        kaleci = next((o for o in self.oyuncular.values() if o.mevki == "KL" and o.taraf == rakip), None)
        if kaleci:
            self.ozel_hedef[kaleci.id] = (kale_x - yon * 0.3, EN / 2)
        self.duran_kullanan = sutcu

    def degaj(self, hucum_eden, sonuc, sure):
        """Kurtarıştan sonra kaleci topu uzağa atar; auttan sonra topu altı pas çizgisine koyup vurur."""
        savunan = "dep" if hucum_eden == "ev" else "ev"
        kaleci = next((o for o in self.oyuncular.values() if o.mevki == "KL" and o.taraf == savunan), None)
        if kaleci is None or self.gol_bekliyor:
            return
        yon = self.hucum_yonu(savunan)
        self.top_izi.clear()
        if sonuc != "kurtaris":
            kale_x = 0 if savunan == "ev" else BOY
            nokta = (kale_x + yon * 5.5, random.choice((EN / 2 - 6, EN / 2 + 6)))
            self.top_hareket = None
            self.top = [nokta[0], nokta[1], 0.0]
            kaleci.x, kaleci.y = nokta[0] - yon * 1.2, nokta[1]
            self.yazi = ("Aut atışı", "#c9c9c9", self.zaman + 1100)
        self.ozel_hedef = {}
        self.ofsayt = False
        alici = max((o for o in self.oyuncular.values() if o.taraf == savunan and o.mevki != "KL"),
                    key=lambda o: o.x * yon, default=None)
        hedef = (BOY / 2 + yon * random.uniform(-4, 14), random.uniform(12, EN - 12))
        kaleci.vurus, kaleci.vurus_yon = self.zaman + 320, yon
        self.top_at(hedef, sure * 0.75, yukseklik=11)
        self.sahip = alici.id if alici else None
        if alici:
            self.ozel_hedef[alici.id] = hedef
        self.hucum_eden = savunan

    def ofsayt_bayragi(self, kosan):
        """Yan hakem bayrağını kaldırır, oyun durur."""
        yan = self.yan_hakemler[0] if kosan.taraf == "ev" else self.yan_hakemler[1]
        yan.bayrak = self.zaman + 1800
        self.yazi = (f"OFSAYT  ({kosan.ad})", "#ffd36a", self.zaman + 1600)
        self.top_hareket = None
        self.sahip = None
        self.ofsayt = False
        self.ozel_hedef = {kosan.id: (kosan.x, kosan.y)}

    def kart_goster(self, renk, sure):
        """Hakem faul yapan oyuncuya koşar ve kartı havaya kaldırır."""
        faulcu = self.son_faulcu if self.son_faulcu in self.oyuncular.values() else None
        if faulcu is not None:
            self.hakem_hedef = (faulcu.x + 1.6, faulcu.y - 1.2)
        self.hakem.kart = (renk, self.zaman + sure)

    def sut_cek(self, sutcu, sonuc, sure):
        kale_x = BOY if sutcu.taraf == "ev" else 0
        sutcu.vurus, sutcu.vurus_yon = self.zaman + 320, 1 if kale_x else -1
        self.top_izi.clear()
        self.iz_bitis = self.zaman + sure * 0.5 + 200
        self.hakem_hedef = None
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
        self.hakem_hedef = None
        self.top_izi.clear()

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
            if self.zaman < self.iz_bitis:
                self.top_izi.append(tuple(self.top))
            elif self.top_izi:
                self.top_izi.popleft()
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
                self.top_donus += abs(sahip.x + yon * 0.6 - self.top[0]) * 1.4
                self.top = [sahip.x + yon * 0.6, sahip.y, 0.1]
            return
        bas, son, zaman_bas, sure, yukseklik = self.top_hareket
        oran = min(1.0, (self.zaman - zaman_bas) / sure)
        once = (self.top[0], self.top[1])
        # Yerden giden top sürtünmeyle yavaşlar; havadaki top düz gider
        yatay = 1 - (1 - oran) ** 2 if yukseklik <= 0.6 else oran
        self.top[0] = bas[0] + (son[0] - bas[0]) * yatay
        self.top[1] = bas[1] + (son[1] - bas[1]) * yatay
        self.top[2] = bas[2] + (son[2] - bas[2]) * oran + 4 * yukseklik * oran * (1 - oran)
        self.top_donus += math.dist(once, self.top[:2]) * 1.4
        if oran >= 1:
            self.top_hareket = None
            if self.gol_bekliyor and (self.top[0] <= 0 or self.top[0] >= BOY):
                self.gol_karesi = len(self.kayit)
                self.file = (0 if self.top[0] <= 0 else BOY, self.zaman)
                golcu = self.oyuncular.get(self.sevinc[0]) if self.sevinc else None
                if golcu is not None:
                    self.cosku[golcu.taraf] = self.zaman + 4500
                    self.konfeti_at(self.renkler[golcu.taraf])
                self.sarsinti = self.zaman + 500
                self.sevinci_baslat()
                self.after(2200, self.tekrari_baslat)
            elif yukseklik > 1.5 and not self.gol_bekliyor:
                # Havadan inen top bir kez seker
                dx, dy = son[0] - bas[0], son[1] - bas[1]
                uzunluk = max(0.1, math.hypot(dx, dy))
                hedef = (max(0.5, min(BOY - 0.5, son[0] + dx / uzunluk * 2.5)),
                         max(0.5, min(EN - 0.5, son[1] + dy / uzunluk * 2.5)))
                self.top_hareket = (tuple(self.top), (hedef[0], hedef[1], 0.0), self.zaman, 320, yukseklik * 0.18)

    def konfeti_at(self, renkler):
        renkler = renkler + ("#ffffff", "#ffd36a")
        self.konfeti = [[random.random(), random.uniform(-0.35, 0), random.uniform(0.009, 0.016),
                         random.choice(renkler), random.uniform(0, 6.28)] for i in range(90)]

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
            if o.dusme > self.zaman:
                o.hiz = 0.0
                continue                                 # yerde, kalkmayı bekliyor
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
        self.ayir()
        # Hakem oyunun çaprazında, topa 15 m uzakta durur
        yon = self.hucum_yonu(self.hucum_eden) if self.hucum_eden else 1
        hakem_yeri = (max(5, min(BOY - 5, tx - yon * 10)), max(4, min(EN - 4, ty + 11)))
        if self.hakem_hedef is not None:
            hakem_yeri = self.hakem_hedef
        self.yuru(self.hakem, hakem_yeri, adim * 1.1)
        # Oyundan çıkanlar orta çizgideki kenara yürür
        for o in list(self.cikanlar):
            self.yuru(o, (BOY / 2, -3.0), adim * 0.45)
            if math.dist((o.x, o.y), (BOY / 2, -3.0)) < 0.3:
                self.cikanlar.remove(o)
        # Yan hakemler kendi yarı sahalarında savunmanın sondan ikinci oyuncusunu (ya da topu) takip eder
        for yan, savunan, yy in ((self.yan_hakemler[0], "dep", EN + 0.9), (self.yan_hakemler[1], "ev", -0.9)):
            xler = sorted((o.x for o in self.oyuncular.values() if o.taraf == savunan), reverse=(savunan == "dep"))
            hiza = xler[1] if len(xler) >= 2 else BOY / 2
            if savunan == "dep":
                hiza = max(BOY / 2, min(BOY, max(hiza, tx)))
            else:
                hiza = max(0, min(BOY / 2, min(hiza, tx)))
            self.yuru(yan, (hiza, yy), adim * 0.95)
        # Teknik direktörler teknik alanda topu takip eder
        for hoca in self.hocalar:
            x0 = BOY / 2 + (-9 if hoca.id == "td_ev" else 9)
            self.yuru(hoca, (x0 + max(-3.0, min(3.0, (tx - x0) * 0.08)), EN + 1.3), adim * 0.25)

    def ayir(self):
        """Oyuncular üst üste binmesin: birbirine 1 metreden fazla yaklaşanlar itilir."""
        liste = [o for o in self.oyuncular.values() if o.kayma <= self.zaman and o.dusme <= self.zaman]
        for i, a in enumerate(liste):
            for b in liste[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                uzaklik2 = dx * dx + dy * dy
                if 0 < uzaklik2 < 0.9:
                    uzaklik = math.sqrt(uzaklik2)
                    itme = (0.95 - uzaklik) / uzaklik * 0.25
                    a.x, a.y = a.x - dx * itme, a.y - dy * itme
                    b.x, b.y = b.x + dx * itme, b.y + dy * itme

    def yuru(self, o, hedef, hiz):
        """Oyuncuyu hedefine doğru en fazla 'hiz' metre götürür; koşu animasyonunun fazını ilerletir."""
        dx, dy = hedef[0] - o.x, hedef[1] - o.y
        mesafe = math.hypot(dx, dy)
        once = (o.x, o.y)
        if mesafe > 0.05:
            k = min(1.0, hiz / mesafe)
            o.x += dx * k
            o.y += dy * k
            if abs(dx * k) > 0.03:
                o.yon = 1 if dx > 0 else -1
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

    def kamera_ayarla(self, tekrar):
        """Bu karenin kamera ayarlarını hesaplar (her nokta için yeniden hesaplanmasın).
        Yakınlaştırma, perspektif görüntünün ekrandaki odak noktası etrafında büyütülmesidir."""
        g, h = self.winfo_width(), self.winfo_height()
        ad, kam_y, kam_z, yakin = KAMERALAR[self.kamera]
        if yakin is None:            # otomatik reji: kaleye yaklaşınca ve duran toplarda yakın çekim
            kaleye = min(self.top[0], BOY - self.top[0])
            yakin = 1.0
            if tekrar:
                yakin = 1.6
            elif kaleye < 26 or self.duran_kullanan is not None and self.ozel_hedef:
                yakin = 1.4
        odak = h * 0.74 / (kam_z * (1 / (0 - kam_y) - 1 / (EN + 4 - kam_y)))
        ufuk = h * 0.96 - kam_z * odak / (0 - kam_y)
        taktik = ad == "Taktik"
        if taktik:                   # bütün saha ekrana sığsın
            yakin = min(1.0, g * 0.9 / ((BOY + 8) * odak / (0 - kam_y)))
        self.yakinlik += (yakin - self.yakinlik) * (0.3 if tekrar or taktik else 0.06)
        ham_sy = ufuk + (kam_z - self.top[2]) * odak / (self.top[1] - kam_y)
        if self.kamera_sy is None:
            self.kamera_sy = ham_sy
        self.kamera_sy += (ham_sy - self.kamera_sy) * 0.1
        z = self.yakinlik
        # Büyütülen görüntünün dikey odağı: top ekranın ortasına doğru (taktik kamerada sahanın ortası)
        merkez = ufuk + kam_z * odak / (EN / 2 - kam_y) if taktik else self.kamera_sy
        sarsinti = 0.0
        if self.sarsinti > self.zaman:
            sarsinti = math.sin(self.zaman * 0.09) * 6 * (self.sarsinti - self.zaman) / 500
        self.p = (g, h, kam_y, kam_z, odak, ufuk, z, merkez, sarsinti)

    def izdusum(self, x, y, z=0.0):
        """Saha noktasını ekrana düşürür. Döndürür: (ekran_x, ekran_y, ölçek px/m)"""
        if self.p is None:
            self.kamera_ayarla(False)
        g, h, kam_y, kam_z, odak, ufuk, yakin, merkez, sarsinti = self.p
        olcek = odak / max(0.5, y - kam_y)
        sx = g / 2 + (x - self.kamera_x) * olcek * yakin + sarsinti
        sy = ufuk + (kam_z - z) * olcek
        # Odak noktası yakınlaştıkça ekranın ortasına kayar (yakinlik 1 iken görüntü hiç değişmez)
        pay = min(1.0, abs(yakin - 1) / 0.25)
        sy = merkez + (h * 0.55 - merkez) * pay + (sy - merkez) * yakin
        return sx, sy, olcek * yakin

    def tiklandi(self, olay):
        """Sağ üstteki kamera düğmeleri."""
        for i, (x1, y1, x2, y2) in enumerate(self.kamera_dugmeleri()):
            if x1 <= olay.x <= x2 and y1 <= olay.y <= y2:
                self.kamera = i
                self.kamera_sy = None
                self.ciz()
                return

    def kamera_dugmeleri(self):
        g = self.winfo_width()
        genislik = 64
        sol = g - 10 - genislik * len(KAMERALAR)
        return [(sol + i * genislik, 10, sol + (i + 1) * genislik - 3, 30) for i in range(len(KAMERALAR))]

    def cokgen(self, noktalar, z=0.0, **ayarlar):
        duz = []
        for x, y in noktalar:
            sx, sy, olcek = self.izdusum(x, y, z)
            duz += [sx, sy]
        self.create_polygon(duz, **ayarlar)

    def cizgi(self, noktalar, z=0.0, **ayarlar):
        duz = []
        for x, y in noktalar:
            sx, sy, olcek = self.izdusum(x, y, z)
            duz += [sx, sy]
        self.create_line(duz, **ayarlar)

    def zemin_cizgisi(self, noktalar, kalin=0.14, renk=None):
        """Çime boyanmış çizgi: gerçek genişliği (metre) olan dörtgenler; uzaktaki çizgi incelir."""
        renk = renk or self.cizgi_rengi
        for (x1, y1), (x2, y2) in zip(noktalar, noktalar[1:]):
            dx, dy = x2 - x1, y2 - y1
            uzunluk = math.hypot(dx, dy)
            if uzunluk < 1e-6:
                continue
            nx, ny = -dy / uzunluk * kalin / 2, dx / uzunluk * kalin / 2
            self.cokgen([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)],
                        fill=renk, outline="")

    def ciz(self, tekrar=False):
        if self.winfo_width() < 50:
            return
        g, h = self.winfo_width(), self.winfo_height()
        onu = self.hucum_yonu(self.hucum_eden) * 7 if self.hucum_eden and not tekrar else 0
        hedef_x = max(16, min(BOY - 16, self.top[0] + onu))
        if KAMERALAR[self.kamera][0] == "Taktik":
            hedef_x = BOY / 2
        self.kamera_x += (hedef_x - self.kamera_x) * (0.25 if tekrar else 0.08)
        self.kamera_ayarla(tekrar)
        self.cizgi_rengi = saydam("#f4f8f2", 225)

        # 1. arka katman: gökyüzü, tribünler, seyirci, çim, panolar
        self.kare_basla(g, h)
        self.resim_yapistir(self.gok_resmi(g, h), 0, 0)
        self.tribun_ciz()
        self.cim_ciz()
        self.panolar_ciz()
        self.kulubeler_ciz()

        # 2. ön katman (yüksek çözünürlük): çizgiler, gölgeler, kaleler, insanlar, top
        self.on_katman()
        self.saha_cizgileri()
        if self.ofsayt and not tekrar:
            self.ofsayt_cizgisi()
        insanlar = list(self.oyuncular.values()) + self.cikanlar + [self.hakem] + self.yan_hakemler + self.hocalar
        for o in insanlar:
            self.golge_ciz(o)
        self.top_golgesi()
        nesneler = [("kale", 0), ("kale", BOY)] + [("oyuncu", o) for o in insanlar] + [("top",)]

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
                self.top_izi_ciz()
                self.top_ciz()

        # 3. üst katman: hava, konfeti, kenar karartması, yazılar
        self.ust_katman()
        self.hava_ciz()
        self.konfeti_ciz()
        self.resim_yapistir(self.vinyet_resmi(g, h), 0, 0)
        if KAMERALAR[self.kamera][0] != "Taktik":
            self.mini_harita()
        self.yazilari_ciz(tekrar)
        self.kare_bitir()

    # -------------------------------------------------------- hazır resimler (önbellekli)

    def gok_resmi(self, g, h):
        """Gökyüzü: yukarıdan ufka doğru renk geçişi; gece ışık direklerinin parıltısı."""
        anahtar = ("gok", g, h, self.gece, self.hava)
        if self.onbellek.get("gok_anahtar") != anahtar:
            if self.gece:
                ust, alt = "#02050a", "#1a2633"
            elif self.hava == "acik":
                ust, alt = "#3f74ad", "#b9d3ea"
            else:
                ust, alt = "#5d6873", "#b3bcc4"
            maske = Image.linear_gradient("L").resize((g, h))
            resim = Image.composite(Image.new("RGB", (g, h), alt), Image.new("RGB", (g, h), ust), maske)
            self.onbellek["gok"] = resim.convert("RGBA")
            self.onbellek["gok_anahtar"] = anahtar
        return self.onbellek["gok"]

    def parilti_resmi(self, yaricap, renk, guc=0.85, basik=False):
        """Yumuşak, saydam ışık lekesi (merkezde parlak, kenara doğru kaybolur). basik: yatay elips."""
        anahtar = ("parilti", yaricap, renk, guc, basik)
        if anahtar not in self.onbellek:
            boyut = max(2, int(yaricap * 2))
            uzaklik = Image.radial_gradient("L").resize((boyut * 2, boyut // 3) if basik else (boyut, boyut))
            alfa = uzaklik.point(lambda v: max(0, 255 - v * 2) * guc)
            resim = Image.new("RGBA", alfa.size, renk)
            resim.putalpha(alfa)
            self.onbellek[anahtar] = resim
        return self.onbellek[anahtar]

    def vinyet_resmi(self, g, h):
        """Kenarlarda hafif kararma (yayın kamerası görünümü)."""
        anahtar = ("vinyet", g, h)
        if anahtar not in self.onbellek:
            uzaklik = Image.radial_gradient("L").resize((g, h))
            alfa = uzaklik.point(lambda v: max(0, v - 120) * 0.75)
            resim = Image.new("RGBA", (g, h), (0, 0, 0, 0))
            resim.putalpha(alfa)
            self.onbellek[anahtar] = resim
        return self.onbellek[anahtar]

    # -------------------------------------------------------- stadyum

    def yuzey(self, noktalar, **ayarlar):
        """Üç boyutlu noktalardan (x, y, z) çokgen çizer."""
        duz = []
        for x, y, z in noktalar:
            sx, sy, olcek = self.izdusum(x, y, z)
            duz += [sx, sy]
        self.create_polygon(duz, **ayarlar)

    def tribun_ciz(self):
        """Üç boyutlu ana tribün ve kale arkası tribünleri: takım renginde koltuklar, beton basamaklar,
        çatı ve altındaki gölge, gece ışık direkleri."""
        gece = self.gece
        on, arka = TRIBUN_ON, TRIBUN_ARKA
        koltuk = renk_karis(self.renkler["ev"][0], "#3a3f45", 0.55)
        if gece:
            koltuk, beton, cati, cati_alt = koyu(koltuk, 0.55), "#1a2028", "#0b0e12", "#07090c"
        else:
            beton, cati, cati_alt = "#7d858d", "#3a4047", "#262b30"
        if gece:                                 # ışık direkleri ve parıltıları
            for x in (-16, BOY * 0.28, BOY * 0.72, BOY + 16):
                sx, sy, olcek = self.izdusum(x, arka + 4, 21)
                parilti = self.parilti_resmi(int(max(40, olcek * 9)), "#fff3d0")
                self.resim_yapistir(parilti, sx - parilti.width / 2, sy - parilti.height / 2)
                en = max(6, olcek * 3.2)
                self.create_rectangle(sx - en, sy - en * 0.35, sx + en, sy + en * 0.35, fill="#fffbe8", outline="#c9c2a0")
        # Üst kat ve çatı
        self.yuzey([(-30, arka + 2, 13.5), (BOY + 30, arka + 2, 13.5), (BOY + 30, arka + 18, 25),
                    (-30, arka + 18, 25)], fill=koyu(koltuk, 0.25), outline="")
        # Kale arkası tribünleri
        for x0, x1 in ((-6, -28), (BOY + 6, BOY + 28)):
            self.yuzey([(x0, -8, 0.6), (x0, on, 0.6), (x1, on, 12), (x1, -8, 12)], fill=koltuk, outline="")
            self.yuzey([(x1, -8, 12), (x1, on, 12), (x1, on, 15), (x1, -8, 15)], fill=cati, outline="")
        # Ana tribün: koltuk sıraları (iki tonlu) ve beton basamak kenarları
        self.yuzey([(-28, on, 0.6), (BOY + 28, on, 0.6), (BOY + 28, arka, 11.8), (-28, arka, 11.8)], fill=koltuk,
                   outline="")
        for i in range(0, 20):
            v1, v2 = i / 20, (i + 0.25) / 20
            y1, z1 = on + v1 * (arka - on), 0.6 + v1 * 11.2
            y2, z2 = on + v2 * (arka - on), 0.6 + v2 * 11.2
            self.yuzey([(-28, y1, z1), (BOY + 28, y1, z1), (BOY + 28, y2, z2), (-28, y2, z2)], fill=beton, outline="")
        for x in range(-20, int(BOY) + 30, 15):           # merdivenler
            self.yuzey([(x - 0.6, on, 0.6), (x + 0.6, on, 0.6), (x + 0.6, arka, 11.8), (x - 0.6, arka, 11.8)],
                       fill=beton, outline="")
        self.seyirci_ciz()
        # Çatı: alt yüzü ve ön kenarı; çatının tribüne düşürdüğü gölge
        self.yuzey([(-30, arka - 9, 11.8 + 3.0), (BOY + 30, arka - 9, 11.8 + 3.0), (BOY + 30, arka + 2, 13.5),
                    (-30, arka + 2, 13.5)], fill=cati_alt, outline="")
        self.yuzey([(-30, arka - 9, 14.8), (BOY + 30, arka - 9, 14.8), (BOY + 30, arka - 9, 15.6),
                    (-30, arka - 9, 15.6)], fill=cati, outline="")
        if not gece:
            self.yuzey([(-28, arka - 7, 7.8), (BOY + 28, arka - 7, 7.8), (BOY + 28, arka, 11.8), (-28, arka, 11.8)],
                       fill=saydam("#000000", 70), outline="")
        for x in range(-20, int(BOY) + 30, 30):           # çatı direkleri
            a, b = self.izdusum(x, arka - 1, 11.8), self.izdusum(x, arka - 1, 14.6)
            self.create_line(a[0], a[1], b[0], b[1], fill=cati, width=max(1, a[2] * 0.25))

    def seyirci_ciz(self):
        """Seyirciler: takım renginde ya da günlük giysili gövde ve baş; atakta dalgalanır, golde zıplar."""
        g = self.winfo_width()
        if "seyirci_renk" not in self.onbellek:
            rng = random.Random(self.motor.takim["ev"] + "renk")
            notr = ("#2b2f36", "#4a4f57", "#6d6259", "#8a8f96", "#3b4a5e", "#5a3d34", "#d6d6d6", "#1f2a3a")
            renkler = []
            for yer, u, v, taraf, renkli, faz in self.seyirciler:
                if renkli:
                    ana, ikinci = self.renkler[taraf]
                    temel = ana if faz < 4.2 else ikinci
                else:
                    temel = rng.choice(notr)
                govde = koyu(temel, rng.uniform(0, 0.25))
                ten = TEN[rng.randrange(len(TEN))]
                renkler.append((govde, ten, koyu(govde, 0.6), koyu(ten, 0.6)))
            self.onbellek["seyirci_renk"] = renkler
        heyecan = 0.12
        if self.hucum_eden and abs(self.top[0] - (BOY if self.hucum_eden == "ev" else 0)) < 25:
            heyecan = 0.3
        for (yer, u, v, taraf, renkli, faz), (govde, ten, govde_g, ten_g) in zip(self.seyirciler,
                                                                               self.onbellek["seyirci_renk"]):
            if yer == "ana":
                x, y, z = u, TRIBUN_ON + v * (TRIBUN_ARKA - TRIBUN_ON), 0.6 + v * 11.2
            else:
                x = (-6 - v * 22) if yer == "sol" else (BOY + 6 + v * 22)
                y, z = u, 0.6 + v * 11.4
            cosku = self.cosku[taraf] > self.zaman
            z += 0.45 + (0.7 * abs(math.sin(self.zaman * 0.02 + faz)) if cosku
                         else heyecan * math.sin(self.zaman * 0.006 + faz))
            sx, sy, olcek = self.izdusum(x, y, z)
            if sx < -4 or sx > g + 4:
                continue
            r = max(0.9, olcek * 0.26)
            if self.gece:
                govde, ten = govde_g, ten_g
            self.create_oval(sx - r, sy - r * 0.4, sx + r, sy + r * 1.8, fill=govde, outline="")
            if r > 1.4:
                self.create_oval(sx - r * 0.55, sy - r * 1.35, sx + r * 0.55, sy - r * 0.2, fill=ten, outline="")
            if cosku and r > 1.4 and faz > 3:             # kollar havada
                self.create_line(sx - r, sy, sx - r * 1.3, sy - r * 1.8, fill=govde, width=max(1, r * 0.5))
                self.create_line(sx + r, sy, sx + r * 1.3, sy - r * 1.8, fill=govde, width=max(1, r * 0.5))
            if self.gece and (cosku or heyecan > 0.2) and random.random() < 0.004:
                self.create_oval(sx - r * 1.2, sy - r * 1.6, sx + r * 1.2, sy + r * 0.8, fill=saydam("#ffffff", 220), outline="")

    def cim_ciz(self):
        """Çim: biçilmiş şeritler, saha çevresi; uzak tarafa doğru hafif pus, yakın tarafta gölge."""
        if self.gece:
            cim1, cim2, cevre = "#2f8440", "#287636", "#1f4d29"
        elif self.hava == "acik":
            cim1, cim2, cevre = "#4a9a45", "#3f893c", "#2f6332"
        else:
            cim1, cim2, cevre = "#3b8640", "#337738", "#28572c"
        if self.hava == "kar":
            cim1, cim2 = acik(cim1, 0.18), acik(cim2, 0.18)
        self.cokgen([(-30, -14), (BOY + 30, -14), (BOY + 30, TRIBUN_ON), (-30, TRIBUN_ON)], fill=cevre, outline="")
        self.cokgen([(-4, -4), (BOY + 4, -4), (BOY + 4, EN + 4), (-4, EN + 4)], fill=cim2, outline="")
        serit = BOY / 18
        for i in range(0, 18, 2):
            self.cokgen([(i * serit, -4), ((i + 1) * serit, -4), ((i + 1) * serit, EN + 4), (i * serit, EN + 4)],
                        fill=cim1, outline="")
        # Uzak taraf: atmosfer pusu; yakın taraf: hafif koyuluk (derinlik hissi)
        pus = "#c9d8e8" if not self.gece else "#9fb2c4"
        for i in range(6):
            y1, y2 = EN * 0.5 + i * (EN * 0.5 + 4) / 6, EN * 0.5 + (i + 1) * (EN * 0.5 + 4) / 6
            self.cokgen([(-30, y1), (BOY + 30, y1), (BOY + 30, y2), (-30, y2)], fill=saydam(pus, 4 + i * 5),
                        outline="")
        for i in range(4):
            y1, y2 = -14 + i * 5, -14 + (i + 1) * 5
            self.cokgen([(-30, y1), (BOY + 30, y1), (BOY + 30, y2), (-30, y2)], fill=saydam("#000000", 40 - i * 10),
                        outline="")
        if self.hava == "yagmur":                    # ıslak çimde ışık yansıması
            sx, sy, olcek = self.izdusum(self.kamera_x, EN * 0.7)
            parilti = self.parilti_resmi(int(olcek * 30), "#dfe9f2", guc=0.18, basik=True)
            self.resim_yapistir(parilti, sx - parilti.width / 2, sy - parilti.height / 2)

    def panolar_ciz(self):
        """Uzak yan çizginin arkasındaki LED reklam panoları (gece parlak)."""
        ana, ikinci = self.renkler["ev"]
        parca = BOY / 6
        kayma = (self.zaman / 6000) % 4                      # panolar ara sıra yazı değiştirir
        for i in range(-1, 7):
            x1, x2 = i * parca, (i + 1) * parca - 0.3
            a, b = self.izdusum(x1, EN + 3.2, 0), self.izdusum(x2, EN + 3.2, 0)
            c, d = self.izdusum(x2, EN + 3.2, 1.0), self.izdusum(x1, EN + 3.2, 1.0)
            sira = (i + int(kayma)) % 4
            renk = ("#0b2742", ana, "#161a1f", ikinci)[sira]
            if self.gece:
                renk = acik(renk, 0.12)
            self.create_polygon(a[0], a[1], b[0], b[1], c[0], c[1], d[0], d[1], fill=renk, outline="")
            self.create_line(d[0], d[1], c[0], c[1], fill="#0a0a0a", width=max(1, a[2] * 0.08))
            yazi_rengi = saha.numara_rengi(renk)
            self.create_text((a[0] + b[0]) / 2, (a[1] + d[1]) / 2, text=self.tabela_yazilari[sira],
                             fill=yazi_rengi, font=(KALIN_YAZI_TIPI, max(5, int(a[2] * 0.5))))

    def kulubeler_ciz(self):
        """Orta çizginin iki yanında yedek kulübeleri (takım renginde koltuklar, şeffaf çatı)."""
        for taraf, x1, x2 in (("ev", BOY / 2 - 15, BOY / 2 - 5), ("dep", BOY / 2 + 5, BOY / 2 + 15)):
            on, arka, boy = EN + 1.9, EN + 3.0, 1.9
            self.yuzey([(x1, arka, 0), (x2, arka, 0), (x2, arka, boy), (x1, arka, boy)], fill="#20262c", outline="")
            self.yuzey([(x1 + 0.3, arka - 0.2, 0.45), (x2 - 0.3, arka - 0.2, 0.45), (x2 - 0.3, arka - 0.2, 0.95),
                        (x1 + 0.3, arka - 0.2, 0.95)], fill=self.renkler[taraf][0], outline="")
            for x in (x1, x2):
                self.yuzey([(x, on, 0), (x, arka, 0), (x, arka, boy), (x, on, boy)], fill=saydam("#cfe3f0", 70),
                           outline="")
            self.yuzey([(x1, on, boy), (x2, on, boy), (x2, arka, boy), (x1, arka, boy)], fill=saydam("#cfe3f0", 110),
                       outline="")

    # -------------------------------------------------------- saha

    def saha_cizgileri(self):
        z = self.zemin_cizgisi
        z([(0, 0), (BOY, 0), (BOY, EN), (0, EN), (0, 0)])
        z([(BOY / 2, 0), (BOY / 2, EN)])
        z([(BOY / 2 + 9.15 * math.cos(a / 40 * math.tau), EN / 2 + 9.15 * math.sin(a / 40 * math.tau))
           for a in range(41)])
        self.nokta_ciz(BOY / 2, EN / 2)
        for kale_x, yon in ((0, 1), (BOY, -1)):
            z([(kale_x, EN / 2 - 20.15), (kale_x + yon * 16.5, EN / 2 - 20.15),
               (kale_x + yon * 16.5, EN / 2 + 20.15), (kale_x, EN / 2 + 20.15)])
            z([(kale_x, EN / 2 - 9.15), (kale_x + yon * 5.5, EN / 2 - 9.15),
               (kale_x + yon * 5.5, EN / 2 + 9.15), (kale_x, EN / 2 + 9.15)])
            penalti = kale_x + yon * 11
            self.nokta_ciz(penalti, EN / 2)
            z([(penalti + yon * 9.15 * math.cos(math.radians(a)), EN / 2 + 9.15 * math.sin(math.radians(a)))
               for a in range(-53, 54, 4)])
            for kose_y, isaret in ((0, 1), (EN, -1)):
                z([(kale_x + yon * math.cos(math.radians(a)), kose_y + isaret * math.sin(math.radians(a)))
                   for a in range(0, 91, 10)])
                p1, p2 = self.izdusum(kale_x, kose_y, 0), self.izdusum(kale_x, kose_y, 1.5)
                self.create_line(p1[0], p1[1], p2[0], p2[1], fill="#eeeeee", width=max(1, p1[2] * 0.05))
                dalga = math.sin(self.zaman * 0.008 + kose_y) * p1[2] * 0.12
                bay = p1[2] * 0.55
                self.create_polygon(p2[0], p2[1], p2[0] + bay * yon, p2[1] + bay * 0.3 + dalga, p2[0],
                                    p2[1] + bay * 0.55, fill="#ffcc33", outline="")

    def nokta_ciz(self, x, y):
        sx, sy, olcek = self.izdusum(x, y)
        r = max(1.0, olcek * 0.16)
        k = (self.izdusum(x, y + 0.16)[1] - sy) or -0.5
        self.create_oval(sx - r, sy - abs(k), sx + r, sy + abs(k), fill=self.cizgi_rengi, outline="")

    def ofsayt_cizgisi(self):
        """Savunmanın sondan ikinci oyuncusunun hizasında yarı saydam ofsayt çizgisi."""
        savunan = "dep" if self.hucum_eden == "ev" else "ev"
        xler = sorted((o.x for o in self.oyuncular.values() if o.taraf == savunan), reverse=(savunan == "dep"))
        if len(xler) >= 2:
            self.zemin_cizgisi([(xler[1], 0), (xler[1], EN)], kalin=0.22, renk=saydam("#ffd36a", 190))

    def golge_ciz(self, o):
        """Gündüz güneşin tek, gece ışık direklerinin dört yöne düşürdüğü yarı saydam gölgeler."""
        sx, sy, olcek = self.izdusum(o.x, o.y)
        if sx < -60 or sx > self.winfo_width() + 60:
            return
        yatik = o.dalis > self.zaman or o.kayma > self.zaman or o.dusme > self.zaman
        r = olcek * 0.42 * FIGUR
        self.create_oval(sx - r, sy - r * 0.22, sx + r, sy + r * 0.22, fill=saydam("#000000", 85), outline="")
        if yatik:
            return
        if self.gece:
            yonler, alfa = ((-0.7, 0.6, 0.6), (0.7, 0.6, 0.6), (-0.6, -0.5, 0.45), (0.6, -0.5, 0.45)), 38
        elif self.hava != "acik":
            yonler, alfa = ((0.3, 0.3, 0.5),), 40
        else:
            yonler, alfa = ((0.9, 0.7, 1.0),), 75
        boy = 1.7 * FIGUR * 0.55
        for dx, dy, uzunluk in yonler:
            ux, uy = o.x + dx * boy * uzunluk * 2, o.y + dy * boy * uzunluk * 2
            nx, ny = -dy * 0.25, dx * 0.25
            self.cokgen([(o.x + nx, o.y + ny), (ux + nx * 0.5, uy + ny * 0.5), (ux - nx * 0.5, uy - ny * 0.5),
                         (o.x - nx, o.y - ny)], fill=saydam("#000000", alfa), outline="")

    def kale_ciz(self, x):
        derin = -2 if x == 0 else 2
        if self.file and self.file[0] == x and self.zaman - self.file[1] < 1100:
            gecen = self.zaman - self.file[1]
            derin *= 1 + 0.45 * math.sin(gecen / 70) * (1 - gecen / 1100)     # file dalgalanır
        a, b = EN / 2 - 3.66, EN / 2 + 3.66
        ag = saydam("#ffffff", 70)
        # File: arka yüz, yan yüzler ve üst; ince ağ ipleri
        for i in range(0, 17):
            yy = a + (b - a) * i / 16
            p, q = self.izdusum(x + derin * 0.5, yy, 2.44), self.izdusum(x + derin, yy, 0)
            self.create_line(p[0], p[1], q[0], q[1], fill=ag, width=1)
            u = self.izdusum(x, yy, 2.44)
            self.create_line(u[0], u[1], p[0], p[1], fill=ag, width=1)
        for i in range(1, 7):
            zz = 2.44 * i / 7
            k = 1 - zz / 2.44
            p, q = self.izdusum(x + derin * (0.5 + 0.5 * k), a, zz), self.izdusum(x + derin * (0.5 + 0.5 * k), b, zz)
            self.create_line(p[0], p[1], q[0], q[1], fill=ag, width=1)
            for yy in (a, b):
                s1, s2 = self.izdusum(x, yy, zz), self.izdusum(x + derin * (0.5 + 0.5 * k), yy, zz)
                self.create_line(s1[0], s1[1], s2[0], s2[1], fill=ag, width=1)
        for yy in (a, b):
            for i in range(1, 5):
                xx = x + derin * i / 4
                s1, s2 = self.izdusum(xx, yy, 0), self.izdusum(x + derin * 0.5 * i / 4, yy, 2.44)
                self.create_line(s1[0], s1[1], s2[0], s2[1], fill=ag, width=1)
        # Direkler ve üst direk (gölgeli beyaz)
        for yy in (a, b):
            p1, p2 = self.izdusum(x, yy, 0), self.izdusum(x, yy, 2.44)
            k = max(1.5, p1[2] * 0.13)
            self.create_line(p1[0], p1[1], p2[0], p2[1], fill="#d9dde0", width=k, capstyle="round")
            self.create_line(p1[0] - k * 0.2, p1[1], p2[0] - k * 0.2, p2[1], fill="#ffffff", width=k * 0.55)
        u1, u2 = self.izdusum(x, a, 2.44), self.izdusum(x, b, 2.44)
        k = max(1.5, u1[2] * 0.13)
        self.create_line(u1[0], u1[1], u2[0], u2[1], fill="#d9dde0", width=k, capstyle="round")
        self.create_line(u1[0], u1[1] - k * 0.2, u2[0], u2[1] - k * 0.2, fill="#ffffff", width=k * 0.5)

    # -------------------------------------------------------- insanlar

    def renkler_(self, o):
        """Oyuncunun giysi renkleri: (forma, şort, çorap, ayakkabı, ten, saç)."""
        forma, kenar = o.renk, o.kenar
        if o.taraf == "hakem":
            return forma, "#111111", "#111111", "#0c0c0c", o.ten, o.sac
        if o.taraf == "hoca":
            return "#23282d", "#1a1d20", "#1a1d20", "#0c0c0c", o.ten, o.sac
        sort = "#1b1b1b" if saha.renk_farki(forma, "#1b1b1b") > 120 else "#f2f2f2"
        if o.mevki == "KL":
            sort = koyu(forma, 0.55)
        return forma, sort, kenar, "#101010", o.ten, o.sac

    def uzuv(self, a, b, kalin, renk):
        self.create_line(a[0], a[1], b[0], b[1], fill=renk, width=max(1.2, kalin), capstyle="round")

    def oyuncu_ciz(self, o):
        """Eklemli insan figürü: koşu döngüsünde dizler bükülür, ayak yerden kalkar, kollar ters sallanır;
        gövde koşarken öne eğilir. Forma tek yandan gölgelenir. Vuruşta bacak uzanır, kafa için sıçrar."""
        ayak = self.izdusum(o.x, o.y, 0)
        olcek = ayak[2]
        if ayak[0] < -40 or ayak[0] > self.winfo_width() + 40:
            return
        m = max(3.0, olcek * FIGUR)                 # figürün piksel/metre ölçeği
        forma, sort, corap, krampon, ten, sac = self.renkler_(o)
        if o.dalis > self.zaman:
            self.yatay_ciz(o, m, 0.6, o.dalis_yon)                # kaleci topa uçar
            return
        if o.kayma > self.zaman:
            self.yatay_ciz(o, m, 0.15, -o.kayma_yon)              # ayakları önde kayar
            return
        if o.dusme > self.zaman:
            self.yatay_ciz(o, m, 0.12, 1 if o.x < BOY / 2 else -1)
            return
        sx = ayak[0]
        z0 = o.yukseklik(self.zaman)
        taban = self.izdusum(o.x, o.y, z0)[1]
        f = o.yon

        def P(dx, z):
            return sx + dx * m, taban - z * m

        hareket = min(1.0, o.hiz / (OYUNCU_HIZI * KARE_MS / 1000) * 1.3)
        egim = 0.08 * hareket * f
        vuruyor = o.vurus > self.zaman
        havada = z0 > 0.02
        bacaklar = []
        for sira, ek in ((0, math.pi), (1, 0.0)):        # önce uzak bacak, sonra yakın bacak
            p = o.faz + ek
            salinim = math.sin(p) * 0.3 * hareket
            kalkis = max(0.0, math.cos(p)) * 0.2 * hareket
            kalca = (0.03 * f * (1 if sira else -1), 0.93)
            ayak_n = (f * salinim, 0.07 + kalkis)
            diz = ((kalca[0] + ayak_n[0]) / 2 + f * (0.07 + kalkis * 0.6), 0.5 + kalkis * 0.5)
            vuran = 1 if o.vurus_yon == f else 0
            if vuruyor and sira == vuran:
                ayak_n, diz = (o.vurus_yon * 0.6, 0.32), (o.vurus_yon * 0.32, 0.56)
            elif havada:
                ayak_n, diz = (-f * 0.12 + sira * 0.08 * f, 0.22), (f * 0.14, 0.5)
            bacaklar.append((sira, kalca, diz, ayak_n))
        omuz_z, bel_z = 1.46, 0.98
        kollar = []
        for sira, ek in ((0, 0.0), (1, math.pi)):          # kollar bacakların tersine
            p = o.faz + ek
            s = math.sin(p) * 0.26 * hareket
            omuz = (egim + 0.02 * f * (1 if sira else -1), omuz_z - 0.04)
            dirsek = (omuz[0] + f * s * 0.55, omuz[1] - 0.27)
            el = (dirsek[0] + f * (s * 0.6 + 0.12 * hareket), dirsek[1] - 0.24 + 0.1 * hareket)
            if havada:
                dirsek, el = (omuz[0] + f * 0.12 * (1 if sira else -1), omuz[1] + 0.1), \
                             (omuz[0] + f * 0.2 * (1 if sira else -1), omuz[1] + 0.35)
            kollar.append((sira, omuz, dirsek, el))
        kart = o.id == "hakem" and o.kart and o.kart[1] > self.zaman
        bayrak = o.taraf == "hakem" and o.id != "hakem"
        if kart:
            kollar[1] = (1, kollar[1][1], (kollar[1][1][0] + 0.05, omuz_z + 0.25), (kollar[1][1][0] + 0.08, omuz_z + 0.55))
        if bayrak and o.bayrak > self.zaman:
            kollar[1] = (1, kollar[1][1], (kollar[1][1][0] + 0.08, omuz_z + 0.22), (kollar[1][1][0] + 0.1, omuz_z + 0.5))

        def bacak_ciz(sira, kalca, diz, ayak_n):
            golge = 0.22 if sira == 0 else 0.0
            K, D, A = P(*kalca), P(*diz), P(*ayak_n)
            if o.taraf == "hoca":
                self.uzuv(K, D, 0.16 * m, koyu(sort, golge))
                self.uzuv(D, A, 0.14 * m, koyu(sort, golge))
            else:
                self.uzuv(K, D, 0.15 * m, koyu(ten, golge))           # uyluk
                self.uzuv(D, A, 0.12 * m, koyu(corap, golge))         # çorap
                self.uzuv(P(diz[0] * 0.6 + ayak_n[0] * 0.4, diz[1] * 0.6 + ayak_n[1] * 0.4), A, 0.13 * m,
                          koyu(corap, golge))
            ucu = (ayak_n[0] + f * 0.11, ayak_n[1] - 0.02)
            self.uzuv(A, P(*ucu), 0.09 * m, krampon)

        def kol_ciz(sira, omuz, dirsek, el):
            golge = 0.25 if sira == 0 else 0.0
            O, D, E = P(*omuz), P(*dirsek), P(*el)
            kol = koyu(forma, golge)
            self.uzuv(O, D, 0.11 * m, kol)
            self.uzuv(D, E, 0.085 * m, kol if o.mevki == "KL" or o.taraf == "hoca" else koyu(ten, golge))
            r = 0.055 * m * (1.4 if o.mevki == "KL" else 1)
            el_renk = "#e9eef2" if o.mevki == "KL" else koyu(ten, golge)
            self.create_oval(E[0] - r, E[1] - r, E[0] + r, E[1] + r, fill=el_renk, outline="")

        kol_ciz(*kollar[0])
        bacak_ciz(*bacaklar[0])
        bacak_ciz(*bacaklar[1])
        # Şort
        self.create_polygon(*P(-0.19, bel_z + 0.04), *P(0.19, bel_z + 0.04), *P(0.21 + 0.03 * f, 0.7),
                            *P(-0.21 + 0.03 * f, 0.7), fill=sort, outline="")
        if o.taraf == "hoca":                   # uzun palto
            self.create_polygon(*P(egim - 0.24, omuz_z), *P(egim + 0.24, omuz_z), *P(0.26, 0.58), *P(-0.26, 0.58),
                                fill=forma, outline="")
        # Gövde (forma) ve ışık almayan yanı
        self.create_polygon(*P(egim - 0.24, omuz_z), *P(egim + 0.24, omuz_z), *P(0.18, bel_z - 0.02),
                            *P(-0.18, bel_z - 0.02), fill=forma, outline="")
        self.create_polygon(*P(egim + 0.06, omuz_z), *P(egim + 0.24, omuz_z), *P(0.18, bel_z - 0.02),
                            *P(0.04, bel_z - 0.02), fill=koyu(forma, 0.16), outline="")
        self.create_polygon(*P(egim - 0.24, omuz_z), *P(egim + 0.24, omuz_z), *P(egim + 0.22, omuz_z - 0.05),
                            *P(egim - 0.22, omuz_z - 0.05), fill=o.kenar if o.taraf != "hoca" else forma,
                            outline="")
        if m > 9 and o.no != "":
            cx, cy = P(egim * 0.5, (omuz_z + bel_z) / 2 + 0.02)
            self.create_text(cx, cy, text=str(o.no), fill=saha.numara_rengi(forma),
                             font=(KALIN_YAZI_TIPI, max(5, int(m * 0.17))))
        # Boyun ve baş
        bx, by = P(egim * 1.2, omuz_z + 0.2)
        self.uzuv(P(egim, omuz_z - 0.02), P(egim * 1.1, omuz_z + 0.08), 0.08 * m, koyu(ten, 0.12))
        rx, ry = 0.11 * m, 0.13 * m
        self.create_oval(bx - rx, by - ry, bx + rx, by + ry, fill=ten, outline="")
        self.create_arc(bx - rx * 1.05, by - ry * 1.08, bx + rx * 1.05, by + ry * 0.9, start=0 if f < 0 else 20,
                        extent=160, fill=sac, outline="")
        kol_ciz(*kollar[1])
        if kart:
            el = P(*kollar[1][3])
            self.create_rectangle(el[0] - 0.08 * m, el[1] - 0.26 * m, el[0] + 0.08 * m, el[1] - 0.02 * m,
                                  fill=o.kart[0], outline="#111111", width=0.5)
        if bayrak:
            el = P(*kollar[1][3])
            ucu = (el[0] + 0.12 * m, el[1] - 0.55 * m)
            self.create_line(el[0], el[1], ucu[0], ucu[1], fill="#e6e6e6", width=max(1, 0.025 * m))
            dalga = math.sin(self.zaman * 0.03) * 0.05 * m if o.bayrak > self.zaman else 0
            self.create_polygon(ucu[0], ucu[1], ucu[0] + 0.3 * m, ucu[1] + 0.05 * m + dalga, ucu[0] + 0.3 * m,
                                ucu[1] + 0.22 * m + dalga, ucu[0], ucu[1] + 0.2 * m, fill="#ff4d3d", outline="")
        if o.taraf in ("hakem", "hoca"):
            return
        bas_ust = by - ry - 3
        if o.id == self.sahip or m > 16:
            self.create_text(bx + 1, bas_ust - 6, text=o.ad, fill=saydam("#000000", 160), font=(YAZI_TIPI, 8))
            self.create_text(bx, bas_ust - 7, text=o.ad, fill="white", font=(YAZI_TIPI, 8))
        if o.id == self.sahip and self.top_hareket is None:
            uc = bas_ust - 16                      # topa sahip oyuncunun üstünde küçük ok
            self.create_polygon(bx - 4, uc - 6, bx + 4, uc - 6, bx, uc, fill=forma, outline="white")

    def yatay_ciz(self, o, m, z, yon):
        """Yerde ya da havada yatay duran insan (kaleci uçuşu, kayarak müdahale, düşen oyuncu).
        yon: başın baktığı taraf."""
        forma, sort, corap, krampon, ten, sac = self.renkler_(o)
        sx, y, olcek = self.izdusum(o.x, o.y, z)
        y -= 0.12 * m
        kalca_x, omuz_x = sx - yon * 0.25 * m, sx + yon * 0.28 * m
        for dy, golge in ((-0.05, 0.22), (0.05, 0.0)):       # bacaklar
            diz = (kalca_x - yon * 0.42 * m, y + dy * m)
            ayak = (kalca_x - yon * 0.85 * m, y + (dy + 0.03) * m)
            self.uzuv((kalca_x, y), diz, 0.15 * m, koyu(ten, golge))
            self.uzuv(diz, ayak, 0.12 * m, koyu(corap, golge))
            self.uzuv(ayak, (ayak[0] - yon * 0.1 * m, ayak[1] - 0.03 * m), 0.09 * m, krampon)
        self.uzuv((kalca_x + yon * 0.04 * m, y), (kalca_x - yon * 0.2 * m, y), 0.3 * m, sort)
        self.uzuv((kalca_x + yon * 0.05 * m, y), (omuz_x, y - 0.02 * m), 0.36 * m, forma)
        self.uzuv((kalca_x + yon * 0.05 * m, y + 0.08 * m), (omuz_x, y + 0.06 * m), 0.14 * m, koyu(forma, 0.18))
        el = (omuz_x + yon * 0.55 * m, y - 0.18 * m)
        self.uzuv((omuz_x, y - 0.05 * m), el, 0.1 * m, forma if o.mevki == "KL" else ten)
        r = 0.06 * m * (1.4 if o.mevki == "KL" else 1)
        self.create_oval(el[0] - r, el[1] - r, el[0] + r, el[1] + r,
                         fill="#e9eef2" if o.mevki == "KL" else ten, outline="")
        bx = omuz_x + yon * 0.2 * m
        self.create_oval(bx - 0.13 * m, y - 0.12 * m, bx + 0.13 * m, y + 0.1 * m, fill=ten, outline="")
        self.create_arc(bx - 0.13 * m, y - 0.13 * m, bx + 0.13 * m, y + 0.1 * m, start=90 if yon < 0 else -90,
                        extent=180, fill=sac, outline="")

    # -------------------------------------------------------- top ve efektler

    def top_golgesi(self):
        x, y, z = self.top
        golge = self.izdusum(x, y, 0)
        r = max(2.5, 0.26 * golge[2]) / (1 + z * 0.15)
        self.create_oval(golge[0] - r, golge[1] - r * 0.35, golge[0] + r, golge[1] + r * 0.35,
                         fill=saydam("#000000", max(25, 110 - z * 18)), outline="")

    def top_izi_ciz(self):
        """Şutta topun arkasında incelerek kaybolan iz."""
        iz = list(self.top_izi) if self.zaman < self.iz_bitis + 400 else []
        for i in range(1, len(iz)):
            a, b = self.izdusum(*iz[i - 1]), self.izdusum(*iz[i])
            oran = i / len(iz)
            self.create_line(a[0], a[1], b[0], b[1], fill=saydam("#ffffff", 40 + 150 * oran),
                             width=max(1, b[2] * 0.2 * oran), capstyle="round")

    def top_ciz(self):
        """Gölgelendirilmiş top: alt-sağ yarısı koyu, sol üstte parlama; desen top yuvarlandıkça döner."""
        x, y, z = self.top
        top = self.izdusum(x, y, z + 0.11)
        r = max(2.5, 0.26 * top[2])
        cx, cy = top[0], top[1] - r * 0.6
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#aeb4ba", outline="")
        self.create_oval(cx - r * 0.95, cy - r * 0.95, cx + r * 0.8, cy + r * 0.8, fill="#f3f4f5", outline="")
        for aci in (self.top_donus, self.top_donus + 2.1, self.top_donus + 4.2):
            px, py = cx + math.cos(aci) * r * 0.5, cy + math.sin(aci) * r * 0.35
            k = r * 0.24
            self.create_oval(px - k, py - k, px + k, py + k, fill="#2b2f33", outline="")
        self.create_oval(cx - r * 0.55, cy - r * 0.6, cx - r * 0.15, cy - r * 0.25, fill=saydam("#ffffff", 200),
                         outline="")

    def hava_ciz(self):
        """Yağmur çizgileri ya da yavaşça düşen kar taneleri (yarı saydam)."""
        if self.hava == "acik":
            return
        g, h = self.winfo_width(), self.winfo_height()
        if self.hava == "yagmur":
            self.create_rectangle(0, 0, g, h, fill=saydam("#7d8c99", 22), outline="")
            renk = saydam("#b9c9d8", 90 if self.gece else 110)
            for i in range(150):
                x, y = random.uniform(0, g + 40), random.uniform(-20, h)
                uzunluk = random.uniform(10, 20)
                self.create_line(x, y, x - uzunluk * 0.25, y + uzunluk, fill=renk, width=1)
        else:
            for p in self.parcaciklar:
                p[1] = (p[1] + 0.0035 * p[2]) % 1.0
                x = (p[0] + 0.01 * math.sin(self.zaman * 0.002 + p[2] * 9)) % 1.0 * g
                r = 1.2 * p[2] + 0.6
                self.create_oval(x - r, p[1] * h - r, x + r, p[1] * h + r, fill=saydam("#f4f7fa", 210), outline="")

    def konfeti_ciz(self):
        """Golden sonra ekranın üstünden takım renklerinde konfeti yağar (dönen kâğıt parçaları)."""
        if not self.konfeti:
            return
        g, h = self.winfo_width(), self.winfo_height()
        kalan = []
        for p in self.konfeti:
            p[1] += p[2]
            p[4] += 0.2
            if p[1] > 1.05:
                continue
            kalan.append(p)
            x, y = p[0] * g + math.sin(p[4]) * 8, p[1] * h
            if y < 0:
                continue
            en, boy = 4 * abs(math.cos(p[4])) + 1, 2.5
            c, s = math.cos(p[4] * 0.7), math.sin(p[4] * 0.7)
            self.create_polygon(x - en * c + boy * s, y - en * s - boy * c, x + en * c + boy * s, y + en * s - boy * c,
                                x + en * c - boy * s, y + en * s + boy * c, x - en * c - boy * s, y - en * s + boy * c,
                                fill=p[3], outline="")
        self.konfeti = kalan

    # -------------------------------------------------------- ekran yazıları

    def mini_harita(self):
        """Sağ altta tüm sahayı yukarıdan gösteren küçük harita."""
        g, h = self.winfo_width(), self.winfo_height()
        en, boy = 150, 150 * EN / BOY
        x0, y0 = g - en - 14, h - boy - 14
        self.yuvarlak_kutu(x0 - 5, y0 - 5, x0 + en + 5, y0 + boy + 5, 6, fill=saydam("#0b1118", 200))
        self.create_rectangle(x0, y0, x0 + en, y0 + boy, fill=saydam("#2f7a3d", 200), outline="")
        self.create_rectangle(x0, y0, x0 + en, y0 + boy, fill="", outline=saydam("#ffffff", 120))
        self.create_line(x0 + en / 2, y0, x0 + en / 2, y0 + boy, fill=saydam("#ffffff", 120))
        k = en / BOY
        for kale_x in (0, BOY):
            a = x0 + kale_x * k
            b = a + (16.5 * k if kale_x == 0 else -16.5 * k)
            self.create_rectangle(min(a, b), y0 + (EN / 2 - 20.15) * k, max(a, b), y0 + (EN / 2 + 20.15) * k,
                                  fill="", outline=saydam("#ffffff", 120))
        yarim = self.winfo_width() / 2 / max(1.0, self.izdusum(0, EN / 2)[2])
        sol, sag = max(0, self.kamera_x - yarim), min(BOY, self.kamera_x + yarim)
        self.create_rectangle(x0 + sol * k, y0, x0 + sag * k, y0 + boy, fill=saydam("#ffffff", 22),
                              outline=saydam("#ffffff", 90))
        for o in self.oyuncular.values():
            px, py = x0 + o.x * k, y0 + (EN - o.y) * k       # harita yukarıdan; yakın kenar aşağıda
            r = 3 if o.id != self.sahip else 4
            self.create_oval(px - r, py - r, px + r, py + r, fill=o.renk, outline=o.kenar)
        tx, ty = x0 + self.top[0] * k, y0 + (EN - self.top[1]) * k
        self.create_oval(tx - 2.5, ty - 2.5, tx + 2.5, ty + 2.5, fill="white", outline="#111111")

    def yazilari_ciz(self, tekrar=False):
        """Yayın grafikleri: skor tabelası, stadyum bilgisi, topla oynama, kamera düğmeleri, mesajlar."""
        g = self.winfo_width()
        m = self.motor
        ev, dep = m.takim["ev"], m.takim["dep"]
        f_ad, f_skor = (KALIN_YAZI_TIPI, 10), (KALIN_YAZI_TIPI, 12)
        en_ev, en_dep = self.yazi_genisligi(ev, *f_ad), self.yazi_genisligi(dep, *f_ad)
        x = 12
        genislik = en_ev + en_dep + 150
        self.yuvarlak_kutu(x, 10, x + genislik, 38, 6, fill=saydam("#0b1118", 225))
        self.create_rectangle(x + 8, 16, x + 12, 32, fill=self.renkler["ev"][0], outline="")
        self.create_text(x + 18, 24, text=ev, anchor="w", fill="white", font=f_ad)
        skor_x = x + 24 + en_ev
        self.yuvarlak_kutu(skor_x, 14, skor_x + 50, 34, 4, fill="#e9eef2")
        self.create_text(skor_x + 25, 24, text=f"{m.skor['ev']} - {m.skor['dep']}", fill="#0b1118", font=f_skor)
        self.create_text(skor_x + 58, 24, text=dep, anchor="w", fill="white", font=f_ad)
        self.create_rectangle(skor_x + 62 + en_dep, 16, skor_x + 66 + en_dep, 32, fill=self.renkler["dep"][0],
                              outline="")
        self.yuvarlak_kutu(x + genislik - 46, 14, x + genislik - 6, 34, 4, fill="#2ea043")
        self.create_text(x + genislik - 26, 24, text=f"{m.dakika}'", fill="white", font=f_ad)
        hava = {"acik": "açık", "yagmur": "yağmurlu", "kar": "karlı"}[self.hava]
        bilgi = f"{self.stadyum_adi}  ·  {self.seyirci:,} seyirci".replace(",", ".") + \
            f"  ·  {'akşam' if self.gece else 'gündüz'}, {hava}"
        self.create_text(x + 2, 47, text=bilgi, anchor="w", fill="#000000", font=(YAZI_TIPI, 8))
        self.create_text(x + 1, 46, text=bilgi, anchor="w", fill="#e3eaf0", font=(YAZI_TIPI, 8))
        # Topla oynama çubuğu
        ev_yuzde = max(20, min(80, m.topla_oynama()))
        cubuk = 170
        self.yuvarlak_kutu(x, 56, x + cubuk, 62, 3, fill=self.renkler["dep"][0])
        self.yuvarlak_kutu(x, 56, x + cubuk * ev_yuzde / 100, 62, 3, fill=self.renkler["ev"][0])
        self.create_text(x + cubuk + 7, 60, text=f"Topla oynama %{ev_yuzde} - %{100 - ev_yuzde}", anchor="w",
                         fill="#e3eaf0", font=(YAZI_TIPI, 8))
        for i, (x1, y1, x2, y2) in enumerate(self.kamera_dugmeleri()):
            secili = i == self.kamera
            self.yuvarlak_kutu(x1, y1, x2, y2, 5, fill="#2a7de1" if secili else saydam("#0b1118", 210),
                               outline=saydam("#ffffff", 50))
            self.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=KAMERALAR[i][0], fill="white",
                             font=(KALIN_YAZI_TIPI if secili else YAZI_TIPI, 8))
        if tekrar:
            self.yuvarlak_kutu(g - 120, 38, g - 10, 64, 6, fill="#c62832")
            self.create_text(g - 65, 51, text="▶ TEKRAR", fill="white", font=(KALIN_YAZI_TIPI, 11))
            return
        if self.yazi and self.zaman <= self.yazi[2]:
            metin, renk, son = self.yazi
            buyuk = metin.startswith("GOOOL")
            boyut = 26 if buyuk else 13
            y = 82 if buyuk else 66
            genislik = self.yazi_genisligi(metin, KALIN_YAZI_TIPI, boyut) + 44
            self.yuvarlak_kutu(g / 2 - genislik / 2, y - boyut, g / 2 + genislik / 2, y + boyut, 8,
                               fill=saydam("#0b1118", 215))
            self.yuvarlak_kutu(g / 2 - genislik / 2, y - boyut, g / 2 - genislik / 2 + 6, y + boyut, 3, fill=renk)
            self.create_text(g / 2 + 3, y, text=metin, fill=renk, font=(KALIN_YAZI_TIPI, boyut))

    def durdur(self):
        self.calisiyor = False
