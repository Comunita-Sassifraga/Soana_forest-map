# Usi civici in Valle Soana – note sui dati

## Da dove vengono

Report "Atti" per comune scaricati il 23/10/2026 dal servizio *Usi civici consultazione dati* della Regione Piemonte (`data/raw/usi_civici/`). La Regione tiene una banca dati centralizzata degli atti amministrativi e delle particelle catastali interessate da usi civici.

Ogni file avverte che **i dati non sono probatori** e vanno verificati presso il Commissariato Usi Civici di Piemonte, Liguria e Valle d'Aosta.

## Le due tabelle

**`atti.csv`** – un atto per riga

| campo | significato |
|---|---|
| `id_atto` | identificativo creato da noi: `COMUNE-AAAAMMGG-n` |
| `data` | data dell'atto (ISO, AAAA-MM-GG) |
| `forma` | es. ORDINANZA COMMISSARIALE, DECRETO MINISTERIALE |
| `tipo` | es. ORD. (OMOLOG. VERB. DI) LEGITTIMAZIONE |
| `n_particelle`, `superficie_totale_mq` | calcolati dalle particelle |
| `file_origine` | il report da cui viene la riga |

**`particelle.csv`** – una particella per riga

| campo | significato |
|---|---|
| `id_atto` | atto a cui appartiene |
| `foglio`, `particella` | senza zeri iniziali (`0006`/`0092` → `6`/`92`) |
| `particella_originale` | come scritta nel report, per controllo |
| `rif_catastale` | `foglio/particella`, comodo per cercare |
| `superficie_mq` | superficie registrata (si presume in m²) |
| `localita` | località così come scritta nell'atto (con prefissi e varianti: `Reg.Molino`, `CAVAGNOLE`…) |
| `toponimo` | nome normalizzato da [`data/toponimi.csv`](../data/toponimi.csv); vuoto se la località è vuota o non è un toponimo |
| `toponimo_prefisso` | prefisso tolto dal nome, es. `Regione` per `Reg.` |
| `uso` | qualità colturale: PRATO, BOSCO, PASCOLO, SEMINATIVO, INCOLTO, DESTINAZIONI VARIE |
| `uso_originale` | valore grezzo (`.N. PRATO`) |
| `status` | LEGITTIMATO, AFFRANCATO |

## Toponimi

`data/toponimi.csv` è una tabella curata a mano (versionata) che collega ogni località scritta negli atti (`comune`, `localita_originale`) a un nome normalizzato: `toponimo`, `toponimo_prefisso`, `note`. Lo script la usa per riempire le colonne `toponimo` e `toponimo_prefisso` di `particelle.csv`; la colonna `localita` resta il dato originale.

Regole seguite:

- il prefisso `Reg.` va in `toponimo_prefisso` (`Regione`) e il nome resta senza;
- maiuscole/minuscole all'italiana (`PONTE INGRIA` → `Ponte Ingria`);
- si uniscono solo varianti grafiche evidenti (`Chiapetto` → `Chiappetto`, `SOTTO FORNASE` → `Sotto Fornace`), con una nota;
- i casi dubbi restano separati con la nota "variante incerta di …" (Cavagnola/Cavagnole/Cavagnale, Forzo al/del Molino, Riva-Piampra/Rivo Piampra, Tressi/Tressia, Treina/Trina);
- i valori che non sono toponimi hanno `toponimo` vuoto e una nota: i rimandi `(vedi f.0009-n.0103)` e il segno di ripetizione `"` usato a Ingria (rimanda a una riga precedente del report, non risolvibile con certezza);
- le celle vuote non compaiono nella tabella.

Se un nuovo report contiene una località non ancora presente, lo script si ferma e chiede di aggiungerla a `data/toponimi.csv`.

## Come leggere lo status

- **LEGITTIMATO** – il terreno era di uso civico ma occupato da un privato; con la legittimazione (L. 1766/1927, artt. 9-10) l'occupazione è stata regolarizzata imponendo un canone di natura enfiteutica. Il terreno è passato al privato.
- **AFFRANCATO** – il canone è stato riscattato: il legame con l'uso civico è chiuso.

Quindi questo primo strato mostra soprattutto **dove l'uso civico è stato liquidato**, non le terre collettive ancora esistenti (pascoli e boschi comunali di categoria A). Per quelle servono altre fonti: verbali di accertamento, decreti di assegnazione a categoria, inventari comunali.

## Cose da sapere

- Valprato Soana ha un solo atto "SITUAZIONE DA DEFINIRE" senza particelle: l'accertamento non risulta concluso.
- L'atto di Ingria del 1938 (DECRETO MINISTERIALE – AUT. DESTINAZIONE SOMME) riguarda l'uso dei soldi incassati, non particelle.
- A Ronco l'unica particella AFFRANCATA (`9/105`) ha superficie 0 e rimanda alla `9/103`.
- Alcune particelle sono suddivise in lettere (`26-a`, `26-b`…) o hanno numerazione storica (`2AD`): difficilmente corrispondono 1:1 al catasto attuale.

## Campi aggiunti nella mappa (`particelle.geojson`)

| campo | significato |
|---|---|
| `corrispondenza` | quanto ci si può fidare della posizione: *esatta*, *da verificare: superficie diversa*, *approssimata: porzione di questa particella*, *approssimata: solo posizione indicativa* (vedi [cartografia.md](cartografia.md)) |
| `particelle_atto` | le particelle dell'atto rappresentate da quel poligono (più d'una se erano porzioni della stessa) |
| `n_particelle_atto` | quante sono |
| `area_mappa_mq` | superficie del poligono nel catasto attuale |
| `data`, `forma`, `tipo` | dell'atto (vuoti se la voce riunisce particelle di atti diversi) |

## Idee per i prossimi strati

- Demanio civico attuale (categoria A) dai comuni o dal Commissariato.
- Punto su mappa per i toponimi normalizzati (`data/toponimi.csv`).
- Confronto con le aree del Parco Nazionale Gran Paradiso e con i piani forestali.
