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
# Maç motoru her dakikanın olaylarını verir (gol, şut, kart...). Bu dosya o dakikayı
# kısa bir animasyona çevirir: topa sahip olan takım paslaşır, atak varsa top ceza
# sahasına taşınır ve şut çekilir; oyuncular dizilişlerine göre topa doğru kayar.
# =============================================================================

import math
import random
import tkinter as tk

from oyun.taktik import yerlesim
from arayuz import saha
from arayuz.tema import KALIN_YAZI_TIPI, YAZI_TIPI

BOY, EN = 105.0, 68.0                  # saha (metre)
KAMERA_Y, KAMERA_Z = -19.0, 15.0       # kamera yan çizginin 19 m dışında, 15 m yükseklikte
KARE_MS = 40                           # 25 kare/saniye
OYUNCU_HIZI = 11.0                     # m/s (animasyon zamanında)
FIGUR = 1.6                            # oyuncular okunaklı olsun diye gerçeğinden büyük çizilir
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
        self.hedef = temel
        self.renk = renk
        self.kenar = kenar
        self.ten = TEN[sum(map(ord, oyuncu["ad"])) % len(TEN)]


class Mac3D(tk.Canvas):
    """Canlı maçın 3D sahnesi. dakika(olaylar, sure_ms) her maç dakikası için çağrılır."""

    def __init__(self, ust, durum, motor, **ayarlar):
        super().__init__(ust, background="#10161c", highlightthickness=0, **ayarlar)
        self.durum = durum
        self.motor = motor
        renkler = saha.mac_renkleri(durum, motor.takim["ev"], motor.takim["dep"])
        self.renkler = {t: (renkler[t]["forma"], renkler[t]["kenar"]) for t in ("ev", "dep")}
        if renkler["ev"]["forma"] == renkler["dep"]["forma"]:
            self.renkler["dep"] = ("#e0703a", "#ffffff")
        self.oyuncular = {}
        self.top = [BOY / 2, EN / 2, 0.0]
        self.top_hareket = None                 # (başlangıç, bitiş, zaman_bas, süre, yükseklik)
        self.sahip = None                       # topu süren oyuncunun kimliği
        self.zaman = 0.0                        # animasyon saati (ms)
        self.plan = []                          # [(zaman, işlem), ...]
        self.kamera_x = BOY / 2
        self.yazi = None                        # (metin, renk, bitiş zamanı)
        self.hucum_eden = None
        self.calisiyor = True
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

    # -------------------------------------------------------- bir dakikanın planı

    def dakika(self, olaylar, sure_ms):
        """Motorun bu dakikadaki olaylarını sure_ms uzunluğunda bir animasyona çevirir."""
        self.kadro_esitle()
        self.plan = []
        bas = self.zaman
        firsat = next((olay for olay in olaylar if olay[0] in ("gol", "firsat")), None)
        if firsat:
            taraf = firsat[1]
        else:
            topla = self.motor.topla_oynama()
            taraf = "ev" if random.random() < topla / 100 else "dep"
        self.hucum_eden = taraf
        yon = self.hucum_yonu(taraf)
        takim = self.takim(taraf)
        if not takim:
            return
        orta_sahalar = [o for o in takim if o.mevki in ("OS", "DF")] or takim
        forvetler = [o for o in takim if o.mevki in ("FV", "OS")] or takim

        adimlar = []
        if firsat:
            # Atak: orta sahadan iki pas, sonra şut
            adimlar.append(("pas", random.choice(orta_sahalar), None))
            adimlar.append(("pas", random.choice(forvetler), (BOY / 2 + yon * random.uniform(20, 30),
                                                               random.uniform(18, 50))))
            sutcu_id = None
            if firsat[0] == "gol" and self.motor.goller:
                sutcu_id = self.motor.goller[-1][2]
            elif firsat[0] == "firsat":
                sutcu_id = firsat[2].split("|")[2]
            sutcu = self.oyuncular.get(sutcu_id) or random.choice(forvetler)
            adimlar.append(("pas", sutcu, (BOY / 2 + yon * random.uniform(33, 40), random.uniform(24, 44))))
            sonuc = "gol" if firsat[0] == "gol" else firsat[2].split("|")[1]
            adimlar.append(("sut", sutcu, sonuc))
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

    def islem_yap(self, islem, sure):
        tur = islem[0]
        if tur == "pas":
            alan, hedef = islem[1], islem[2]
            nokta = hedef or (alan.hedef if alan.hedef else (alan.x, alan.y))
            if hedef is None:
                nokta = (alan.x + self.hucum_yonu(alan.taraf) * random.uniform(2, 8), alan.y + random.uniform(-5, 5))
            nokta = (max(1, min(BOY - 1, nokta[0])), max(1, min(EN - 1, nokta[1])))
            mesafe = math.dist(self.top[:2], nokta)
            self.top_at(nokta, sure * 0.8, yukseklik=min(6, mesafe / 8) if mesafe > 22 else 0.3)
            alan.hedef = nokta
            self.sahip = alan.id
        elif tur == "sut":
            sutcu, sonuc = islem[1], islem[2]
            kale_x = BOY if sutcu.taraf == "ev" else 0
            if sonuc == "gol":
                nokta = (kale_x + (1.2 if kale_x else -1.2), random.uniform(30.8, 37.2))
                self.top_at(nokta, sure * 0.5, yukseklik=random.uniform(0.6, 2.0), son_z=random.uniform(0.3, 1.8))
                self.yazi = ("GOOOL!  " + sutcu.ad, "#ffffff", self.zaman + 2600)
            elif sonuc == "kurtaris":
                kaleci = next((o for o in self.oyuncular.values() if o.mevki == "KL" and o.taraf != sutcu.taraf), None)
                nokta = (kaleci.x, kaleci.y) if kaleci else (kale_x, EN / 2)
                self.top_at(nokta, sure * 0.5, yukseklik=1.2)
                self.yazi = (f"Kurtarış!  ({sutcu.ad} şut)", "#9fd3ff", self.zaman + 1500)
                if kaleci:
                    self.sahip = kaleci.id
            else:
                nokta = (kale_x + (2.5 if kale_x else -2.5), random.choice((random.uniform(22, 29), random.uniform(39, 46))))
                self.top_at(nokta, sure * 0.5, yukseklik=3.0)
                self.yazi = (f"Az farkla dışarı  ({sutcu.ad})", "#c9c9c9", self.zaman + 1500)
            if sonuc != "kurtaris":
                self.sahip = None
        elif tur == "yazi":
            self.yazi = (islem[1], islem[2], self.zaman + sure)

    def top_at(self, nokta, sure, yukseklik=0.3, son_z=0.0):
        self.top_hareket = (tuple(self.top), (nokta[0], nokta[1], son_z), self.zaman, max(120, sure), yukseklik)

    def santra(self):
        """Gol sonrası top orta noktaya döner."""
        self.top = [BOY / 2, EN / 2, 0.0]
        self.top_hareket = None
        self.sahip = None

    # -------------------------------------------------------- kare döngüsü

    def kare(self):
        if not self.calisiyor or not self.winfo_exists():
            return
        self.zaman += KARE_MS
        while self.plan and self.plan[0][0] <= self.zaman:
            zaman, islem, sure = self.plan.pop(0)
            self.islem_yap(islem, sure)
        self.top_guncelle()
        self.oyunculari_guncelle()
        self.ciz()
        self.after(KARE_MS, self.kare)

    def top_guncelle(self):
        if self.top_hareket is None:
            sahip = self.oyuncular.get(self.sahip)
            if sahip:
                yon = self.hucum_yonu(sahip.taraf)
                self.top = [sahip.x + yon * 0.6, sahip.y, 0.1]
            return
        bas, son, zaman_bas, sure, yukseklik = self.top_hareket
        oran = min(1.0, (self.zaman - zaman_bas) / sure)
        self.top[0] = bas[0] + (son[0] - bas[0]) * oran
        self.top[1] = bas[1] + (son[1] - bas[1]) * oran
        self.top[2] = bas[2] + (son[2] - bas[2]) * oran + 4 * yukseklik * oran * (1 - oran)
        if oran >= 1:
            self.top_hareket = None
            if self.yazi and self.yazi[0].startswith("GOOOL") and (self.top[0] <= 0 or self.top[0] >= BOY):
                self.after(1800, self.santra)

    def oyunculari_guncelle(self):
        tx, ty = self.top[0], self.top[1]
        adim = OYUNCU_HIZI * KARE_MS / 1000
        for o in self.oyuncular.values():
            yon = self.hucum_yonu(o.taraf)
            if o.id == self.sahip and self.top_hareket is None:
                hedef = (o.x + yon * 0.25, o.y)          # topla ilerler
            elif o.mevki == "KL":
                kale_x = 2 if o.taraf == "ev" else BOY - 2
                hedef = (kale_x + yon * max(0, min(8, (abs(tx - kale_x) < 35) * 3)), EN / 2 + (ty - EN / 2) * 0.15)
            else:
                ileri = 7 if o.taraf == self.hucum_eden else -6
                hx = o.temel[0] + yon * ileri + (tx - BOY / 2) * 0.38
                hy = o.temel[1] + (ty - EN / 2) * 0.22
                hedef = (hx, hy)
                # topa en yakın rakip pres yapar
            dx, dy = hedef[0] - o.x, hedef[1] - o.y
            mesafe = math.hypot(dx, dy)
            if mesafe > 0.05:
                k = min(1.0, adim / mesafe)
                o.x += dx * k
                o.y += dy * k
            o.x = max(-1, min(BOY + 1, o.x))
            o.y = max(-1.5, min(EN + 1, o.y))
        # Topa en yakın savunmacı topa koşar (pres)
        if self.hucum_eden:
            savunanlar = [o for o in self.oyuncular.values() if o.taraf != self.hucum_eden and o.mevki != "KL"]
            if savunanlar:
                en_yakin = min(savunanlar, key=lambda o: math.dist((o.x, o.y), (tx, ty)))
                dx, dy = tx - en_yakin.x, ty - en_yakin.y
                mesafe = math.hypot(dx, dy)
                if mesafe > 2:
                    en_yakin.x += dx / mesafe * adim * 0.6
                    en_yakin.y += dy / mesafe * adim * 0.6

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

    def ciz(self):
        if self.winfo_width() < 50:
            return
        # Kamera topu yumuşakça takip eder, sahanın dışına taşmaz
        g = self.winfo_width()
        hedef_x = max(16, min(BOY - 16, self.top[0]))
        self.kamera_x += (hedef_x - self.kamera_x) * 0.08
        self.delete("all")
        h = self.winfo_height()
        self.create_rectangle(0, 0, g, h, fill="#141d24", outline="")
        # tribün şeridi
        sx, sy, o = self.izdusum(0, EN + 4)
        self.create_rectangle(0, 0, g, sy, fill="#1b2630", outline="")
        for i in range(0, g, 14):
            self.create_line(i, sy - 6, i + 7, sy - 18, fill="#25333f", width=3)
        # çim şeritleri
        self.cokgen([(-4, -4), (BOY + 4, -4), (BOY + 4, EN + 4), (-4, EN + 4)], fill=CIM2, outline="")
        serit = BOY / 14
        for i in range(0, 14, 2):
            self.cokgen([(i * serit, -4), ((i + 1) * serit, -4), ((i + 1) * serit, EN + 4), (i * serit, EN + 4)],
                        fill=CIM1, outline="")
        # çizgiler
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

        # Kaleler, oyuncular ve top derinliğe göre (uzaktan yakına) çizilir
        nesneler = [("kale", 0, EN / 2), ("kale", BOY, EN / 2)]
        nesneler += [("oyuncu", o) for o in self.oyuncular.values()]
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
        self.yazilari_ciz()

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
        # file
        for yy in (a, b):
            p = self.izdusum(x, yy, 2.44)
            q = self.izdusum(x + derin, yy, 0)
            self.create_line(p[0], p[1], q[0], q[1], fill="#9aa8a0", width=1)
        q1, q2 = self.izdusum(x + derin, a, 0), self.izdusum(x + derin, b, 0)
        self.create_line(q1[0], q1[1], q2[0], q2[1], fill="#9aa8a0", width=1)

    def oyuncu_ciz(self, o):
        ayak = self.izdusum(o.x, o.y, 0)
        olcek = ayak[2]
        if ayak[0] < -40 or ayak[0] > self.winfo_width() + 40:
            return
        en = max(4, 0.62 * olcek * FIGUR)
        # gölge
        self.create_oval(ayak[0] - en * 0.9, ayak[1] - en * 0.25, ayak[0] + en * 0.9, ayak[1] + en * 0.25,
                         fill="#1d4d27", outline="")
        diz = self.izdusum(o.x, o.y, 0.55 * FIGUR)[1]
        bel = self.izdusum(o.x, o.y, 0.95 * FIGUR)[1]
        omuz = self.izdusum(o.x, o.y, 1.45 * FIGUR)[1]
        bas = self.izdusum(o.x, o.y, 1.7 * FIGUR)[1]
        # bacaklar (çorap), şort, forma, baş
        self.create_rectangle(ayak[0] - en * 0.42, diz, ayak[0] + en * 0.42, ayak[1], fill=o.kenar, outline="")
        self.create_rectangle(ayak[0] - en * 0.5, bel, ayak[0] + en * 0.5, diz, fill="#1b1b1b" if o.renk != "#1b1b1b"
                              else "#eeeeee", outline="")
        self.create_rectangle(ayak[0] - en * 0.55, omuz, ayak[0] + en * 0.55, bel, fill=o.renk, outline=o.kenar)
        r = max(2, en * 0.32)
        self.create_oval(ayak[0] - r, bas - r, ayak[0] + r, bas + r, fill=o.ten, outline="")
        if olcek * FIGUR > 9:
            self.create_text(ayak[0], (omuz + bel) / 2, text=str(o.no), fill=saha.numara_rengi(o.renk),
                             font=(KALIN_YAZI_TIPI, max(6, int(olcek * 0.35))))
        if o.id == self.sahip or olcek * FIGUR > 16:
            self.create_text(ayak[0], bas - r - 7, text=o.ad, fill="white", font=(YAZI_TIPI, 8))

    def top_ciz(self):
        x, y, z = self.top
        golge = self.izdusum(x, y, 0)
        top = self.izdusum(x, y, z + 0.11)
        r = max(3, 0.3 * top[2])
        self.create_oval(golge[0] - r, golge[1] - r * 0.35, golge[0] + r, golge[1] + r * 0.35, fill="#1d4d27",
                         outline="")
        self.create_oval(top[0] - r, top[1] - r, top[0] + r, top[1] + r, fill="white", outline="#333333")

    def yazilari_ciz(self):
        g = self.winfo_width()
        m = self.motor
        skor = f"{m.takim['ev']}  {m.skor['ev']} - {m.skor['dep']}  {m.takim['dep']}    {m.dakika}'"
        self.create_rectangle(10, 10, 20 + len(skor) * 7.2, 36, fill="#0d1318", outline="#2f3b45")
        self.create_text(16, 23, text=skor, anchor="w", fill="white", font=(KALIN_YAZI_TIPI, 10))
        if self.yazi and self.zaman <= self.yazi[2]:
            metin, renk, son = self.yazi
            buyuk = metin.startswith("GOOOL")
            boyut = 26 if buyuk else 13
            y = 70 if buyuk else 56
            genislik = len(metin) * boyut * 0.62 + 30
            self.create_rectangle(g / 2 - genislik / 2, y - boyut, g / 2 + genislik / 2, y + boyut,
                                  fill="#0d1318", outline=renk, width=2)
            self.create_text(g / 2, y, text=metin, fill=renk, font=(KALIN_YAZI_TIPI, boyut))

    def durdur(self):
        self.calisiyor = False
