# Registro delle modifiche

Formato ispirato a [Keep a Changelog](https://keepachangelog.com/it/1.1.0/); numerazione [SemVer](https://semver.org/lang/it/).
Finché la versione è `0.x` la struttura dei dati può ancora cambiare.

## [Non rilasciato]

### Mappa
- **Geolocalizzazione**: pulsante ⌖ sotto lo zoom che mostra la posizione del dispositivo (pallino blu e cerchio di precisione) e la segue mentre ci si sposta. Il popup dice in quale particella degli atti ci si trova, con la sua scheda; entrando o uscendo da una particella compare un avviso. Fuori dalla Valle Soana la mappa non si sposta. La posizione resta nel browser: non viene inviata né salvata.

## [0.1.0] – 2026-12-03

Prima versione pubblica: lo strato degli **usi civici** della Valle Soana, dai report della Regione Piemonte alla mappa web.

### Dati
- Atti e particelle dei report "Atti" della Regione Piemonte (estrazione del 23/10/2026) per Ronco Canavese, Ingria e Valprato Soana: 6 atti, 529 particelle, in `atti.csv` e `particelle.csv`.
- Toponimi normalizzati in `data/toponimi.csv` (73 → 71 distinti), con le varianti incerte lasciate separate e annotate.
- Abbinamento con la cartografia catastale dell'Agenzia delle Entrate (dicembre 2026): **522 particelle su 529 in mappa** in `particelle.geojson`, con il grado di affidabilità di ogni abbinamento (`corrispondenza`).
- Lista di lavoro per la verifica manuale: `da_verificare.csv`, 133 voci (29 ad alta priorità).

### Mappa
- Mappa web su GitHub Pages: filtri per comune, uso e affidabilità; scheda di ogni particella con i dati dell'atto; funziona da telefono. La superficie non indicata nell'atto appare come "non indicata".

### Proprietà
- Strato **"Proprietà oggi"**: tabella `data/proprieta.csv` con il *tipo* di proprietario attuale di ogni particella della mappa (comune, ente pubblico, privato, misto), da compilare a mano. Mai nomi di privati: lo impongono i test. Guida in `docs/proprieta.md`.
- Mappa: "Colora per" uso o proprietà, filtro e riga nella scheda di ogni particella.
- *Aggiorna mappa* aggiunge alla tabella le particelle nuove conservando il compilato; la release allega anche `proprieta.csv`.

### Automazione
- *Aggiorna mappa*: scarica la cartografia catastale, rifà l'abbinamento e la lista di verifica (3 febbraio, 3 agosto o a mano).
- *Pubblica mappa*: pubblica la pagina su GitHub Pages (avviso, non errore, se Pages non è attivo).
- *Verifica dati*: test (pytest) e controllo del codice (ruff) a ogni modifica.
- *Rilascio*: alla pubblicazione di una versione allega i file dei dati alla release.
- Dependabot per GitHub Actions e librerie Python.

### Limiti noti
- I dati **non hanno valore probatorio**: vanno verificati presso il Commissariato Usi Civici.
- Quasi tutte le particelle sono *legittimate* negli anni '30: la mappa mostra soprattutto dove l'uso civico è stato liquidato, non l'attuale demanio civico.
- 100 particelle hanno lo stesso numero ma una superficie diversa (probabili frazionamenti); 67 hanno solo una posizione indicativa; 7 non sono collocabili.
- Valprato Soana ha un solo atto "situazione da definire", senza particelle.
- A Ingria 31 particelle hanno come località solo `"` (idem), non risolto.

[Non rilasciato]: https://github.com/Comunita-Sassifraga/Soana_forest-map/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Comunita-Sassifraga/Soana_forest-map/releases/tag/v0.1.0
