# Cartografia catastale e mappa

La cartografia catastale vettoriale dell'Agenzia delle Entrate è open data con licenza **CC-BY 4.0**: si può usare e ridistribuire citando la fonte ("Agenzia delle Entrate – Cartografia catastale"). L'Agenzia la aggiorna ogni sei mesi.

## Come si genera la mappa

```
PIEMONTE.zip (download massivo, ~1,5 GB)
  └─ TO.zip
       ├─ H539_RONCO CANAVESE.zip   → *_ple.gml (particelle), *_map.gml (fogli)
       ├─ E301_INGRIA.zip
       └─ B510_VALPRATO SOANA.zip
            │  scripts/catasto_scarica.py
            ▼
data/raw/catasto/*.gml   (non in git: si riscarica)
            │  scripts/usi_civici_catasto.py   (+ particelle.csv degli atti)
            ▼
data/processed/usi_civici/particelle.geojson  +  particelle_non_trovate.csv
            │  mappa/index.html  (GitHub Pages)
            ▼
https://comunita-sassifraga.github.io/Soana_forest-map/
```

Tutto questo lo fa il workflow **Aggiorna mappa** su GitHub (*Actions → Aggiorna mappa → Run workflow*), che parte anche da solo il 3 febbraio e il 3 agosto. Il workflow **Pubblica mappa** rimette online la pagina ogni volta che cambiano i dati o `mappa/`.

## Come vengono abbinate le particelle

Il codice di ogni particella nel catasto ha la forma `IT.AGE.PLA.H539_000600.92` → comune H539, foglio 0006, allegato 0, sviluppo 0, particella 92 (campo `INSPIREID_LOCALID`). Lo script prova in ordine:

1. **Stesso comune, foglio e numero.** Poi confronta la superficie della mappa con quella dell'atto: entro ±20% l'abbinamento è *esatto*, altrimenti *da verificare* (di solito la particella è stata frazionata dopo gli anni '30).
2. **Particella madre.** Negli atti molte particelle sono porzioni (`26-a`, `2AD`, `218C`) che oggi non esistono più come tali. Si aggancia la particella `26`, `2`, `218` dello stesso foglio e la si segna come *approssimata*; le porzioni che cadono sulla stessa madre diventano un'unica voce con l'elenco delle particelle dell'atto.
3. Se la madre è oggi più di 4 volte più grande (o più piccola) della somma delle porzioni, il poligono intero sarebbe fuorviante: si tiene **solo un punto indicativo** al suo interno.

Quello che resta va in `particelle_non_trovate.csv`, da ricostruire con le visure storiche o le mappe d'impianto.

Note tecniche emerse con i dati veri:
- i file `*_map.gml` contengono i fogli, non le particelle: vengono saltati;
- alcuni poligoni hanno anelli non chiusi: vengono riparati in lettura (`on_invalid="fix"`), altrimenti si perderebbe l'intero comune;
- il sistema di riferimento è EPSG:6706 (RDN2008, latitudine prima della longitudine); lo script converte in WGS84 e controlla che le coordinate cadano in Canavese.

## In QGIS

- Il GeoJSON si apre trascinandolo nella finestra. Per colorarlo come la mappa web usa il campo `uso` (categorizzato) e `corrispondenza` per il bordo.
- Per vedere sotto le mappe catastali ufficiali: *Layer → Aggiungi layer WMS*, URL `https://wms.cartografia.agenziaentrate.gov.it/inspire/wms/ows01.php`, layer *Particelle* e *Codice particella*, sistema EPSG:6706 o EPSG:25832. (Nella mappa web non c'è perché il servizio non offre la proiezione usata dalle mappe web.)
- Il servizio WFS dell'Agenzia (`https://wfs.cartografia.agenziaentrate.gov.it/inspire/wfs/owfs01.php`) accetta solo richieste per riquadro e, nelle prove del dicembre 2026, per la Valle Soana rispondeva "Richiesta non valida" o andava in timeout: per questo la repo usa il download massivo.
