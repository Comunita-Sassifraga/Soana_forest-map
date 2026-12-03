# Soana forest map

[![Verifica dati](https://github.com/Comunita-Sassifraga/Soana_forest-map/actions/workflows/verifica.yml/badge.svg)](https://github.com/Comunita-Sassifraga/Soana_forest-map/actions/workflows/verifica.yml)
[![Pubblica mappa](https://github.com/Comunita-Sassifraga/Soana_forest-map/actions/workflows/pubblica-mappa.yml/badge.svg)](https://comunita-sassifraga.github.io/Soana_forest-map/)
[![Versione](https://img.shields.io/github/v/release/Comunita-Sassifraga/Soana_forest-map?label=versione)](CHANGELOG.md)
[![Licenza: MIT](https://img.shields.io/badge/codice-MIT-blue)](LICENSE)
[![Dati catastali: CC-BY 4.0](https://img.shields.io/badge/catasto-CC--BY%204.0-lightgrey)](docs/cartografia.md)

Mappa GIS aperta della **Valle Soana** (Ronco Canavese, Valprato Soana, Ingria – Città metropolitana di Torino), curata da Comunità Sassifraga.
*Open GIS map of Valle Soana, Piedmont (Italy). Documentation is in Italian.*

Il primo strato è quello degli **usi civici**: gli atti e le particelle catastali registrati dalla Regione Piemonte per i tre comuni della valle, ripuliti in tabelle aperte e collocati sulla mappa catastale attuale.

🗺️ **Mappa:** https://comunita-sassifraga.github.io/Soana_forest-map/
(oppure apri [`particelle.geojson`](data/processed/usi_civici/particelle.geojson): GitHub lo mostra già come mappa)

> ⚠️ **I dati non hanno valore probatorio.** Come avverte la stessa fonte, vanno verificati con una ricerca documentale presso il Commissariato Usi Civici di Piemonte, Liguria e Valle d'Aosta. Questa repo serve a orientarsi, non a stabilire se un terreno è gravato o meno.

## Cosa c'è (usi civici)

| Comune | Atti | Particelle | Superficie registrata |
|---|---|---|---|
| Ronco Canavese | 1 (legittimazione, 1934) | 457 | ~41 ha |
| Ingria | 4 (3 legittimazioni 1935–37, 1 decreto 1938) | 72 | ~114 ha |
| Valprato Soana | 1 ("situazione da definire") | 0 | – |

**In mappa: 522 particelle su 529.**

| Abbinamento con il catasto attuale | Particelle |
|---|---|
| Esatto: stesso numero, superficie coerente (±20%) o non indicata | 298 |
| Stesso numero ma superficie diversa: probabile frazionamento, da verificare | 100 |
| Approssimato: era una porzione (`26-a`, `2AD`…) e si mostra la particella madre | 57 |
| Solo posizione indicativa: la particella madre oggi è molto più grande o più piccola | 67 |
| Non collocabili ([elenco](data/processed/usi_civici/particelle_non_trovate.csv)) | 7 |

🏛️ **Proprietà oggi**: per ogni particella si sta ricostruendo *che tipo* di soggetto la possiede ora (Comune, ente pubblico, privato), senza nomi di privati. Tabella: [`data/proprieta.csv`](data/proprieta.csv), istruzioni: [docs/proprieta.md](docs/proprieta.md).

🔎 **Serve aiuto per la verifica**: le voci incerte sono raccolte, con priorità e cosa fare, in [`da_verificare.csv`](data/processed/usi_civici/da_verificare.csv) (133 voci, 29 ad alta priorità). Come si fa: [docs/verifica.md](docs/verifica.md).

Quasi tutte le particelle hanno stato **LEGITTIMATO**: erano terre civiche occupate da privati e l'occupazione è stata regolarizzata negli anni '30 con un canone (L. 1766/1927, art. 9). Non sono quindi, di norma, l'attuale demanio civico collettivo: per quello servono altre fonti (vedi [docs/usi_civici.md](docs/usi_civici.md)).

## Struttura

```
data/
  comuni.csv                     codici ISTAT e catastali dei 3 comuni
  toponimi.csv                   località degli atti -> toponimo normalizzato
  proprieta.csv                  tipo di proprietà attuale (compilato a mano, niente nomi di privati)
  raw/usi_civici/                report .xls originali, NON modificati
  raw/catasto/                   cartografia catastale scaricata (esclusa da git)
  processed/usi_civici/
    atti.csv                     un atto per riga
    particelle.csv               una particella per riga, con id_atto
    particelle.geojson           (generato) particelle in mappa, con l'affidabilità dell'abbinamento
    particelle_non_trovate.csv   (generato) particelle da cercare a mano
    da_verificare.csv            (generato) lista di lavoro; stato/esito/fonte si compilano a mano
scripts/
  usi_civici_estrai.py           .xls -> CSV
  catasto_scarica.py             scarica la cartografia catastale dei 3 comuni
  usi_civici_catasto.py          CSV + cartografia catastale -> GeoJSON
  lista_verifica.py              GeoJSON -> lista delle particelle da verificare
  proprieta_modello.py           aggiunge a proprieta.csv le particelle nuove della mappa
mappa/index.html                 la mappa web (Leaflet)
.github/workflows/
  verifica.yml                   test a ogni modifica
  aggiorna-mappa.yml             scarica il catasto e rigenera il GeoJSON (febbraio, agosto o a mano)
  pubblica-mappa.yml             pubblica la mappa su GitHub Pages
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

Per rigenerare la mappa **non serve il tuo computer**: su GitHub vai in *Actions → Aggiorna mappa → Run workflow*. In circa 5 minuti scarica la cartografia catastale aggiornata, rifà l'abbinamento, aggiorna la lista di verifica, salva i risultati e ripubblica la mappa. Parte anche da sola il 3 febbraio e il 3 agosto, quando l'Agenzia delle Entrate aggiorna i dati.

In locale (scarica ~1,5 GB):

```bash
python scripts/catasto_scarica.py        # estrae i 3 comuni in data/raw/catasto/
python scripts/usi_civici_catasto.py     # crea particelle.geojson
python scripts/lista_verifica.py         # aggiorna da_verificare.csv senza perdere gli esiti
python -m http.server                    # poi apri http://localhost:8000/mappa/
```

Il GeoJSON si apre anche in QGIS o in [geojson.io](https://geojson.io). Dettagli in [docs/cartografia.md](docs/cartografia.md).

## Aggiornare i dati

1. Scarica di nuovo il report "Atti" per comune dal [servizio Usi Civici della Regione Piemonte](https://servizi.regione.piemonte.it/catalogo/usi-civici-regione-piemonte-0).
2. Mettilo in `data/raw/usi_civici/` (puoi tenere i vecchi: il nome contiene la data di estrazione) e rilancia lo script.
3. Apri una pull request: i test girano da soli e `git diff` sui CSV mostra esattamente cosa è cambiato.
4. Dopo l'unione lancia *Aggiorna mappa* per rifare l'abbinamento con il catasto.

## Versioni

La versione attuale è la **0.1** (vedi [CHANGELOG.md](CHANGELOG.md)). Ogni release su GitHub ha in allegato i file dei dati (GeoJSON e CSV) così come erano in quella versione: per citare o riusare i dati, usa quelli.

Per pubblicare una nuova versione: aggiorna `CHANGELOG.md` e `CITATION.cff`, poi *Releases → Draft a new release*, tag `vX.Y.Z`. Il workflow *Rilascio* allega i file da solo.

## Come citare

Usa il pulsante *Cite this repository* su GitHub (da `CITATION.cff`) e cita anche le fonti dei dati: Regione Piemonte (usi civici) e Agenzia delle Entrate (cartografia catastale, CC-BY 4.0).

## Fonti e licenze

- Usi civici: Regione Piemonte – servizio *Usi civici consultazione dati*, estrazione del 23/10/2026.
- Cartografia catastale: Agenzia delle Entrate, servizi open data (da citare come fonte).
- Codice: licenza MIT (vedi `LICENSE`). I dati restano dei rispettivi enti: se li riusi, cita le fonti.

Segnalazioni e correzioni: apri una [issue](https://github.com/Comunita-Sassifraga/Soana_forest-map/issues).
