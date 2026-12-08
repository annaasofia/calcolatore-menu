import streamlit as st
import pandas as pd
import io
import math
import difflib
import unicodedata
from collections import defaultdict

# ---------------------------------------------------------------------------
# Dizionario del menù: (dose_7_10, dose_11_14, dose_15_17, dose_adulti) in grammi
# Fonte principale: LARN/SINU - Tabella 4 "Porzioni indicative per l'età evolutiva
# (1-17 anni)".
# ---------------------------------------------------------------------------
menu = {
    "Latte e derivati": {
        "Latte per colazione": (200, 200, 200, 200),
        "Latte per merenda": (125, 125, 125, 125),
        "Yogurt": (125, 125, 125, 125),
        "Formaggio freschi/Mozzarella": (70, 70, 100, 100),
        "Formaggio per insalata di riso": (20, 20, 30, 30),
        "Formaggio stagionato": (50, 50, 50, 50),
    },
    "Carne, pesce, uova": {
        "Carne rossa o bianca": (80, 100, 100, 100),
        "Carne conservata/Affettato/Insaccato": (50, 50, 50, 50),
        "Pesce/Molluschi/Crostacei fresco/surgelato": (80, 150, 150, 150),
        "Pesce conservato (Tonno)": (50, 50, 50, 50),
        "Uova": (50, 50, 50, 50),
    },
    "Legumi": {
        "Legumi freschi": (90, 120, 150, 150),
        "Legumi secchi": (30, 40, 50, 50),
    },
    "Cereali e derivati, tuberi": {
        "Pasta/Riso/Orzo/Farro/Polenta": (70, 100, 100, 80),
        "Pasta fresca all'uovo": (80, 100, 100, 100),
        "Pasta all'uovo ripiena": (125, 125, 125, 125),
        "Gnocchi": (180, 200, 200, 200),
        "Pasta all'uovo per minestra": (40, 50, 50, 50),
        "Riso per insalate": (50, 60, 60, 60),
        "Pizza": (200, 350, 350, 200),
        "Patate/Patate per purè/Tuberi": (150, 200, 200, 200),
        "Pane": (50, 50, 50, 50),
        "Sostituti del pane (Cracker, Grissini, Taralli)": (40, 40, 50, 30),
        "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)": (40, 40, 50, 30),
    },
    "Verdure e ortaggi": {
        "Verdura cruda/Insalate a foglia": (50, 50, 80, 80),
        "Verdura da cuocere e ortaggi": (150, 200, 200, 200),
    },
    "Frutta": {
        "Frutta fresca": (100, 120, 150, 150),
        "Frutta secca a guscio e semi oleosi": (30, 30, 30, 30),
        "Succhi di frutta": (200, 200, 200, 200),
        "Spremute/Succhi di frutta": (200, 200, 200, 200),
    },
    "Grassi da condimento": {
        "Olio extravergine/Burro": (10, 10, 10, 10)
    },
    "Dolciumi": {
        "Torte": (50, 100, 100, 70),
        "Dolci al cucchiaio/Gelati/Sorbetti": (100, 125, 125, 100),
        "Cioccolato/Biscotti": (40, 30, 30, 30),
        "Zucchero/Miele": (2.5, 5, 5, 5),
        "Nutella/Marmellata": (25, 30, 30, 10)
    },
    "Altro": {
        "Sugo per pasta (Ragù, Pesto, Panna)": (20, 25, 30, 30),
        "Passata di pomodoro per pasta": (50, 60, 70, 70),
        "Tè per colazione": (250, 250, 250, 250),
    }
}

# ---------------------------------------------------------------------------
# FREQUENZE DI CONSUMO
# Per ogni gruppo e per ciascun profilo: (minimo, massimo, testo, unità)
# unità = "giorno" oppure "settimana". None = nessun limite numerico.
#
# Fonte: tabella "Quantità e frequenze di consumo – adulti e bambini 7-10 anni"
# (Linee Guida CREA per una Sana Alimentazione 2018: Tabella 9.1 adulti,
# Tabella 9.2 bambini 7-10 anni).
# Fanno eccezione i salumi, che non compaiono nella tabella: per loro si usa
# l'indicazione generale "al massimo 1 volta a settimana".
# Per correggere un valore basta modificare i numeri qui sotto.
# ---------------------------------------------------------------------------
FREQUENZE = {
    "cereali": {
        "nome": "Pasta, riso e cereali",
        "bambini": (2, 2, "2 volte al giorno", "giorno"),
        "adulti": (1, 2, "1 e ½ volte al giorno", "giorno"),
    },
    "pane": {
        "nome": "Pane",
        "bambini": (2, 3, "2-3 volte al giorno", "giorno"),
        "adulti": (3, 4, "3-4 volte al giorno", "giorno"),
    },
    "pizza": {
        "nome": "Pizza",
        "bambini": (None, 1, "1 volta a settimana", "settimana"),
        "adulti": (None, 1, "1 volta a settimana (indicativo)", "settimana"),
    },
    "forno": {
        "nome": "Sostituti del pane, prodotti da forno, cereali colazione",
        "bambini": (None, 1, "1 volta al giorno (colazione)", "giorno"),
        "adulti": (None, 2, "1-2 volte a settimana", "settimana"),
    },
    "patate": {
        "nome": "Patate e gnocchi",
        "bambini": (None, 1, "1 volta a settimana", "settimana"),
        "adulti": (None, 2, "2 volte a settimana", "settimana"),
    },
    "verdura_cotta": {
        "nome": "Verdura da cuocere",
        "bambini": (2, None, "2 volte al giorno", "giorno"),
        "adulti": (2, None, "2-3 volte al giorno", "giorno"),
    },
    "insalata": {
        "nome": "Insalate a foglia",
        "bambini": (2, None, "2 volte al giorno", "giorno"),
        "adulti": (2, None, "2-3 volte al giorno", "giorno"),
    },
    "frutta": {
        "nome": "Frutta fresca",
        "bambini": (2, None, "2-3 volte al giorno", "giorno"),
        "adulti": (3, None, "3 volte al giorno", "giorno"),
    },
    "frutta_secca": {
        "nome": "Frutta secca a guscio",
        "bambini": (None, 3, "3 volte a settimana", "settimana"),
        "adulti": (None, 2, "2 volte a settimana", "settimana"),
    },
    "latte": {
        "nome": "Latte",
        "bambini": (1, 1, "1 volta al giorno", "giorno"),
        "adulti": (None, 3, "3 volte al giorno (latte o yogurt)", "giorno"),
    },
    "yogurt": {
        "nome": "Yogurt",
        "bambini": (None, 5, "5 volte a settimana", "settimana"),
        "adulti": (None, 3, "3 volte al giorno (in alternativa al latte)", "giorno"),
    },
    "formaggi_freschi": {
        "nome": "Formaggi freschi",
        "bambini": (None, 3, "3 volte a settimana", "settimana"),
        "adulti": (None, 3, "3 volte a settimana", "settimana"),
    },
    "formaggi_stagionati": {
        "nome": "Altri formaggi (stagionati)",
        "bambini": (None, 3, "3 volte a settimana", "settimana"),
        "adulti": (None, 3, "3 volte a settimana", "settimana"),
    },
    "pesce": {
        "nome": "Pesce, molluschi, crostacei",
        "bambini": (3, 3, "3 volte a settimana", "settimana"),
        "adulti": (2, 3, "2-3 volte a settimana", "settimana"),
    },
    "carne": {
        "nome": "Carne (rossa e bianca)",
        "bambini": (None, 3, "3 volte a settimana (rossa e bianca insieme)", "settimana"),
        "adulti": (None, 3, "bianca 2 volte + rossa max 1 volta a settimana", "settimana"),
    },
    "salumi": {
        "nome": "Salumi e carne conservata",
        "bambini": (None, 1, "al massimo 1 volta a settimana", "settimana"),
        "adulti": (None, 1, "al massimo 1 volta a settimana", "settimana"),
    },
    "uova": {
        "nome": "Uova",
        "bambini": (2, 2, "2 volte a settimana", "settimana"),
        "adulti": (2, 4, "2-4 volte a settimana", "settimana"),
    },
    "legumi": {
        "nome": "Legumi",
        "bambini": (3, None, "3 volte a settimana", "settimana"),
        "adulti": (3, None, "3-4 volte a settimana", "settimana"),
    },
    "olio": {
        "nome": "Olio extravergine di oliva",
        "bambini": (None, None, "2 e ½ volte al giorno", "giorno"),
        "adulti": (None, None, "3 volte al giorno", "giorno"),
    },
    "dolci": {
        "nome": "Dolci (torte, budini, cioccolato, creme spalmabili)",
        "bambini": (None, 3, "3 volte a settimana", "settimana"),
        "adulti": (None, 1, "consumo occasionale", "settimana"),
    },
    "zucchero": {
        "nome": "Zucchero e miele",
        "bambini": (None, 1, "1 volta al giorno (facoltativo)", "giorno"),
        "adulti": (None, 2, "max 1 e ½ volta al giorno", "giorno"),
    },
}

# A quale gruppo di frequenza appartiene ogni alimento del menù
FREQ_ALIMENTO = {
    "Latte per colazione": "latte",
    "Latte per merenda": "latte",
    "Yogurt": "yogurt",
    "Formaggio freschi/Mozzarella": "formaggi_freschi",
    "Formaggio per insalata di riso": "formaggi_stagionati",
    "Formaggio stagionato": "formaggi_stagionati",
    "Carne rossa o bianca": "carne",
    "Carne conservata/Affettato/Insaccato": "salumi",
    "Pesce/Molluschi/Crostacei fresco/surgelato": "pesce",
    "Pesce conservato (Tonno)": "pesce",
    "Uova": "uova",
    "Legumi freschi": "legumi",
    "Legumi secchi": "legumi",
    "Pasta/Riso/Orzo/Farro/Polenta": "cereali",
    "Pasta fresca all'uovo": "cereali",
    "Pasta all'uovo ripiena": "cereali",
    "Gnocchi": "patate",
    "Pasta all'uovo per minestra": "cereali",
    "Riso per insalate": "cereali",
    "Pizza": "pizza",
    "Patate/Patate per purè/Tuberi": "patate",
    "Pane": "pane",
    "Sostituti del pane (Cracker, Grissini, Taralli)": "forno",
    "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)": "forno",
    "Verdura cruda/Insalate a foglia": "insalata",
    "Verdura da cuocere e ortaggi": "verdura_cotta",
    "Frutta fresca": "frutta",
    "Frutta secca a guscio e semi oleosi": "frutta_secca",
    "Olio extravergine/Burro": "olio",
    "Torte": "dolci",
    "Dolci al cucchiaio/Gelati/Sorbetti": "dolci",
    "Cioccolato/Biscotti": "dolci",
    "Nutella/Marmellata": "dolci",
    "Zucchero/Miele": "zucchero",
}

# Parole chiave per la ricerca: cibi comuni che rientrano in ogni voce del menù
SINONIMI = {
    "Latte per colazione": ["latte", "cappuccino", "latte e cacao", "caffelatte"],
    "Latte per merenda": ["latte", "frappè", "frullato"],
    "Yogurt": ["yogurt", "yoghurt", "latte fermentato"],
    "Formaggio freschi/Mozzarella": ["mozzarella", "ricotta", "stracchino", "crescenza", "robiola",
                                     "primo sale", "fiocchi di latte", "formaggio fresco", "philadelphia"],
    "Formaggio per insalata di riso": ["emmental", "formaggio a cubetti", "insalata di riso"],
    "Formaggio stagionato": ["parmigiano", "grana", "asiago", "montasio", "pecorino", "fontina",
                             "emmental", "formaggio grattugiato", "provolone"],
    "Carne rossa o bianca": ["pollo", "tacchino", "manzo", "vitello", "maiale", "coniglio", "hamburger",
                             "polpette", "cotoletta", "spezzatino", "arrosto", "fettina", "petto di pollo",
                             "bistecca", "macinato", "scaloppine"],
    "Carne conservata/Affettato/Insaccato": ["prosciutto", "prosciutto cotto", "prosciutto crudo", "salame",
                                             "mortadella", "bresaola", "speck", "wurstel", "salsiccia",
                                             "pancetta", "affettati", "salumi", "coppa"],
    "Pesce/Molluschi/Crostacei fresco/surgelato": ["merluzzo", "salmone", "orata", "branzino", "platessa",
                                                   "sogliola", "gamberi", "calamari", "seppie", "cozze",
                                                   "bastoncini di pesce", "nasello", "trota", "pesce"],
    "Pesce conservato (Tonno)": ["tonno", "sgombro", "sardine", "acciughe", "tonno in scatola"],
    "Uova": ["uovo", "uova", "frittata", "uova sode", "omelette"],
    "Legumi freschi": ["fagioli", "ceci", "lenticchie", "piselli", "fave", "fagioli in scatola", "edamame"],
    "Legumi secchi": ["fagioli secchi", "ceci secchi", "lenticchie secche", "legumi secchi"],
    "Pasta/Riso/Orzo/Farro/Polenta": ["pasta", "spaghetti", "penne", "fusilli", "maccheroni", "rigatoni",
                                      "riso", "risotto", "orzo", "farro", "polenta", "cous cous", "couscous"],
    "Pasta fresca all'uovo": ["tagliatelle", "fettuccine", "lasagne", "pappardelle"],
    "Pasta all'uovo ripiena": ["tortellini", "ravioli", "agnolotti", "tortelloni", "cappelletti"],
    "Gnocchi": ["gnocchi", "gnocchi di patate"],
    "Pasta all'uovo per minestra": ["pastina", "minestra", "brodo", "stelline"],
    "Riso per insalate": ["insalata di riso", "riso freddo"],
    "Pizza": ["pizza", "focaccia", "pizzette"],
    "Patate/Patate per purè/Tuberi": ["patate", "purè", "pure", "patatine", "patate al forno"],
    "Pane": ["pane", "panino", "rosetta", "piadina", "toast", "pane in cassetta", "baguette"],
    "Sostituti del pane (Cracker, Grissini, Taralli)": ["cracker", "grissini", "taralli", "gallette",
                                                         "crostini", "friselle"],
    "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)": [
        "brioche", "croissant", "cornetto", "merendine", "cereali", "fette biscottate", "corn flakes",
        "muesli", "plumcake"],
    "Verdura cruda/Insalate a foglia": ["insalata", "lattuga", "rucola", "radicchio", "valeriana",
                                        "pomodori", "carote crude", "cetrioli"],
    "Verdura da cuocere e ortaggi": ["zucchine", "melanzane", "peperoni", "spinaci", "broccoli", "fagiolini",
                                     "carote", "cavolfiore", "minestrone", "verdure grigliate", "bieta",
                                     "piselli", "pomodori", "verdura cotta"],
    "Frutta fresca": ["mela", "pera", "banana", "pesca", "albicocca", "anguria", "melone", "fragole", "uva",
                      "arancia", "kiwi", "susine", "prugne", "ciliegie", "mandarino", "frutta"],
    "Frutta secca a guscio e semi oleosi": ["noci", "mandorle", "nocciole", "arachidi", "pistacchi",
                                            "anacardi", "semi"],
    "Succhi di frutta": ["succo", "succo di frutta", "tè freddo", "estathe", "ace", "bibita"],
    "Spremute/Succhi di frutta": ["spremuta", "spremuta d'arancia", "succo 100%"],
    "Olio extravergine/Burro": ["olio", "olio d'oliva", "burro", "olio di semi"],
    "Torte": ["torta", "crostata", "ciambella", "torta margherita", "strudel"],
    "Dolci al cucchiaio/Gelati/Sorbetti": ["budino", "gelato", "sorbetto", "tiramisù", "panna cotta",
                                           "ghiacciolo"],
    "Cioccolato/Biscotti": ["cioccolato", "biscotti", "wafer", "cioccolatini", "frollini"],
    "Zucchero/Miele": ["zucchero", "miele"],
    "Nutella/Marmellata": ["nutella", "crema spalmabile", "marmellata", "confettura"],
    "Sugo per pasta (Ragù, Pesto, Panna)": ["ragù", "pesto", "panna", "besciamella", "sugo"],
    "Passata di pomodoro per pasta": ["passata", "pomodoro", "sugo di pomodoro", "polpa di pomodoro"],
    "Tè per colazione": ["tè", "the", "camomilla", "tisana", "infuso"],
}

FASCE_BASE = ["Bambine/i (7-10 anni)", "Ragazze/i (11-14 anni)", "Ragazze/i (15-17 anni)", "Adulti/Capi"]
PASTI = ["Colazione", "Merenda", "Pranzo", "Cena"]
PROFILI = {"bambini": "Bambine/i (età evolutiva)", "adulti": "Adulti/Capi"}

# Mappa alimento -> categoria, utile per la ricerca
CATEGORIA_DI = {cibo: cat for cat, cibi in menu.items() for cibo in cibi}


# ---------------------------------------------------------------------------
# Funzioni di supporto
# ---------------------------------------------------------------------------
def normalizza(testo):
    """Minuscole, senza accenti e senza punteggiatura: 'Tè' -> 'te', 'Purè' -> 'pure'."""
    testo = unicodedata.normalize("NFD", str(testo).lower())
    testo = "".join(c for c in testo if unicodedata.category(c) != "Mn")
    testo = "".join(c if c.isalnum() else " " for c in testo)
    return " ".join(testo.split())


def testo_frequenza(cibo, profilo):
    gruppo = FREQ_ALIMENTO.get(cibo)
    if not gruppo:
        return "nessuna indicazione di frequenza"
    return FREQUENZE[gruppo][profilo][2]


def cerca_alimenti(query):
    """Restituisce le voci del menù che corrispondono alla ricerca, la più pertinente per prima.
    Ignora maiuscole e accenti e tollera piccoli errori di battitura."""
    q = normalizza(query)
    if not q:
        return []
    risultati = []
    for cibo in CATEGORIA_DI:
        termini = [cibo, CATEGORIA_DI[cibo]] + SINONIMI.get(cibo, [])
        termini_n = [normalizza(t) for t in termini]
        parole = {p for t in termini_n for p in t.split()}
        punteggio = 0.0
        for t in termini_n:
            if q == t:
                punteggio = max(punteggio, 1.0)
            elif t.startswith(q):
                punteggio = max(punteggio, 0.9)
            elif (" " + q) in (" " + t):  # la ricerca inizia all'inizio di una parola
                punteggio = max(punteggio, 0.8)
            elif len(q) >= 4:
                punteggio = max(punteggio, difflib.SequenceMatcher(None, q, t).ratio() * 0.85)
        for p in parole:
            if q == p:
                punteggio = max(punteggio, 0.95)
            elif len(q) >= 3 and p.startswith(q):
                punteggio = max(punteggio, 0.88)
            elif len(q) >= 4:  # tolleranza agli errori di battitura solo per parole non troppo corte
                punteggio = max(punteggio, difflib.SequenceMatcher(None, q, p).ratio() * 0.9)
        if punteggio >= 0.68:
            risultati.append((punteggio, cibo))
    risultati.sort(key=lambda x: (-x[0], x[1]))
    return [cibo for _, cibo in risultati]


def scheda_alimento(cibo):
    """Mostra dosi e frequenze di una voce del menù."""
    categoria = CATEGORIA_DI[cibo]
    d710, d1114, d1517, dad = menu[categoria][cibo]
    st.markdown(f"### {cibo}")
    st.caption(f"Categoria: {categoria}")
    esempi = SINONIMI.get(cibo)
    if esempi:
        st.caption("Comprende ad esempio: " + ", ".join(esempi))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("7-10 anni", f"{d710} g")
    c2.metric("11-14 anni", f"{d1114} g")
    c3.metric("15-17 anni", f"{d1517} g")
    c4.metric("Adulti", f"{dad} g")

    gruppo = FREQ_ALIMENTO.get(cibo)
    if gruppo:
        g = FREQUENZE[gruppo]
        st.markdown(f"**Quante volte?** (gruppo: _{g['nome']}_)")
        f1, f2 = st.columns(2)
        f1.info(f"👧 **Bambine/i:** {g['bambini'][2]}")
        f2.info(f"🧑 **Adulti:** {g['adulti'][2]}")
        altri = [c for c, gg in FREQ_ALIMENTO.items() if gg == gruppo and c != cibo]
        if altri:
            st.caption("La frequenza vale per tutto il gruppo, insieme a: " + "; ".join(altri))
    else:
        st.info("Per questo alimento le linee guida non danno una frequenza specifica: è un condimento o va usato con moderazione.")


def volte(n):
    return f"{n} volta" if n == 1 else f"{n} volte"


def giorni_di(item, n_giorni):
    g = item.get("giorno", 0)
    if g == 0:
        return list(range(1, n_giorni + 1))
    return [g] if g <= n_giorni else []


def controllo_frequenze(menu_items, n_giorni, profilo):
    """Conta quante volte compare ogni gruppo (un pasto = una volta) e confronta con le frequenze."""
    occorrenze = defaultdict(set)  # gruppo -> {(giorno, pasto)}
    for item in menu_items:
        gruppo = FREQ_ALIMENTO.get(item["cibo"])
        if not gruppo:
            continue
        for d in giorni_di(item, n_giorni):
            occorrenze[gruppo].add((d, item["pasto"]))

    righe = []
    n_settimane = math.ceil(n_giorni / 7)
    for gruppo, info in FREQUENZE.items():
        minimo, massimo, testo, unita = info[profilo]
        occ = occorrenze.get(gruppo, set())
        if minimo is None and massimo is None and not occ:
            continue

        if unita == "settimana":
            for w in range(n_settimane):
                giorni_sett = range(w * 7 + 1, min((w + 1) * 7, n_giorni) + 1)
                conta = sum(1 for d, _ in occ if d in giorni_sett)
                etichetta = info["nome"] + (f" — settimana {w + 1}" if n_settimane > 1 else "")
                periodo = f"in {len(giorni_sett)} giorni" if len(giorni_sett) < 7 else "in settimana"
                stato = "✅ OK"
                if massimo is not None and conta > massimo:
                    stato = f"⚠️ Supera il massimo ({massimo})"
                elif minimo is not None and conta < math.floor(minimo * len(giorni_sett) / 7):
                    stato = "🔻 Sotto il consigliato"
                elif minimo is None and massimo is None:
                    stato = "ℹ️ Nessun limite"
                righe.append({"Gruppo": etichetta, "Consigliato": testo,
                              "Nel menù": f"{volte(conta)} {periodo}", "Stato": stato,
                              "Presente": conta > 0})
        else:
            per_giorno = {d: sum(1 for dd, _ in occ if dd == d) for d in range(1, n_giorni + 1)}
            sopra = [d for d, c in per_giorno.items() if massimo is not None and c > massimo]
            sotto = [d for d, c in per_giorno.items() if minimo is not None and c < minimo]
            valori = sorted(set(per_giorno.values()))
            nel_menu = (f"{volte(valori[0])} al giorno" if len(valori) == 1
                        else f"da {valori[0]} a {valori[-1]} volte al giorno")
            if sopra:
                stato = f"⚠️ Supera il massimo ({massimo}) nei giorni: " + ", ".join(map(str, sopra))
            elif sotto:
                stato = "🔻 Sotto il consigliato" + (
                    " nei giorni: " + ", ".join(map(str, sotto)) if len(sotto) < n_giorni else "")
            elif minimo is None and massimo is None:
                stato = "ℹ️ Nessun limite"
            else:
                stato = "✅ OK"
            righe.append({"Gruppo": info["nome"], "Consigliato": testo,
                          "Nel menù": nel_menu, "Stato": stato,
                          "Presente": len(occ) > 0})
    return pd.DataFrame(righe, columns=["Gruppo", "Consigliato", "Nel menù", "Stato", "Presente"])


# ---------------------------------------------------------------------------
# Pagina
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Calcolatore dosi menù", page_icon="🍽️", layout="wide")

st.session_state.setdefault("menu_items", [])   # elementi del menù
st.session_state.setdefault("fasce_extra", [])  # fasce d'età personalizzate
st.session_state.setdefault("alimento_scelto", None)  # voce aperta nella consultazione

st.title("🍽️🐞 Calcolatore dosi menù")
st.write("Calcola le dosi secondo gli standard **SINU** e controlla le **frequenze settimanali** consigliate.")
st.caption(
    "📚 Dosi basate su: [Standard Quantitativi delle Porzioni – SINU]"
    "(https://sinu.it/wp-content/uploads/2025/01/Standard-Quantitativi-delle-Porzioni.pdf) · "
    "Frequenze: Linee guida per una sana alimentazione, CREA 2018"
)

MOD_SINGOLO = "🔹 Calcolo rapido"
MOD_MENU = "📅 Menù completo"
MOD_CONSULTA = "🔍 Consulta alimenti"
DESCRIZIONI = {
    MOD_SINGOLO: "Calcola la quantità totale di un singolo alimento.",
    MOD_MENU: "Costruisci il menù di più giorni e più pasti, controlla le frequenze e scarica la lista della spesa.",
    MOD_CONSULTA: "Cerca un alimento e scopri dosi e quante volte a settimana è consigliato.",
}

# Selettore in stile "segmented control" (Apple): una barra grigia a tutta
# larghezza divisa in tre parti, con l'opzione scelta su un rettangolo bianco.
st.markdown(
    """
    <style>
    /* barra grigia a tutta larghezza */
    .st-key-modalita, .st-key-modalita .stRadio { width: 100% !important; }
    .st-key-modalita div[role="radiogroup"] {
        display: flex;
        flex-wrap: nowrap;
        width: 100%;
        gap: 0;
        padding: 3px;
        background: #e3e3e8;
        border-radius: 10px;
    }
    /* ogni opzione occupa un terzo */
    .st-key-modalita div[role="radiogroup"] > div,
    .st-key-modalita div[role="radiogroup"] > label {
        flex: 1 1 0;
        min-width: 0;
        margin: 0;
    }
    .st-key-modalita label[data-testid="stRadioOption"],
    .st-key-modalita label[data-baseweb="radio"] {
        display: flex;
        width: 100%;
        height: 100%;
        justify-content: center;
        align-items: center;
        margin: 0;
        padding: 8px 10px;
        border-radius: 8px;
        cursor: pointer;
        transition: background 0.2s ease, box-shadow 0.2s ease;
    }
    .st-key-modalita label[data-testid="stRadioOption"] > div {
        justify-content: center;
    }
    /* nasconde il pallino */
    .st-key-modalita label[data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]),
    .st-key-modalita label[data-baseweb="radio"] > div:first-child {
        display: none !important;
    }
    .st-key-modalita label p {
        margin: 0;
        color: #3a3a3c;
        font-weight: 500;
        text-align: center;
    }
    /* opzione scelta: rettangolo bianco in rilievo */
    .st-key-modalita label:has(input:checked) {
        background: #ffffff;
        box-shadow: 0 3px 8px rgba(0, 0, 0, 0.12), 0 3px 1px rgba(0, 0, 0, 0.04);
    }
    .st-key-modalita label:has(input:checked) p {
        color: #1c1c1e;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

modalita = st.radio(
    "Cosa vuoi fare?", [MOD_SINGOLO, MOD_MENU, MOD_CONSULTA], horizontal=True, key="modalita", width="stretch"
)
st.caption(DESCRIZIONI[modalita])

st.divider()

# ===========================================================================
# MODALITÀ 1 — CALCOLO RAPIDO SINGOLO ALIMENTO
# ===========================================================================
if modalita == MOD_SINGOLO:
    categoria_s = st.selectbox("Seleziona categoria:", list(menu.keys()), key="cat_singolo")
    cibo_s = st.selectbox("Seleziona alimento:", list(menu[categoria_s].keys()), key="cibo_singolo")
    st.caption(
        f"📆 Frequenza consigliata — bambine/i: **{testo_frequenza(cibo_s, 'bambini')}** · "
        f"adulti: **{testo_frequenza(cibo_s, 'adulti')}**"
    )

    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
    with col_s1:
        n_710_s = st.number_input("Bambine/i 7-10:", min_value=0, step=1, key="n_710_singolo")
    with col_s2:
        n_1114_s = st.number_input("Ragazzi/e 11-14:", min_value=0, step=1, key="n_1114_singolo")
    with col_s3:
        n_1517_s = st.number_input("Ragazzi/e 15-17:", min_value=0, step=1, key="n_1517_singolo")
    with col_s4:
        n_adulti_s = st.number_input("Adulti:", min_value=0, step=1, key="n_adulti_singolo")

    if st.button("Calcola", key="calcola_singolo"):
        dose_710, dose_1114, dose_1517, dose_a_s = menu[categoria_s][cibo_s]
        totale_s = (
            n_710_s * dose_710
            + n_1114_s * dose_1114
            + n_1517_s * dose_1517
            + n_adulti_s * dose_a_s
        )
        st.success(f"Totale: {totale_s} g = {totale_s/1000:.2f} kg")
        st.info(
            f"Dose: {dose_710} g (7-10 anni) · {dose_1114} g (11-14 anni) · "
            f"{dose_1517} g (15-17 anni) · {dose_a_s} g (adulto) "
            "(Standard LARN/SINU: Società Italiana di Nutrizione Umana)"
        )

# ===========================================================================
# MODALITÀ 3 — CONSULTAZIONE ALIMENTI
# ===========================================================================
elif modalita == MOD_CONSULTA:
    st.header("🔍 Cerca un alimento")
    st.write(
        "Scrivi un cibo (es. *pollo*, *mozzarella*, *tortellini*, *nutella*): non importa "
        "se usi maiuscole, accenti o fai un piccolo errore di battitura."
    )
    query = st.text_input("Cerca:", placeholder="Es. prosciutto, ceci, gelato…", key="query_ricerca")

    if query.strip():
        trovati = cerca_alimenti(query)
        if not trovati:
            st.warning("Nessun alimento trovato. Prova con un'altra parola o sfoglia le categorie qui sotto.")
        else:
            st.caption(f"{len(trovati)} risultati — clicca su una voce per vedere dosi e frequenze")
            for i, cibo in enumerate(trovati[:8]):
                if st.button(f"{cibo}  ·  _{CATEGORIA_DI[cibo]}_", key=f"ris_{i}_{cibo}",
                             width="stretch"):
                    st.session_state.alimento_scelto = cibo
            if st.session_state.alimento_scelto not in trovati:
                st.session_state.alimento_scelto = trovati[0] if len(trovati) == 1 else None

    with st.expander("📂 Oppure sfoglia per categoria", expanded=not query.strip()):
        cat_b = st.selectbox("Categoria:", list(menu.keys()), key="cat_sfoglia")
        cibo_b = st.selectbox("Alimento:", list(menu[cat_b].keys()), key="cibo_sfoglia")
        if st.button("Mostra", key="mostra_sfoglia"):
            st.session_state.alimento_scelto = cibo_b

    if st.session_state.alimento_scelto:
        st.divider()
        scheda_alimento(st.session_state.alimento_scelto)

    with st.expander("📋 Tabella completa delle frequenze consigliate"):
        tab_freq = pd.DataFrame(
            [{"Gruppo": g["nome"], "Bambine/i": g["bambini"][2], "Adulti": g["adulti"][2]}
             for g in FREQUENZE.values()]
        )
        st.dataframe(tab_freq, width="stretch", hide_index=True)

# ===========================================================================
# MODALITÀ 2 — MENÙ COMPLETO
# ===========================================================================
else:

    # -----------------------------------------------------------------
    # 1. PARTECIPANTI E GIORNI
    # -----------------------------------------------------------------
    st.header("1️⃣ Partecipanti e durata")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        n_710 = st.number_input("Bambine/i 7-10:", min_value=0, step=1, value=0)
    with col2:
        n_1114 = st.number_input("Ragazzi/e 11-14:", min_value=0, step=1, value=0)
    with col3:
        n_1517 = st.number_input("Ragazzi/e 15-17:", min_value=0, step=1, value=0)
    with col4:
        n_adulti = st.number_input("Adulti / Capi:", min_value=0, step=1, value=0)
    with col5:
        n_giorni = st.number_input("Numero di giorni (volo estivo):", min_value=1, step=1, value=1)

    with st.expander("➕ Aggiungi fasce d'età personalizzate (es. Lupetti 8-11)"):
        st.caption(
            "Per esigenze diverse dalle 4 fasce standard (es. Lupetti), imposta una "
            "percentuale rispetto alla dose adulto standard per calibrarle tu stessa."
        )
        fc1, fc2, fc3, fc4 = st.columns([3, 2, 2, 1])
        with fc1:
            nome_fascia = st.text_input("Nome fascia", key="nome_fascia_input", placeholder="Es. Esploratori/Guide 12-16")
        with fc2:
            numero_fascia = st.number_input("Numero persone", min_value=0, step=1, key="numero_fascia_input")
        with fc3:
            perc_fascia = st.number_input(
                "% dose adulto", min_value=10, max_value=200, value=100, step=5, key="perc_fascia_input"
            )
        with fc4:
            st.write("")
            st.write("")
            if st.button("Aggiungi"):
                if nome_fascia.strip() and numero_fascia > 0:
                    st.session_state.fasce_extra.append(
                        {"nome": nome_fascia.strip(), "numero": numero_fascia, "percentuale": perc_fascia}
                    )
                    st.rerun()
                else:
                    st.warning("Inserisci un nome e un numero di persone maggiore di 0.")

        if st.session_state.fasce_extra:
            for i, f in enumerate(st.session_state.fasce_extra):
                fr1, fr2 = st.columns([5, 1])
                fr1.write(f"**{f['nome']}** — {f['numero']} persone ({f['percentuale']}% dose adulto)")
                if fr2.button("🗑️", key=f"del_fascia_{i}"):
                    st.session_state.fasce_extra.pop(i)
                    st.rerun()

    totale_persone = n_710 + n_1114 + n_1517 + n_adulti + sum(f["numero"] for f in st.session_state.fasce_extra)
    st.caption(f"Totale partecipanti: **{totale_persone}** · Durata: **{n_giorni} giorni**")

    profilo = st.radio(
        "Frequenze di riferimento per il controllo:",
        list(PROFILI.keys()),
        format_func=lambda k: PROFILI[k],
        horizontal=True,
        help="Per il Volo Estivo usa le frequenze dell'età evolutiva (riferite a 7-10 anni).",
    )

    st.divider()

    # ---------------------------------------------------------------------------
    # 2. COSTRUZIONE MENÙ
    # ---------------------------------------------------------------------------
    st.header("2️⃣ Costruisci il menù")
    st.caption(
        "Scegli **Tutti i giorni** per ciò che si ripete ogni giorno (es. latte a colazione), "
        "oppure un giorno preciso per i piatti che cambiano (es. pesce il giorno 2)."
    )

    OPZIONI_GIORNO = [0] + list(range(1, n_giorni + 1))
    mc0, mc1, mc2, mc3, mc4 = st.columns([2, 2, 2, 3, 1])
    with mc0:
        giorno = st.selectbox(
            "Giorno:", OPZIONI_GIORNO,
            format_func=lambda g: "Tutti i giorni" if g == 0 else f"Giorno {g}",
        )
    with mc1:
        pasto = st.selectbox("Pasto:", PASTI)
    with mc2:
        categoria = st.selectbox("Categoria:", list(menu.keys()))
    with mc3:
        cibo = st.selectbox("Alimento:", list(menu[categoria].keys()))
    with mc4:
        st.write("")
        st.write("")
        if st.button("➕ Aggiungi"):
            dose_710, dose_1114, dose_1517, dose_a = menu[categoria][cibo]
            st.session_state.menu_items.append(
                {
                    "giorno": giorno,
                    "pasto": pasto,
                    "categoria": categoria,
                    "cibo": cibo,
                    "dose_710": dose_710,
                    "dose_1114": dose_1114,
                    "dose_1517": dose_1517,
                    "dose_a": dose_a,
                }
            )
            st.rerun()
    st.caption(f"📆 {cibo}: consigliato **{testo_frequenza(cibo, profilo)}**")

    # Mostra il menù costruito, raggruppato per giorno e per pasto
    if st.session_state.menu_items:
        st.subheader("Il tuo menù")
        fuori = [it for it in st.session_state.menu_items if it.get("giorno", 0) > n_giorni]
        if fuori:
            st.warning(
                f"{len(fuori)} alimenti sono assegnati a giorni oltre la durata del volo "
                f"({n_giorni} giorni) e non vengono conteggiati."
            )
        giorni_presenti = sorted({it.get("giorno", 0) for it in st.session_state.menu_items})
        for g in giorni_presenti:
            st.markdown(f"#### {'🔁 Tutti i giorni' if g == 0 else f'📅 Giorno {g}'}")
            for p in PASTI:
                items_pasto = [
                    (i, item) for i, item in enumerate(st.session_state.menu_items)
                    if item["pasto"] == p and item.get("giorno", 0) == g
                ]
                if items_pasto:
                    st.markdown(f"**{p}**")
                    for i, item in items_pasto:
                        rc1, rc2 = st.columns([6, 1])
                        rc1.write(
                            f"- {item['cibo']} _{item['categoria']}_ "
                            f"({item['dose_710']} g · 7-10 | {item['dose_1114']} g · 11-14 | "
                            f"{item['dose_1517']} g · 15-17 | {item['dose_a']} g · adulto) "
                            f"— 📆 {testo_frequenza(item['cibo'], profilo)}"
                        )
                        if rc2.button("🗑️", key=f"del_item_{i}"):
                            st.session_state.menu_items.pop(i)
                            st.rerun()
        if st.button("🧹 Svuota tutto il menù"):
            st.session_state.menu_items = []
            st.rerun()
    else:
        st.info("Nessun alimento ancora aggiunto al menù.")

    st.divider()

    # ---------------------------------------------------------------------------
    # 3. CONTROLLO FREQUENZE
    # ---------------------------------------------------------------------------
    st.header("3️⃣ Controllo frequenze settimanali")

    if not st.session_state.menu_items:
        st.info("Aggiungi alimenti al menù per vedere il controllo delle frequenze.")
    else:
        st.caption(
            f"Confronto con le frequenze per **{PROFILI[profilo]}**. Ogni pasto in cui compare un "
            "alimento del gruppo conta come una volta."
        )
        df_freq = controllo_frequenze(st.session_state.menu_items, n_giorni, profilo)
        superati = df_freq[df_freq["Stato"].str.startswith("⚠️")]
        if len(superati):
            st.error(
                "⚠️ Alcuni alimenti superano il limite massimo consigliato: "
                + ", ".join(superati["Gruppo"])
            )
        else:
            st.success("✅ Nessun gruppo supera il limite massimo consigliato.")

        presenti = df_freq[df_freq["Presente"]].drop(columns="Presente")
        scarsi = df_freq[(~df_freq["Presente"]) | df_freq["Stato"].str.startswith("🔻")]
        scarsi = scarsi[scarsi["Stato"].str.startswith("🔻")].drop(columns="Presente")
        st.markdown("**Gruppi presenti nel menù**")
        st.dataframe(presenti, width="stretch", hide_index=True)
        if len(scarsi):
            with st.expander(f"🔻 Gruppi assenti o sotto il consigliato ({len(scarsi)})"):
                st.caption("Utile per completare il menù: questi gruppi compaiono meno volte di quanto consigliato.")
                st.dataframe(scarsi, width="stretch", hide_index=True)

    st.divider()

    # ---------------------------------------------------------------------------
    # 4. CALCOLO TOTALI
    # ---------------------------------------------------------------------------
    st.header("4️⃣ Totali e lista della spesa")

    if not st.session_state.menu_items:
        st.warning("Aggiungi almeno un alimento al menù per calcolare i totali.")
    else:
        righe = []
        for item in st.session_state.menu_items:
            n_volte = len(giorni_di(item, n_giorni))
            if n_volte == 0:
                continue
            dose_710, dose_1114, dose_1517, dose_a = (
                item["dose_710"], item["dose_1114"], item["dose_1517"], item["dose_a"]
            )
            totale_persone_g = (
                n_710 * dose_710 + n_1114 * dose_1114 + n_1517 * dose_1517 + n_adulti * dose_a
            )
            for f in st.session_state.fasce_extra:
                totale_persone_g += f["numero"] * dose_a * (f["percentuale"] / 100)
            totale_g = totale_persone_g * n_volte
            g = item.get("giorno", 0)
            righe.append(
                {
                    "Giorno": "Tutti" if g == 0 else str(g),
                    "Pasto": item["pasto"],
                    "Categoria": item["categoria"],
                    "Alimento": item["cibo"],
                    "Totale (g)": round(totale_g, 1),
                    "Totale (kg)": round(totale_g / 1000, 2),
                }
            )

        df = pd.DataFrame(righe, columns=["Giorno", "Pasto", "Categoria", "Alimento", "Totale (g)", "Totale (kg)"])

        # Aggregazione per alimento (nel caso lo stesso cibo compaia in più pasti o giorni)
        df_agg = (
            df.groupby(["Categoria", "Alimento"], as_index=False)[["Totale (g)", "Totale (kg)"]]
            .sum()
            .sort_values(["Categoria", "Alimento"])
        )

        tab1, tab2 = st.tabs(["📋 Per pasto", "🛒 Lista della spesa (aggregata)"])
        with tab1:
            st.dataframe(df, width="stretch", hide_index=True)
        with tab2:
            st.dataframe(df_agg, width="stretch", hide_index=True)

        totale_kg_generale = df_agg["Totale (kg)"].sum()
        st.success(f"**Totale generale: {totale_kg_generale:.2f} kg** su {n_giorni} giorni per {totale_persone} persone")

        # -----------------------------------------------------------------
        # Export CSV
        # -----------------------------------------------------------------
        csv_buffer = io.StringIO()
        df_agg.to_csv(csv_buffer, index=False, sep=";", decimal=",")
        st.download_button(
            "⬇️ Scarica lista della spesa (CSV)",
            data=csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="lista_spesa_cambusa.csv",
            mime="text/csv",
        )

        # -----------------------------------------------------------------
        # Export PDF (fpdf2)
        # -----------------------------------------------------------------
        try:
            from fpdf import FPDF

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(0, 10, "Lista della spesa - Cambusa", ln=True)
            pdf.set_font("Helvetica", "", 11)
            pdf.cell(
                0, 8,
                f"Partecipanti: {n_710} (7-10), {n_1114} (11-14), {n_1517} (15-17), {n_adulti} adulti"
                + (", " + ", ".join(f"{f['numero']} {f['nome']}" for f in st.session_state.fasce_extra)
                   if st.session_state.fasce_extra else "")
                + f" | Giorni: {n_giorni}",
                ln=True,
            )
            pdf.ln(4)

            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(80, 8, "Categoria", border=1)
            pdf.cell(70, 8, "Alimento", border=1)
            pdf.cell(20, 8, "kg", border=1, ln=True)
            pdf.set_font("Helvetica", "", 10)
            for _, r in df_agg.iterrows():
                pdf.cell(80, 8, str(r["Categoria"])[:40], border=1)
                pdf.cell(70, 8, str(r["Alimento"])[:35], border=1)
                pdf.cell(20, 8, f"{r['Totale (kg)']:.2f}", border=1, ln=True)

            pdf.ln(4)
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, f"Totale: {totale_kg_generale:.2f} kg", ln=True)

            pdf_bytes = bytes(pdf.output(dest="S"))
            st.download_button(
                "⬇️ Scarica lista della spesa (PDF)",
                data=pdf_bytes,
                file_name="lista_spesa_cambusa.pdf",
                mime="application/pdf",
            )
        except ImportError:
            st.caption("💡 Installa `fpdf2` (`pip install fpdf2`) per abilitare anche l'export in PDF.")

st.divider()
foot_col1, foot_col2 = st.columns(2)
with foot_col1:
    st.markdown("**🐞 Calcolatore dosi menù**")
    st.caption(
        "Strumento realizzato da *Anna Sofia Moro* per la tesina di brevetto in Branca Coccinelle (FSE)."
    )
    st.caption(
        "© 2026 Anna Sofia Moro – Tutti i diritti riservati. L'app è liberamente consultabile; "
        "per riutilizzare o adattare il codice è necessario il permesso dell'autrice."
    )
    st.caption(
        "⚠️ Le dosi e le frequenze sono indicazioni generali basate su LARN/SINU (V revisione) e "
        "Linee guida CREA 2018: non sostituiscono il parere di un nutrizionista o di un medico, "
        "in particolare in caso di allergie, intolleranze o esigenze alimentari specifiche."
    )
    st.caption("📧 Suggerimenti e segnalazioni: [annasofiamoro+cambusa@gmail.com](mailto:annasofiamoro+cambusa@gmail.com)")
    st.caption(
        "Strumento indipendente, non ufficiale dell'Associazione Italiana Guide e Scouts d'Europa Cattolici."
    )
with foot_col2:
    st.markdown("**📚 Fonti**")
    st.caption(
        "Le dosi sono basate sugli standard nazionali LARN/SINU "
        "(Società Italiana di Nutrizione Umana):"
    )
    st.caption(
        "[Standard Quantitativi delle Porzioni – SINU (PDF)]"
        "(https://sinu.it/wp-content/uploads/2025/01/Standard-Quantitativi-delle-Porzioni.pdf)"
    )
    st.caption(
        "Le frequenze di consumo seguono le Linee guida per una sana alimentazione (CREA, 2018), "
        "Tabella 9.1 (adulti) e Tabella 9.2 (bambini 7-10 anni). Sono raccomandazioni generali: "
        "nel Volo Estivo vanno adattate a durata del campo, attività fisica e disponibilità della cambusa."
    )
