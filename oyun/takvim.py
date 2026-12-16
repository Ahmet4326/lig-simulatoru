# =============================================================================
# oyun/takvim.py
# Sezon takvimi. Sezon, sırayla oynanan "günlerden" oluşur:
#   - hafta sonu günleri: bütün liglerin o haftaki maçları
#   - Avrupa günleri: Şampiyonlar Ligi, Avrupa Ligi ve Konferans Ligi maçları
#   - ulusal kupa günleri (salı): Türkiye Kupası, FA Cup... turları
# Ligler farklı sayıda hafta sürse de (34 ya da 38) hepsi aynı hafta sonu biter.
# Milli maç aralarında lig oynanmaz.
# =============================================================================

from datetime import date, timedelta

from oyun.veriler import AY_ADLARI, GUN_ADLARI

CUMARTESI_SAYISI = 42                 # Ağustos ortasından Mayıs sonuna kadar
MILLI_ARALAR = (3, 8, 13, 32)         # bu cumartesilerde milli maç arası var (Eylül, Ekim, Kasım, Mart)

# Avrupa maç günleri: hangi lig haftasonundan sonraki çarşambada oynanacağı ve ne oynanacağı.
# (hafta sonu sırası, aşama, indeks) -> lig aşamasında indeks = maç günü, elemelerde 0/1 = 1. ve 2. maç
AVRUPA_PLANI = (
    (4, "lig", 0), (6, "lig", 1), (8, "lig", 2), (10, "lig", 3), (12, "lig", 4), (14, "lig", 5),
    (19, "lig", 6), (20, "lig", 7),
    (23, "playoff", 0), (24, "playoff", 1),
    (26, "son16", 0), (27, "son16", 1),
    (29, "ceyrek", 0), (30, "ceyrek", 1),
    (32, "yari", 0), (33, "yari", 1),
)

# Ulusal kupa turları: hangi hafta sonundan sonraki salı oynanacağı (final son haftadan önceki salı)
ULUSAL_PLANI = ((6, "on_eleme"), (13, "son16"), (20, "ceyrek"), (27, "yari"))

ASAMA_ADLARI = {"lig": "Lig aşaması", "playoff": "Play-off", "son16": "Son 16", "ceyrek": "Çeyrek final",
                "yari": "Yarı final", "final": "Final"}


def hafta_sonlari(yil):
    """Sezonun lig oynanan cumartesileri (milli aralar hariç, 38 tane)."""
    ilk = date(yil, 8, 15)
    while ilk.weekday() != 5:              # 5 = cumartesi
        ilk += timedelta(days=1)
    return [ilk + timedelta(weeks=i) for i in range(CUMARTESI_SAYISI) if i not in MILLI_ARALAR]


def takvim_olustur(yil, lig_hafta_sayilari, kupa_lig_maclari):
    """Sezonun bütün günlerini sırasıyla hazırlar.

    Parametreler:
        yil                : sezonun başladığı yıl (2026 -> 2026-27)
        lig_hafta_sayilari : {lig kodu: kaç hafta} ör. {"TR": 34, "ENG": 38}
        kupa_lig_maclari   : {kupa kodu: lig aşamasında kaç maç} ör. {"SL": 8, "KL": 6}
    Döndürür: [{"tarih", "tur", "ligler": {kod: hafta indeksi}, "kupalar": [[kod, aşama, indeks]]}, ...]
    """
    cumartesiler = hafta_sonlari(yil)
    son = len(cumartesiler) - 1
    gunler = [{"tarih": gun.isoformat(), "tur": "hafta_sonu", "ligler": {}, "kupalar": []}
              for gun in cumartesiler]

    # Her lig haftasını hafta sonlarına eşit aralıkla yay: ilk hafta ilk, son hafta son cumartesi
    for kod, hafta_sayisi in lig_hafta_sayilari.items():
        for hafta in range(hafta_sayisi):
            sira = round(hafta * son / max(1, hafta_sayisi - 1))
            gunler[sira]["ligler"][kod] = hafta

    # Avrupa günleri ilgili hafta sonundan sonraki çarşambaya eklenir
    avrupa = {}
    for sira, asama, indeks in AVRUPA_PLANI:
        for kod, lig_mac in kupa_lig_maclari.items():
            if asama == "lig" and indeks >= lig_mac:
                continue
            avrupa.setdefault(sira, []).append([kod, asama, indeks])

    ulusal = dict(ULUSAL_PLANI)
    ulusal[son - 1] = "final"

    takvim = []
    for sira, gun in enumerate(gunler):
        takvim.append(gun)
        if sira in ulusal:
            sali = cumartesiler[sira] + timedelta(days=3)
            takvim.append({"tarih": sali.isoformat(), "tur": "ulusal", "ligler": {}, "kupalar": [],
                           "ulusal": ulusal[sira]})
        if sira in avrupa:
            carsamba = cumartesiler[sira] + timedelta(days=4)
            takvim.append({"tarih": carsamba.isoformat(), "tur": "avrupa", "ligler": {}, "kupalar": avrupa[sira]})

    # Milli maç araları: lig oynanmayan cumartesilerde milli takım maçları
    ilk = date(yil, 8, 15)
    while ilk.weekday() != 5:
        ilk += timedelta(days=1)
    for i in MILLI_ARALAR:
        takvim.append({"tarih": (ilk + timedelta(weeks=i)).isoformat(), "tur": "milli", "ligler": {}, "kupalar": []})
    takvim.sort(key=lambda gun: gun["tarih"])

    # Finaller ligler bittikten sonraki cumartesi
    final_gunu = cumartesiler[-1] + timedelta(days=7)
    takvim.append({"tarih": final_gunu.isoformat(), "tur": "avrupa", "ligler": {},
                   "kupalar": [[kod, "final", 0] for kod in kupa_lig_maclari]})
    return takvim


def tarih_nesnesi(tarih):
    """'2026-08-15' -> date(2026, 8, 15)"""
    return date.fromisoformat(tarih)


def tarih_yazisi(tarih, gun_adi=True):
    """'2026-08-15' -> '15 Ağustos 2026, Cumartesi'"""
    gun = tarih_nesnesi(tarih)
    yazi = f"{gun.day} {AY_ADLARI[gun.month - 1]} {gun.year}"
    return yazi + ", " + GUN_ADLARI[gun.weekday()] if gun_adi else yazi


def kisa_tarih(tarih):
    """'2026-08-15' -> '15 Ağu'"""
    gun = tarih_nesnesi(tarih)
    return f"{gun.day} {AY_ADLARI[gun.month - 1][:3]}"


def ay_adi(tarih):
    """'2026-08-15' -> 'Ağustos'"""
    return AY_ADLARI[tarih_nesnesi(tarih).month - 1]


def transfer_donemi_mi(tarih):
    """Transfer dönemi açık mı? Yaz dönemi sezon başlayana kadar (Ağustos), devre arası Ocak ayı."""
    return tarih_nesnesi(tarih).month in (1, 8)
