# Come contribuire

Grazie dell'interesse! La repo è curata da Comunità Sassifraga; segnalazioni e correzioni sono benvenute, anche da chi non scrive codice.

## Segnalare un errore

Apri una [issue](https://github.com/Comunita-Sassifraga/Soana_forest-map/issues/new/choose) e scegli il modello:

- **Errore nella mappa o nei dati**: una particella nel posto sbagliato, un numero che non torna, la pagina che non funziona;
- **Particella da verificare / correggere**: una particella non trovata o un documento che la riguarda;
- **Proposta di nuovo strato**: nuovi dati da aggiungere alla mappa.

Indica sempre comune, foglio/particella (o `id_atto`) e, se ce l'hai, la fonte (documento, archivio, data).

## Proporre correzioni ai dati

1. Fai un fork e apri una pull request.
2. **Non modificare mai a mano i file in `data/raw/`**: sono le estrazioni originali delle fonti. Se la fonte è cambiata, aggiungi il nuovo file accanto al vecchio (il nome contiene la data di estrazione).
3. Tutto ciò che sta in `data/processed/` si **rigenera con gli script**, non si corregge a mano:
   ```bash
   python scripts/usi_civici_estrai.py   # .xls -> CSV
   pytest -q                             # controlli sui dati
   ```
   Il GeoJSON si rigenera con *Actions → Aggiorna mappa → Run workflow* (vedi [docs/cartografia.md](docs/cartografia.md)).
4. Se un dato della fonte è sbagliato, la correzione va nello script (con un commento che citi il documento), così resta tracciata e si ripete a ogni aggiornamento.

## Dati personali

La repo è pubblica: **non inserire mai nomi, codici fiscali, indirizzi o altri dati di persone private**, né nei dati né nelle issue. Per la proprietà delle particelle si indica solo la categoria (vedi [docs/proprieta.md](docs/proprieta.md)); visure e documenti con nominativi restano fuori dalla repo.

## Aggiungere un nuovo strato

Prima apri una issue con il modello *Proposta di nuovo strato*, per verificare fonte e licenza. Poi segui la stessa struttura degli usi civici:

| Cosa | Dove |
|---|---|
| dati originali, non modificati | `data/raw/<strato>/` |
| dati ripuliti e generati | `data/processed/<strato>/` |
| script | `scripts/<strato>_*.py` (es. `scripts/<strato>_estrai.py`) |
| test | `tests/test_<strato>.py` |
| documentazione | `docs/<strato>.md`: fonte, licenza, glossario, come aggiornare |

## Convenzioni

- Documentazione, commenti, nomi di colonne e messaggi di commit in **italiano**.
- CSV in UTF-8 con intestazione; coordinate in WGS84 (EPSG:4326) nei GeoJSON.
- Gli script si lanciano dalla radice della repo e non chiedono input interattivi.
- Prima della pull request: `pytest -q` e `ruff check scripts tests` devono passare (lo controlla anche il workflow *Verifica dati*).
- Commit piccoli, con un messaggio che dica cosa cambia e perché.

## Licenze e attribuzione

- **Codice**: licenza MIT (vedi [`LICENSE`](LICENSE)). Contribuendo accetti che il tuo codice sia distribuito con la stessa licenza.
- **Dati**: restano dei rispettivi enti e vanno citati se li riusi:
  - usi civici: Regione Piemonte – servizio *Usi civici consultazione dati*;
  - cartografia catastale: Agenzia delle Entrate – Cartografia catastale, licenza CC-BY 4.0.
- Per un nuovo strato usa solo dati con licenza che ne consenta la ridistribuzione, e indicala nella documentazione.
- Per citare la repo vedi [`CITATION.cff`](CITATION.cff).
