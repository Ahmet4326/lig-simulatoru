# =============================================================================
# oyun/ligler_veri.py
# Oyundaki ligler, kulüpler ve Avrupa kupaları.
#
# Her kulüp: (ad, güç puanı, ana renk, ikinci renk)
#   - Güç puanı (1-100) kadrosu otomatik üretilen kulüplerde ilk 11'in ortalama
#     reytingi olur. Süper Lig kulüplerinin gerçek kadroları veri/kadrolar.csv
#     dosyasındadır; onların gücü kadrodan hesaplanır.
#   - Güç puanları benim tahminimdir, resmi bir veri değildir.
#   - Süper Lig listesi 2026-27 sezonuna, diğer ligler 2025-26 sezonundaki
#     kulüplere göredir. Bir kulübü değiştirmek için bu dosyayı düzenlemek yeterli.
#
# "alt_lig": ligin bir alt kademesindeki kulüpler. Alt lig oynatılmaz; her sezon
# sonunda ligden düşenler bu havuza iner, havuzdan güçlü olanlar yükselir.
# =============================================================================

# Avrupa kupaları. "lig_mac": lig aşamasında her takımın oynadığı maç sayısı.
# Ödüller milyon € cinsinden (gerçek UEFA ödüllerine yakın, yuvarlanmış değerler).
KUPALAR = {
    "SL": {"ad": "Şampiyonlar Ligi", "kisa": "ŞL", "lig_mac": 8, "renk": "#3b6fd8",
           "odul": {"katilim": 18.6, "galibiyet": 2.1, "beraberlik": 0.7, "playoff": 1.0, "son16": 11.0,
                    "ceyrek": 12.5, "yari": 15.0, "final": 18.5, "sampiyon": 6.5}},
    "AL": {"ad": "Avrupa Ligi", "kisa": "AL", "lig_mac": 8, "renk": "#e8772e",
           "odul": {"katilim": 4.3, "galibiyet": 0.45, "beraberlik": 0.15, "playoff": 0.3, "son16": 1.75,
                    "ceyrek": 2.5, "yari": 3.5, "final": 6.0, "sampiyon": 6.0}},
    "KL": {"ad": "Konferans Ligi", "kisa": "KL", "lig_mac": 6, "renk": "#2fa86a",
           "odul": {"katilim": 3.2, "galibiyet": 0.4, "beraberlik": 0.13, "playoff": 0.2, "son16": 0.8,
                    "ceyrek": 1.3, "yari": 2.5, "final": 4.0, "sampiyon": 3.0}},
}
KUPA_SIRASI = ("SL", "AL", "KL")
KUPA_TAKIM_SAYISI = 36

LIGLER = {
    "TR": {
        "ad": "Süper Lig", "ulke": "Türkiye", "havuz": "tr", "yabanci_orani": 0.35, "dusme": 3,
        # Avrupa kontenjanı: kupa -> (ilk sıra, son sıra)
        "avrupa": {"SL": (1, 2), "AL": (3, 3), "KL": (4, 5)},
        "takimlar": (
            ("Galatasaray", 86, "#A90432", "#FDB912"), ("Fenerbahçe", 88, "#FFED00", "#002D72"),
            ("Beşiktaş", 82, "#111111", "#FFFFFF"), ("Trabzonspor", 79, "#7A1E3A", "#6CABDD"),
            ("Başakşehir", 73, "#F26522", "#1B2A4E"), ("Samsunspor", 72, "#E30613", "#FFFFFF"),
            ("Göztepe", 71, "#FFD200", "#E30613"), ("Çorum FK", 68, "#E30613", "#111111"),
            ("Konyaspor", 68, "#008250", "#FFFFFF"), ("Alanyaspor", 68, "#F47B20", "#00843D"),
            ("Kasımpaşa", 68, "#0D2C6C", "#FFFFFF"), ("Çaykur Rizespor", 68, "#005BAC", "#00A651"),
            ("Amed SK", 67, "#008000", "#D71920"), ("Gaziantep FK", 67, "#D2232A", "#111111"),
            ("Kocaelispor", 67, "#00843D", "#111111"), ("Gençlerbirliği", 67, "#E30613", "#111111"),
            ("Eyüpspor", 67, "#5B2C83", "#FCE300"), ("Erzurumspor FK", 66, "#1E5AA8", "#FFFFFF"),
        ),
        "alt_lig": (
            ("Antalyaspor", 66, "#E30613", "#FFFFFF"), ("Kayserispor", 65, "#E30613", "#FFE600"),
            ("Fatih Karagümrük", 65, "#E30613", "#111111"), ("Sivasspor", 64, "#E30613", "#FFFFFF"),
            ("Bodrum FK", 63, "#00843D", "#FFFFFF"), ("Pendikspor", 62, "#E30613", "#FFFFFF"),
            ("Bandırmaspor", 62, "#E30613", "#0055A4"), ("Iğdır FK", 61, "#0055A4", "#E30613"),
            ("Hatayspor", 61, "#8B1538", "#FFFFFF"), ("Adana Demirspor", 60, "#0055A4", "#00A3E0"),
        ),
    },
    "ENG": {
        "ad": "Premier League", "ulke": "İngiltere", "havuz": "en", "yabanci_orani": 0.62, "dusme": 3,
        "avrupa": {"SL": (1, 4), "AL": (5, 6), "KL": (7, 7)},
        "takimlar": (
            ("Arsenal", 90, "#EF0107", "#FFFFFF"), ("Manchester City", 90, "#6CABDD", "#1C2C5B"),
            ("Liverpool", 90, "#C8102E", "#00B2A9"), ("Chelsea", 88, "#034694", "#FFFFFF"),
            ("Newcastle United", 86, "#241F20", "#FFFFFF"), ("Tottenham Hotspur", 85, "#FFFFFF", "#132257"),
            ("Aston Villa", 85, "#670E36", "#95BFE5"), ("Manchester United", 85, "#DA291C", "#FBE122"),
            ("Brighton", 84, "#0057B8", "#FFFFFF"), ("Crystal Palace", 83, "#1B458F", "#C4122E"),
            ("Nottingham Forest", 83, "#DD0000", "#FFFFFF"), ("Bournemouth", 82, "#DA291C", "#000000"),
            ("Brentford", 82, "#E30613", "#FFFFFF"), ("Fulham", 82, "#FFFFFF", "#000000"),
            ("Everton", 81, "#003399", "#FFFFFF"), ("West Ham United", 81, "#7A263A", "#1BB1E7"),
            ("Wolverhampton", 80, "#FDB913", "#231F20"), ("Leeds United", 80, "#FFFFFF", "#1D428A"),
            ("Sunderland", 80, "#EB172B", "#FFFFFF"), ("Burnley", 78, "#6C1D45", "#99D6EA"),
        ),
        "alt_lig": (
            ("Leicester City", 78, "#003090", "#FDBE11"), ("Southampton", 77, "#D71920", "#FFFFFF"),
            ("Ipswich Town", 77, "#0044A9", "#FFFFFF"), ("Sheffield United", 76, "#EE2737", "#000000"),
            ("Middlesbrough", 75, "#E11B22", "#FFFFFF"), ("Coventry City", 75, "#6CABDD", "#FFFFFF"),
            ("West Bromwich", 74, "#122F67", "#FFFFFF"), ("Norwich City", 74, "#FFF200", "#00A650"),
            ("Watford", 73, "#FBEE23", "#ED2127"), ("Hull City", 72, "#F5A12D", "#000000"),
        ),
    },
    "ESP": {
        "ad": "La Liga", "ulke": "İspanya", "havuz": "es", "yabanci_orani": 0.38, "dusme": 3,
        "avrupa": {"SL": (1, 4), "AL": (5, 6), "KL": (7, 7)},
        "takimlar": (
            ("Real Madrid", 91, "#FFFFFF", "#FEBE10"), ("Barcelona", 90, "#A50044", "#004D98"),
            ("Atlético Madrid", 87, "#CB3524", "#272E61"), ("Athletic Club", 84, "#EE2523", "#FFFFFF"),
            ("Villarreal", 84, "#FFE667", "#005187"), ("Real Betis", 83, "#00954C", "#FFFFFF"),
            ("Real Sociedad", 82, "#0067B1", "#FFFFFF"), ("Girona", 80, "#CD2534", "#FFFFFF"),
            ("Sevilla", 80, "#FFFFFF", "#D81920"), ("Valencia", 80, "#FFFFFF", "#EE3524"),
            ("Celta Vigo", 80, "#8AC3EE", "#E5254E"), ("Osasuna", 79, "#D91A21", "#0A346F"),
            ("Rayo Vallecano", 79, "#FFFFFF", "#E53027"), ("Mallorca", 78, "#E20613", "#000000"),
            ("Getafe", 78, "#005999", "#FFFFFF"), ("Espanyol", 78, "#007FC8", "#FFFFFF"),
            ("Alavés", 78, "#0761AF", "#FFFFFF"), ("Levante", 76, "#B4053F", "#004F98"),
            ("Elche", 76, "#FFFFFF", "#05642C"), ("Real Oviedo", 75, "#0059A8", "#FFFFFF"),
        ),
        "alt_lig": (
            ("Las Palmas", 75, "#FFE400", "#0055A4"), ("Valladolid", 74, "#921B88", "#FFFFFF"),
            ("Leganés", 74, "#0062A8", "#FFFFFF"), ("Almería", 74, "#EE1C25", "#FFFFFF"),
            ("Granada", 73, "#C8102E", "#FFFFFF"), ("Cádiz", 72, "#FFE500", "#0045A7"),
            ("Eibar", 72, "#A6192E", "#003DA5"), ("Sporting Gijón", 71, "#E30613", "#FFFFFF"),
            ("Real Zaragoza", 71, "#FFFFFF", "#0055A4"), ("Deportivo La Coruña", 71, "#0055A4", "#FFFFFF"),
        ),
    },
    "ITA": {
        "ad": "Serie A", "ulke": "İtalya", "havuz": "it", "yabanci_orani": 0.58, "dusme": 3,
        "avrupa": {"SL": (1, 4), "AL": (5, 6), "KL": (7, 7)},
        "takimlar": (
            ("Inter", 88, "#0068A8", "#000000"), ("Napoli", 86, "#12A0D7", "#FFFFFF"),
            ("Juventus", 86, "#000000", "#FFFFFF"), ("Milan", 86, "#FB090B", "#000000"),
            ("Atalanta", 85, "#1E71B8", "#000000"), ("Roma", 84, "#8E1F2F", "#F0BC42"),
            ("Lazio", 83, "#87D8F7", "#FFFFFF"), ("Bologna", 83, "#1A2F48", "#A21C26"),
            ("Como", 82, "#1C3F94", "#FFFFFF"), ("Fiorentina", 82, "#482E92", "#FFFFFF"),
            ("Torino", 79, "#8A1E03", "#FFFFFF"), ("Udinese", 79, "#000000", "#FFFFFF"),
            ("Genoa", 78, "#A41D21", "#002F6C"), ("Sassuolo", 77, "#00A752", "#000000"),
            ("Cagliari", 77, "#A6192E", "#002350"), ("Parma", 77, "#FFDD00", "#1B3C8C"),
            ("Lecce", 76, "#FFED00", "#E2001A"), ("Hellas Verona", 76, "#FFE600", "#003C80"),
            ("Cremonese", 75, "#ED1C24", "#A0A0A0"), ("Pisa", 75, "#000000", "#0050A0"),
        ),
        "alt_lig": (
            ("Empoli", 75, "#005AA7", "#FFFFFF"), ("Monza", 75, "#E30613", "#FFFFFF"),
            ("Venezia", 74, "#000000", "#F37021"), ("Palermo", 74, "#F5B6CD", "#000000"),
            ("Sampdoria", 73, "#1B5497", "#FFFFFF"), ("Bari", 72, "#E30613", "#FFFFFF"),
            ("Spezia", 72, "#FFFFFF", "#000000"), ("Frosinone", 72, "#FFE300", "#0055A4"),
        ),
    },
    "GER": {
        "ad": "Bundesliga", "ulke": "Almanya", "havuz": "de", "yabanci_orani": 0.52, "dusme": 3,
        "avrupa": {"SL": (1, 4), "AL": (5, 6), "KL": (7, 7)},
        "takimlar": (
            ("Bayern München", 90, "#DC052D", "#0066B2"), ("Bayer Leverkusen", 86, "#E32221", "#000000"),
            ("Borussia Dortmund", 86, "#FDE100", "#000000"), ("RB Leipzig", 85, "#DD0741", "#FFFFFF"),
            ("Eintracht Frankfurt", 83, "#E1000F", "#000000"), ("Stuttgart", 83, "#FFFFFF", "#E32219"),
            ("Freiburg", 81, "#E2001A", "#000000"), ("Wolfsburg", 80, "#65B32E", "#FFFFFF"),
            ("Mönchengladbach", 80, "#FFFFFF", "#1A9F3B"), ("Hoffenheim", 80, "#1C63B7", "#FFFFFF"),
            ("Mainz 05", 80, "#C3141E", "#FFFFFF"), ("Union Berlin", 79, "#EB1923", "#FFFFFF"),
            ("Werder Bremen", 79, "#1D9053", "#FFFFFF"), ("Augsburg", 78, "#BA3733", "#46714D"),
            ("1. FC Köln", 77, "#FFFFFF", "#ED1C24"), ("Hamburger SV", 77, "#FFFFFF", "#0A3F86"),
            ("St. Pauli", 76, "#624839", "#FFFFFF"), ("Heidenheim", 76, "#E2001A", "#003B79"),
        ),
        "alt_lig": (
            ("Holstein Kiel", 75, "#003C8F", "#FFFFFF"), ("Bochum", 75, "#005CA9", "#FFFFFF"),
            ("Schalke 04", 75, "#004D9D", "#FFFFFF"), ("Hertha BSC", 74, "#005CA9", "#FFFFFF"),
            ("Darmstadt", 73, "#004E9E", "#FFFFFF"), ("Fortuna Düsseldorf", 73, "#E30613", "#FFFFFF"),
            ("Hannover 96", 73, "#C8102E", "#FFFFFF"), ("Kaiserslautern", 72, "#E2001A", "#FFFFFF"),
            ("Nürnberg", 72, "#9B1B30", "#000000"), ("Karlsruhe", 71, "#00519E", "#FFFFFF"),
        ),
    },
    "FRA": {
        "ad": "Ligue 1", "ulke": "Fransa", "havuz": "fr", "yabanci_orani": 0.45, "dusme": 3,
        "avrupa": {"SL": (1, 3), "AL": (4, 5), "KL": (6, 6)},
        "takimlar": (
            ("Paris Saint-Germain", 90, "#004170", "#DA291C"), ("Marseille", 84, "#FFFFFF", "#2FAEE0"),
            ("Monaco", 83, "#E51B22", "#FFFFFF"), ("Lille", 82, "#E01E13", "#20325F"),
            ("Lyon", 82, "#FFFFFF", "#DA0812"), ("Nice", 80, "#C8102E", "#000000"),
            ("Lens", 80, "#FFD100", "#E30613"), ("Rennes", 80, "#E13327", "#000000"),
            ("Strasbourg", 80, "#009FE3", "#FFFFFF"), ("Brest", 78, "#E30613", "#FFFFFF"),
            ("Toulouse", 78, "#3C1A5B", "#FFFFFF"), ("Nantes", 76, "#FDE100", "#00843D"),
            ("Auxerre", 75, "#FFFFFF", "#0055A4"), ("Paris FC", 75, "#0F2A4C", "#FFFFFF"),
            ("Angers", 74, "#000000", "#FFFFFF"), ("Le Havre", 74, "#0095D9", "#1B2A4A"),
            ("Lorient", 74, "#F58113", "#000000"), ("Metz", 73, "#8B1538", "#FFFFFF"),
        ),
        "alt_lig": (
            ("Montpellier", 73, "#0066B3", "#F37021"), ("Saint-Étienne", 73, "#009639", "#FFFFFF"),
            ("Reims", 73, "#E2001A", "#FFFFFF"), ("Troyes", 71, "#0055A4", "#FFFFFF"),
            ("Guingamp", 70, "#E30613", "#000000"), ("Caen", 70, "#0055A4", "#E30613"),
            ("Bastia", 69, "#0055A4", "#FFFFFF"), ("Bordeaux", 69, "#1B2A4A", "#FFFFFF"),
        ),
    },
    "POR": {
        "ad": "Liga Portugal", "ulke": "Portekiz", "havuz": "pt", "yabanci_orani": 0.55, "dusme": 2,
        "avrupa": {"SL": (1, 2), "AL": (3, 3), "KL": (4, 4)},
        "takimlar": (
            ("Benfica", 84, "#E83030", "#FFFFFF"), ("Sporting CP", 84, "#008057", "#FFFFFF"),
            ("Porto", 83, "#00428C", "#FFFFFF"), ("Braga", 79, "#E30613", "#FFFFFF"),
            ("Vitória Guimarães", 76, "#FFFFFF", "#000000"), ("Famalicão", 74, "#0055A4", "#FFFFFF"),
            ("Santa Clara", 73, "#E30613", "#FFFFFF"), ("Gil Vicente", 73, "#E30613", "#0055A4"),
            ("Estoril", 73, "#FFED00", "#0055A4"), ("Moreirense", 72, "#00843D", "#FFFFFF"),
            ("Rio Ave", 72, "#00843D", "#FFFFFF"), ("Casa Pia", 72, "#000000", "#FFFFFF"),
            ("Arouca", 72, "#FFED00", "#0055A4"), ("Nacional", 71, "#000000", "#FFFFFF"),
            ("Estrela Amadora", 70, "#E30613", "#00843D"), ("Alverca", 70, "#E30613", "#FFFFFF"),
            ("Tondela", 69, "#FFE600", "#00843D"), ("AVS", 69, "#E30613", "#FFFFFF"),
        ),
        "alt_lig": (
            ("Boavista", 69, "#000000", "#FFFFFF"), ("Farense", 68, "#000000", "#FFFFFF"),
            ("Vizela", 67, "#0055A4", "#FFFFFF"), ("Chaves", 67, "#0055A4", "#E30613"),
            ("Portimonense", 66, "#000000", "#FFFFFF"), ("Marítimo", 66, "#E30613", "#00843D"),
            ("Académico Viseu", 65, "#000000", "#FFFFFF"),
        ),
    },
    "NED": {
        "ad": "Eredivisie", "ulke": "Hollanda", "havuz": "nl", "yabanci_orani": 0.45, "dusme": 2,
        "avrupa": {"SL": (1, 2), "AL": (3, 3), "KL": (4, 4)},
        "takimlar": (
            ("PSV", 82, "#ED1C24", "#FFFFFF"), ("Feyenoord", 81, "#E00000", "#FFFFFF"),
            ("Ajax", 80, "#FFFFFF", "#D2122E"), ("AZ", 79, "#E30613", "#FFFFFF"),
            ("Twente", 77, "#E30613", "#FFFFFF"), ("Utrecht", 76, "#E30613", "#FFFFFF"),
            ("NEC", 75, "#E30613", "#00843D"), ("Go Ahead Eagles", 74, "#E30613", "#FFDE00"),
            ("Heerenveen", 73, "#0055A4", "#FFFFFF"), ("Sparta Rotterdam", 72, "#E30613", "#FFFFFF"),
            ("Groningen", 72, "#00843D", "#FFFFFF"), ("Fortuna Sittard", 72, "#FFE600", "#00843D"),
            ("PEC Zwolle", 71, "#0055A4", "#FFFFFF"), ("NAC Breda", 71, "#FFE600", "#000000"),
            ("Heracles", 70, "#000000", "#FFFFFF"), ("Excelsior", 70, "#E30613", "#000000"),
            ("Telstar", 69, "#FFFFFF", "#E30613"), ("Volendam", 69, "#F58113", "#FFFFFF"),
        ),
        "alt_lig": (
            ("Willem II", 69, "#E30613", "#0055A4"), ("RKC Waalwijk", 68, "#FFE600", "#0055A4"),
            ("Almere City", 68, "#E30613", "#000000"), ("Vitesse", 68, "#FFE600", "#000000"),
            ("De Graafschap", 67, "#0055A4", "#FFFFFF"), ("Roda JC", 67, "#FFE600", "#000000"),
            ("Cambuur", 66, "#FFE600", "#0055A4"), ("ADO Den Haag", 66, "#00843D", "#FFE600"),
        ),
    },
}

# Oynatılan liglerin dışındaki Avrupa kulüpleri. Lig maçı oynamazlar; Avrupa
# kupalarındaki boş yerleri güçlerine göre (biraz da şansa göre) doldururlar.
# (ad, ülke, isim havuzu, güç, ana renk, ikinci renk)
DIGER_KULUPLER = (
    ("Club Brugge", "Belçika", "nl", 80, "#0055A4", "#000000"),
    ("Celtic", "İskoçya", "en", 79, "#018749", "#FFFFFF"),
    ("Olympiacos", "Yunanistan", "yunan", 79, "#E30613", "#FFFFFF"),
    ("RB Salzburg", "Avusturya", "de", 78, "#FFFFFF", "#E30613"),
    ("Şahtar Donetsk", "Ukrayna", "slav", 78, "#F58113", "#000000"),
    ("Union SG", "Belçika", "fr", 77, "#FFE600", "#0055A4"),
    ("Rangers", "İskoçya", "en", 77, "#0055A4", "#FFFFFF"),
    ("PAOK", "Yunanistan", "yunan", 77, "#000000", "#FFFFFF"),
    ("Slavia Prag", "Çekya", "slav", 77, "#E30613", "#FFFFFF"),
    ("Dinamo Zagreb", "Hırvatistan", "balkan", 77, "#0055A4", "#FFFFFF"),
    ("Kızılyıldız", "Sırbistan", "balkan", 77, "#E30613", "#FFFFFF"),
    ("Kopenhag", "Danimarka", "nordik", 76, "#FFFFFF", "#0055A4"),
    ("Young Boys", "İsviçre", "de", 76, "#FFE600", "#000000"),
    ("Sparta Prag", "Çekya", "slav", 76, "#8B1538", "#FFFFFF"),
    ("Anderlecht", "Belçika", "fr", 76, "#4B2D84", "#FFFFFF"),
    ("Genk", "Belçika", "nl", 76, "#0055A4", "#FFFFFF"),
    ("Bodø/Glimt", "Norveç", "nordik", 76, "#FFE600", "#000000"),
    ("AEK Atina", "Yunanistan", "yunan", 76, "#FFE600", "#000000"),
    ("Panathinaikos", "Yunanistan", "yunan", 76, "#00843D", "#FFFFFF"),
    ("Midtjylland", "Danimarka", "nordik", 75, "#000000", "#E30613"),
    ("Dinamo Kiev", "Ukrayna", "slav", 75, "#FFFFFF", "#0055A4"),
    ("Gent", "Belçika", "nl", 75, "#0055A4", "#FFFFFF"),
    ("Sturm Graz", "Avusturya", "de", 75, "#000000", "#FFFFFF"),
    ("Basel", "İsviçre", "de", 75, "#E30613", "#0055A4"),
    ("Antwerp", "Belçika", "nl", 74, "#E30613", "#FFFFFF"),
    ("Ferencváros", "Macaristan", "slav", 74, "#00843D", "#FFFFFF"),
    ("Qarabağ", "Azerbaycan", "tr", 74, "#000000", "#FFFFFF"),
    ("Viktoria Plzen", "Çekya", "slav", 74, "#E30613", "#0055A4"),
    ("Partizan", "Sırbistan", "balkan", 74, "#000000", "#FFFFFF"),
    ("Legia Varşova", "Polonya", "slav", 74, "#00843D", "#FFFFFF"),
    ("Lech Poznan", "Polonya", "slav", 73, "#0055A4", "#FFFFFF"),
    ("Maccabi Tel Aviv", "İsrail", "ibrani", 73, "#FFE600", "#0055A4"),
    ("Ludogorets", "Bulgaristan", "balkan", 73, "#00843D", "#FFFFFF"),
    ("Malmö", "İsveç", "nordik", 73, "#6CABDD", "#FFFFFF"),
    ("Brøndby", "Danimarka", "nordik", 72, "#FFE600", "#0055A4"),
    ("Rapid Wien", "Avusturya", "de", 72, "#00843D", "#FFFFFF"),
    ("LASK", "Avusturya", "de", 72, "#000000", "#FFFFFF"),
    ("Servette", "İsviçre", "fr", 72, "#8B1538", "#FFFFFF"),
    ("Lugano", "İsviçre", "it", 72, "#000000", "#FFFFFF"),
    ("Hajduk Split", "Hırvatistan", "balkan", 72, "#FFFFFF", "#0055A4"),
    ("Molde", "Norveç", "nordik", 72, "#0055A4", "#FFFFFF"),
    ("Raków", "Polonya", "slav", 72, "#E30613", "#0055A4"),
    ("FCSB", "Romanya", "balkan", 71, "#E30613", "#0055A4"),
    ("Rijeka", "Hırvatistan", "balkan", 71, "#FFFFFF", "#0055A4"),
    ("Djurgården", "İsveç", "nordik", 71, "#0055A4", "#E30613"),
    ("Pafos", "Kıbrıs", "yunan", 71, "#0055A4", "#FFFFFF"),
    ("Häcken", "İsveç", "nordik", 70, "#FFE600", "#000000"),
    ("CFR Cluj", "Romanya", "balkan", 70, "#8B1538", "#FFFFFF"),
    ("Maccabi Haifa", "İsrail", "ibrani", 70, "#00843D", "#FFFFFF"),
    ("Hearts", "İskoçya", "en", 70, "#8B1538", "#FFFFFF"),
    ("Jagiellonia", "Polonya", "slav", 70, "#FFE600", "#E30613"),
    ("APOEL", "Kıbrıs", "yunan", 69, "#FFE600", "#0055A4"),
    ("Omonia", "Kıbrıs", "yunan", 69, "#00843D", "#FFFFFF"),
    ("Celje", "Slovenya", "balkan", 69, "#FFE600", "#0055A4"),
    ("Slovan Bratislava", "Slovakya", "slav", 69, "#6CABDD", "#FFFFFF"),
    ("Rosenborg", "Norveç", "nordik", 69, "#FFFFFF", "#000000"),
    ("Aberdeen", "İskoçya", "en", 68, "#E30613", "#FFFFFF"),
    ("Mlada Boleslav", "Çekya", "slav", 68, "#0055A4", "#FFFFFF"),
    ("Olimpija Ljubljana", "Slovenya", "balkan", 67, "#00843D", "#FFFFFF"),
    ("Shamrock Rovers", "İrlanda", "en", 66, "#00843D", "#FFFFFF"),
    ("Zrinjski Mostar", "Bosna-Hersek", "balkan", 66, "#E30613", "#FFFFFF"),
    ("Sheriff Tiraspol", "Moldova", "slav", 66, "#FFE600", "#000000"),
    ("Kairat", "Kazakistan", "slav", 65, "#FFE600", "#000000"),
    ("Breidablik", "İzlanda", "nordik", 63, "#00843D", "#FFFFFF"),
    ("KuPS", "Finlandiya", "nordik", 63, "#FFE600", "#000000"),
)

# Ligin kısa adı ekranda yer kazanmak için
LIG_KISA_ADLARI = {"TR": "Süper Lig", "ENG": "Premier L.", "ESP": "La Liga", "ITA": "Serie A",
                   "GER": "Bundesliga", "FRA": "Ligue 1", "POR": "Liga Portugal", "NED": "Eredivisie"}
