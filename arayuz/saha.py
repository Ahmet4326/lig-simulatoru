# =============================================================================
# arayuz/saha.py
# Maç detayının matplotlib ile çizilen görselleri:
#
#   oyuncu_konumlari() -> her oyuncunun sahadaki yerini hesaplar
#   saha_ciz()         -> ilk 11'leri saha üzerinde çizer
#   istatistik_ciz()   -> iki takımın istatistiklerini karşılaştırma çubuklarıyla çizer
#   olaylar_ciz()      -> gol, kart ve sakatlıkları dakika sırasıyla zaman çizelgesi olarak çizer
# Kulüp renkleri artık oyunun durumundan (durum["takimlar"][takım]["renk"]) okunuyor,
# çünkü oyunda yüzlerce kulüp var.
# =============================================================================

import os

from matplotlib.patches import Arc, Circle, Rectangle

from oyun.istatistik import ISTATISTIK_ADLARI, mac_istatistik_satirlari, logo_dosya_adi
from oyun.veriler import MEVKILER, VARSAYILAN_RENKLER
from arayuz.yollar import LOGO_KLASORU


def logo_dosyasi(takim):
    """Takımın logo dosyasının yolu: 'Fenerbahçe' -> veri/logolar/fenerbahce.png
    Logo yoksa None döndürür (o zaman kulüp renklerinde rozet çizilir)."""
    yol = os.path.join(LOGO_KLASORU, logo_dosya_adi(takim))
    return yol if os.path.exists(yol) else None


# Saha ölçüleri (metre gibi düşünülebilir): 105 x 68
SAHA_BOYU = 105
SAHA_ENI = 68

# Her mevkinin kendi kalesinden uzaklığı (ev sahibi için; deplasman aynalanır)
MEVKI_UZAKLIGI = {"KL": 5, "DF": 17, "OS": 32, "FV": 45}

SAHA_RENGI = "#1e4d2b"
CIM_SERIDI = "#22593a"      # çimdeki açık renkli şeritler
CIZGI = "#6f9c7a"
DEP_RENGI = "#e0703a"       # iki takımın vurgu rengi çok benzerse deplasmanınki bu olur
YAZI_RENGI = "#ececec"
SOLUK_RENK = "#9a9a9a"
IZ_RENGI = "#333333"        # çubukların arkasındaki gri iz
AYRAC_RENGI = "#2a2a2a"     # "İlk yarı", "Maç sonu" şeritlerinin zemini
LIG_ORTALAMASI_RENGI = "#8a8a8a"


# ------------------------------------------------------------ kulüp renkleri

def renk_bilesenleri(renk):
    """'#A90432' -> (169, 4, 50)"""
    renk = renk.lstrip("#")
    return tuple(int(renk[i:i + 2], 16) for i in (0, 2, 4))


def parlaklik(renk):
    """Rengin ne kadar açık olduğu (0 siyah, 1 beyaz). İnsan gözü yeşili daha parlak görür."""
    r, g, b = renk_bilesenleri(renk)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def renk_farki(renk1, renk2):
    """İki renk birbirine ne kadar benziyor? (0 aynı renk, ~440 siyah-beyaz)"""
    return sum((a - b) ** 2 for a, b in zip(renk_bilesenleri(renk1), renk_bilesenleri(renk2))) ** 0.5


def takim_renkleri(durum, takim):
    """Kulübün (ana renk, ikinci renk) ikilisi."""
    bilgi = durum["takimlar"].get(takim)
    if bilgi is None or not bilgi.get("renk"):
        return VARSAYILAN_RENKLER
    return tuple(bilgi["renk"])


def numara_rengi(forma):
    """Formanın üstündeki yazı: açık formada siyah, koyu formada beyaz."""
    return "#111111" if parlaklik(forma) > 0.6 else "white"


def vurgu_rengi(ana, ikinci):
    """Koyu zemin üstünde okunacak renk (yazı ve çubuklar için).
    Ana renk çok koyuysa (siyah, lacivert) ikinci renk kullanılır."""
    if parlaklik(ana) >= 0.22:
        return ana
    if parlaklik(ikinci) >= 0.22:
        return ikinci
    return "#bbbbbb"


def takim_vurgusu(durum, takim):
    return vurgu_rengi(*takim_renkleri(durum, takim))


def mac_renkleri(durum, ev, dep):
    """Maçtaki iki takımın forma ve vurgu renkleri.
    Renkler birbirine çok benziyorsa (ör. iki kırmızı takım) deplasman ikinci rengini giyer.
    Döndürür: {"ev": {"forma", "kenar", "vurgu"}, "dep": {...}}"""
    ev_ana, ev_ikinci = takim_renkleri(durum, ev)
    dep_ana, dep_ikinci = takim_renkleri(durum, dep)
    if renk_farki(ev_ana, dep_ana) < 120:
        dep_ana, dep_ikinci = dep_ikinci, dep_ana      # deplasman forması
    renkler = {"ev": {"forma": ev_ana, "kenar": ev_ikinci, "vurgu": vurgu_rengi(ev_ana, ev_ikinci)},
               "dep": {"forma": dep_ana, "kenar": dep_ikinci, "vurgu": vurgu_rengi(dep_ana, dep_ikinci)}}
    # Çubuk ve yazı renkleri de birbirine benzemesin
    if renk_farki(renkler["ev"]["vurgu"], renkler["dep"]["vurgu"]) < 90:
        renkler["dep"]["vurgu"] = DEP_RENGI
    return renkler


def kisa_ad(ad_soyad):
    """Uzun isimler sahaya sığsın diye sadece soyadı döndürür: 'Victor Osimhen' -> 'Osimhen'."""
    return ad_soyad.split()[-1]


def puan_rengi(puan):
    """Maç puanı rozetinin rengi: iyi yeşil, kötü kırmızı, orta gri."""
    if puan >= 7.5:
        return "#22b383"
    elif puan <= 5.9:
        return "#d9534f"
    return "#6b6b6b"


# ------------------------------------------------------------ saha

def oyuncu_olaylari(sonuc, oyuncu_id):
    """Oyuncunun maçta kaç gol attığını ve hangi kartı gördüğünü bulur.
    Döndürür: (gol sayısı, kart) -> kart: "" / "Sarı" / "Kırmızı" """
    gol_sayisi = sum(1 for gol in sonuc["goller"] if gol[2] == oyuncu_id)
    kart = ""
    for kayit in sonuc["kartlar"]:
        if kayit[2] == oyuncu_id:
            if kayit[4] == "Sarı" and kart == "":
                kart = "Sarı"
            elif kayit[4] != "Sarı":
                kart = "Kırmızı"     # kırmızı, sarıdan daha önemli
    return gol_sayisi, kart


def oyuncu_konumlari(durum, sonuc, taraf):
    """Bir takımın ilk 11'ini sahaya yerleştirir.

    Oyuncular mevkilerine göre sıralara ayrılır (kaleci, defans, orta saha, forvet).
    Her sıra sahanın enine eşit aralıklarla dizilir. Ev sahibi soldan sağa,
    deplasman sağdan sola oynar.
    Döndürür: [(x, y, oyuncu, maç puanı, gol sayısı, kart), ...]
    """
    ilk11 = [durum["oyuncular"][oyuncu_id] for oyuncu_id in sonuc["ilk11"][taraf] if oyuncu_id in durum["oyuncular"]]
    konumlar = []
    for mevki in MEVKILER:
        oyuncular = [oyuncu for oyuncu in ilk11 if oyuncu["mevki"] == mevki]
        x = MEVKI_UZAKLIGI[mevki]
        if taraf == "dep":
            x = SAHA_BOYU - x
        for i, oyuncu in enumerate(oyuncular):
            y = SAHA_ENI * (i + 1) / (len(oyuncular) + 1)
            gol_sayisi, kart = oyuncu_olaylari(sonuc, oyuncu["id"])
            konumlar.append((x, y, oyuncu, sonuc["puanlar"].get(oyuncu["id"], 6.0), gol_sayisi, kart))
    return konumlar


def sahayi_ciz(eksen):
    """Boş sahayı çizer: şeritli çim, kenar çizgileri, orta saha, ceza sahaları."""
    eksen.add_patch(Rectangle((0, 0), SAHA_BOYU, SAHA_ENI, facecolor=SAHA_RENGI, edgecolor="none"))
    serit = SAHA_BOYU / 10
    for i in range(1, 10, 2):
        eksen.add_patch(Rectangle((i * serit, 0), serit, SAHA_ENI, facecolor=CIM_SERIDI, edgecolor="none"))
    eksen.add_patch(Rectangle((0, 0), SAHA_BOYU, SAHA_ENI, fill=False, edgecolor=CIZGI, linewidth=1.5))
    eksen.plot([SAHA_BOYU / 2, SAHA_BOYU / 2], [0, SAHA_ENI], color=CIZGI, linewidth=1.2)
    eksen.add_patch(Circle((SAHA_BOYU / 2, SAHA_ENI / 2), 9.15, fill=False, edgecolor=CIZGI, linewidth=1.2))
    for kale_x, yon, aci in ((0, 1, -53), (SAHA_BOYU, -1, 127)):
        eksen.add_patch(Rectangle((kale_x, SAHA_ENI / 2 - 20.15), 16.5 * yon, 40.3,
                                  fill=False, edgecolor=CIZGI, linewidth=1.2))
        eksen.add_patch(Rectangle((kale_x, SAHA_ENI / 2 - 9.15), 5.5 * yon, 18.3,
                                  fill=False, edgecolor=CIZGI, linewidth=1.2))
        eksen.add_patch(Arc((kale_x + 11 * yon, SAHA_ENI / 2), 18.3, 18.3, theta1=aci, theta2=aci + 106,
                            edgecolor=CIZGI))


def saha_ciz(eksen, durum, sonuc):
    """İki takımın ilk 11'ini puanları, golleri ve kartlarıyla sahaya çizer."""
    eksen.clear()
    sahayi_ciz(eksen)
    renkler = mac_renkleri(durum, sonuc["ev"], sonuc["dep"])

    for taraf in ("ev", "dep"):
        forma = renkler[taraf]["forma"]
        for x, y, oyuncu, puan, gol_sayisi, kart in oyuncu_konumlari(durum, sonuc, taraf):
            eksen.add_patch(Circle((x, y), 2.6, facecolor=forma, edgecolor=renkler[taraf]["kenar"],
                                   linewidth=2.2, zorder=3))
            eksen.text(x, y, str(oyuncu["forma_no"]), ha="center", va="center", color=numara_rengi(forma),
                       fontsize=8, fontweight="bold", zorder=4)
            eksen.text(x, y - 4.8, kisa_ad(oyuncu["ad"]), ha="center", va="center", color="white",
                       fontsize=7.5, zorder=4,
                       bbox={"boxstyle": "round,pad=0.2", "facecolor": "#0b1f12", "edgecolor": "none", "alpha": 0.6})
            eksen.text(x + 3.4, y + 2.6, f"{puan:.1f}", ha="center", va="center", color="white",
                       fontsize=6.5, fontweight="bold", zorder=5,
                       bbox={"boxstyle": "round,pad=0.25", "facecolor": puan_rengi(puan), "edgecolor": "none"})
            if gol_sayisi > 0:
                eksen.add_patch(Circle((x - 3.3, y + 2.6), 1.0, facecolor="white", edgecolor="black",
                                       linewidth=0.6, zorder=5))
                if gol_sayisi > 1:
                    eksen.text(x - 5.2, y + 2.6, str(gol_sayisi), ha="center", va="center",
                               color="white", fontsize=6.5, fontweight="bold", zorder=5)
            if kart != "":
                kart_rengi = "#f2c12e" if kart == "Sarı" else "#e03131"
                eksen.add_patch(Rectangle((x - 4.2, y - 3.0), 1.3, 1.8, facecolor=kart_rengi,
                                          edgecolor="none", zorder=5))

    eksen.set_xlim(-2, SAHA_BOYU + 2)
    eksen.set_ylim(-2, SAHA_ENI + 2)
    eksen.set_aspect("equal")
    eksen.axis("off")


# ------------------------------------------------------------ istatistikler

def deger_yazisi(deger, anahtar):
    """İstatistik değerini ekranda göstereceğim hale getirir (topla oynama: %55)."""
    return "%" + str(deger) if anahtar == "topla_oynama" else str(deger)


def cubuk_oranlari(ev_degeri, dep_degeri):
    """İki değerin çubuk uzunluklarını 0-1 arasında hesaplar."""
    en_buyuk = max(ev_degeri, dep_degeri)
    if en_buyuk == 0:
        return 0, 0
    return ev_degeri / en_buyuk, dep_degeri / en_buyuk


def baslik_satiri_ciz(eksen, y, sol, orta, sag, sol_renk, sag_renk, orta_boyut=15):
    """Grafiğin üstüne solda ve sağda iki başlık, ortada bir yazı yazar."""
    eksen.text(0.0, y, sol, ha="left", va="center", color=sol_renk, fontsize=12, fontweight="bold")
    eksen.text(1.0, y, sag, ha="right", va="center", color=sag_renk, fontsize=12, fontweight="bold")
    eksen.text(0.5, y, orta, ha="center", va="center", color=YAZI_RENGI, fontsize=orta_boyut, fontweight="bold")


def karsilastirma_ciz(eksen, satirlar, sol_renk, sag_renk):
    """İki tarafı karşılaştırır: ortada istatistiğin adı, iki yanda değerler, altında ortadan
    iki yana uzanan çubuklar. Öndeki tarafın çubuğu parlak, geride olanınki soluk.
    satirlar: [(sol değer, ad, sağ değer, sol yazı, sağ yazı), ...]
    Döndürür: satır sayısı"""
    satir_sayisi = len(satirlar)
    yarim_boy = 0.46
    for i, (sol_deger, ad, sag_deger, sol_yazi, sag_yazi) in enumerate(satirlar):
        y = satir_sayisi - 1 - i
        eksen.text(0.5, y + 0.32, ad.replace(" %", ""), ha="center", va="center", color=SOLUK_RENK, fontsize=9.5)
        eksen.text(0.0, y + 0.32, sol_yazi, ha="left", va="center", color=YAZI_RENGI, fontsize=11,
                   fontweight="bold")
        eksen.text(1.0, y + 0.32, sag_yazi, ha="right", va="center", color=YAZI_RENGI, fontsize=11,
                   fontweight="bold")
        eksen.add_patch(Rectangle((0.5 - yarim_boy, y - 0.06), 2 * yarim_boy, 0.12,
                                  facecolor=IZ_RENGI, edgecolor="none"))
        sol_oran, sag_oran = cubuk_oranlari(sol_deger, sag_deger)
        sol_parlaklik = 1.0 if sol_deger >= sag_deger else 0.45
        sag_parlaklik = 1.0 if sag_deger >= sol_deger else 0.45
        if sol_oran > 0:
            eksen.add_patch(Rectangle((0.5 - yarim_boy * sol_oran, y - 0.06), yarim_boy * sol_oran - 0.004, 0.12,
                                      facecolor=sol_renk, alpha=sol_parlaklik, edgecolor="none"))
        if sag_oran > 0:
            eksen.add_patch(Rectangle((0.504, y - 0.06), yarim_boy * sag_oran - 0.004, 0.12,
                                      facecolor=sag_renk, alpha=sag_parlaklik, edgecolor="none"))
    eksen.set_xlim(-0.02, 1.02)
    eksen.set_ylim(-0.6, satir_sayisi + 0.5)
    eksen.axis("off")
    return satir_sayisi


def topla_oynama_ciz(eksen, y, ev_yuzde, ev_renk, dep_renk):
    """Topla oynamayı iki renge bölünmüş tek bir kalın çubukla çizer."""
    eksen.text(0.5, y + 0.42, "Topla oynama", ha="center", va="center", color=SOLUK_RENK, fontsize=9.5)
    ev_boy = ev_yuzde / 100
    eksen.add_patch(Rectangle((0.0, y - 0.16), ev_boy - 0.003, 0.32, facecolor=ev_renk, edgecolor="none"))
    eksen.add_patch(Rectangle((ev_boy + 0.003, y - 0.16), 1 - ev_boy - 0.003, 0.32, facecolor=dep_renk,
                              edgecolor="none"))
    eksen.text(0.015, y, f"%{ev_yuzde}", ha="left", va="center", color=numara_rengi(ev_renk), fontsize=11,
               fontweight="bold")
    eksen.text(0.985, y, f"%{100 - ev_yuzde}", ha="right", va="center", color=numara_rengi(dep_renk),
               fontsize=11, fontweight="bold")


def istatistik_ciz(eksen, durum, sonuc):
    """Bir maçın iki takımının istatistiklerini çizer: en üstte iki renkli topla oynama
    çubuğu, altında diğer istatistiklerin karşılaştırma çubukları."""
    eksen.clear()
    satirlar = []
    for (anahtar, _), (ev_degeri, ad, dep_degeri) in zip(ISTATISTIK_ADLARI, mac_istatistik_satirlari(sonuc)):
        if anahtar == "topla_oynama":
            continue
        satirlar.append((ev_degeri, ad, dep_degeri, deger_yazisi(ev_degeri, anahtar), deger_yazisi(dep_degeri, anahtar)))
    renkler = mac_renkleri(durum, sonuc["ev"], sonuc["dep"])
    satir_sayisi = karsilastirma_ciz(eksen, satirlar, renkler["ev"]["vurgu"], renkler["dep"]["vurgu"])
    topla_oynama_ciz(eksen, satir_sayisi + 0.35, sonuc["istat"]["ev"]["topla_oynama"],
                     renkler["ev"]["vurgu"], renkler["dep"]["vurgu"])
    eksen.set_ylim(-0.6, satir_sayisi + 1.0)


def takim_istatistik_ciz(eksen, durum, takim, karsilastirma_satirlari):
    """Takımın maç başı istatistiklerini lig ortalamasıyla karşılaştırarak çizer."""
    eksen.clear()
    if len(karsilastirma_satirlari) == 0:
        eksen.text(0.5, 0.5, "İstatistik için en az bir lig maçı oynanmalı", ha="center", va="center",
                   color=SOLUK_RENK, fontsize=11, transform=eksen.transAxes)
        eksen.axis("off")
        return
    satirlar = []
    for takim_degeri, ad, lig_degeri in karsilastirma_satirlari:
        on_ek = "%" if ad == "Topla oynama %" else ""
        satirlar.append((takim_degeri, ad, lig_degeri, on_ek + str(takim_degeri), on_ek + str(lig_degeri)))
    renk = takim_vurgusu(durum, takim)
    satir_sayisi = karsilastirma_ciz(eksen, satirlar, renk, LIG_ORTALAMASI_RENGI)
    baslik_satiri_ciz(eksen, satir_sayisi + 0.1, takim, "maç başına", "Lig ortalaması",
                      renk, LIG_ORTALAMASI_RENGI, orta_boyut=9)


# ------------------------------------------------------------ oyuncu puan grafiği

def oyuncu_puan_grafigi_ciz(eksen, mac_gecmisi):
    """Oyuncunun son maçlardaki puanlarını renkli sütunlarla çizer (form grafiği).
    mac_gecmisi: istatistik.oyuncu_mac_gecmisi() sonucu (en yenisi başta)"""
    eksen.clear()
    if len(mac_gecmisi) == 0:
        eksen.text(0.5, 0.5, "Bu sezon henüz ilk 11'de oynamadı", ha="center", va="center",
                   color=SOLUK_RENK, fontsize=11, transform=eksen.transAxes)
        eksen.axis("off")
        return

    maclar = mac_gecmisi[::-1]             # soldan sağa: eskiden yeniye
    etiketler = []
    toplam = 0
    for i, mac in enumerate(maclar):
        puan = mac["Puan"]
        toplam += puan
        eksen.bar(i, puan, width=0.62, color=puan_rengi(puan))
        eksen.text(i, puan + 0.12, f"{puan:.1f}", ha="center", va="bottom", color=YAZI_RENGI, fontsize=9,
                   fontweight="bold")
        katki = " ".join(f"{mac[anahtar]}{harf}" for anahtar, harf in (("Gol", "G"), ("Asist", "A")) if mac[anahtar] > 0)
        if katki != "":
            eksen.text(i, 0.35, katki, ha="center", va="bottom", color="white", fontsize=8, fontweight="bold")
        rakip = mac["Rakip"].split()[0][:4]
        etiketler.append(f"{mac['Tarih']}\n{rakip}")

    ortalama = toplam / len(maclar)
    eksen.axhline(ortalama, color=SOLUK_RENK, linewidth=1, linestyle="--")
    eksen.set_xticks(list(range(len(maclar))))
    eksen.set_xticklabels(etiketler, fontsize=7.5, color=SOLUK_RENK)
    eksen.set_ylim(0, 11)
    eksen.set_yticks([])
    eksen.set_xlim(-0.6, max(len(maclar), 5) - 0.4)
    for kenar in ("top", "right", "left"):
        eksen.spines[kenar].set_visible(False)
    eksen.spines["bottom"].set_color(IZ_RENGI)
    eksen.tick_params(length=0)
    eksen.set_facecolor("#1c1c1c")
    eksen.set_title(f"Son maçlardaki puanları   (- - ortalama {ortalama:.2f})", loc="left",
                    color=YAZI_RENGI, fontsize=10)


# ------------------------------------------------------------ maç olayları

def olay_isareti_ciz(eksen, x, y, tur):
    """Gol için top, kart için sarı/kırmızı dikdörtgen, sakatlık için kırmızı artı çizer."""
    if tur == "GOL":
        eksen.plot(x, y, marker="o", markersize=12, markerfacecolor="white", markeredgecolor="#111111",
                   markeredgewidth=1.2, zorder=3)
        eksen.plot(x, y, marker="p", markersize=5, markerfacecolor="#111111", markeredgecolor="none", zorder=4)
        return
    if tur == "Sakatlık":
        eksen.plot(x, y, marker="P", markersize=12, markerfacecolor="#e03131", markeredgecolor="white",
                   markeredgewidth=0.8, zorder=3)
        return
    if tur == "Değişiklik":
        eksen.plot(x, y + 0.12, marker="^", markersize=7, markerfacecolor="#5fd38d", markeredgecolor="none", zorder=3)
        eksen.plot(x, y - 0.12, marker="v", markersize=7, markerfacecolor="#ff7b72", markeredgecolor="none", zorder=3)
        return
    kart_sekli = [(-0.6, -1), (0.6, -1), (0.6, 1), (-0.6, 1)]
    if tur in ("Sarı", "Kırmızı"):
        renk = "#f2c12e" if tur == "Sarı" else "#e03131"
        eksen.plot(x, y, marker=kart_sekli, markersize=12, markerfacecolor=renk, markeredgecolor="none", zorder=3)
    else:
        # İkinci sarıdan kırmızı: arkada sarı, önde biraz kaymış kırmızı kart
        eksen.plot(x - 0.006, y + 0.06, marker=kart_sekli, markersize=12, markerfacecolor="#f2c12e",
                   markeredgecolor="none", zorder=3)
        eksen.plot(x + 0.006, y - 0.06, marker=kart_sekli, markersize=12, markerfacecolor="#e03131",
                   markeredgecolor="none", zorder=4)


def zaman_cizelgesi_satirlari(sonuc):
    """Olaylar ekranının satırlarını dakika sırasıyla hazırlar. Gollerin yanına o anki skor
    yazılır; ilk yarının, normal sürenin ve uzatmaların sonuna ayraç satırı eklenir.
    Döndürür: [("olay", dakika, taraf, tür, ad, alt yazı, skor) ya da ("ayrac", yazı), ...]"""
    olaylar = ([(dakika, 0, takim, "GOL", golcu, asist) for dakika, takim, golcu_id, golcu, asist_id, asist in sonuc["goller"]]
               + [(dakika, 1, takim, tur, ad, None) for dakika, takim, oyuncu_id, ad, tur in sonuc["kartlar"]]
               + [(dakika, 2, takim, "Sakatlık", ad, f"{hafta} hafta yok")
                  for dakika, takim, oyuncu_id, ad, hafta in sonuc.get("sakatliklar", [])]
               + [(dakika, 3, takim, "Değişiklik", giren, "Çıkan: " + cikan)
                  for dakika, takim, cikan_id, cikan, giren_id, giren in sonuc.get("degisiklikler", [])])
    olaylar.sort(key=lambda olay: (olay[0], olay[1]))

    satirlar = []
    ev_gol = dep_gol = 0
    ayraclar = [(45, "İLK YARI"), (90, "NORMAL SÜRE")] if sonuc.get("uzatma") else [(45, "İLK YARI")]
    for dakika, sira, takim, tur, ad, alt in olaylar:
        while ayraclar and dakika > ayraclar[0][0]:
            satirlar.append(("ayrac", f"{ayraclar.pop(0)[1]}   {ev_gol} - {dep_gol}"))
        taraf = "ev" if takim == sonuc["ev"] else "dep"
        skor = ""
        if tur == "GOL":
            if taraf == "ev":
                ev_gol += 1
            else:
                dep_gol += 1
            skor = f"{ev_gol} - {dep_gol}"
            alt = "Asist: " + alt if alt else None
        satirlar.append(("olay", dakika, taraf, tur, ad, alt, skor))
    for dakika, yazi in ayraclar:
        satirlar.append(("ayrac", f"{yazi}   {ev_gol} - {dep_gol}"))
    son = "UZATMALAR SONU" if sonuc.get("uzatma") else "MAÇ SONU"
    satirlar.append(("ayrac", f"{son}   {sonuc['ev_gol']} - {sonuc['dep_gol']}"))
    if sonuc.get("penaltilar"):
        satirlar.append(("ayrac", f"PENALTILAR   {sonuc['penaltilar'][0]} - {sonuc['penaltilar'][1]}"))
    return satirlar


def olaylar_ciz(eksen, durum, sonuc):
    """Maçın olaylarını dikey zaman çizelgesi olarak çizer: ortada dakika rozetleri,
    ev sahibinin olayları solda, deplasmanınkiler sağda."""
    eksen.clear()
    renkler = mac_renkleri(durum, sonuc["ev"], sonuc["dep"])
    satirlar = zaman_cizelgesi_satirlari(sonuc)
    satir_sayisi = len(satirlar)

    eksen.plot([0.5, 0.5], [0.3, satir_sayisi - 0.3], color="#3a3a3a", linewidth=2, zorder=1)
    for i, satir in enumerate(satirlar):
        y = satir_sayisi - 0.5 - i
        if satir[0] == "ayrac":
            eksen.text(0.5, y, satir[1], ha="center", va="center", color=SOLUK_RENK, fontsize=8.5,
                       fontweight="bold", zorder=4,
                       bbox={"boxstyle": "round,pad=0.5", "facecolor": AYRAC_RENGI, "edgecolor": "none"})
            continue

        satir_tipi, dakika, taraf, tur, ad, alt, skor = satir
        eksen.text(0.5, y, f"{dakika}'", ha="center", va="center", color=YAZI_RENGI, fontsize=8.5,
                   fontweight="bold", zorder=4,
                   bbox={"boxstyle": "circle,pad=0.45", "facecolor": "#262626", "edgecolor": "#4a4a4a"})
        if taraf == "ev":
            yon, hiza, kenar_x, kenar_hiza = -1, "right", 0.02, "left"
        else:
            yon, hiza, kenar_x, kenar_hiza = 1, "left", 0.98, "right"
        olay_isareti_ciz(eksen, 0.5 + yon * 0.065, y, tur)
        yazi_x = 0.5 + yon * 0.1
        if tur == "GOL":
            eksen.text(yazi_x, y + 0.12, ad, ha=hiza, va="center", color=YAZI_RENGI, fontsize=10.5,
                       fontweight="bold")
            if alt:
                eksen.text(yazi_x, y - 0.22, alt, ha=hiza, va="center", color=SOLUK_RENK, fontsize=8.5)
            eksen.text(kenar_x, y, skor, ha=kenar_hiza, va="center", color=numara_rengi(renkler[taraf]["vurgu"]),
                       fontsize=9.5, fontweight="bold",
                       bbox={"boxstyle": "round,pad=0.35", "facecolor": renkler[taraf]["vurgu"], "edgecolor": "none"})
        elif tur == "Değişiklik":
            eksen.text(yazi_x, y + 0.12, "↑ " + ad, ha=hiza, va="center", color="#5fd38d", fontsize=10)
            eksen.text(yazi_x, y - 0.22, "↓ " + alt.replace("Çıkan: ", ""), ha=hiza, va="center", color="#ff7b72",
                       fontsize=8.5)
        elif tur == "Sakatlık":
            eksen.text(yazi_x, y + 0.12, ad, ha=hiza, va="center", color=YAZI_RENGI, fontsize=10)
            eksen.text(yazi_x, y - 0.22, "Sakatlandı · " + alt, ha=hiza, va="center", color=SOLUK_RENK, fontsize=8.5)
        else:
            aciklama = ad
            if tur != "Sarı":
                aciklama += "  (kırmızı kart)" if tur == "Kırmızı" else "  (ikinci sarıdan kırmızı)"
            eksen.text(yazi_x, y, aciklama, ha=hiza, va="center", color=YAZI_RENGI, fontsize=10)

    mac_adami = durum["oyuncular"].get(sonuc["mac_adami"])
    if mac_adami is not None:
        eksen.text(0.5, -0.55, f"★  Maçın adamı:  {mac_adami['ad']}  ·  {mac_adami['takim']}  ·  "
                               f"{sonuc['puanlar'][sonuc['mac_adami']]}",
                   ha="center", va="center", color="#f2c12e", fontsize=10, fontweight="bold",
                   bbox={"boxstyle": "round,pad=0.6", "facecolor": "#2b2612", "edgecolor": "#6b5a1e"})
    eksen.set_xlim(-0.01, 1.01)
    eksen.set_ylim(-1.2, satir_sayisi + 0.1)
    eksen.axis("off")


# ------------------------------------------------------------ ısı haritası ve pas ağı

def analiz_ciz(eksen, durum, sonuc, taraf):
    """Canlı oynanan maçın ısı haritası ve pas ağı (3D görünümün kaydettiği verilerle).
    Isı: takımın oyuncularının sahada en çok bulunduğu yerler. Pas ağı: oyuncuların ortalama
    konumları ve aralarındaki pas sayısı (kalın çizgi = çok pas)."""
    import numpy as np
    eksen.clear()
    analiz = sonuc["analiz"]
    sahayi_ciz(eksen)
    izgara = np.array(analiz["isi"][taraf], dtype=float).T          # satır: y, sütun: x
    if izgara.max() > 0:
        renkler = "Reds" if taraf == "dep" else "Blues"
        oran = np.ma.masked_less(izgara / izgara.max(), 0.06)      # boş kareler saydam kalır
        eksen.imshow(oran, extent=(0, SAHA_BOYU, 0, SAHA_ENI), origin="lower", cmap=renkler, alpha=0.6,
                     interpolation="nearest", zorder=1, vmin=0, vmax=1)
    renk = mac_renkleri(durum, sonuc["ev"], sonuc["dep"])[taraf]
    konumlar = analiz["konumlar"]
    oynayanlar = [i for i in sonuc["ilk11"][taraf] + sonuc.get("oyuna_girenler", {}).get(taraf, []) if i in konumlar]
    paslar = [(a, b, n) for a, b, n in analiz["paslar"][taraf] if a in konumlar and b in konumlar]
    en_cok = max((n for a, b, n in paslar), default=1)
    for a, b, n in paslar:
        (x1, y1), (x2, y2) = konumlar[a], konumlar[b]
        eksen.plot([x1, x2], [y1, y2], color="white", alpha=0.25 + 0.6 * n / en_cok,
                   linewidth=0.8 + 4 * n / en_cok, zorder=2)
    katilim = {}
    for a, b, n in paslar:
        katilim[a] = katilim.get(a, 0) + n
        katilim[b] = katilim.get(b, 0) + n
    for oyuncu_id in oynayanlar:
        oyuncu = durum["oyuncular"].get(oyuncu_id)
        if oyuncu is None:
            continue
        x, y = konumlar[oyuncu_id]
        r = 1.6 + min(2.4, katilim.get(oyuncu_id, 0) * 0.25)
        eksen.add_patch(Circle((x, y), r, facecolor=renk["forma"], edgecolor=renk["kenar"], linewidth=1.5,
                               zorder=3))
        eksen.text(x, y, str(oyuncu["forma_no"]), ha="center", va="center", fontsize=7,
                   color=numara_rengi(renk["forma"]), fontweight="bold", zorder=4)
    yon = "→" if taraf == "ev" else "←"
    eksen.set_title(f"{sonuc[taraf]}   (hücum yönü {yon})", color=renk["vurgu"], fontsize=10, loc="left")
    eksen.set_xlim(-2, SAHA_BOYU + 2)
    eksen.set_ylim(-2, SAHA_ENI + 2)
    eksen.set_aspect("equal")
    eksen.axis("off")
