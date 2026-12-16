# =============================================================================
# arayuz/oyuncu_profili.py
# Oyuncu profili penceresi: kimlik bilgileri, reyting / potansiyel / değer,
# bu sezonki lig ve Avrupa istatistikleri, kariyer toplamı, son maçlardaki
# puan grafiği ve maç listesi.
# =============================================================================

import tkinter as tk
from tkinter import ttk

from oyun import istatistik
from oyun import scout
from oyun.moral import form_yazisi
from oyun.ozellikler import ozellikler, one_cikanlar, ozellik_rengi
from arayuz.yuzler import yuz_resmi
from oyun.oyuncu import piyasa_degeri, deger_yazisi
from oyun.sozlesme import maas_yazisi
from oyun.veriler import MEVKI_ADLARI
from arayuz import saha
from arayuz.bilesenler import yazi_etiketi, rozet_resmi, grafik_olustur, Tablo
from arayuz.mac_detay import yeni_pencere
from arayuz.tema import KART_RENGI, SOLUK_YAZI, ALTIN, reyting_rengi


def bilgi_kutusu(ust, baslik, deger, renk="#333333", sutun=0):
    kutu = tk.Frame(ust, background=renk)
    kutu.grid(row=0, column=sutun, sticky="nsew", padx=(0, 6))
    ust.columnconfigure(sutun, weight=1)
    yazi_etiketi(kutu, baslik, 8, renk="#dddddd", zemin=renk).pack(pady=(6, 0))
    yazi_etiketi(kutu, str(deger), 15, True, renk="white", zemin=renk).pack(pady=(0, 6))


def istatistik_satiri(ust, baslik, a, satir):
    yazi_etiketi(ust, baslik, 9, True, renk=SOLUK_YAZI).grid(row=satir, column=0, sticky="w", pady=2)
    degerler = (a["mac"], a["gol"], a["asist"], a.get("sari", 0), a.get("kirmizi", 0), istatistik.ortalama_puan(a))
    for i, deger in enumerate(degerler, start=1):
        yazi_etiketi(ust, str(deger), 10, True).grid(row=satir, column=i, padx=8)


def oyuncu_profili_penceresi(uyg, oyuncu_id):
    durum = uyg.durum
    oyuncu = durum["oyuncular"][oyuncu_id]
    pencere = yeni_pencere(uyg.pencere, oyuncu["ad"], "1180x880")
    zemin = ttk.Frame(pencere, padding=14)
    zemin.pack(fill="both", expand=True)

    # Üst kart: rozet, ad, kulüp, mevki
    ust = tk.Frame(zemin, background=KART_RENGI)
    ust.pack(fill="x")
    tk.Label(ust, image=yuz_resmi(oyuncu, durum, 112), background=KART_RENGI).pack(side="left", padx=16, pady=12)
    kimlik = tk.Frame(ust, background=KART_RENGI)
    kimlik.pack(side="left", fill="y", pady=14)
    yazi_etiketi(kimlik, f"{oyuncu['forma_no']}. {oyuncu['ad']}", 20, True).pack(anchor="w")
    alt = f"{MEVKI_ADLARI[oyuncu['mevki']]} · {oyuncu['yas']} yaş · {oyuncu.get('uyruk') or '-'}"
    if oyuncu.get("altyapi"):
        alt += " · altyapıdan"
    yazi_etiketi(kimlik, alt, 10, renk=SOLUK_YAZI).pack(anchor="w")
    kulup = yazi_etiketi(kimlik, " " + oyuncu["takim"] + "  ·  " + istatistik.takim_ligi_adi(durum, oyuncu["takim"]),
                         10, image=rozet_resmi(oyuncu["takim"], 20), compound="left", cursor="hand2")
    kulup.pack(anchor="w", pady=(6, 0))
    kulup.bind("<Button-1>", lambda olay: (pencere.destroy(), uyg.takim_ac(oyuncu["takim"])))
    durum_yazisi = istatistik.durum_yazisi(oyuncu)
    if durum_yazisi:
        yazi_etiketi(kimlik, durum_yazisi, 10, True, renk="#ff7b72").pack(anchor="w", pady=(4, 0))

    kutular = tk.Frame(ust, background=KART_RENGI)
    kutular.pack(side="right", padx=16, pady=14)
    bilinen = scout.bilinen(durum, oyuncu)
    bilgi_kutusu(kutular, "Reyting", bilinen["guc"],
                 reyting_rengi(oyuncu["guc"]) if "-" not in bilinen["guc"] else "#3a3a3a", 0)
    bilgi_kutusu(kutular, "Potansiyel", bilinen["pot"], "#3a3a3a", 1)
    bilgi_kutusu(kutular, "Değer", deger_yazisi(piyasa_degeri(oyuncu)), "#3a3a3a", 2)
    degisim = istatistik.degisim_yazisi(oyuncu)
    bilgi_kutusu(kutular, "Değişim", degisim or "-", "#3a3a3a", 3)

    # İstatistikler
    orta = tk.Frame(zemin, background=KART_RENGI)
    orta.pack(fill="x", pady=(10, 0))
    tablo = tk.Frame(orta, background=KART_RENGI)
    tablo.pack(side="left", padx=16, pady=12)
    for i, baslik in enumerate(("", "Maç", "Gol", "Asist", "Sarı", "Kırmızı", "Ort. puan")):
        yazi_etiketi(tablo, baslik, 8, True, renk="#7a7a7a").grid(row=0, column=i, padx=8, sticky="w" if i == 0 else "")
    istatistik_satiri(tablo, "Bu sezon · lig", oyuncu["s"], 1)
    istatistik_satiri(tablo, "Bu sezon · Avrupa", oyuncu["ks"], 2)
    sag = tk.Frame(orta, background=KART_RENGI)
    sag.pack(side="left", fill="both", expand=True, padx=16, pady=12)
    yazi_etiketi(sag, istatistik.evre_yazisi(oyuncu["yas"]), 10, True, renk=ALTIN).pack(anchor="w")
    yazi_etiketi(sag, f"Form: {form_yazisi(oyuncu.get('form', 0))}  ·  Sözleşme: Haziran {oyuncu.get('sozlesme', 0) + 1}"
                      f"  ·  Maaş: {maas_yazisi(oyuncu.get('maas', 0))}", 9, renk="#d0d0d0").pack(anchor="w", pady=(2, 0))
    if oyuncu.get("kiralik"):
        from oyun.kiralik import kiralik_yazisi
        yazi_etiketi(sag, kiralik_yazisi(oyuncu), 9, True, renk="#9fd3ff", wraplength=380, justify="left").pack(
            anchor="w", pady=(4, 0))
    kariyer = istatistik.kariyer_yazisi(oyuncu)
    if kariyer:
        yazi_etiketi(sag, kariyer, 9, renk=SOLUK_YAZI, wraplength=380, justify="left").pack(anchor="w", pady=(4, 0))
    if oyuncu["kariyer"].get("kupalar"):
        yazi_etiketi(sag, "🏆 " + ", ".join(oyuncu["kariyer"]["kupalar"][-4:]), 9, renk=ALTIN, wraplength=380,
                     justify="left").pack(anchor="w", pady=(4, 0))

    # Özellikler (1-20)
    ozellik_karti = tk.Frame(zemin, background=KART_RENGI)
    ozellik_karti.pack(fill="x", pady=(10, 0))
    ozellik_baslik = tk.Frame(ozellik_karti, background=KART_RENGI)
    ozellik_baslik.pack(fill="x", padx=16, pady=(10, 2))
    yazi_etiketi(ozellik_baslik, "ÖZELLİKLER", 8, True, renk="#7a7a7a").pack(side="left")
    gizli = uyg.kariyer_modu and not scout.raporu_var(durum, oyuncu) and oyuncu["guc"] < scout.UNLU_OYUNCU_SINIRI
    if gizli:
        def scout_gonder():
            basarili, mesaj = scout.oyuncu_izle(durum, oyuncu["id"])
            uyg.bildirim(basarili, mesaj)
            uyg.kaydedilmedi = True
            dugme.state(["disabled"])
        dugme = ttk.Button(ozellik_baslik, text="Scout gönder (2 gün)", command=scout_gonder)
        dugme.pack(side="right")
        yazi_etiketi(ozellik_baslik, "Özellikleri görmek için scout raporu gerekli  ", 9, renk=SOLUK_YAZI).pack(
            side="right")
    else:
        yazi_etiketi(ozellik_baslik, "Öne çıkanlar: " + ", ".join(one_cikanlar(oyuncu)), 9, renk=ALTIN).pack(
            side="right")
    izgara = tk.Frame(ozellik_karti, background=KART_RENGI)
    izgara.pack(fill="x", padx=16, pady=(0, 10))
    for sutun, (grup, degerler) in enumerate(ozellikler(oyuncu).items()):
        kutu = tk.Frame(izgara, background=KART_RENGI)
        kutu.grid(row=0, column=sutun, sticky="nw", padx=(0, 30))
        yazi_etiketi(kutu, grup, 10, True, renk=SOLUK_YAZI).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 2))
        for satir, (ad, deger) in enumerate(degerler, start=1):
            yazi_etiketi(kutu, ad, 9, anchor="w", width=15).grid(row=satir, column=0, sticky="w")
            tk.Label(kutu, text="?" if gizli else str(deger), width=3,
                     background="#3a3a3a" if gizli else ozellik_rengi(deger),
                     foreground="#bbbbbb" if gizli else "#111111",
                     font=("Segoe UI Semibold", 9)).grid(row=satir, column=1, pady=1)

    # Puan grafiği ve maç listesi
    gecmis = istatistik.oyuncu_mac_gecmisi(durum, oyuncu_id, 10)
    alan = ttk.Frame(zemin)
    alan.pack(fill="x", pady=(10, 0))
    figur, eksen, tuval = grafik_olustur(alan, 9, 2.0)
    figur.subplots_adjust(left=0.02, right=0.99, top=0.86, bottom=0.2)
    saha.oyuncu_puan_grafigi_ciz(eksen, gecmis)
    tuval.draw()
    maclar = Tablo(zemin, ("Tarih", "Yarışma", "Rakip", "Yer", "Skor", "Puan", "Gol", "Asist"), {"Rakip": 200},
                   yukseklik=5, rozet_sutunu="Rakip", siralanabilir=False,
                   cift_tik=lambda s: uyg.mac_ac(s["mac"]), bos_yazi="Bu sezon ilk 11'de oynamadı")
    maclar.pack(fill="both", expand=True, pady=(10, 0))
    maclar.doldur(gecmis)
    return pencere
