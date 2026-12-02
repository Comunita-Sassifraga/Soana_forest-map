# Soana forest map

Mappa GIS aperta della **Valle Soana** (Ronco Canavese, Valprato Soana, Ingria – Città metropolitana di Torino), curata da Comunità Sassifraga.
*Open GIS map of Valle Soana, Piedmont (Italy). Documentation is in Italian.*

Il primo strato è quello degli **usi civici**: gli atti e le particelle catastali registrati dalla Regione Piemonte per i tre comuni della valle, ripuliti in tabelle aperte e collegabili alla mappa catastale.

> ⚠️ **I dati non hanno valore probatorio.** Come avverte la stessa fonte, vanno verificati con una ricerca documentale presso il Commissariato Usi Civici di Piemonte, Liguria e Valle d'Aosta. Questa repo serve a orientarsi, non a stabilire se un terreno è gravato o meno.

## Cosa c'è (usi civici)

| Comune | Atti | Particelle | Superficie registrata |
|---|---|---|---|
| Ronco Canavese | 1 (legittimazione, 1934) | 457 | ~41 ha |
| Ingria | 4 (3 legittimazioni 1935–37, 1 decreto 1938) | 72 | ~114 ha |
| Valprato Soana | 1 ("situazione da definire") | 0 | – |

Quasi tutte le particelle hanno stato **LEGITTIMATO**: erano terre civiche occupate da privati e l'occupazione è stata regolarizzata negli anni '30 con un canone (L. 1766/1927, art. 9). Non sono quindi, di norma, l'attuale demanio civico collettivo: per quello servono altre fonti (vedi [docs/usi_civici.md](docs/usi_civici.md)).

## Struttura

```
data/
  comuni.csv                     codici ISTAT e catastali dei 3 comuni
  raw/usi_civici/                report .xls originali, NON modificati
  raw/catasto/                   cartografia catastale scaricata (esclusa da git)
  processed/usi_civici/
    atti.csv                     un atto per riga
    particelle.csv               una particella per riga, con id_atto
    particelle.geojson           (generato) particelle con geometria
scripts/
  usi_civici_estrai.py           .xls -> CSV
  usi_civici_catasto.py          CSV + cartografia catastale -> GeoJSON
tests/                           controlli automatici sui dati
docs/                            glossario, fonti, come aggiornare
```

Regola d'oro: **i file in `data/raw/` non si toccano a mano.** Tutto ciò che sta in `data/processed/` si rigenera con gli script.

## Come usarla

```bash
git clone https://github.com/Comunita-Sassifraga/Soana_forest-map.git
cd Soana_forest-map
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/usi_civici_estrai.py      # rigenera i CSV dai .xls
pytest                                   # controlla che tutto torni
```

Per la mappa: scarica la cartografia catastale dei tre comuni seguendo [docs/cartografia.md](docs/cartografia.md), mettila in `data/raw/catasto/` e lancia `python scripts/usi_civici_catasto.py`. Il GeoJSON risultante si apre in QGIS, in [geojson.io](https://geojson.io) o direttamente su GitHub.

## Aggiornare i dati

1. Scarica di nuovo il report "Atti" per comune dal [servizio Usi Civici della Regione Piemonte](https://servizi.regione.piemonte.it/catalogo/usi-civici-regione-piemonte-0).
2. Mettilo in `data/raw/usi_civici/` (puoi tenere i vecchi: il nome contiene la data di estrazione) e rilancia lo script.
3. Apri una pull request: i test girano da soli e `git diff` sui CSV mostra esattamente cosa è cambiato.

## Fonti e licenze

- Usi civici: Regione Piemonte – servizio *Usi civici consultazione dati*, estrazione del 23/10/2026.
- Cartografia catastale: Agenzia delle Entrate, servizi open data (da citare come fonte).
- Codice: licenza MIT (vedi `LICENSE`). I dati restano dei rispettivi enti: se li riusi, cita le fonti.

Segnalazioni e correzioni: apri una [issue](https://github.com/Comunita-Sassifraga/Soana_forest-map/issues).
