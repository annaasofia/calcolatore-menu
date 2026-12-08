# 🍽️🐞 Calcolatore dosi menù

**Calcolatore dosi menù** è un'applicazione web pensata per aiutare le Capo Cambusa a pianificare i pasti durante il **Volo Estivo** (campo scout estivo) e in generale nella vita di Cerchio. Permette di calcolare in modo rapido e affidabile le quantità di cibo necessarie in base al numero di bambine/i e adulti presenti, evitando sprechi e garantendo porzioni adeguate.

🔗 **App online:** [calcolatore-menu-v2.streamlit.app](https://calcolatore-menu-v2.streamlit.app)

---

## A cosa serve

Chi si occupa di cambusa durante un campo scout sa quanto sia delicato calcolare le giuste quantità di cibo: porzioni troppo piccole lasciano le bambine con fame, porzioni troppo grandi generano sprechi e costi inutili. Questo calcolatore nasce dall'esperienza diretta come cambusiera in tre edizioni di Volo Estivo della Branca Coccinelle, con l'obiettivo di rendere questo lavoro più semplice, preciso e replicabile da qualsiasi Capo.

Le dosi e le frequenze non sono stime a occhio, ma si basano su fonti scientifiche riconosciute:

- **LARN** (Livelli di Assunzione di Riferimento di Nutrienti ed energia) – Standard Quantitativi delle Porzioni, SINU (Società Italiana di Nutrizione Umana)
- **CREA** – Linee Guida per una Sana Alimentazione (Revisione 2018)

## Funzionalità

- **Tre modalità**, scelte da un selettore in alto: calcolo rapido, menù completo, consultazione alimenti
- **Calcolo rapido** delle dosi totali di un singolo alimento
- **Menù completo** su più giorni e più pasti (colazione, merenda, pranzo, cena), con alimenti che si ripetono ogni giorno oppure assegnati a un giorno preciso
- **Piatti composti** (es. pasta al ragù, insalata di riso, pollo con patate) che aggiungono in un colpo tutti gli ingredienti, e possibilità di **creare piatti personalizzati**
- Dosi distinte per **quattro fasce d'età** (7-10, 11-14, 15-17 anni, adulti) e possibilità di aggiungere **fasce personalizzate** (es. Lupetti) in percentuale rispetto alla dose adulto
- **Frequenze di consumo** consigliate (CREA 2018) accanto a ogni alimento e **controllo automatico**: l'app avvisa se un gruppo di alimenti supera il limite massimo settimanale o giornaliero (carne rossa e bianca controllate separatamente per gli adulti)
- **Allergie e intolleranze**: si indica quante persone hanno ciascuno dei 14 allergeni UE e l'app segnala gli alimenti del menù che li contengono o possono contenerli
- **Griglia del menù** giorni × pasti, scaricabile in **PDF** da stampare e in **Excel** (con la lista della spesa in un secondo foglio)
- **Lista della spesa** aggregata con le quantità **in confezioni** (litri di latte, vasetti di yogurt, uova, pacchi di pasta…), scaricabile in **CSV** e **PDF**
- **Salvataggio del menù** in un file da ricaricare in seguito, condividere con le altre capo o riusare l'anno successivo
- **Consultazione alimenti** con barra di ricerca tollerante a maiuscole, accenti ed errori di battitura (es. "pollo", "mozarela", "tortellini"), che mostra dosi, frequenze e allergeni di ogni voce
- Interfaccia semplice, pensata per essere usata anche sul campo da chi non ha competenze tecniche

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
   python -m streamlit run appv2.py
   ```

## Struttura del progetto

```
.
├── appv2.py             # Applicazione Streamlit (versione attuale)
├── appv1.py             # Prima versione dell'app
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

Segnalazioni, correzioni ai valori nutrizionali o suggerimenti per nuove funzionalità sono benvenuti: apri una issue (se hai un account GitHub) oppure scrivi direttamente via email ([annasofiamoro+cambusa@gmail.com](mailto:annasofiamoro+cambusa@gmail.com)).

## Diritti d'autore

© 2026 Anna Sofia Moro – Tutti i diritti riservati.

L'app è liberamente consultabile online. Il codice e i contenuti di questo repository non sono distribuiti con una licenza open source: per riutilizzarli, modificarli o adattarli (ad esempio per il tuo Cerchio, Branco o Riparto) è necessario chiedere il permesso all'autrice. Non è consentito alcun uso commerciale.

Le dosi e le frequenze sono indicazioni generali basate su LARN/SINU (V revisione) e Linee guida CREA 2018: non sostituiscono il parere di un nutrizionista o di un medico, in particolare in caso di allergie, intolleranze o esigenze alimentari specifiche.

Strumento indipendente, non ufficiale dell'Associazione Italiana Guide e Scouts d'Europa Cattolici.

---

Realizzato da **Anna Sofia Moro**  
📧 Contatti: [annasofiamoro+cambusa@gmail.com](mailto:annasofiamoro+cambusa@gmail.com)
