# Scaricare la cartografia catastale

La cartografia catastale vettoriale dell'Agenzia delle Entrate è open data con licenza **CC-BY 4.0**: si può usare e ridistribuire citando la fonte ("Agenzia delle Entrate – Cartografia catastale").

I file sono pesanti e si aggiornano ogni sei mesi, quindi **non vanno messi in git**: `data/raw/catasto/` è nel `.gitignore`. Si scaricano in locale quando servono.

## Strada 1 – QGIS con il servizio WFS (consigliata per 3 comuni)

1. In QGIS: *Layer → Aggiungi layer → Aggiungi layer WFS/OGC API*.
2. Nuova connessione, URL: `https://wfs.cartografia.agenziaentrate.gov.it/inspire/wfs/owfs01.php`
3. Scegli il layer delle particelle (CadastralParcel), zooma sulla Valle Soana e spunta "Recupera solo le geometrie nell'estensione corrente".
4. Tasto destro sul layer → *Esporta → Salva elementi come…* → GeoPackage, salvalo in `data/raw/catasto/valle_soana.gpkg`.

## Strada 2 – Download massivo (tutto il Piemonte)

Dal portale dell'Agenzia delle Entrate, sezione "Download massivo cartografia catastale", scarica il pacchetto della regione Piemonte (GML dentro diversi zip annidati). Estrai solo le cartelle dei tre comuni, riconoscibili dal codice catastale:

| Comune | Codice catastale |
|---|---|
| Ingria | E301 |
| Ronco Canavese | H539 |
| Valprato Soana | B510 |

e copia i `.gml` in `data/raw/catasto/`.

## Unire

```bash
python scripts/usi_civici_catasto.py
```

Lo script cerca il campo con il riferimento catastale INSPIRE (`NATIONALCADASTRALREFERENCE` o `INSPIREID_LOCALID`, maiuscole o minuscole), nella forma `IT.AGE.PLA.H539_000600.92` → comune H539, foglio 0006, allegato 0, sviluppo 0, particella 92. Riconosce anche la forma senza prefisso e quella dei comuni divisi in sezioni. Se il tuo file ha invece colonne separate, indicale:

```bash
python scripts/usi_civici_catasto.py --col-comune COMUNE --col-foglio FOGLIO --col-particella NUMERO
```

## Cosa aspettarsi

Gli atti sono degli anni '30. Da allora molte particelle sono state frazionate, accorpate o rinumerate; quelle di Ingria hanno ancora la vecchia numerazione alfanumerica (`2H`, `2AD`…). È quindi normale che una buona parte finisca in `particelle_non_trovate.csv`: quelle vanno ricostruite con le visure storiche o le mappe d'impianto, e sono un ottimo lavoro da dividere tra più persone tramite issue.
