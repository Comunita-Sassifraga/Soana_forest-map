# Verifica manuale delle particelle

L'abbinamento automatico tra gli atti degli anni '30 e il catasto attuale (vedi [cartografia.md](cartografia.md)) lascia una parte di particelle incerte. La lista di lavoro per controllarle a mano è

**[`data/processed/usi_civici/da_verificare.csv`](../data/processed/usi_civici/da_verificare.csv)**

una riga per ogni voce da controllare. Si apre con qualsiasi foglio di calcolo (LibreOffice, Excel: separatore virgola, codifica UTF-8) o direttamente su GitHub.

## Cosa c'è nella lista

Lo script `scripts/lista_verifica.py` legge `particelle.geojson` e `particelle_non_trovate.csv` e prende:

| tipo di voce | da dove | cosa vuol dire |
|---|---|---|
| superficie diversa | `corrispondenza` = *da verificare: superficie diversa* | stesso foglio e numero nel catasto attuale, ma la superficie non torna (oltre ±20%): di solito la particella è stata frazionata o fusa dopo gli anni '30 |
| solo posizione indicativa | `corrispondenza` = *approssimata: solo posizione indicativa* | una o più porzioni dell'atto (`26-a`, `2AD`…) agganciate alla particella "madre", che oggi è più di 4 volte più grande o più piccola (o la superficie delle porzioni non è indicata): in mappa c'è solo un punto |
| non trovata | `particelle_non_trovate.csv` | né lo stesso numero né una particella madre esistono nel foglio attuale: non è in mappa |

Le voci *esatte* e *approssimata: porzione di questa particella* non sono in lista: si possono comunque verificare, ma non sono la priorità.

### Colonne

| colonna | significato |
|---|---|
| `priorita` | alta / media / bassa, vedi sotto |
| `comune`, `foglio`, `rif_catastale` | particella del catasto attuale (per le non trovate: come scritta nell'atto) |
| `particelle_atto` | le particelle o porzioni dell'atto, come scritte nel report regionale |
| `id_atto` | atto (o atti) di provenienza, vedi `atti.csv` |
| `localita`, `uso` | dall'atto. Un `"` nella località è il "come sopra" del documento originale |
| `superficie_atto_mq` | superficie registrata nell'atto (vuota se non indicata) |
| `superficie_mappa_mq` | superficie del poligono nel catasto attuale (vuota per le non trovate) |
| `rapporto` | `superficie_mappa_mq / superficie_atto_mq` (1 = coincide) |
| `motivo` | perché la voce è in lista |
| `cosa_fare` | il primo controllo da fare |
| `stato`, `esito`, `fonte` | **da compilare a mano**, vedi sotto |

### Regola di priorità

| priorità | quando |
|---|---|
| **alta** | particella non trovata (non è in mappa), oppure `rapporto` < 0,1 o > 10 (la mappa è sbagliata di un ordine di grandezza) |
| **media** | `rapporto` tra 0,1 e 0,25 o tra 4 e 10, oppure rapporto non calcolabile perché l'atto non indica la superficie |
| **bassa** | `rapporto` tra 0,25 e 4: differenza moderata, quasi sempre un frazionamento che sposta poco la mappa |

L'ordine nel file è: priorità, comune, foglio, numero di particella.

## Riepilogo (cartografia catastale del 2 dicembre 2026)

**133 voci da verificare.**

| comune | alta | media | bassa | totale |
|---|---:|---:|---:|---:|
| Ingria | 4 | 4 | 3 | 11 |
| Ronco Canavese | 25 | 27 | 70 | 122 |
| **totale** | **29** | **31** | **73** | **133** |

| tipo di voce | alta | media | bassa | totale |
|---|---:|---:|---:|---:|
| superficie diversa | 9 | 18 | 73 | 100 |
| solo posizione indicativa | 13 | 13 | – | 26 |
| non trovata | 7 | – | – | 7 |

Le 26 voci "solo posizione indicativa" raccolgono 67 particelle o porzioni degli atti (una sola voce di Ingria, `3/2`, ne riunisce 19 per circa 35 ha). Le 7 non trovate sono tutte a Ronco Canavese. Valprato Soana non ha particelle negli atti.

Questi numeri cambiano quando si rigenera la mappa: quelli aggiornati li stampa lo script.

## Come si verifica una particella

La colonna `cosa_fare` indica il primo passo; in generale le fonti sono queste, dalla più semplice.

1. **Visura catastale storica** della particella (Catasto Terreni, Agenzia delle Entrate). Mostra la storia della particella: frazionamenti, fusioni, soppressioni, cambi di numero, con le particelle derivate. È il controllo giusto per quasi tutte le voci "superficie diversa" e per le non trovate. Si richiede online o agli sportelli dell'Agenzia delle Entrate (Ufficio provinciale di Torino – Territorio); modalità ed eventuali costi vanno controllati sul sito dell'Agenzia al momento della richiesta. Le visure storiche informatizzate possono non arrivare fino agli anni '30: in quel caso serve la documentazione cartacea.
2. **Mappa d'impianto** del foglio (la mappa originale del Nuovo Catasto Terreni, su cui sono state disegnate le particelle degli atti). Confrontandola con la mappa attuale si ritrovano le porzioni `26-a`, `2AD`… e si vede come è cambiata la particella. Serve soprattutto per le voci "solo posizione indicativa". Un estratto si chiede all'Agenzia delle Entrate; per le mappe più vecchie può essere utile informarsi anche presso l'Archivio di Stato. Per un primo confronto con la mappa attuale basta QGIS con il WMS catastale (vedi [cartografia.md](cartografia.md)).
3. **Commissariato per la liquidazione degli Usi Civici di Piemonte, Liguria e Valle d'Aosta**: conserva i fascicoli delle legittimazioni (verbali, perizie, elenchi delle particelle con i confini) ed è l'unica fonte con valore probatorio sugli usi civici. Va interpellato per le voci che le fonti catastali non chiariscono, e in ogni caso prima di trarre conclusioni giuridiche su un terreno.
4. **Archivio comunale** (Ronco Canavese, Ingria): copie degli atti di legittimazione, ruoli dei canoni enfiteutici, delibere, eventuali inventari dei beni civici. Spesso è il modo più rapido per avere i documenti degli anni '30 e i nomi degli intestatari.

Consigli pratici:
- conviene lavorare **per foglio**: una mappa d'impianto o una richiesta all'archivio copre molte voci insieme (il file è già ordinato per foglio dentro ogni priorità);
- nell'`esito` scrivi cosa hai trovato in modo che serva a correggere la mappa: le particelle attuali corrispondenti, la data del frazionamento, se la superficie dell'atto era sbagliata;
- **niente dati personali** nel CSV (nomi degli intestatari, codici fiscali): la repo è pubblica. Scrivi solo riferimenti catastali e documentali.

## Come registrare l'esito

Si compilano solo le ultime tre colonne:

| colonna | valori |
|---|---|
| `stato` | `da fare` (iniziale), `in corso`, `fatto`, `non risolvibile` |
| `esito` | testo libero, breve. Es.: `frazionata nel 1962: oggi 34/20 e 34/211`; `porzioni b e d = attuali 16/301, 16/302`; `superficie dell'atto errata, particella corretta` |
| `fonte` | il documento consultato, con data. Es.: `visura storica, 2027-01-15`; `mappa d'impianto foglio 7`; `Commissariato, fascicolo …`; `archivio comunale di Ingria, …` |

Le altre colonne si rigenerano dallo script: non modificarle a mano.

Per salvare il lavoro si fa una **pull request**:

1. su GitHub apri `data/processed/usi_civici/da_verificare.csv`, premi la matita (*Edit this file*) e modifica le righe; oppure lavora in locale con un foglio di calcolo, salvando come CSV UTF-8 separato da virgole, senza cambiare l'ordine e i nomi delle colonne;
2. scegli *Create a new branch … and start a pull request* e nella descrizione riassumi cosa hai verificato;
3. i test girano da soli: se segnalano che il file "non è aggiornato", di solito il foglio di calcolo ha cambiato il formato (separatore, codifica, numeri). In locale basta rilanciare `python scripts/lista_verifica.py`: riscrive il file nel formato giusto **tenendo** gli esiti.

Gli esiti non correggono da soli la mappa: servono a correggere l'abbinamento (o a disegnare a mano le porzioni) in un secondo momento.

## Rigenerare la lista senza perdere gli esiti

```bash
python scripts/lista_verifica.py
```

Va rilanciato dopo ogni *Aggiorna mappa*, che per ora non lo fa da solo: il test `tests/test_lista_verifica.py` fallisce se il CSV non corrisponde al GeoJSON. Se `da_verificare.csv` esiste già, lo script:

- riprende `stato`, `esito` e `fonte` di ogni riga già compilata (cioè con `stato` diverso da `da fare` o con `esito`/`fonte` non vuoti), riconoscendola dalla chiave **`comune` + `rif_catastale` + `particelle_atto`**. Basterebbero `comune` + `rif_catastale`, ma due particelle di Ingria (`3/2` e `22/232`) compaiono due volte: una come particella intera di un atto e una come madre delle porzioni di altri atti;
- **non cancella** le voci già compilate che non sono più in lista (per esempio perché con il nuovo catasto sono diventate *esatte*): le tiene in fondo al file con il motivo preceduto da `[non più in lista dopo l'ultimo aggiornamento]`, e lo segnala a schermo. Le voci mai toccate che escono dalla lista spariscono semplicemente.

Se una chiave cambia (per esempio una nuova porzione si aggiunge a `particelle_atto`), l'esito finisce tra le voci "non più in lista" invece di andare perso: va ricopiato a mano sulla riga nuova.
