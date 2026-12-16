# =============================================================================
# oyun/oyuncu.py
# Oyuncularla ilgili işler:
#   1) kadrolar.csv dosyasından gerçek oyuncuları okumak
#   2) Kadrosu olmayan kulüpler için gerçekçi bir kadro üretmek
#   3) Eksik mevkiler için oyuncu üretip kadroyu tamamlamak
#   4) Maç öncesi ilk 11'i seçmek (menajerin tercihleri dahil)
#   5) Emekli olanların yerine altyapıdan genç oyuncu yükseltmek
#   6) Piyasa değeri hesaplamak
# =============================================================================

import csv
import math
import random

from oyun.isimler import HAVUZLAR, isim_uret, yabanci_havuz_sec, uyruk_sec
from oyun.veriler import (ALTYAPI_NUMARALARI, KADRO_EN_AZ, KADRO_HEDEF, MEVKILER,
                          EN_DUSUK_REYTING, EN_YUKSEK_REYTING)

# Altyapıdan yükselen Türk oyunculara bugünün gençlerinde sık görülen adlar verilir.
GENC_ADLARI = (
    "Emir", "Ege", "Aras", "Kuzey", "Çınar", "Alp", "Poyraz", "Yağız", "Berat", "Eymen",
    "Miraç", "Ayaz", "Mete", "Atlas", "Tuna", "Baran", "Rüzgar", "Kerem", "Arda", "Efe",
    "Yiğit", "Emirhan", "Alperen", "Doğukan", "Berkay", "Görkem", "Metehan", "Bora", "Kağan", "Talha",
    "Enes", "Semih", "Yusuf", "Ömer Faruk", "Muhammed", "Furkan", "Eren", "Batuhan", "Arda Can", "Mert",
)
GENC_SOYADLARI = (
    "Akgün", "Kocabaş", "Sezer", "Aktaş", "Erkan", "Tosun", "Gündoğdu", "Yücel", "Kalkan", "Önal",
    "Karakaya", "Eroğlu", "Uçar", "Demirci", "Sağlam", "Kökçü", "Ayhan", "Kahraman", "Gök", "Toprak",
)

# İlk 11'de her mevkiden kaç oyuncu "as" sayılır (kadro üretirken kullanılıyor)
AS_SAYISI = {"KL": 1, "DF": 4, "OS": 4, "FV": 2}
# Asların arkasındaki yedek sayısı; kalanlar (KADRO_HEDEF'e kadar) genç oyuncu olur
URETILEN_YEDEK_SAYISI = {"KL": 1, "DF": 3, "OS": 3, "FV": 1}


def satirdan_oku(satir, alan):
    """CSV satırındaki bir alanı boşluklarından temizleyip döndürür.
    Alan hiç yoksa boş metin ("") döndürür."""
    return (satir.get(alan) or "").strip()


def kadrolari_yukle(dosya):
    """kadrolar.csv dosyasındaki gerçek oyuncuları okur.

    Parametre: dosya -> okunacak CSV dosyasının yolu
    Döndürür : (kadrolar, uyarilar)
        kadrolar -> {"Galatasaray": [{"ad": ..., "mevki": ..., "guc": ..., "yas": ...}, ...], ...}
        uyarilar -> hatalı satırlar için mesaj listesi
    Dosyada hatalı bir satır varsa program durmaz, o satır atlanır.
    İsteğe bağlı "uyruk" sütunu varsa oyuncunun uyruğu da okunur.
    """
    kadrolar = {}
    uyarilar = []
    try:
        with open(dosya, encoding="utf-8-sig", newline="") as f:
            for satir_no, satir in enumerate(csv.DictReader(f), start=2):    # 1. satır başlık satırı
                takim = satirdan_oku(satir, "takim")
                ad = satirdan_oku(satir, "ad")
                mevki = satirdan_oku(satir, "mevki").upper()
                guc_metni = satirdan_oku(satir, "guc")

                if takim == "" or ad == "":
                    uyarilar.append(f"kadrolar.csv {satir_no}. satır: takım veya ad boş, atlandı.")
                    continue
                if mevki not in MEVKILER:
                    uyarilar.append(f"kadrolar.csv {satir_no}. satır: '{mevki}' diye bir mevki yok, atlandı.")
                    continue
                try:
                    guc = int(guc_metni)
                except ValueError:
                    uyarilar.append(f"kadrolar.csv {satir_no}. satır: güç '{guc_metni}' sayı değil, atlandı.")
                    continue
                if not 1 <= guc <= 99:
                    uyarilar.append(f"kadrolar.csv {satir_no}. satır: güç 1 ile 99 arasında olmalı, atlandı.")
                    continue
                # Yaş sütunu yoksa ya da hatalıysa oyuncuyu atmıyorum, rastgele bir yaş veriyorum
                try:
                    yas = int(satirdan_oku(satir, "yas"))
                except ValueError:
                    yas = 0
                if not 16 <= yas <= 40:
                    yas = random.randint(20, 32)

                oyuncu = {"ad": ad, "mevki": mevki, "guc": guc, "yas": yas, "uyruk": satirdan_oku(satir, "uyruk")}
                # İsteğe bağlı "no" sütunu: oyuncunun gerçek forma numarası
                no = satirdan_oku(satir, "no")
                if no.isdigit() and 1 <= int(no) <= 99:
                    oyuncu["forma_no"] = int(no)
                kadrolar.setdefault(takim, []).append(oyuncu)
    except FileNotFoundError:
        uyarilar.append(f"'{dosya}' bulunamadı, bütün kadrolar otomatik üretilecek.")
    except (OSError, UnicodeDecodeError, csv.Error) as hata:
        uyarilar.append(f"'{dosya}' okunamadı ({hata}), bütün kadrolar otomatik üretilecek.")
    return kadrolar, uyarilar


def bos_oyuncu_istat():
    """Bir oyuncunun sezonluk lig istatistikleri (her sezon sıfırlanır)."""
    return {"mac": 0, "gol": 0, "asist": 0, "sari": 0, "kirmizi": 0, "puan_toplam": 0.0, "mac_adami": 0}


def bos_avrupa_istat():
    """Bir oyuncunun sezonluk Avrupa kupası istatistikleri."""
    return {"mac": 0, "gol": 0, "asist": 0, "puan_toplam": 0.0}


def oyuncu_ekle(durum, oyuncu):
    """Oyuncuya benzersiz bir kimlik (id) verir ve oyuncular sözlüğüne ekler.
    Döndürür: oyuncunun kimliği"""
    oyuncu_id = "o" + str(durum["sonraki_id"])
    durum["sonraki_id"] += 1
    oyuncu["id"] = oyuncu_id
    oyuncu["ceza"] = 0                  # lig maçlarında kaç maç cezalı
    oyuncu["aceza"] = 0                 # Avrupa maçlarında kaç maç cezalı
    oyuncu["asari"] = 0                 # Avrupa'da gördüğü sarı kart (her 3 sarı 1 maç ceza)
    oyuncu["sakat"] = 0                 # kaç hafta sakat
    oyuncu["degisim"] = 0               # geçen sezona göre reyting değişimi
    oyuncu.setdefault("altyapi", False)  # altyapıdan mı yükseldi
    oyuncu.setdefault("uyruk", "")
    # Simülasyondaki kariyeri (emekli olunca özeti saklanır)
    oyuncu["kariyer"] = {"sezon": 0, "mac": 0, "gol": 0, "asist": 0, "en_yuksek": oyuncu["guc"],
                         "avrupa_mac": 0, "avrupa_gol": 0, "kupalar": []}
    oyuncu["s"] = bos_oyuncu_istat()    # sezon lig istatistikleri
    oyuncu["ks"] = bos_avrupa_istat()   # sezon Avrupa istatistikleri
    oyuncu["form"] = 0.0                # son maçlardaki puanlara göre form (-2 ile +2)
    oyuncu["formlar"] = []
    if "sozlesme" not in oyuncu:
        from oyun.sozlesme import sozlesme_ver
        sozlesme_ver(oyuncu, durum["sezon"])
    durum["oyuncular"][oyuncu_id] = oyuncu
    return oyuncu_id


def sinirla(reyting):
    """Reytingi oyundaki sınırların içinde tutar."""
    return max(EN_DUSUK_REYTING, min(EN_YUKSEK_REYTING, reyting))


def potansiyel_hesapla(guc, yas):
    """Oyuncunun kariyerinde ulaşabileceği en yüksek reyting (potansiyel).
    Genç oyuncunun önünde daha çok gelişme payı var; 28 yaşından sonra
    oyuncu zirvesine ulaşmış sayılır."""
    if yas <= 21:
        artis = random.randint(6, 16)
    elif yas <= 24:
        artis = random.randint(3, 10)
    elif yas <= 27:
        artis = random.randint(0, 4)
    else:
        artis = random.randint(0, 1)
    return min(EN_YUKSEK_REYTING, guc + artis)


def altyapi_potansiyeli(guc, takim_gucu):
    """Gencin potansiyeli, takımın seviyesine göre. Çoğu genç takımın seviyesine
    yakın bir oyuncu olur, azı yıldız adayıdır:
    %5 büyük yetenek, %20 takımın üstünde, %45 takım seviyesinde, %30 yedek seviyesinde."""
    sans = random.random()
    if sans < 0.05:
        artis = random.randint(12, 18)
    elif sans < 0.25:
        artis = random.randint(5, 11)
    elif sans < 0.70:
        artis = random.randint(0, 4)
    else:
        artis = random.randint(-6, -1)
    return min(EN_YUKSEK_REYTING, max(takim_gucu + artis, guc + 3))


def bos_forma_numarasi(kullanilan_numaralar, aralik=(1, 99)):
    """Takımda kullanılmayan bir forma numarası bulur ve kümeye ekler."""
    bos = [numara for numara in range(aralik[0], aralik[1] + 1) if numara not in kullanilan_numaralar]
    if not bos:
        bos = [numara for numara in range(1, 100) if numara not in kullanilan_numaralar] or [99]
    numara = random.choice(bos) if aralik != (1, 99) else bos[0]
    kullanilan_numaralar.add(numara)
    return numara


def altyapi_oyuncusu_uret(takim, mevki, takim_gucu, kullanilan_isimler, kullanilan_numaralar,
                          havuz="tr", ulke="Türkiye", tesis=3):
    """Emekli olan (ya da satılan) oyuncunun yerine takımın altyapısından 17-19 yaşında bir genç yükselir.

    Parametreler:
        takim, mevki         : gencin takımı ve mevkisi
        takim_gucu           : takımın gücü; büyük kulübün altyapısı daha iyi oyuncu çıkarır
        kullanilan_isimler   : oyundaki bütün isimler (küme)
        kullanilan_numaralar : takımda kullanılan forma numaraları (küme)
        havuz, ulke          : gencin isminin geleceği havuz ve uyruğu
    Döndürür: oyuncu sözlüğü
    """
    # tesis: altyapı tesisinin seviyesi (1-5); iyi tesis daha hazır ve daha yetenekli gençler çıkarır
    guc = max(EN_DUSUK_REYTING, takim_gucu - random.randint(12, 20) + (tesis - 3))
    numara = bos_forma_numarasi(kullanilan_numaralar, ALTYAPI_NUMARALARI)
    if havuz == "tr":
        # Türk gençlere bugünün gençlerinde sık görülen adlar verilir
        isim = isim_uret(kullanilan_isimler, adlar=GENC_ADLARI,
                         soyadlar=HAVUZLAR["tr"]["soyadlar"] + GENC_SOYADLARI)
    else:
        isim = isim_uret(kullanilan_isimler, havuz)
    return {
        "ad": isim, "mevki": mevki, "guc": guc, "uyruk": ulke,
        "yas": random.choice((17, 18, 18, 18, 19)), "takim": takim, "forma_no": numara,
        "potansiyel": altyapi_potansiyeli(guc, takim_gucu + (tesis - 3) * 3), "altyapi": True,
    }


def oyuncu_kimligi_sec(havuz, ulke, yabanci_orani):
    """Üretilecek oyuncunun hangi havuzdan geleceğini ve uyruğunu seçer.
    Döndürür: (havuz, uyruk)"""
    if random.random() < yabanci_orani:
        yabanci = yabanci_havuz_sec(haric=havuz)
        return yabanci, uyruk_sec(yabanci)
    return havuz, ulke


def kadro_uret(takim_adi, takim_gucu, kullanilan_isimler, havuz="tr", ulke="Türkiye", yabanci_orani=0.35):
    """Gerçek kadrosu olmayan bir kulüp için 23 kişilik, gerçekçi bir kadro üretir.
    Her mevkide ilk oyuncular as (takımın gücüne yakın), sonrakiler yedek,
    en sondakiler genç olur. Büyük kulüplerde bir iki yıldız oyuncu çıkabilir.
    Döndürür: oyuncu sözlüklerinin listesi (forma numarası verilmemiş)"""
    kadro = []
    soyadlari = set()           # aynı takımda aynı soyadı olmasın
    for mevki in MEVKILER:
        for sira in range(KADRO_HEDEF[mevki]):
            if sira < AS_SAYISI[mevki]:
                guc = takim_gucu + random.randint(-3, 3)
                yas = random.randint(22, 31)
                if random.random() < 0.08:
                    guc += random.randint(3, 6)          # takımın yıldızı
            elif sira < AS_SAYISI[mevki] + URETILEN_YEDEK_SAYISI[mevki]:
                guc = takim_gucu - random.randint(3, 9)
                yas = random.randint(20, 33)
            else:
                guc = takim_gucu - random.randint(8, 15)
                yas = random.randint(17, 21)
            oyuncu_havuzu, uyruk = oyuncu_kimligi_sec(havuz, ulke, yabanci_orani)
            guc = sinirla(guc)
            kadro.append({"ad": isim_uret(kullanilan_isimler, oyuncu_havuzu, takim_soyadlari=soyadlari),
                          "mevki": mevki, "guc": guc,
                          "yas": yas, "uyruk": uyruk, "potansiyel": potansiyel_hesapla(guc, yas)})
    return kadro


def kadro_tamamla(gercek_oyuncular, takim_gucu, kullanilan_isimler, havuz="tr", ulke="Türkiye"):
    """Gerçek kadrosu olan takımda eksik mevkileri üretilen oyuncularla doldurur.
    Gerçek kadrosu olan takımda üretilen oyuncular yedek seviyesinde olur, yoksa
    uydurma bir oyuncu gerçek yıldızların önüne geçebilir.
    Döndürür: oyuncu sözlüklerinin listesi"""
    kadro = [dict(oyuncu) for oyuncu in gercek_oyuncular]
    yedek_gucu = takim_gucu - 8
    soyadlari = {oyuncu["ad"].split()[-1] for oyuncu in kadro}
    for mevki in MEVKILER:
        eksik = KADRO_EN_AZ[mevki] - sum(1 for oyuncu in kadro if oyuncu["mevki"] == mevki)
        for i in range(eksik):
            yas = random.randint(18, 33)
            guc = sinirla(yedek_gucu + random.randint(-6, 6))
            kadro.append({"ad": isim_uret(kullanilan_isimler, havuz, takim_soyadlari=soyadlari), "mevki": mevki, "guc": guc, "yas": yas,
                          "uyruk": ulke})
    for oyuncu in kadro:
        oyuncu.setdefault("potansiyel", potansiyel_hesapla(oyuncu["guc"], oyuncu["yas"]))
    return kadro


def forma_numaralarini_ver(kadro, takim_adi):
    """Forma numaraları. Gerçek numarası bilinen oyuncular kendi numarasını giyer (aynı numara
    iki kez varsa ikincisi değiştirilir); diğerlerine boştaki en küçük numaralar sırayla verilir:
    önce kaleciler, sonra defans, orta saha, forvet."""
    kadro.sort(key=lambda oyuncu: (MEVKILER.index(oyuncu["mevki"]), -oyuncu["guc"]))
    kullanilan = set()
    for oyuncu in kadro:
        if oyuncu.get("forma_no") and oyuncu["forma_no"] not in kullanilan:
            kullanilan.add(oyuncu["forma_no"])
        else:
            oyuncu["forma_no"] = None
    numara = 1
    for oyuncu in kadro:
        if oyuncu["forma_no"] is None:
            while numara in kullanilan:
                numara += 1
            oyuncu["forma_no"] = numara
            kullanilan.add(numara)
        oyuncu["takim"] = takim_adi
    return kadro


# ------------------------------------------------------------ piyasa değeri

def piyasa_degeri(oyuncu):
    """Oyuncunun piyasa değeri (milyon €). Reyting arttıkça katlanarak artar;
    genç ve potansiyeli yüksek oyuncu daha değerli, 30 yaşından sonra değer düşer.
    Örnek: 70 reyting ~2.7 M€, 80 ~14 M€, 88 ~55 M€."""
    deger = 0.5 * math.exp((oyuncu["guc"] - 60) * 0.168)
    yas = oyuncu["yas"]
    if yas <= 23:
        deger *= 1 + max(0, oyuncu["potansiyel"] - oyuncu["guc"]) * 0.06
    elif yas >= 30:
        deger *= max(0.15, 1 - (yas - 29) * 0.14)
    if deger >= 10:
        return round(deger)
    return round(deger, 1) if deger >= 1 else round(max(0.1, deger), 2)


def deger_yazisi(milyon):
    """Para miktarını okunur yazar: 0.45 -> '450 B€', 12.5 -> '12.5 M€'."""
    if abs(milyon) < 1:
        return f"{round(milyon * 1000)} B€"
    if abs(milyon) >= 100:
        return f"{round(milyon)} M€"
    return f"{milyon:.1f} M€".replace(".0 ", " ")


# ------------------------------------------------------------ ilk 11

def guc_degeri(oyuncu):
    """Sıralama yaparken kullanılır: oyuncunun gücünü döndürür."""
    return oyuncu["guc"]


def secim_puani(oyuncu):
    """İlk 11 seçerken kullanılır. Güce küçük bir şans payı ekliyorum ki
    yedek oyuncular da ara sıra forma giyebilsin (rotasyon)."""
    return oyuncu["guc"] + random.uniform(0, 6)


def ilk_onbir_sec(kadro, dizilis=(4, 4, 2), tercih=None):
    """Kadrodan dizilişe uygun 11 oyuncu seçer.

    Parametreler:
        kadro   : seçilebilecek oyuncuların listesi (cezalı ve sakatlar zaten çıkarılmış)
        dizilis : (defans, orta saha, forvet) sayıları, varsayılan 4-4-2
        tercih  : menajerin ilk 11'i (oyuncu kimlikleri). Bunlardan oynayabilecek
                  olanlar önce alınır, eksik kalan yerler otomatik doldurulur.
    Döndürür: 11 oyuncudan oluşan liste
    """
    gereken = {"KL": 1, "DF": dizilis[0], "OS": dizilis[1], "FV": dizilis[2]}
    onbir = []
    if tercih:
        uygunlar = {oyuncu["id"]: oyuncu for oyuncu in kadro}
        onbir = [uygunlar[oyuncu_id] for oyuncu_id in tercih if oyuncu_id in uygunlar][:11]
        for oyuncu in onbir:
            gereken[oyuncu["mevki"]] = max(0, gereken[oyuncu["mevki"]] - 1)
        # Menajerin seçimi rotasyona girmesin diye şans payı kullanılmıyor
        puan = guc_degeri
    else:
        puan = secim_puani

    secilenler = {oyuncu["id"] for oyuncu in onbir}
    yedekler = []
    for mevki in MEVKILER:
        # Her mevkide en iyiler başa gelsin
        mevkidekiler = sorted([o for o in kadro if o["mevki"] == mevki and o["id"] not in secilenler],
                              key=puan, reverse=True)
        onbir += mevkidekiler[:gereken[mevki]]
        yedekler += mevkidekiler[gereken[mevki]:]

    # Bir mevkide yeterli oyuncu yoksa (ör. cezalılar yüzünden) boşluğu
    # en güçlü yedeklerle doldur
    yedekler.sort(key=guc_degeri, reverse=True)
    onbir += yedekler[:max(0, 11 - len(onbir))]
    # Ekranda düzgün görünsün diye mevki sırasına diz
    onbir.sort(key=lambda oyuncu: MEVKILER.index(oyuncu["mevki"]))
    return onbir[:11]


def en_iyi_onbir_ortalamasi(oyuncular):
    """Kadronun en iyi 11 oyuncusunun reyting ortalaması (takım gücü için)."""
    en_iyiler = sorted((oyuncu["guc"] for oyuncu in oyuncular), reverse=True)[:11]
    return sum(en_iyiler) / len(en_iyiler) if en_iyiler else 60
