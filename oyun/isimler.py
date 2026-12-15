# =============================================================================
# oyun/isimler.py
# Kadrosu otomatik üretilen kulüplerin oyuncu ve hoca isimleri.
# Her ülke grubu için bir ad listesi, bir soyad listesi ve oyuncuya verilecek
# uyruklar var. İsimler rastgele birleştirildiği için hepsi uydurmadır; gerçek
# ünlü bir futbolcuyla birebir aynı isim çıkmasın diye YASAKLI_ISIMLER kümesi
# kullanılıyor.
# =============================================================================

import random

HAVUZLAR = {
    "tr": {
        "adlar": ("Ahmet", "Mehmet", "Mustafa", "Ali", "Hüseyin", "Hasan", "İbrahim", "Emre", "Burak", "Murat",
                  "Yusuf", "Ömer", "Kerem", "Arda", "Berk", "Can", "Cem", "Deniz", "Efe", "Eren",
                  "Furkan", "Gökhan", "Hakan", "İsmail", "Kaan", "Kadir", "Mert", "Oğuz", "Onur", "Orhan",
                  "Ozan", "Selim", "Serkan", "Sinan", "Tolga", "Tuna", "Uğur", "Umut", "Volkan", "Yasin",
                  "Yiğit", "Batuhan", "Enes", "Emirhan", "Barış", "Alperen", "Doğukan", "Halil", "Recep", "Taha"),
        "soyadlar": ("Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Yıldırım", "Öztürk", "Aydın", "Özdemir",
                     "Arslan", "Doğan", "Kılıç", "Aslan", "Çetin", "Kara", "Koç", "Kurt", "Özkan", "Şimşek",
                     "Polat", "Erdoğan", "Güneş", "Aksoy", "Bulut", "Keskin", "Ünal", "Tekin", "Bozkurt", "Karaca",
                     "Uysal", "Taş", "Coşkun", "Duman", "Akın", "Sarı", "Erdem", "Turan", "Güler", "Avcı",
                     "Akbulut", "Korkmaz", "Tunç", "Kaplan", "Özer", "Işık", "Altun", "Ateş", "Bayram", "Yavuz"),
        "ulkeler": ("Türkiye",),
    },
    "en": {
        "adlar": ("Harry", "Jack", "James", "Oliver", "George", "Charlie", "Thomas", "Daniel", "Lewis", "Ben",
                  "Kyle", "Jordan", "Mason", "Callum", "Ryan", "Luke", "Aaron", "Tyler", "Josh", "Sam",
                  "Liam", "Jamie", "Nathan", "Ollie", "Morgan", "Alfie", "Archie", "Freddie", "Harvey", "Joe"),
        "soyadlar": ("Smith", "Johnson", "Walker", "Taylor", "Brown", "Wilson", "Davies", "Evans", "Roberts", "Wright",
                     "Robinson", "Thompson", "White", "Hughes", "Edwards", "Green", "Hall", "Wood", "Harris", "Clarke",
                     "Jackson", "Turner", "Hill", "Moore", "Cooper", "Ward", "Morris", "King", "Baker", "Barnes",
                     "Mitchell", "Bennett", "Foster", "Lloyd", "Marshall", "Ellis", "Pearson", "Holmes", "Webb", "Rowe"),
        "ulkeler": ("İngiltere", "İngiltere", "İngiltere", "İskoçya", "Galler", "İrlanda"),
    },
    "es": {
        "adlar": ("Sergio", "Álvaro", "Pablo", "Pedro", "Dani", "Marcos", "Rodrigo", "Mikel", "Iker", "Unai",
                  "Raúl", "Javier", "Carlos", "Diego", "Alejandro", "Adrián", "Hugo", "Gonzalo", "Jorge", "Nico",
                  "Ander", "Óscar", "Íñigo", "Borja", "Víctor", "Rubén", "Fran", "Aitor", "Joan", "Martín"),
        "soyadlar": ("García", "Fernández", "González", "Rodríguez", "López", "Martínez", "Sánchez", "Pérez", "Gómez",
                     "Martín", "Jiménez", "Ruiz", "Hernández", "Díaz", "Moreno", "Muñoz", "Álvarez", "Romero",
                     "Navarro", "Torres", "Domínguez", "Vázquez", "Gil", "Serrano", "Molina", "Ortega", "Delgado",
                     "Castro", "Morales", "Iglesias", "Herrera", "Garrido", "Prieto", "Cano", "Lozano", "Calvo"),
        "ulkeler": ("İspanya",),
    },
    "it": {
        "adlar": ("Lorenzo", "Federico", "Alessandro", "Nicolò", "Matteo", "Davide", "Giacomo", "Andrea", "Marco",
                  "Francesco", "Gianluca", "Riccardo", "Simone", "Stefano", "Giovanni", "Luca", "Manuel", "Mattia",
                  "Giorgio", "Leonardo", "Daniele", "Tommaso", "Pietro", "Emanuele", "Filippo", "Gabriele",
                  "Samuele", "Michele", "Alessio", "Cristian"),
        "soyadlar": ("Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino",
                     "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Mancini", "Costa", "Giordano", "Rizzo",
                     "Lombardi", "Moretti", "Barbieri", "Fontana", "Santoro", "Mariani", "Rinaldi", "Caruso",
                     "Ferraro", "Galli", "Martini", "Leone", "Longo", "Gentile", "Vitale", "Serra", "Coppola"),
        "ulkeler": ("İtalya",),
    },
    "de": {
        "adlar": ("Lukas", "Leon", "Jonas", "Felix", "Maximilian", "Niklas", "Tim", "Jan", "Florian", "Julian",
                  "Kevin", "Marco", "Tobias", "Moritz", "Paul", "Fabian", "Philipp", "David", "Benjamin", "Dennis",
                  "Sebastian", "Robin", "Nico", "Lennart", "Jannik", "Luca", "Malte", "Erik", "Timo", "Kai"),
        "soyadlar": ("Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Schulz",
                     "Hoffmann", "Koch", "Richter", "Klein", "Wolf", "Schröder", "Neumann", "Schwarz", "Zimmermann",
                     "Braun", "Krüger", "Hofmann", "Hartmann", "Lange", "Werner", "Krause", "Lehmann", "Köhler",
                     "Maier", "Herrmann", "König", "Walter", "Peters", "Möller", "Vogel", "Jung"),
        "ulkeler": ("Almanya", "Almanya", "Almanya", "Avusturya", "İsviçre"),
    },
    "fr": {
        "adlar": ("Lucas", "Hugo", "Théo", "Nathan", "Mathis", "Enzo", "Louis", "Raphaël", "Antoine", "Adrien",
                  "Benjamin", "Jules", "Maxime", "Clément", "Florian", "Alexandre", "Romain", "Thomas", "Pierre",
                  "Bastien", "Quentin", "Valentin", "Baptiste", "Matteo", "Rayan", "Yanis", "Ibrahima", "Moussa",
                  "Mamadou", "Killian"),
        "soyadlar": ("Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit", "Durand", "Leroy",
                     "Moreau", "Simon", "Laurent", "Lefebvre", "Michel", "Garcia", "David", "Bertrand", "Roux",
                     "Vincent", "Fournier", "Morel", "Girard", "André", "Mercier", "Lambert", "Bonnet", "François",
                     "Legrand", "Fontaine", "Rousseau", "Blanc", "Guerin", "Henry", "Perrin", "Morin"),
        "ulkeler": ("Fransa", "Fransa", "Fransa", "Belçika", "İsviçre"),
    },
    "nl": {
        "adlar": ("Daan", "Sem", "Lucas", "Milan", "Levi", "Luuk", "Bram", "Jesse", "Thijs", "Stijn",
                  "Teun", "Ruben", "Joey", "Kenneth", "Wout", "Davy", "Joël", "Noa", "Jens", "Rick",
                  "Sven", "Tim", "Koen", "Lars", "Niels", "Bart", "Gijs", "Jasper", "Mats", "Thomas"),
        "soyadlar": ("Jansen", "de Vries", "van den Berg", "Bakker", "Janssen", "Visser", "Smit", "Meijer",
                     "de Boer", "Mulder", "de Groot", "Bos", "Vos", "Peters", "Hendriks", "van Leeuwen", "Dekker",
                     "Brouwer", "de Wit", "Dijkstra", "Smits", "de Graaf", "van der Meer", "van der Linden", "Kok",
                     "Jacobs", "de Haan", "Vermeulen", "van den Heuvel", "van der Veen", "van den Bosch",
                     "Willems", "Kuipers", "Timmermans", "Peeters", "Maes"),
        "ulkeler": ("Hollanda", "Hollanda", "Hollanda", "Belçika"),
    },
    "pt": {
        "adlar": ("João", "Diogo", "Rúben", "Bernardo", "Pedro", "Gonçalo", "Rafael", "Tiago", "André", "Nuno",
                  "Francisco", "Miguel", "Ricardo", "Fábio", "Bruno", "Hugo", "Rodrigo", "Tomás", "Duarte",
                  "Martim", "Afonso", "Gustavo", "Henrique", "Samuel", "Renato", "Nélson", "Sérgio", "Luís",
                  "Vasco", "Rui"),
        "soyadlar": ("Silva", "Santos", "Ferreira", "Pereira", "Oliveira", "Costa", "Rodrigues", "Martins", "Sousa",
                     "Fernandes", "Gonçalves", "Gomes", "Lopes", "Marques", "Alves", "Almeida", "Ribeiro", "Pinto",
                     "Carvalho", "Teixeira", "Moreira", "Correia", "Mendes", "Nunes", "Soares", "Vieira",
                     "Monteiro", "Cardoso", "Rocha", "Neves", "Coelho", "Cruz", "Cunha", "Pires", "Antunes"),
        "ulkeler": ("Portekiz",),
    },
    "br": {
        "adlar": ("Gabriel", "Lucas", "Matheus", "Vinícius", "Bruno", "Thiago", "Felipe", "Igor", "Gustavo",
                  "Rafael", "Danilo", "Éder", "Wesley", "Murilo", "Douglas", "Caio", "Renan", "Luiz", "Paulo",
                  "André", "Arthur", "Gerson", "Fabrício", "Léo", "Kaio", "Breno", "Yuri", "Marcos", "Pedro",
                  "Everton"),
        "soyadlar": ("Silva", "Santos", "Souza", "Oliveira", "Pereira", "Lima", "Carvalho", "Ferreira", "Rodrigues",
                     "Almeida", "Costa", "Gomes", "Martins", "Araújo", "Barbosa", "Ribeiro", "Rocha", "Dias",
                     "Nascimento", "Moura", "Cardoso", "Teixeira", "Correia", "Batista", "Freitas", "Nunes",
                     "Mendes", "Vieira", "Monteiro", "Andrade", "Campos", "Pinheiro", "Moraes", "Castro", "Fonseca"),
        "ulkeler": ("Brezilya",),
    },
    "latin": {
        "adlar": ("Enzo", "Julián", "Nicolás", "Facundo", "Agustín", "Santiago", "Matías", "Joaquín", "Franco",
                  "Tomás", "Valentín", "Thiago", "Exequiel", "Gonzalo", "Leandro", "Rodrigo", "Germán",
                  "Ezequiel", "Maximiliano", "Luciano", "Mauricio", "Federico", "Juan", "Camilo", "Andrés",
                  "Sebastián", "Felipe", "Jhon", "Brian", "Kevin"),
        "soyadlar": ("González", "Rodríguez", "Fernández", "López", "Martínez", "Pérez", "Gómez", "Sosa",
                     "Romero", "Acosta", "Benítez", "Medina", "Herrera", "Suárez", "Aguirre", "Giménez",
                     "Molina", "Ríos", "Cabrera", "Paredes", "Vega", "Ojeda", "Correa", "Castillo", "Rojas",
                     "Mosquera", "Cuesta", "Arias", "Valencia", "Zapata", "Quintero", "Pizarro", "Ramírez"),
        "ulkeler": ("Arjantin", "Arjantin", "Uruguay", "Kolombiya", "Şili", "Ekvador", "Paraguay"),
    },
    "afrika": {
        "adlar": ("Mohamed", "Ibrahim", "Moussa", "Abdoulaye", "Seydou", "Ousmane", "Amadou", "Cheikh",
                  "Ismaïla", "Yves", "Serge", "Wilfried", "Franck", "Victor", "Samuel", "Emmanuel", "Kelechi",
                  "Chidera", "Kwame", "Kofi", "Youssef", "Hakim", "Nayef", "Bilal", "Karim", "Ayoub", "Hamza",
                  "Christian", "Didier", "Joseph"),
        "soyadlar": ("Diallo", "Traoré", "Koné", "Coulibaly", "Camara", "Touré", "Keita", "Sangaré", "Cissé",
                     "Sow", "Ndiaye", "Diop", "Sarr", "Fofana", "Bamba", "Kouassi", "Kouamé", "Konaté",
                     "Doumbia", "Mensah", "Owusu", "Boateng", "Asante", "Osei", "Adeyemi", "Okafor", "Eze",
                     "Okonkwo", "Nwosu", "Balogun", "Adebayo", "Ndlovu", "El Amrani", "Benali", "Haddad"),
        "ulkeler": ("Senegal", "Fildişi Sahili", "Mali", "Gana", "Nijerya", "Kamerun", "Fas", "Cezayir",
                    "Gine", "Burkina Faso"),
    },
    "nordik": {
        "adlar": ("Erik", "Magnus", "Oscar", "Emil", "Viktor", "Jonas", "Mathias", "Andreas", "Kristoffer",
                  "Sander", "Henrik", "Rasmus", "Mikkel", "Anders", "Lars", "Jesper", "Martin", "Ole",
                  "Sebastian", "Fredrik", "Johan", "Gustav", "Albin", "Hugo", "Tobias", "Mads", "Frederik",
                  "Joakim", "Elias", "Noah"),
        "soyadlar": ("Hansen", "Johansen", "Olsen", "Larsen", "Andersen", "Pedersen", "Nilsen", "Kristiansen",
                     "Jensen", "Karlsson", "Nilsson", "Eriksson", "Larsson", "Andersson", "Johansson",
                     "Persson", "Svensson", "Gustafsson", "Lindqvist", "Berg", "Lund", "Dahl", "Holm", "Strand",
                     "Haugen", "Bakken", "Nygaard", "Christensen", "Mortensen", "Sørensen", "Rasmussen",
                     "Poulsen", "Madsen", "Virtanen", "Korhonen"),
        "ulkeler": ("Danimarka", "Norveç", "İsveç", "Finlandiya", "İzlanda"),
    },
    "slav": {
        "adlar": ("Jakub", "Tomáš", "Michał", "Piotr", "Kamil", "Mateusz", "Krzysztof", "Łukasz", "Bartosz",
                  "Adam", "Ondřej", "Lukáš", "Patrik", "Václav", "Martin", "Dominik", "Oleksandr", "Andriy",
                  "Mykola", "Vitaliy", "Artem", "Dmytro", "Serhiy", "Roman", "Pavel", "Ivan", "Marek", "Filip",
                  "Daniel", "Szymon"),
        "soyadlar": ("Nowak", "Kowalski", "Wiśniewski", "Wójcik", "Kowalczyk", "Woźniak", "Dąbrowski",
                     "Kozłowski", "Jankowski", "Mazur", "Krawczyk", "Novák", "Svoboda", "Novotný", "Dvořák",
                     "Černý", "Procházka", "Kučera", "Veselý", "Horák", "Němec", "Kovalenko", "Bondarenko",
                     "Tkachenko", "Kravchenko", "Melnyk", "Petrenko", "Boyko", "Moroz", "Lysenko", "Sokolov",
                     "Popov", "Volkov", "Szabó", "Nagy"),
        "ulkeler": ("Polonya", "Çekya", "Ukrayna", "Slovakya", "Macaristan"),
    },
    "balkan": {
        "adlar": ("Luka", "Marko", "Nikola", "Stefan", "Milan", "Ivan", "Josip", "Mateo", "Ante", "Dejan",
                  "Dušan", "Filip", "Lazar", "Nemanja", "Aleksandar", "Uroš", "Mario", "Andrej", "Bojan",
                  "Darko", "Goran", "Petar", "Mihai", "Andrei", "Alexandru", "Răzvan", "Ionuț", "Georgi",
                  "Dimitar", "Kristian"),
        "soyadlar": ("Jovanović", "Petrović", "Nikolić", "Marković", "Đorđević", "Stojanović", "Ilić",
                     "Stanković", "Pavlović", "Milošević", "Horvat", "Kovačević", "Babić", "Marić", "Jurić",
                     "Knežević", "Vuković", "Perić", "Popescu", "Ionescu", "Dumitru", "Stan", "Radu", "Georgiev",
                     "Dimitrov", "Todorov", "Petkov", "Begović", "Hadžić", "Mehmedović", "Kovač", "Lukić"),
        "ulkeler": ("Sırbistan", "Hırvatistan", "Bosna-Hersek", "Slovenya", "Romanya", "Bulgaristan"),
    },
    "yunan": {
        "adlar": ("Giorgos", "Kostas", "Dimitris", "Nikos", "Vasilis", "Christos", "Panagiotis", "Andreas",
                  "Ioannis", "Thanasis", "Stelios", "Lefteris", "Manolis", "Alexandros", "Sotiris", "Fotis",
                  "Petros", "Michalis", "Anastasios", "Konstantinos"),
        "soyadlar": ("Papadopoulos", "Pappas", "Georgiou", "Oikonomou", "Nikolaidis", "Dimitriou",
                     "Konstantinidis", "Vlachos", "Ioannou", "Makris", "Athanasiou", "Christodoulou",
                     "Karagiannis", "Alexiou", "Antoniou", "Panagiotou", "Stavrou", "Kyriakou", "Lambrou",
                     "Michailidis"),
        "ulkeler": ("Yunanistan", "Yunanistan", "Kıbrıs"),
    },
    "ibrani": {
        "adlar": ("Omer", "Eran", "Dor", "Liel", "Gavriel", "Yonatan", "Itay", "Shon", "Tomer", "Eli",
                  "Roy", "Ido", "Nir", "Amit", "Ofir"),
        "soyadlar": ("Cohen", "Levi", "Mizrahi", "Peretz", "Biton", "Dahan", "Avraham", "Friedman", "Malka",
                     "Azoulay", "Katz", "Yosef", "Shapira", "Golan", "Ben-David"),
        "ulkeler": ("İsrail",),
    },
}

# Lig dışından gelen (yabancı) oyuncuların hangi havuzlardan geleceği ve ağırlıkları
YABANCI_HAVUZ_AGIRLIKLARI = {"br": 18, "afrika": 20, "latin": 10, "fr": 9, "es": 7, "pt": 6, "nordik": 6,
                             "slav": 7, "balkan": 7, "nl": 4, "de": 4, "en": 3, "it": 2, "tr": 2}

# Rastgele birleşince gerçek ünlü futbolcuların adı çıkan ikililer
YASAKLI_ISIMLER = {
    "Charlie Taylor", "Lewis Hall", "Ben White", "Kyle Walker", "Callum Wilson", "Liam Cooper", "Harry Wilson",
    "Ben Davies", "Callum Robinson", "Ben Foster", "Jack Clarke", "Luke Thomas", "Joe Hart", "Jack Wilson",
    "Pedro González", "Rodrigo Hernández", "Fermín López", "Raúl García", "Javier Martínez", "Diego López",
    "Gonzalo García", "Nico González", "Íñigo Martínez", "Sergio Gómez", "Javier Hernández", "Pedro Rodríguez",
    "Álvaro Fernández", "Martín Zubimendi", "Dani García", "Joan García", "Óscar Rodríguez", "Carlos Soler",
    "Gianluca Mancini", "Samuele Ricci", "Andrea Conti", "Lorenzo Colombo", "Marco Bruno", "Alessio Romagnoli",
    "Jonas Hofmann", "Robin Koch", "Timo Werner", "Marco Richter", "Kevin Schade", "Erik Durm",
    "Benjamin André", "Antoine Dupont", "Thomas Henry", "Lucas Hernandez", "Hugo Martin",
    "Bernardo Silva", "Bruno Fernandes", "Diogo Costa", "Nuno Mendes", "João Neves", "Pedro Gonçalves",
    "Rúben Neves", "João Moutinho", "Ricardo Pereira", "André Silva", "Rafael Silva", "Gonçalo Ramos",
    "Thiago Silva", "Douglas Costa", "Lucas Moura", "Gabriel Barbosa", "Danilo Pereira", "Bruno Silva",
    "Gabriel Silva", "Lucas Silva", "Everton Ribeiro", "Pedro Rocha", "Arthur Cabral",
    "Enzo Fernández", "Nicolás González", "Leandro Paredes", "Joaquín Correa", "Facundo Medina",
    "Santiago Giménez", "Jhon Arias", "Lucas Martínez", "Thiago Almada",
    "Ismaïla Sarr", "Moussa Sow", "Seydou Keita", "Mohamed Camara", "Ibrahim Sangaré", "Mamadou Sakho",
    "Andreas Christensen", "Mathias Jensen", "Sander Berge", "Henrik Larsson", "Patrik Andersson",
    "Jakub Kamiński", "Dejan Stanković", "Darko Kovačević", "Petar Stojanović", "Andrei Radu", "Ivan Ilić",
    "Lazar Marković", "Dor Peretz", "Mario Jurić",
}


def soyadi(isim):
    return isim.split()[-1]


def isim_uret(kullanilan_isimler, havuz="tr", adlar=None, soyadlar=None, takim_soyadlari=None):
    """Havuzdan rastgele bir ad + soyad üretir. Aynı isim iki kez olmasın diye
    kullanılan isimleri bir kümede (set) tutuyorum.

    Parametreler:
        kullanilan_isimler : oyundaki bütün isimler (küme), yeni isim buna eklenir
        havuz              : HAVUZLAR sözlüğündeki ülke grubu ("tr", "en", ...)
        adlar, soyadlar    : verilirse havuz yerine bu listeler kullanılır
        takim_soyadlari    : takımdaki oyuncuların soyadları (küme). Verilirse aynı takımda
                             aynı soyadı olmamasına çalışılır (sahada iki "Georgiou" garip duruyor)
    """
    adlar = adlar or HAVUZLAR[havuz]["adlar"]
    soyadlar = soyadlar or HAVUZLAR[havuz]["soyadlar"]
    for deneme in range(200):
        isim = random.choice(adlar) + " " + random.choice(soyadlar)
        if isim in kullanilan_isimler or isim in YASAKLI_ISIMLER:
            continue
        # İlk denemelerde takımda olmayan bir soyadı aranır; bulunamazsa tekrar kabul edilir
        if takim_soyadlari is not None and deneme < 150 and soyadi(isim) in takim_soyadlari:
            continue
        kullanilan_isimler.add(isim)
        if takim_soyadlari is not None:
            takim_soyadlari.add(soyadi(isim))
        return isim
    # Bütün birleşimler tükendiyse (çok küçük havuz) sona harf ekleyerek ayırt et
    isim = random.choice(adlar) + " " + random.choice(soyadlar) + " " + random.choice("ABCDEFGHJKLMNPRST") + "."
    kullanilan_isimler.add(isim)
    return isim


def yabanci_havuz_sec(haric=None):
    """Yabancı bir oyuncu için rastgele bir havuz seçer (lig ülkesinin kendi havuzu hariç)."""
    havuzlar = [havuz for havuz in YABANCI_HAVUZ_AGIRLIKLARI if havuz != haric]
    agirliklar = [YABANCI_HAVUZ_AGIRLIKLARI[havuz] for havuz in havuzlar]
    return random.choices(havuzlar, weights=agirliklar)[0]


def uyruk_sec(havuz):
    """Havuzdaki ülkelerden birini oyuncunun uyruğu olarak seçer."""
    return random.choice(HAVUZLAR[havuz]["ulkeler"])
