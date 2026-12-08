# 🍽️🐞 Calcolatore dosi menù

**Calcolatore dosi menù** è un'applicazione web pensata per aiutare le Capo Cambusa a pianificare i pasti durante il **Volo Estivo** (campo scout estivo) e in generale nella vita di Cerchio. Permette di calcolare in modo rapido e affidabile le quantità di cibo necessarie in base al numero di bambine/i e adulti presenti, evitando sprechi e garantendo porzioni adeguate.

🔗 **App online:** [calcolatore-menu-v2.streamlit.app](https://calcolatore-menu-v2.streamlit.app)

---

## A cosa serve

Chi si occupa di cambusa durante un campo scout sa quanto sia delicato calcolare le giuste quantità di cibo: porzioni troppo piccole lasciano le bambine con fame, porzioni troppo grandi generano sprechi e costi inutili. Questo calcolatore nasce dall'esperienza diretta come cambusiera in tre edizioni di Volo Estivo della Branca Coccinelle, con l'obiettivo di rendere questo lavoro più semplice, preciso e replicabile da qualsiasi Capo.

Le dosi utilizzate non sono indicative ma si basano su fonti scientifiche riconosciute:

- **LARN** (Livelli di Assunzione di Riferimento di Nutrienti ed energia) – Standard Quantitativi delle Porzioni, SINU (Società Italiana di Nutrizione Umana)
- **CREA** – Linee Guida per una Sana Alimentazione (Revisione 2018)

## Funzionalità

- Calcolo automatico delle dosi totali per ogni alimento, distinte tra **bambine/i (7-10 anni)** e **adulti**
- Ampio dizionario di alimenti organizzato per categorie (latte e derivati, carne/pesce/uova, legumi, cereali, verdure, frutta, condimenti, dolciumi, altro)
- Interfaccia semplice, pensata per essere usata anche sul campo da chi non ha competenze tecniche
- Risultato immediato in grammi e chilogrammi, con indicazione della dose pro capite

## Come usarla

### Online
Basta aprire il link [calcolatore-menu-v2.streamlit.app](https://calcolatore-menu-v2.streamlit.app): non serve installare nulla.

### In locale
1. Clona questo repository:
   ```bash
   git clone https://github.com/annaasofia/calcolatore-menu.git
   cd calcolatore-menu
   ```
2. Installa le dipendenze:
   ```bash
   pip install -r requirements.txt
   ```
3. Avvia l'app:
   ```bash
   python -m streamlit run app.py
   ```

## Struttura del progetto

```
.
├── app.py               # Applicazione Streamlit
├── requirements.txt     # Dipendenze Python
└── README.md            # Questo file
```

## Fonti

- LARN – Livelli di Assunzione di Riferimento di Nutrienti ed energia, SINU
- CREA – Linee Guida per una Sana Alimentazione, Revisione 2018
- Consigli per il menù del Volo Estivo, Portale Branca Coccinelle FSE

## Contesto

Questo progetto è stato realizzato nell'ambito di una tesina per il brevetto di Capo FSE, dedicata al ruolo educativo e metodologico della cambusa nella Branca Coccinelle.

## Contributi e suggerimenti

Segnalazioni, correzioni ai valori nutrizionali o suggerimenti per nuove funzionalità sono benvenuti: apri una issue (se hai account GitHub) oppure scrivi direttamente via email ([annasofiamoro+cambusa@gmail.com](mailto:annasofiamoro+cambusa@gmail.com)).

## Diritti d'autore

© 2026 Anna Sofia Moro – Tutti i diritti riservati.

L'app è liberamente consultabile online. Il codice e i contenuti di questo repository non sono distribuiti con una licenza open source: per riutilizzarli, modificarli o adattarli (ad esempio per il tuo Cerchio, Branco o Riparto) è necessario chiedere il permesso all'autrice. Non è consentito alcun uso commerciale.

Le dosi e le frequenze sono indicazioni generali basate su LARN/SINU (V revisione) e Linee guida CREA 2018: non sostituiscono il parere di un nutrizionista o di un medico, in particolare in caso di allergie, intolleranze o esigenze alimentari specifiche.

Strumento indipendente, non ufficiale dell'Associazione Italiana Guide e Scouts d'Europa Cattolici.

---

Realizzato da **Anna Sofia Moro**  
📧 Contatti: [annasofiamoro+cambusa@gmail.com](mailto:annasofiamoro+cambusa@gmail.com)
