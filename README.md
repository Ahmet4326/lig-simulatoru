# Lig Simülatörü — Avrupa futbolu menajerlik oyunu

Python ve tkinter ile yazılmış bir futbol menajerlik / lig simülasyonu masaüstü oyunu.
Avrupa'nın 8 liginde 150'den fazla kulüp, üç Avrupa kupası ve sezonlar boyu süren bir kariyer modu var.

> **English summary:** A desktop football-management game written in Python (tkinter + matplotlib).
> It simulates 8 European leagues and the three UEFA-style cups (36-team league phase, play-offs,
> two-legged knockouts, extra time and penalties). You can manage a club with board objectives,
> tactics, transfers and job offers, or just watch every league play out. The game engine is pure
> Python with no UI code, and it is covered by unit tests.

![Ana sayfa](docs/ana.png)

## Ekran görüntüleri

| 3D canlı maç (oyuncu değişikliği, taktik) | Maç öncesi ekranı |
|---|---|
| ![Canlı maç](docs/canli_mac.png) | ![Maç öncesi](docs/mac_oncesi.png) |

| Taktik tahtası | Oyuncu profili ve özellikleri |
|---|---|
| ![Taktik](docs/taktik.png) | ![Oyuncu profili](docs/oyuncu_profili.png) |

| Isı haritası ve pas ağı | Scout raporları |
|---|---|
| ![Analiz](docs/analiz.png) | ![Scout](docs/scout.png) |

| Kadro | Avrupa kupası eleme ağacı |
|---|---|
| ![Kadro](docs/kadro.png) | ![Avrupa](docs/avrupa.png) |

| Puan durumu | Ulusal kupa |
|---|---|
| ![Puan durumu](docs/puan.png) | ![Ulusal kupa](docs/ulusal.png) |

| Milli takımlar ve Dünya Kupası | İstatistik merkezi ve başarımlar |
|---|---|
| ![Milli takımlar](docs/milli.png) | ![İstatistik merkezi](docs/merkez.png) |

| Transfer piyasası (satın al / kirala) | Kiralık oyuncular |
|---|---|
| ![Transfer](docs/transfer.png) | ![Kiralıklar](docs/kiralik.png) |

| Maç detayı | |
|---|---|
| ![Maç detayı](docs/mac_detayi.png) | |

## Özellikler

**Ligler**
- Süper Lig, Premier Lig, La Liga, Serie A, Bundesliga, Ligue 1, Liga Portugal ve Eredivisie.
- Her ligin kendi Avrupa kontenjanı ve küme düşme sayısı var. Düşen kulüplerin yerine alt ligden takımlar çıkar.
- Süper Lig'de puan eşitliğinde önce ikili averaja bakılır.
- Bütün ligler aynı takvimde oynanır: hafta sonları lig maçları, hafta içi Avrupa geceleri, milli maç araları.

**Avrupa kupaları** (UEFA'nın 2024'ten beri kullandığı biçime benzer)
- Şampiyonlar Ligi, Avrupa Ligi ve Konferans Ligi.
- 36 takımlı tek tablo halinde lig aşaması. Aynı ülkenin takımları mümkün olduğunca eşleşmez.
- Lig aşamasından sonra:
  - 1-8. sıradakiler son 16'ya çıkar.
  - 9-24. sıradakiler play-off oynar.
  - 25-36. sıradakiler elenir.
- Eleme turları rövanşlı oynanır. Toplam skor eşitse rövanşta uzatma, o da eşitse penaltılar oynanır.
- Final tarafsız sahada tek maçtır.
- Katılım, galibiyet ve tur atlama için para ödülleri var.

**Oyuncular**
- Her oyuncunun kendine özgü bir portresi var (isminden türetilir, hep aynı çıkar; ten, saç, sakal, yaş izleri, kulüp forması).
- 1-20 arası özellikler: teknik (bitiricilik, pas, dribbling...), zihinsel (pozisyon alma, vizyon...), fiziksel (hız, dayanıklılık...) ve kalecilik. Özellikler oyuncu geliştikçe değişir.

**Taktik tahtası**
- Oyuncuları sahada fareyle sürükleyip istediğiniz yere koyun; yedeklerle yer değiştirin.
- Oyuncuyu kendi mevkisi dışındaki bölgede oynatırsanız takım güç kaybeder.
- Takım talimatları maçı gerçekten etkiler: pres, tempo, genişlik, savunma hattı, pas stili.

**Scout ve altyapı**
- Scout ağına görev verin (lig, mevki, yaş); scoutlar birkaç günde bir rapor getirir ve gizli yetenekleri öncelikli bulur.
- Raporu olmayan oyuncuların gerçek reytingi bilinmez: aralık olarak görünür (ör. 74-80), potansiyeli ve özellikleri gizlidir. Tek bir oyuncu için de scout gönderebilirsiniz.
- Scout ağı ve altyapı tesisi 1-5 arası geliştirilebilir. İyi tesis daha yetenekli gençler çıkarır; her sezon başında gelen altyapı adaylarından A takıma alacaklarınızı siz seçersiniz.

**Maç günü**
- Her maçınızdan önce **maç öncesi ekranı** açılır: güç ve moral karşılaştırması, rakibin son 5 maçı, tehlikeli oyuncuları, tahmini oyun anlayışı ve sizin muhtemel 11'iniz. Diziliş ve oyun anlayışını burada değiştirebilirsiniz.
- Maç **dakika dakika, 3D görünümde** oynanır: yayın kamerası topu takip eder, oyuncular dizilişe göre hareket eder, paslar, şutlar ve goller sahada görünür. Maça müdahale edebilirsiniz:
  - 5 oyuncu değişikliği hakkı,
  - oyun anlayışını (defansif / dengeli / hücum) maç içinde değiştirme,
  - devre arasında, sakatlıkta ve kırmızı kartta maç kendiliğinden durur.
- Rakip takım da skora göre taktik değiştirir ve oyuncu değişikliği yapar. Eleme maçlarında uzatma ve penaltılar da canlı oynanır.
- 3D görünüm gerçekçi: oyuncular koşarken bacak ve kolları sallanır; hakem topu takip eder; LED reklam panoları ve file ağları var. Yerden paslar yavaşlayarak gider, havadan toplar sekerek düşer. Kaleci kurtarışlarda plonjona atlar, gol atan oyuncu köşe bayrağına koşup takım arkadaşlarıyla sevinir. Savunma düz bir hat halinde çıkar, forvetler ofsayt çizgisinde bekler, kamera atak yönüne doğru önden gider.
- Maçın saati ve havası: hafta içi maçları akşam ışıklar altında, kış aylarında yağmurlu ya da karlı oynanabilir. Gündüz güneş tek gölge, gece ışık direkleri dört gölge düşürür.
- Üç boyutlu stadyum: basamaklı ana tribün ve kale arkaları, takım renklerinde seyirci (deplasman taraftarı köşede), atakta dalgalanan ve golde zıplayan taraftarlar, gece fotoğraf flaşları. Yedek kulübeleri, teknik alanda maçı takip eden teknik direktörler, bayraklı yan hakemler.
- Oyuncu hareketleri: pas ve şutta vuran bacak öne uzanır, ortalarda oyuncu kafa için sıçrar, kart gören oyuncu kayarak müdahale eder ve rakip yere düşer. Kalecilerin forması iki takımdan da farklı renktedir. Top yuvarlandıkça döner, gölgesi yükseldikçe küçülür; golde file dalgalanır. Penaltı noktaları ve yayları, köşe yayları ve rüzgârda sallanan köşe bayrakları var.
- 3D görünümde kornerler ve serbest vuruşlar (baraj dahil) canlandırılır, ataklarda ofsayt çizgisi görünür, savunmacılar pres yapar, goller yavaş çekimde tekrar gösterilir.
- Gerçekçi görüntü: sahne kenarları yumuşatılmış (iki kat çözünürlükte çizilip küçültülür) olarak çizilir. Renk geçişli gökyüzü, gece ışık direklerinin parıltısı, takım renginde koltuklu tribünler ve çatı gölgesi, biçilmiş çim şeritleri ve uzak tarafta pus, gerçek kalınlıkta saha çizgileri, ağ dokulu kaleler, yarı saydam gölgeler ve gölgelendirilmiş top var. Oyuncular eklemli figürlerdir: koşarken dizler bükülür, ayaklar yerden kalkar, gövde öne eğilir; formanın ışık almayan yanı koyudur. Skor tabelası ve mesajlar yayın grafiği gibidir.
- Yayın rejisi: sağ üstteki düğmelerden dört kamera seçilir — **Otomatik** (ceza sahasına yaklaşıldığında, duran toplarda ve tekrarda yakınlaşır), **Geniş**, **Yakın** ve bütün sahayı gösteren **Taktik**. Sağ altta tüm oyuncuları ve kameranın gördüğü bölgeyi gösteren mini harita, skorun altında topla oynama çubuğu var.
- Yeni sahneler: ceza sahasında faul ve penaltı (oyuncular ceza sahası dışına çıkar, kaleci çizgide bekler), kurtarıştan sonra kalecinin degajı ve aut atışı, yan hakemin ofsayt bayrağını kaldırması, hakemin faul yerine koşup sarı/kırmızı kartı havaya kaldırması, kırmızı kart ya da değişiklikle çıkan oyuncunun kenara yürümesi. Şutlarda topun arkasında iz kalır, golde kamera sarsılır ve takım renklerinde konfeti yağar.
- Gerçek stadyum adları ve kapasiteleri; her maçın seyirci sayısı.
- Canlı oynanan maçlardan sonra maç detayında iki takımın ısı haritası ve pas ağı görünür.

**Milli takımlar ve turnuvalar**
- Her ülkenin milli takımı, o ülkeden en iyi 23 oyuncuyla kurulur (46 milli takım). Dünya sıralaması ELO puanıyla tutulur.
- Milli aralarda hazırlık maçları oynanır; oyuncuların milli maç ve gol sayıları kaydedilir, milli maçta sakatlanan oyuncu kulübüne sakat döner.
- Her dört yılda bir Dünya Kupası (32 takım, 8 grup), aralarda Avrupa Şampiyonası (24 takım, 6 grup + en iyi 4 üçüncü) yaz aylarında oynanır. Gruplar, eleme ağacı, uzatma ve penaltılar, gol kralı.

**Başarımlar ve istatistik merkezi**
- 22 başarım: ilk galibiyet, derbi galibiyeti, yenilmezlik serileri, şampiyonluklar, Avrupa kupaları, rekor transferler, altyapı, sadakat...
- Kariyerim: menajer olarak bütün maçlarınız, rekorlarınız (en uzun galibiyet serisi, en farklı galibiyet), sezon sezon galibiyet oranı ve lig sırası grafiği.
- Tüm zamanlar: en golcüler, kulüplerin kupa sayıları, milli turnuva şampiyonları ve kariyerin zaman çizelgesi.

**Form ve moral**
- Oyuncunun son 5 maçtaki puanları formunu belirler; formdaki oyuncu sahada daha güçlüdür.
- Galibiyetler takımın moralini yükseltir, mağlubiyetler düşürür; moral takımın gücünü etkiler.

**Ulusal kupalar**
- Türkiye Kupası, FA Cup, Copa del Rey, Coppa Italia, DFB-Pokal, Coupe de France, Taça de Portugal ve KNVB Beker.
- Tek maç eleme, her tur yeni kura, final tarafsız sahada.

**Kariyer modu**
- Yönetim her sezon bir hedef koyar: şampiyonluk, Avrupa, üst yarı ya da ligde kalmak.
- Yönetimin güveni her maçtan sonra değişir. Güven tükenirse ya da takım küme düşerse kovulursunuz ve daha küçük kulüplerden iş teklifi alırsınız. Başarılı sezonlardan sonra büyük kulüplerden teklif gelir.
- Gelen kutusunda maç sonuçları, sakatlıklar, yönetim uyarıları, transfer teklifleri ve kupa haberleri toplanır.
- Taktik ekranında dizilişi (6 seçenek), oyun anlayışını (defansif / dengeli / hücum) ve kendi ilk 11'inizi belirlersiniz.
- Maçlarınızı dakika dakika "canlı" izleyebilirsiniz.

**Sözleşmeler ve maaşlar**
- Her oyuncunun sözleşme bitiş tarihi ve yıllık maaşı var. Kulübün maaş bütçesi aşılamaz.
- Sözleşmesi biten oyuncuyu uzatmazsanız sezon sonunda bonservissiz ayrılır; Ocak'ta gelen kutusuna uyarı düşer.
- Sözleşmesi biten oyuncular serbest kalır; serbest oyuncuları bonservis ödemeden, sadece maaşla imzalayabilirsiniz.

**Transfer**
- Transfer dönemleri Ağustos, Ocak ve sezon arasıdır.
- Teklifte ödemeyi taksitlendirebilirsiniz (%50 ya da %25 peşin, kalanı gelecek yaz). Satıcı kulübe sonraki satıştan pay (%30'a kadar) verebilir, oyuncuya maaş ve sözleşme süresi önerebilirsiniz. Her transferde oyuncunun menajerine ücret ödenir.
- Kulüp teklifi reddederse istediği bedel "karşı teklif" olarak gösterilir. Bazı oyuncuların (İspanya'da hepsinin) serbest kalma bedeli vardır; bu bedeli ödeyen kulübe satıcı hayır diyemez.
- Oyuncunun piyasa değeri reytingine, yaşına ve potansiyeline göre hesaplanır.
- Satıcı kulüp teklifi oyuncunun kulüpteki önemine göre (yıldız / ilk 11 / yedek) değerlendirir. Aynı teklifi aynı gün tekrarlamak sonucu değiştirmez.
- Yapay zekâ kulüpler kendi aralarında transfer yapar ve sizin oyuncularınıza teklif gönderir.

**Kiralık oyuncular**
- Başka kulüpten oyuncu kiralayın: maaşın ne kadarını (%25-100) üstleneceğinizi, kiralama ücretini ve isterseniz satın alma opsiyonunu (isteğe bağlı ya da zorunlu) teklif edin. Kulüpler yıldızlarını kiralık vermez.
- Kendi oyuncularınızı kiralık gönderin: oyuncuyu oynatmak isteyen kulüplerden maaş payı, ücret ve opsiyon içeren talepler gelir.
- Kiralık sezon sonunda biter. İsteğe bağlı opsiyonu transfer döneminde kullanabilirsiniz; zorunlu opsiyonda oyuncu kalır ve bedel gelecek yaz ödenir. Yapay zekâ kulüpler de süre bulamayan gençlerini kiralar ve beğendikleri oyuncunun opsiyonunu kullanır.

**Uzun kariyer**
- Oyuncular yaşa ve maç performansına göre gelişir ya da geriler.
- Yaşlı oyuncular emekli olur, altyapıdan genç oyuncular gelir.
- Teknik direktörler kovulur ve yerlerine yenileri gelir.
- Her sezonun sonunda Altın Top, Yılın Genç Oyuncusu ve Altın Ayakkabı ödülleri verilir.
- Bütün şampiyonlar, krallar ve ödüller sezon sezon kaydedilir.

**Arayüz**
- Koyu tema ve kulüp logoları ya da kulüp renklerinde rozetler.
- Tablolar başlığa tıklanınca sıralanır.
- Oyuncu ve kulüp aramasında yazdıkça öneri çıkar.
- Maç detayında şunlar var:
  - Saha üzerinde ilk 11'ler ve oyuncu puanları.
  - İstatistik karşılaştırması.
  - Olayların zaman çizelgesi.
- Grafikler: sıralama değişimi, form, gol dağılımı ve lig ortalamasıyla karşılaştırma.

## Kurulum ve çalıştırma

Python 3.10 veya daha yeni bir sürüm gerekir.

```bash
pip install -r requirements.txt
python main.py
```

Kısayollar:
- **Boşluk:** bir sonraki güne geçer.
- **Ctrl+S:** oyunu kaydeder.

Kayıtlar `Belgeler/Lig Simülatörü` klasörüne yazılır. Her sezonun sonunda oyun ayrıca otomatik olarak kaydedilir.

### Testler

```bash
python -m unittest discover -s tests -t .
```

### Tek dosyalık .exe (Windows)

```bash
pip install pyinstaller
pyinstaller lig_simulatoru.spec
```

Çıktı `dist/Lig_Simulatoru.exe` dosyasıdır.

## Proje yapısı

```
main.py                 giriş noktası
oyun/                   oyun motoru (arayüzden bağımsız, saf Python)
  ligler_veri.py        ligler, kulüpler, Avrupa kupaları ve ödülleri
  mac_motoru.py         tek bir maçın simülasyonu (goller, kartlar, sakatlıklar, puanlar)
  canli_mac.py          menajerin maçını dakika dakika oynatan motor (değişiklik, taktik)
  ulusal_kupa.py        ulusal kupalar (Türkiye Kupası, FA Cup...)
  moral.py              oyuncu formu ve takım morali
  sozlesme.py           sözleşmeler, maaşlar, serbest oyuncular
  taktik.py             takım talimatları ve sahadaki yerleşim
  ozellikler.py         oyuncu özellikleri (1-20)
  milli.py              milli takımlar, dünya sıralaması, Dünya Kupası ve Avrupa Şampiyonası
  basarimlar.py         başarımlar, menajer maç kayıtları, tüm zamanlar istatistikleri
  scout.py              scout ağı, oyuncu raporları, altyapı tesisi ve adayları
  stadyum.py            stadyumlar ve seyirci
  lig.py                fikstür, puan tablosu, ikili averaj
  kupa.py               Avrupa kupaları: lig aşaması, play-off, eleme ağacı, final
  takvim.py             sezon takvimi (hafta sonları, Avrupa geceleri, milli aralar)
  sezon.py              oyunun kurulması, gün gün ilerleme, sezon sonu, gelişim, kayıt
  kariyer.py            menajer, yönetimin hedefi ve güveni, kovulma, iş teklifleri
  transfer.py           transfer piyasası, taksitler, satıştan pay, serbest kalma bedeli, yapay zekâ transferleri
  kiralik.py            kiralık oyuncular, satın alma opsiyonları, sezon sonu dönüşleri
  hoca.py               teknik direktörler ve hoca değişiklikleri
  oyuncu.py             oyuncu üretimi, piyasa değeri, ilk 11 seçimi
  isimler.py            ülkelere göre isim havuzları
  istatistik.py         ekranlarda gösterilen bütün tablolar ve sıralamalar
  finans.py             bütçeler ve ödüller
arayuz/                 tkinter arayüzü
  uygulama.py           ana pencere, üst çubuk, menü, simülasyon düğmeleri
  baslangic.py          açılış ekranı ve kulüp seçimi
  mac_oncesi.py         maç öncesi ekranı (rakip analizi, taktik)
  mac_detay.py          maç detayı ve canlı maç penceresi
  mac_3d.py             canlı maçın 3D görünümü (perspektif çizim)
  ressam.py             tuval çizimlerini Pillow ile kenarları yumuşatılmış olarak çizer
  yuzler.py             oyuncu portreleri
  yardim.py             'Nasıl oynanır?' rehberi ve ipuçları
  saha.py               matplotlib çizimleri (saha, istatistik, olaylar)
  sayfalar/milli.py     milli takımlar ve turnuvalar ekranı
  sayfalar/merkez.py    istatistik merkezi ve başarımlar ekranı
  sayfalar/             ana sayfa, kadro, transfer, puan durumu, Avrupa, ...
araclar/                gerçek kadroları ve logoları Wikipedia/Wikidata'dan indiren araç
veri/                   kadrolar ve teknik direktörler (CSV), kulüp logoları
tests/                  birim testleri (unittest)
```

## Maç motoru nasıl çalışıyor?

Her takımın maçta 10 tehlikeli atağı olduğu varsayılır. Bir atağın gole dönme olasılığı birkaç şeye bağlıdır:
- hücum gücü ile rakibin savunma gücü arasındaki fark (güçler eşitse %13),
- ev sahibi avantajı,
- teknik direktörün reytingi,
- oyun anlayışı (defansif / dengeli / hücum).

Goller, asistler ve kartlar oyuncuların mevkisine göre ağırlıklı olarak dağıtılır. Maç puanları gol, asist, kart ve takımın sonucuna göre hesaplanır. Kupa maçlarında gerekirse 30 dakikalık uzatma ve penaltı atışları oynanır.

## Veriler hakkında

- `veri/kadrolar.csv`: 8 lig, alt ligler ve diğer Avrupa kulüplerinin gerçek kadroları (yaklaşık 7.700 oyuncu).
  - Süper Lig kadroları ve reytingleri elle hazırlandı.
  - Diğer kulüplerin kadroları, forma numaraları ve uyrukları İngilizce Wikipedia'daki kulüp sayfalarından, yaşları Wikidata'dan alındı.
  - Açık bir kaynakta oyuncu reytingi olmadığı için reytingler **tahminidir**. Tanınmış oyunculara elle reyting verildi; diğerleri kulübün gücü, oyuncunun yaşı ve forma numarasına göre hesaplandı.
- `veri/logolar/`: kulüp logoları (Wikipedia'daki kulüp sayfalarından).
- `veri/stadyumlar.csv`: kulüplerin stadyum adları ve kapasiteleri (Wikipedia'daki kulüp sayfalarından).
- `veri/teknik_direktorler.csv`: Süper Lig kulüplerinin teknik direktörleri. Diğer kulüplerin hocaları oyunda üretilir.
- Oyuncu portreleri programın çizdiği resimlerdir; gerçek kişilerin görünüşünü yansıtmaz.
- Altyapıdan gelen gençler ve kadrosu bulunamayan birkaç kulübün oyuncuları ülkelere göre isim havuzlarından üretilir. Bu isimler gerçek kişileri temsil etmez.

Verileri güncellemek için (internet gerekir, indirilenler `araclar/onbellek/` klasöründe saklanır):

```bash
python -m araclar.veri_guncelle            # kadrolar ve logolar
python -m araclar.veri_guncelle --kadro    # sadece kadrolar
python -m araclar.veri_guncelle --stadyum  # stadyumlar
```

Wikipedia ve Wikidata içerikleri [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) ve CC0 lisanslıdır.
Kulüp adları ve logoları kulüplerin kendilerine aittir. Bu proje ticari olmayan, eğitim amaçlı bir çalışmadır.
