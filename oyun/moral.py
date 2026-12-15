# =============================================================================
# oyun/moral.py
# Oyuncu formu ve takım morali.
#   - Form: oyuncunun son 5 maçtaki puanlarına göre -2 ile +2 arasında bir değer.
#     Maçta oyuncunun gücüne eklenir (formdaki oyuncu daha iyi oynar).
#   - Moral: takımın 0-100 arası morali. Galibiyet yükseltir, mağlubiyet düşürür,
#     zamanla 60'a (normal) doğru döner. Takımın hücum ve savunma gücünü etkiler.
# =============================================================================

FORM_MAC_SAYISI = 5             # form hesabında kaç maça bakılır
NORMAL_MORAL = 60
EN_AZ_MORAL, EN_COK_MORAL = 15, 98
MORAL_KATSAYISI = 0.04          # moral 60'tan her 1 puan farklıysa güce 0.04 eklenir (en fazla ~±1.6)


def form_hesapla(puanlar):
    """Son maç puanlarından form değeri: 6.4 ortalama normal, 7.2 çok iyi, 5.6 kötü."""
    if not puanlar:
        return 0.0
    ortalama = sum(puanlar) / len(puanlar)
    return round(max(-2.0, min(2.0, (ortalama - 6.4) * 2.5)), 2)


def etkin_guc(oyuncu):
    """Oyuncunun maçtaki gücü: reyting + form."""
    return oyuncu["guc"] + oyuncu.get("form", 0.0)


def takim_morali(durum, takim):
    return durum["takimlar"][takim].get("moral", NORMAL_MORAL)


def moral_etkisi(durum, takim):
    """Moralin takım gücüne etkisi (puan)."""
    return (takim_morali(durum, takim) - NORMAL_MORAL) * MORAL_KATSAYISI


def mac_sonrasi(durum, sonuc):
    """Maçtan sonra oynayanların formunu ve iki takımın moralini günceller."""
    for taraf in ("ev", "dep"):
        oynayanlar = sonuc["ilk11"][taraf] + sonuc.get("oyuna_girenler", {}).get(taraf, [])
        for oyuncu_id in oynayanlar:
            oyuncu = durum["oyuncular"].get(oyuncu_id)
            if oyuncu is None or oyuncu_id not in sonuc["puanlar"]:
                continue
            formlar = oyuncu.setdefault("formlar", [])
            formlar.append(sonuc["puanlar"][oyuncu_id])
            del formlar[:-FORM_MAC_SAYISI]
            oyuncu["form"] = form_hesapla(formlar)

        takim, rakip = sonuc[taraf], sonuc["dep" if taraf == "ev" else "ev"]
        attigi, yedigi = sonuc[taraf + "_gol"], sonuc[("dep" if taraf == "ev" else "ev") + "_gol"]
        if sonuc.get("penaltilar") and attigi == yedigi:
            kazandi = (sonuc["penaltilar"][0] > sonuc["penaltilar"][1]) == (taraf == "ev")
            attigi, yedigi = (1, 0) if kazandi else (0, 1)
        fark = durum["takimlar"][rakip]["guc"] - durum["takimlar"][takim]["guc"]   # + ise rakip güçlü
        if attigi > yedigi:
            degisim = 6 + max(0, fark) * 0.4 + min(3, attigi - yedigi)
        elif attigi == yedigi:
            degisim = 2 if fark > 3 else (-2 if fark < -3 else 0)
        else:
            degisim = -6 - max(0, -fark) * 0.4 - min(3, yedigi - attigi)
        bilgi = durum["takimlar"][takim]
        moral = bilgi.get("moral", NORMAL_MORAL)
        moral += (NORMAL_MORAL - moral) * 0.08 + degisim       # zamanla normale döner
        bilgi["moral"] = round(max(EN_AZ_MORAL, min(EN_COK_MORAL, moral)), 1)


def moral_yazisi(moral):
    if moral >= 85:
        return "Çok yüksek"
    if moral >= 70:
        return "Yüksek"
    if moral >= 50:
        return "Normal"
    if moral >= 35:
        return "Düşük"
    return "Çok düşük"


def form_yazisi(form):
    """Form değerini okla gösterir: ▲▲ çok iyi, ▲ iyi, ▬ normal, ▼ kötü, ▼▼ çok kötü."""
    if form >= 1.2:
        return "▲▲"
    if form >= 0.4:
        return "▲"
    if form > -0.4:
        return "▬"
    if form > -1.2:
        return "▼"
    return "▼▼"


def sezon_basi(durum):
    """Yeni sezonda formlar sıfırlanır, moraller normale yaklaşır."""
    for oyuncu in durum["oyuncular"].values():
        oyuncu["form"] = 0.0
        oyuncu["formlar"] = []
    for bilgi in durum["takimlar"].values():
        bilgi["moral"] = round((bilgi.get("moral", NORMAL_MORAL) + NORMAL_MORAL * 2) / 3, 1)
