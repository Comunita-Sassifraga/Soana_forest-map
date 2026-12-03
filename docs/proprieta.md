# Proprietà attuale delle particelle

La tabella [`data/proprieta.csv`](../data/proprieta.csv) dice **che tipo di soggetto** possiede oggi ogni particella della mappa. Serve a capire, per esempio, quali terreni un tempo di uso civico sono tornati a un Comune e quali sono rimasti a privati.

## Regola fondamentale: niente nomi di privati

La repo e la mappa sono pubbliche. I nomi dei proprietari privati sono dati personali: pubblicarli associati ai terreni non è consentito senza una base giuridica, e la Comunità non ne ha bisogno per questo lavoro. Quindi:

- per i **privati** si scrive solo `privato`, mai nomi, cognomi, codici fiscali, quote o indirizzi;
- il nome si scrive solo per **Comuni ed enti pubblici** (colonna `ente`, es. "Comune di Ronco Canavese");
- le visure e gli appunti con i nominativi restano **fuori dalla repo** (archivio riservato della Comunità).

I test bloccano una tabella con colonne in più, un `ente` compilato per privati o note che sembrano contenere un nome o un codice fiscale. Sono controlli grossolani: la responsabilità resta di chi compila.

## Colonne

| colonna | cosa scrivere |
|---|---|
| `comune`, `foglio`, `particella` | la particella **attuale** (come nella mappa); non si modificano |
| `tipo_proprieta` | `comune`, `ente_pubblico`, `privato`, `misto` (intestatari pubblici e privati insieme); vuoto = non verificato |
| `ente` | solo per `comune` ed `ente_pubblico`: il nome dell'ente |
| `fonte` | da dove viene l'informazione, es. "visura catastale", "elenco beni comunali", "verbale Commissariato" |
| `data_verifica` | quando è stata controllata, formato AAAA-MM-GG |
| `note` | facoltative, senza dati personali |

Una riga riguarda la particella di oggi: se la mappa mostra una particella "madre" (abbinamento approssimato), il tipo di proprietà è quello della madre.

## Come contribuire

1. Verifica una particella (vedi [verifica.md](verifica.md) per le fonti).
2. Su GitHub apri `data/proprieta.csv`, matita ✏️, compila la riga, poi *Commit changes → Create a new branch → Propose changes*.
3. I controlli automatici dicono se qualcosa non va; dopo l'unione la mappa si aggiorna da sola (*Colora per → Proprietà oggi*).

Quando il catasto cambia, il workflow *Aggiorna mappa* aggiunge le righe delle particelle nuove senza toccare quelle già compilate; le righe di particelle che non sono più in mappa restano, così nessuna verifica va persa.
