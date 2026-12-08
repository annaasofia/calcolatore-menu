import streamlit as st
import pandas as pd
import io
import json
import math
import difflib
import html
import unicodedata
from datetime import datetime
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
        "Carne rossa": (80, 100, 100, 100),
        "Carne bianca": (80, 100, 100, 100),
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
# unità = "giorno" oppure "settimana". None nei numeri = nessun limite.
# Un profilo impostato a None = il gruppo non si applica a quel profilo
# (es. per le bambine carne rossa e bianca si contano insieme).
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
    "carne_rossa": {
        "nome": "Carne rossa",
        "bambini": None,
        "adulti": (None, 1, "max 1 volta a settimana", "settimana"),
    },
    "carne_bianca": {
        "nome": "Carne bianca",
        "bambini": None,
        "adulti": (None, 2, "2 volte a settimana", "settimana"),
    },
    "carne": {
        "nome": "Carne (rossa e bianca insieme)",
        "bambini": (None, 3, "3 volte a settimana (rossa e bianca insieme)", "settimana"),
        "adulti": None,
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

# A quali gruppi di frequenza appartiene ogni alimento del menù
# (il primo gruppo valido per il profilo è quello mostrato accanto all'alimento)
FREQ_ALIMENTO = {
    "Latte per colazione": ["latte"],
    "Latte per merenda": ["latte"],
    "Yogurt": ["yogurt"],
    "Formaggio freschi/Mozzarella": ["formaggi_freschi"],
    "Formaggio per insalata di riso": ["formaggi_stagionati"],
    "Formaggio stagionato": ["formaggi_stagionati"],
    "Carne rossa": ["carne_rossa", "carne"],
    "Carne bianca": ["carne_bianca", "carne"],
    "Carne conservata/Affettato/Insaccato": ["salumi"],
    "Pesce/Molluschi/Crostacei fresco/surgelato": ["pesce"],
    "Pesce conservato (Tonno)": ["pesce"],
    "Uova": ["uova"],
    "Legumi freschi": ["legumi"],
    "Legumi secchi": ["legumi"],
    "Pasta/Riso/Orzo/Farro/Polenta": ["cereali"],
    "Pasta fresca all'uovo": ["cereali"],
    "Pasta all'uovo ripiena": ["cereali"],
    "Gnocchi": ["patate"],
    "Pasta all'uovo per minestra": ["cereali"],
    "Riso per insalate": ["cereali"],
    "Pizza": ["pizza"],
    "Patate/Patate per purè/Tuberi": ["patate"],
    "Pane": ["pane"],
    "Sostituti del pane (Cracker, Grissini, Taralli)": ["forno"],
    "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)": ["forno"],
    "Verdura cruda/Insalate a foglia": ["insalata"],
    "Verdura da cuocere e ortaggi": ["verdura_cotta"],
    "Frutta fresca": ["frutta"],
    "Frutta secca a guscio e semi oleosi": ["frutta_secca"],
    "Olio extravergine/Burro": ["olio"],
    "Torte": ["dolci"],
    "Dolci al cucchiaio/Gelati/Sorbetti": ["dolci"],
    "Cioccolato/Biscotti": ["dolci"],
    "Nutella/Marmellata": ["dolci"],
    "Zucchero/Miele": ["zucchero"],
}

# ---------------------------------------------------------------------------
# ALLERGENI (i 14 allergeni da dichiarare in etichetta, Reg. UE 1169/2011)
# Per ogni alimento: "contiene" = lo contiene quasi sempre,
# "puo" = può contenerlo a seconda del prodotto o della ricetta.
# Le indicazioni sono generali: verificare sempre le etichette.
# ---------------------------------------------------------------------------
ALLERGENI = {
    "glutine": "Glutine (celiachia)",
    "latte": "Latte e lattosio",
    "uova": "Uova",
    "pesce": "Pesce",
    "crostacei": "Crostacei",
    "molluschi": "Molluschi",
    "frutta_guscio": "Frutta a guscio",
    "arachidi": "Arachidi",
    "soia": "Soia",
    "sedano": "Sedano",
    "senape": "Senape",
    "sesamo": "Sesamo",
    "solfiti": "Solfiti",
    "lupini": "Lupini",
}

ALLERGENI_ALIMENTO = {
    "Latte per colazione": {"contiene": ["latte"]},
    "Latte per merenda": {"contiene": ["latte"]},
    "Yogurt": {"contiene": ["latte"]},
    "Formaggio freschi/Mozzarella": {"contiene": ["latte"]},
    "Formaggio per insalata di riso": {"contiene": ["latte"]},
    "Formaggio stagionato": {"contiene": ["latte"]},
    "Carne rossa": {"puo": ["glutine", "uova", "latte"],
                    "nota": "Solo per preparati come polpette o hamburger confezionati."},
    "Carne bianca": {"puo": ["glutine", "uova"],
                     "nota": "Solo se impanata (es. cotoletta)."},
    "Carne conservata/Affettato/Insaccato": {"puo": ["latte", "glutine", "senape", "solfiti"]},
    "Pesce/Molluschi/Crostacei fresco/surgelato": {"contiene": ["pesce"], "puo": ["crostacei", "molluschi", "glutine"],
                                                   "nota": "Crostacei e molluschi se presenti nel piatto; glutine nei bastoncini impanati."},
    "Pesce conservato (Tonno)": {"contiene": ["pesce"]},
    "Uova": {"contiene": ["uova"]},
    "Legumi freschi": {"puo": ["soia", "lupini"]},
    "Legumi secchi": {"puo": ["soia", "lupini"]},
    "Pasta/Riso/Orzo/Farro/Polenta": {"contiene": ["glutine"],
                                      "nota": "Pasta, orzo e farro contengono glutine; riso e polenta ne sono naturalmente privi."},
    "Pasta fresca all'uovo": {"contiene": ["glutine", "uova"]},
    "Pasta all'uovo ripiena": {"contiene": ["glutine", "uova"], "puo": ["latte", "soia", "sedano"]},
    "Gnocchi": {"contiene": ["glutine"], "puo": ["uova", "latte"]},
    "Pasta all'uovo per minestra": {"contiene": ["glutine", "uova"]},
    "Riso per insalate": {},
    "Pizza": {"contiene": ["glutine", "latte"]},
    "Patate/Patate per purè/Tuberi": {"puo": ["latte"], "nota": "Il purè di solito contiene latte e burro."},
    "Pane": {"contiene": ["glutine"], "puo": ["sesamo", "soia", "latte"]},
    "Sostituti del pane (Cracker, Grissini, Taralli)": {"contiene": ["glutine"], "puo": ["sesamo", "soia", "latte", "frutta_guscio"]},
    "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)": {
        "contiene": ["glutine"], "puo": ["latte", "uova", "frutta_guscio", "soia"]},
    "Verdura cruda/Insalate a foglia": {"puo": ["sedano"]},
    "Verdura da cuocere e ortaggi": {"puo": ["sedano"]},
    "Frutta fresca": {},
    "Frutta secca a guscio e semi oleosi": {"contiene": ["frutta_guscio"], "puo": ["arachidi", "sesamo"]},
    "Succhi di frutta": {},
    "Spremute/Succhi di frutta": {},
    "Olio extravergine/Burro": {"puo": ["latte"], "nota": "Il burro contiene latte."},
    "Torte": {"contiene": ["glutine", "uova", "latte"], "puo": ["frutta_guscio", "soia"]},
    "Dolci al cucchiaio/Gelati/Sorbetti": {"contiene": ["latte"], "puo": ["uova", "frutta_guscio", "glutine", "soia"]},
    "Cioccolato/Biscotti": {"puo": ["latte", "glutine", "uova", "frutta_guscio", "soia", "arachidi"]},
    "Zucchero/Miele": {},
    "Nutella/Marmellata": {"puo": ["latte", "frutta_guscio", "soia"],
                           "nota": "Le creme spalmabili contengono di solito latte e nocciole."},
    "Sugo per pasta (Ragù, Pesto, Panna)": {"puo": ["latte", "frutta_guscio", "sedano"],
                                            "nota": "Pesto: formaggio e frutta a guscio; panna: latte; ragù: spesso sedano."},
    "Passata di pomodoro per pasta": {},
    "Tè per colazione": {},
}

# ---------------------------------------------------------------------------
# UNITÀ DI ACQUISTO per la lista della spesa: (descrizione, grammi per unità)
# Gli alimenti non elencati vengono indicati in kg.
# ---------------------------------------------------------------------------
UNITA_ACQUISTO = {
    "Latte per colazione": ("litri", 1000),
    "Latte per merenda": ("litri", 1000),
    "Yogurt": ("vasetti da 125 g", 125),
    "Formaggio freschi/Mozzarella": ("mozzarelle da 125 g", 125),
    "Uova": ("uova", 50),
    "Pesce conservato (Tonno)": ("scatolette da 80 g", 80),
    "Legumi freschi": ("barattoli da 240 g sgocciolati", 240),
    "Legumi secchi": ("pacchi da 500 g", 500),
    "Pasta/Riso/Orzo/Farro/Polenta": ("pacchi da 500 g", 500),
    "Pasta fresca all'uovo": ("confezioni da 250 g", 250),
    "Pasta all'uovo ripiena": ("confezioni da 250 g", 250),
    "Gnocchi": ("confezioni da 500 g", 500),
    "Pasta all'uovo per minestra": ("pacchi da 250 g", 250),
    "Riso per insalate": ("pacchi da 1 kg", 1000),
    "Passata di pomodoro per pasta": ("bottiglie da 700 g", 700),
    "Olio extravergine/Burro": ("litri", 920),
    "Succhi di frutta": ("brick da 200 ml", 200),
    "Spremute/Succhi di frutta": ("litri", 1000),
    "Tè per colazione": ("litri di tè", 1000),
}

# ---------------------------------------------------------------------------
# PIATTI COMPOSTI: un piatto aggiunge al menù tutti i suoi componenti
# ---------------------------------------------------------------------------
PIATTI = {
    "Pasta al pomodoro": ["Pasta/Riso/Orzo/Farro/Polenta", "Passata di pomodoro per pasta", "Olio extravergine/Burro"],
    "Pasta al ragù": ["Pasta/Riso/Orzo/Farro/Polenta", "Sugo per pasta (Ragù, Pesto, Panna)"],
    "Pasta al pesto": ["Pasta/Riso/Orzo/Farro/Polenta", "Sugo per pasta (Ragù, Pesto, Panna)"],
    "Gnocchi al pomodoro": ["Gnocchi", "Passata di pomodoro per pasta", "Olio extravergine/Burro"],
    "Insalata di riso": ["Riso per insalate", "Formaggio per insalata di riso", "Pesce conservato (Tonno)",
                         "Olio extravergine/Burro"],
    "Minestrone con pasta": ["Verdura da cuocere e ortaggi", "Pasta all'uovo per minestra", "Olio extravergine/Burro"],
    "Pasta e fagioli": ["Pasta all'uovo per minestra", "Legumi freschi", "Olio extravergine/Burro"],
    "Pollo con patate al forno": ["Carne bianca", "Patate/Patate per purè/Tuberi", "Olio extravergine/Burro"],
    "Hamburger con pane e insalata": ["Carne rossa", "Pane", "Verdura cruda/Insalate a foglia"],
    "Pesce con verdure": ["Pesce/Molluschi/Crostacei fresco/surgelato", "Verdura da cuocere e ortaggi",
                          "Olio extravergine/Burro"],
    "Frittata con verdure": ["Uova", "Verdura da cuocere e ortaggi", "Olio extravergine/Burro"],
    "Panino al prosciutto": ["Pane", "Carne conservata/Affettato/Insaccato"],
    "Colazione latte e biscotti": ["Latte per colazione",
                                   "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)"],
    "Colazione latte, pane e marmellata": ["Latte per colazione", "Pane", "Nutella/Marmellata"],
    "Merenda yogurt e frutta": ["Yogurt", "Frutta fresca"],
    "Merenda pane e cioccolato": ["Pane", "Cioccolato/Biscotti"],
}

# Nomi brevi usati nella griglia del menù
NOMI_BREVI = {
    "Formaggio freschi/Mozzarella": "Formaggio fresco",
    "Formaggio per insalata di riso": "Formaggio a cubetti",
    "Carne conservata/Affettato/Insaccato": "Salumi",
    "Pesce/Molluschi/Crostacei fresco/surgelato": "Pesce",
    "Pesce conservato (Tonno)": "Tonno",
    "Pasta/Riso/Orzo/Farro/Polenta": "Pasta/riso",
    "Patate/Patate per purè/Tuberi": "Patate",
    "Sostituti del pane (Cracker, Grissini, Taralli)": "Cracker/grissini",
    "Prodotti da forno dolci (Brioche, Croissant, Cornetto, Cereali, Fette biscottate)": "Prodotti da forno dolci",
    "Verdura cruda/Insalate a foglia": "Insalata",
    "Verdura da cuocere e ortaggi": "Verdura cotta",
    "Frutta secca a guscio e semi oleosi": "Frutta secca",
    "Spremute/Succhi di frutta": "Spremuta",
    "Olio extravergine/Burro": "Olio",
    "Dolci al cucchiaio/Gelati/Sorbetti": "Budino/gelato",
    "Sugo per pasta (Ragù, Pesto, Panna)": "Sugo",
    "Passata di pomodoro per pasta": "Passata di pomodoro",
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
    "Carne rossa": ["manzo", "vitello", "maiale", "agnello", "cavallo", "hamburger", "polpette", "spezzatino",
                    "arrosto", "bistecca", "macinato", "fettina", "carne rossa"],
    "Carne bianca": ["pollo", "tacchino", "coniglio", "petto di pollo", "cosce di pollo", "cotoletta",
                     "fesa di tacchino", "bocconcini di pollo", "scaloppine", "carne bianca"],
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
CHIAVI_PARTECIPANTI = ["n_710", "n_1114", "n_1517", "n_adulti", "n_giorni"]

# Mappa alimento -> categoria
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


def gruppi_di(cibo):
    return FREQ_ALIMENTO.get(cibo, [])


def testo_frequenza(cibo, profilo):
    for gruppo in gruppi_di(cibo):
        dati = FREQUENZE[gruppo][profilo]
        if dati:
            return dati[2]
    return "nessuna indicazione di frequenza"


def nome_breve(cibo):
    return NOMI_BREVI.get(cibo, cibo)


def allergeni_di(cibo):
    a = ALLERGENI_ALIMENTO.get(cibo, {})
    return a.get("contiene", []), a.get("puo", []), a.get("nota", "")


def testo_allergeni(cibo):
    contiene, puo, _ = allergeni_di(cibo)
    parti = []
    if contiene:
        parti.append("contiene " + ", ".join(ALLERGENI[x].lower() for x in contiene))
    if puo:
        parti.append("può contenere " + ", ".join(ALLERGENI[x].lower() for x in puo))
    return " · ".join(parti) if parti else "nessun allergene principale"


def avvisi_allergeni(cibo, conteggi):
    """Testo degli avvisi per gli allergeni del cibo che riguardano qualcuno del gruppo."""
    contiene, puo, _ = allergeni_di(cibo)
    avvisi = [f"⚠️ {ALLERGENI[a]} ({conteggi[a]})" for a in contiene if conteggi.get(a, 0) > 0]
    avvisi += [f"❓ può contenere {ALLERGENI[a].lower()} ({conteggi[a]})" for a in puo if conteggi.get(a, 0) > 0]
    return avvisi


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
    """Mostra dosi, frequenze e allergeni di una voce del menù."""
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

    if gruppi_di(cibo):
        st.markdown("**Quante volte?**")
        f1, f2 = st.columns(2)
        f1.info(f"👧 **Bambine/i:** {testo_frequenza(cibo, 'bambini')}")
        f2.info(f"🧑 **Adulti:** {testo_frequenza(cibo, 'adulti')}")
        gruppo = gruppi_di(cibo)[-1]
        altri = [c for c, gg in FREQ_ALIMENTO.items() if gruppo in gg and c != cibo]
        if altri:
            st.caption(f"La frequenza del gruppo «{FREQUENZE[gruppo]['nome']}» vale insieme a: " + "; ".join(altri))
    else:
        st.info("Per questo alimento le linee guida non danno una frequenza specifica: è un condimento o va usato con moderazione.")

    contiene, puo, nota = allergeni_di(cibo)
    st.markdown("**Allergeni**")
    if not contiene and not puo:
        st.caption("Nessuno dei 14 allergeni principali.")
    else:
        if contiene:
            st.warning("⚠️ Contiene: " + ", ".join(ALLERGENI[a] for a in contiene))
        if puo:
            st.caption("❓ Può contenere: " + ", ".join(ALLERGENI[a] for a in puo))
        if nota:
            st.caption(nota)
    st.caption("Indicazioni generali: controlla sempre l'etichetta del prodotto che compri.")


def volte(n):
    return f"{n} volta" if n == 1 else f"{n} volte"


def giorni_di(item, n_giorni):
    g = item.get("giorno", 0)
    if g == 0:
        return list(range(1, n_giorni + 1))
    return [g] if g <= n_giorni else []


def nuovo_item(cibo, giorno, pasto, piatto=None):
    categoria = CATEGORIA_DI[cibo]
    d710, d1114, d1517, da = menu[categoria][cibo]
    return {"giorno": giorno, "pasto": pasto, "categoria": categoria, "cibo": cibo, "piatto": piatto,
            "dose_710": d710, "dose_1114": d1114, "dose_1517": d1517, "dose_a": da}


def controllo_frequenze(menu_items, n_giorni, profilo):
    """Conta quante volte compare ogni gruppo (un pasto = una volta) e confronta con le frequenze."""
    occorrenze = defaultdict(set)  # gruppo -> {(giorno, pasto)}
    for item in menu_items:
        for gruppo in gruppi_di(item["cibo"]):
            for d in giorni_di(item, n_giorni):
                occorrenze[gruppo].add((d, item["pasto"]))

    righe = []
    n_settimane = math.ceil(n_giorni / 7)
    for gruppo, info in FREQUENZE.items():
        if info[profilo] is None:
            continue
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


def da_comprare(cibo, grammi):
    """Quantità da comprare in unità pratiche (litri, vasetti, uova, pacchi...), arrotondata per eccesso."""
    if grammi <= 0:
        return "-"
    if cibo in UNITA_ACQUISTO:
        unita, g_unita = UNITA_ACQUISTO[cibo]
        n = math.ceil(grammi / g_unita - 1e-9)
        testo = f"{n} {unita}"
        if cibo == "Uova":
            testo += f" ({math.ceil(n / 6)} confezioni da 6)"
        return testo
    kg = math.ceil(grammi / 100 - 1e-9) / 10
    return f"{kg:.1f} kg".replace(".", ",")


def griglia_menu(menu_items, n_giorni):
    """Tabella pasti x giorni; i piatti composti compaiono con il loro nome."""
    celle = {(p, d): [] for p in PASTI for d in range(1, n_giorni + 1)}
    for item in menu_items:
        etichetta = item.get("piatto") or nome_breve(item["cibo"])
        for d in giorni_di(item, n_giorni):
            if etichetta not in celle[(item["pasto"], d)]:
                celle[(item["pasto"], d)].append(etichetta)
    righe = []
    for p in PASTI:
        riga = {"Pasto": p}
        for d in range(1, n_giorni + 1):
            riga[f"Giorno {d}"] = "\n".join(celle[(p, d)])
        righe.append(riga)
    return pd.DataFrame(righe)


def griglia_html(df):
    stile_cella = "border:1px solid #d0d0d5;padding:6px 8px;vertical-align:top;font-size:0.85rem;"
    intest = "".join(f"<th style='{stile_cella}background:#f0f0f3;text-align:left'>{html.escape(c)}</th>"
                     for c in df.columns)
    corpo = ""
    for _, r in df.iterrows():
        celle = "".join(
            f"<td style='{stile_cella}{'font-weight:600;' if c == 'Pasto' else ''}'>"
            + "<br>".join(html.escape(x) for x in str(r[c]).split("\n")) + "</td>"
            for c in df.columns
        )
        corpo += f"<tr>{celle}</tr>"
    return (f"<div style='overflow-x:auto'><table style='border-collapse:collapse;width:100%'>"
            f"<thead><tr>{intest}</tr></thead><tbody>{corpo}</tbody></table></div>")


def pdf_testo(testo):
    """Il font standard del PDF accetta solo caratteri Latin-1: sostituisce gli altri."""
    sostituzioni = {"–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "…": "...", "≤": "<="}
    for a, b in sostituzioni.items():
        testo = str(testo).replace(a, b)
    return testo.encode("latin-1", "replace").decode("latin-1")


def pdf_griglia(df, n_giorni, sottotitolo):
    from fpdf import FPDF

    pdf = FPDF(orientation="L", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    colonne_giorni = [c for c in df.columns if c != "Pasto"]
    for inizio in range(0, len(colonne_giorni), 7):
        blocco = colonne_giorni[inizio:inizio + 7]
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 15)
        titolo = "Menù del Volo Estivo"
        if len(colonne_giorni) > 7:
            titolo += f" - settimana {inizio // 7 + 1}"
        pdf.cell(0, 9, pdf_testo(titolo), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(0, 6, pdf_testo(sottotitolo), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 10.5)
        larghezze = (25,) + (36,) * len(blocco)
        with pdf.table(col_widths=larghezze, width=min(277, sum(larghezze)), line_height=6,
                       text_align="LEFT", align="LEFT", padding=2.5) as tabella:
            riga = tabella.row()
            for c in ["Pasto"] + blocco:
                riga.cell(pdf_testo(c))
            for _, r in df.iterrows():
                riga = tabella.row()
                for c in ["Pasto"] + blocco:
                    riga.cell(pdf_testo(r[c]))
    return bytes(pdf.output())


def excel_menu(griglia, lista_spesa):
    from openpyxl.styles import Alignment, Font, PatternFill

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        griglia.to_excel(writer, sheet_name="Menù", index=False)
        lista_spesa.to_excel(writer, sheet_name="Lista della spesa", index=False)
        for nome_foglio, larghezza_default in [("Menù", 24), ("Lista della spesa", 22)]:
            ws = writer.sheets[nome_foglio]
            for cella in ws[1]:
                cella.font = Font(bold=True)
                cella.fill = PatternFill("solid", fgColor="EDEDF2")
            for colonna in ws.columns:
                lettera = colonna[0].column_letter
                ws.column_dimensions[lettera].width = larghezza_default
                for cella in colonna:
                    cella.alignment = Alignment(wrap_text=True, vertical="top")
        writer.sheets["Lista della spesa"].column_dimensions["B"].width = 45
        writer.sheets["Lista della spesa"].column_dimensions["E"].width = 34
        writer.sheets["Menù"].column_dimensions["A"].width = 13
    return buffer.getvalue()


def dati_da_salvare():
    return {
        "app": "Calcolatore dosi menù",
        "versione": 2,
        "salvato_il": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "partecipanti": {k: st.session_state[k] for k in CHIAVI_PARTECIPANTI},
        "profilo": st.session_state["profilo"],
        "fasce_extra": st.session_state.fasce_extra,
        "allergie": {a: st.session_state[f"all_{a}"] for a in ALLERGENI},
        "piatti_personalizzati": st.session_state.piatti_custom,
        "menu": [{"giorno": it.get("giorno", 0), "pasto": it["pasto"], "cibo": it["cibo"],
                  "piatto": it.get("piatto")} for it in st.session_state.menu_items],
    }


def applica_menu_salvato(dati):
    """Ripristina un menù salvato. Restituisce gli alimenti che non è stato possibile caricare."""
    p = dati.get("partecipanti", {})
    for k in CHIAVI_PARTECIPANTI:
        st.session_state[k] = max(1 if k == "n_giorni" else 0, int(p.get(k, 1 if k == "n_giorni" else 0)))
    if dati.get("profilo") in PROFILI:
        st.session_state["profilo"] = dati["profilo"]
    st.session_state.fasce_extra = [
        {"nome": str(f["nome"]), "numero": int(f["numero"]), "percentuale": int(f["percentuale"])}
        for f in dati.get("fasce_extra", [])
    ]
    for a in ALLERGENI:
        st.session_state[f"all_{a}"] = int(dati.get("allergie", {}).get(a, 0))
    st.session_state.piatti_custom = {
        str(nome): [c for c in comp if c in CATEGORIA_DI]
        for nome, comp in dati.get("piatti_personalizzati", {}).items()
    }
    items, scartati = [], []
    for it in dati.get("menu", []):
        cibo = it.get("cibo")
        if cibo in CATEGORIA_DI and it.get("pasto") in PASTI:
            items.append(nuovo_item(cibo, int(it.get("giorno", 0)), it["pasto"], it.get("piatto")))
        else:
            scartati.append(str(cibo))
    st.session_state.menu_items = items
    return scartati


# ---------------------------------------------------------------------------
# Pagina
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Calcolatore dosi menù", page_icon="🍽️", layout="wide")

# Mantiene i valori dei campi anche quando si passa da una modalità all'altra
for _k in CHIAVI_PARTECIPANTI + ["profilo"] + [f"all_{a}" for a in ALLERGENI]:
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]

st.session_state.setdefault("menu_items", [])     # elementi del menù
st.session_state.setdefault("fasce_extra", [])    # fasce d'età personalizzate
st.session_state.setdefault("piatti_custom", {})  # piatti creati dall'utente
st.session_state.setdefault("alimento_scelto", None)  # voce aperta nella consultazione
for _k in CHIAVI_PARTECIPANTI:
    st.session_state.setdefault(_k, 1 if _k == "n_giorni" else 0)
st.session_state.setdefault("profilo", "bambini")
for _a in ALLERGENI:
    st.session_state.setdefault(f"all_{_a}", 0)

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
    MOD_MENU: "Costruisci il menù di più giorni e più pasti, controlla frequenze e allergeni, "
              "stampa la griglia e scarica la lista della spesa.",
    MOD_CONSULTA: "Cerca un alimento e scopri dosi, allergeni e quante volte a settimana è consigliato.",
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
        f"adulti: **{testo_frequenza(cibo_s, 'adulti')}** · Allergeni: {testo_allergeni(cibo_s)}"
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
        st.success(f"Totale: {totale_s} g = {totale_s/1000:.2f} kg · Da comprare: {da_comprare(cibo_s, totale_s)}")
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
            st.caption(f"{len(trovati)} risultati — clicca su una voce per vedere dosi, frequenze e allergeni")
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
            [{"Gruppo": g["nome"],
              "Bambine/i": g["bambini"][2] if g["bambini"] else "vedi «Carne (rossa e bianca insieme)»",
              "Adulti": g["adulti"][2] if g["adulti"] else "vedi carne rossa e carne bianca"}
             for g in FREQUENZE.values()]
        )
        st.dataframe(tab_freq, width="stretch", hide_index=True)

# ===========================================================================
# MODALITÀ 2 — MENÙ COMPLETO
# ===========================================================================
else:

    # -----------------------------------------------------------------
    # SALVA / RIPRENDI
    # -----------------------------------------------------------------
    with st.expander("💾 Salva o riprendi un menù"):
        st.caption(
            "Salva il menù sul tuo dispositivo per riprenderlo più tardi, condividerlo con le altre capo "
            "o riusarlo l'anno prossimo. Il file contiene partecipanti, allergie, piatti e menù."
        )
        file_menu = st.file_uploader("Carica un menù salvato (.json)", type=["json"], key="uploader_menu")
        if file_menu is not None and st.session_state.get("menu_caricato_id") != file_menu.file_id:
            try:
                dati_caricati = json.loads(file_menu.getvalue().decode("utf-8"))
                scartati = applica_menu_salvato(dati_caricati)
                st.session_state.menu_caricato_id = file_menu.file_id
                messaggio = f"✅ Menù caricato ({len(st.session_state.menu_items)} alimenti)."
                if scartati:
                    messaggio += " Non riconosciuti e quindi saltati: " + ", ".join(sorted(set(scartati)))
                st.session_state.msg_caricamento = messaggio
                st.rerun()
            except (ValueError, KeyError, TypeError):
                st.error("Il file non sembra un menù salvato con questa app.")
        if st.session_state.get("msg_caricamento"):
            st.success(st.session_state.pop("msg_caricamento"))
        st.download_button(
            "⬇️ Salva il menù attuale",
            data=json.dumps(dati_da_salvare(), ensure_ascii=False, indent=2).encode("utf-8"),
            file_name="menu_volo_estivo.json",
            mime="application/json",
            key="salva_menu_alto",
        )

    # -----------------------------------------------------------------
    # 1. PARTECIPANTI E GIORNI
    # -----------------------------------------------------------------
    st.header("1️⃣ Partecipanti e durata")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        n_710 = st.number_input("Bambine/i 7-10:", min_value=0, step=1, key="n_710")
    with col2:
        n_1114 = st.number_input("Ragazzi/e 11-14:", min_value=0, step=1, key="n_1114")
    with col3:
        n_1517 = st.number_input("Ragazzi/e 15-17:", min_value=0, step=1, key="n_1517")
    with col4:
        n_adulti = st.number_input("Adulti / Capi:", min_value=0, step=1, key="n_adulti")
    with col5:
        n_giorni = st.number_input("Numero di giorni (volo estivo):", min_value=1, step=1, key="n_giorni")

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

    conteggi_allergie = {a: st.session_state[f"all_{a}"] for a in ALLERGENI}
    n_con_allergie = sum(1 for v in conteggi_allergie.values() if v > 0)
    titolo_allergie = "⚠️ Allergie e intolleranze" + (f" ({n_con_allergie} segnalate)" if n_con_allergie else "")
    with st.expander(titolo_allergie):
        st.caption(
            "Indica quante persone hanno ciascuna allergia o intolleranza: gli alimenti del menù che "
            "contengono quell'allergene verranno segnalati. Una persona con più allergie va contata in ognuna."
        )
        colonne_all = st.columns(4)
        for i, (a, etichetta) in enumerate(ALLERGENI.items()):
            with colonne_all[i % 4]:
                st.number_input(etichetta, min_value=0, step=1, key=f"all_{a}")
        conteggi_allergie = {a: st.session_state[f"all_{a}"] for a in ALLERGENI}

    st.caption(f"Totale partecipanti: **{totale_persone}** · Durata: **{n_giorni} giorni**")

    profilo = st.radio(
        "Frequenze di riferimento per il controllo:",
        list(PROFILI.keys()),
        format_func=lambda k: PROFILI[k],
        horizontal=True,
        key="profilo",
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

    tipo_aggiunta = st.radio(
        "Cosa vuoi aggiungere?", ["Alimento singolo", "Piatto composto"], horizontal=True, key="tipo_aggiunta"
    )
    tutti_i_piatti = {**PIATTI, **st.session_state.piatti_custom}

    OPZIONI_GIORNO = [0] + list(range(1, n_giorni + 1))
    mc0, mc1, mc2, mc3 = st.columns([2, 2, 4, 1])
    with mc0:
        giorno = st.selectbox(
            "Giorno:", OPZIONI_GIORNO,
            format_func=lambda g: "Tutti i giorni" if g == 0 else f"Giorno {g}",
        )
    with mc1:
        pasto = st.selectbox("Pasto:", PASTI)

    if tipo_aggiunta == "Alimento singolo":
        with mc2:
            sc1, sc2 = st.columns(2)
            categoria = sc1.selectbox("Categoria:", list(menu.keys()))
            cibo = sc2.selectbox("Alimento:", list(menu[categoria].keys()))
        with mc3:
            st.write("")
            st.write("")
            if st.button("➕ Aggiungi", key="aggiungi_alimento"):
                st.session_state.menu_items.append(nuovo_item(cibo, giorno, pasto))
                st.rerun()
        avvisi = avvisi_allergeni(cibo, conteggi_allergie)
        st.caption(
            f"📆 {cibo}: consigliato **{testo_frequenza(cibo, profilo)}**"
            + (" · " + " ".join(avvisi) if avvisi else "")
        )
    else:
        with mc2:
            piatto_scelto = st.selectbox("Piatto:", list(tutti_i_piatti.keys()))
        with mc3:
            st.write("")
            st.write("")
            if st.button("➕ Aggiungi", key="aggiungi_piatto"):
                for componente in tutti_i_piatti[piatto_scelto]:
                    st.session_state.menu_items.append(nuovo_item(componente, giorno, pasto, piatto_scelto))
                st.rerun()
        componenti = tutti_i_piatti[piatto_scelto]
        avvisi_piatto = sorted({a for c in componenti for a in avvisi_allergeni(c, conteggi_allergie)})
        st.caption(
            "🍽️ Aggiunge: " + ", ".join(nome_breve(c) for c in componenti)
            + (" · " + " ".join(avvisi_piatto) if avvisi_piatto else "")
        )

    with st.expander("✏️ Crea un piatto personalizzato"):
        pc1, pc2, pc3 = st.columns([3, 5, 1])
        with pc1:
            nome_piatto = st.text_input("Nome del piatto", key="nome_piatto_input", placeholder="Es. Polenta e spezzatino")
        with pc2:
            componenti_nuovi = st.multiselect("Alimenti che lo compongono", list(CATEGORIA_DI.keys()),
                                              key="componenti_piatto_input")
        with pc3:
            st.write("")
            st.write("")
            if st.button("Salva", key="salva_piatto"):
                if nome_piatto.strip() and componenti_nuovi:
                    st.session_state.piatti_custom[nome_piatto.strip()] = list(componenti_nuovi)
                    st.rerun()
                else:
                    st.warning("Dai un nome al piatto e scegli almeno un alimento.")
        for nome_p, comp in list(st.session_state.piatti_custom.items()):
            pr1, pr2 = st.columns([6, 1])
            pr1.write(f"**{nome_p}** — " + ", ".join(nome_breve(c) for c in comp))
            if pr2.button("🗑️", key=f"del_piatto_{nome_p}"):
                del st.session_state.piatti_custom[nome_p]
                st.rerun()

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
                        avvisi = avvisi_allergeni(item["cibo"], conteggi_allergie)
                        rc1.write(
                            f"- {item['cibo']}"
                            + (f" _(piatto: {item['piatto']})_" if item.get("piatto") else f" _{item['categoria']}_")
                            + f" ({item['dose_710']} g · 7-10 | {item['dose_1114']} g · 11-14 | "
                            f"{item['dose_1517']} g · 15-17 | {item['dose_a']} g · adulto) "
                            f"— 📆 {testo_frequenza(item['cibo'], profilo)}"
                            + ("  \n  " + " ".join(avvisi) if avvisi else "")
                        )
                        if rc2.button("🗑️", key=f"del_item_{i}"):
                            st.session_state.menu_items.pop(i)
                            st.rerun()
        if st.button("🧹 Svuota tutto il menù"):
            st.session_state.menu_items = []
            st.rerun()

        # Riepilogo allergeni
        allergie_attive = [a for a, n in conteggi_allergie.items() if n > 0]
        if allergie_attive:
            righe_all = []
            for a in allergie_attive:
                contengono = sorted({nome_breve(it["cibo"]) for it in st.session_state.menu_items
                                     if a in allergeni_di(it["cibo"])[0]})
                possono = sorted({nome_breve(it["cibo"]) for it in st.session_state.menu_items
                                  if a in allergeni_di(it["cibo"])[1]})
                righe_all.append({"Allergene": ALLERGENI[a], "Persone": conteggi_allergie[a],
                                  "⚠️ Contengono": ", ".join(contengono) or "—",
                                  "❓ Possono contenere": ", ".join(possono) or "—"})
            st.markdown("**⚠️ Allergeni nel menù**")
            st.caption("Per questi alimenti prepara un'alternativa per le persone indicate, "
                       "e controlla l'etichetta di quelli che «possono contenere» l'allergene.")
            st.dataframe(pd.DataFrame(righe_all), width="stretch", hide_index=True)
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
        scarsi = df_freq[df_freq["Stato"].str.startswith("🔻")].drop(columns="Presente")
        st.markdown("**Gruppi presenti nel menù**")
        st.dataframe(presenti, width="stretch", hide_index=True)
        if len(scarsi):
            with st.expander(f"🔻 Gruppi assenti o sotto il consigliato ({len(scarsi)})"):
                st.caption("Utile per completare il menù: questi gruppi compaiono meno volte di quanto consigliato.")
                st.dataframe(scarsi, width="stretch", hide_index=True)

    st.divider()

    # ---------------------------------------------------------------------------
    # Calcolo totali (serve sia alla griglia/Excel sia alla lista della spesa)
    # ---------------------------------------------------------------------------
    righe = []
    for item in st.session_state.menu_items:
        n_volte = len(giorni_di(item, n_giorni))
        if n_volte == 0:
            continue
        totale_persone_g = (
            n_710 * item["dose_710"] + n_1114 * item["dose_1114"]
            + n_1517 * item["dose_1517"] + n_adulti * item["dose_a"]
        )
        for f in st.session_state.fasce_extra:
            totale_persone_g += f["numero"] * item["dose_a"] * (f["percentuale"] / 100)
        totale_g = totale_persone_g * n_volte
        g = item.get("giorno", 0)
        righe.append({
            "Giorno": "Tutti" if g == 0 else str(g),
            "Pasto": item["pasto"],
            "Categoria": item["categoria"],
            "Alimento": item["cibo"],
            "Totale (g)": round(totale_g, 1),
            "Totale (kg)": round(totale_g / 1000, 2),
        })
    df = pd.DataFrame(righe, columns=["Giorno", "Pasto", "Categoria", "Alimento", "Totale (g)", "Totale (kg)"])
    df_agg = (
        df.groupby(["Categoria", "Alimento"], as_index=False)[["Totale (g)", "Totale (kg)"]]
        .sum()
        .sort_values(["Categoria", "Alimento"])
    )
    df_agg["Da comprare"] = [da_comprare(a, g) for a, g in zip(df_agg["Alimento"], df_agg["Totale (g)"])]
    descrizione_gruppo = (
        f"{totale_persone} partecipanti · {n_giorni} giorni · "
        f"{n_710} bambine/i 7-10, {n_1114} ragazze/i 11-14, {n_1517} ragazze/i 15-17, {n_adulti} adulti"
    )

    # ---------------------------------------------------------------------------
    # 4. GRIGLIA DEL MENÙ
    # ---------------------------------------------------------------------------
    st.header("4️⃣ Griglia del menù")

    if not st.session_state.menu_items:
        st.info("La griglia comparirà quando avrai aggiunto alimenti al menù.")
    else:
        griglia = griglia_menu(st.session_state.menu_items, n_giorni)
        st.markdown(griglia_html(griglia), unsafe_allow_html=True)
        st.write("")
        gd1, gd2 = st.columns(2)
        with gd1:
            try:
                st.download_button(
                    "🖨️ Scarica la griglia (PDF da stampare)",
                    data=pdf_griglia(griglia, n_giorni, descrizione_gruppo),
                    file_name="griglia_menu.pdf",
                    mime="application/pdf",
                    width="stretch",
                )
            except ImportError:
                st.caption("💡 Installa `fpdf2` per scaricare la griglia in PDF.")
        with gd2:
            try:
                st.download_button(
                    "📊 Scarica menù e lista della spesa (Excel)",
                    data=excel_menu(griglia, df_agg),
                    file_name="menu_volo_estivo.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    width="stretch",
                )
            except ImportError:
                st.caption("💡 Installa `openpyxl` per scaricare il file Excel.")

    st.divider()

    # ---------------------------------------------------------------------------
    # 5. TOTALI E LISTA DELLA SPESA
    # ---------------------------------------------------------------------------
    st.header("5️⃣ Totali e lista della spesa")

    if not st.session_state.menu_items:
        st.warning("Aggiungi almeno un alimento al menù per calcolare i totali.")
    else:
        tab1, tab2 = st.tabs(["🛒 Lista della spesa", "📋 Per pasto"])
        with tab1:
            st.dataframe(df_agg, width="stretch", hide_index=True)
            st.caption("«Da comprare» è arrotondato per eccesso alla confezione intera.")
        with tab2:
            st.dataframe(df, width="stretch", hide_index=True)

        totale_kg_generale = df_agg["Totale (kg)"].sum()
        st.success(f"**Totale generale: {totale_kg_generale:.2f} kg** su {n_giorni} giorni per {totale_persone} persone")

        ec1, ec2, ec3 = st.columns(3)
        # Export CSV
        csv_buffer = io.StringIO()
        df_agg.to_csv(csv_buffer, index=False, sep=";", decimal=",")
        ec1.download_button(
            "⬇️ Lista della spesa (CSV)",
            data=csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="lista_spesa_cambusa.csv",
            mime="text/csv",
            width="stretch",
        )

        # Export PDF (fpdf2)
        try:
            from fpdf import FPDF

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(0, 10, "Lista della spesa - Cambusa", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(
                0, 6,
                pdf_testo(
                    descrizione_gruppo
                    + ("; " + ", ".join(f"{f['numero']} {f['nome']}" for f in st.session_state.fasce_extra)
                       if st.session_state.fasce_extra else "")
                ),
                new_x="LMARGIN", new_y="NEXT",
            )
            pdf.ln(3)
            pdf.set_font("Helvetica", "", 9)
            with pdf.table(col_widths=(45, 75, 20, 50), text_align="LEFT", line_height=5) as tabella:
                riga = tabella.row()
                for h in ["Categoria", "Alimento", "kg", "Da comprare"]:
                    riga.cell(h)
                for _, r in df_agg.iterrows():
                    riga = tabella.row()
                    riga.cell(pdf_testo(r["Categoria"]))
                    riga.cell(pdf_testo(r["Alimento"]))
                    riga.cell(f"{r['Totale (kg)']:.2f}".replace(".", ","))
                    riga.cell(pdf_testo(r["Da comprare"]))
            pdf.ln(4)
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, f"Totale: {totale_kg_generale:.2f} kg".replace(".", ","), new_x="LMARGIN", new_y="NEXT")

            ec2.download_button(
                "⬇️ Lista della spesa (PDF)",
                data=bytes(pdf.output()),
                file_name="lista_spesa_cambusa.pdf",
                mime="application/pdf",
                width="stretch",
            )
        except ImportError:
            ec2.caption("💡 Installa `fpdf2` (`pip install fpdf2`) per abilitare anche l'export in PDF.")

        ec3.download_button(
            "💾 Salva il menù (per riprenderlo)",
            data=json.dumps(dati_da_salvare(), ensure_ascii=False, indent=2).encode("utf-8"),
            file_name="menu_volo_estivo.json",
            mime="application/json",
            key="salva_menu_basso",
            width="stretch",
        )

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
    st.caption(
        "Gli allergeni seguono l'elenco dei 14 allergeni del Regolamento UE 1169/2011; le indicazioni "
        "per alimento sono generali e vanno sempre verificate sull'etichetta."
    )
