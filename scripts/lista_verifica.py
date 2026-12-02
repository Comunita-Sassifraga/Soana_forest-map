#!/usr/bin/env python3
"""Crea la lista di lavoro per la verifica manuale delle particelle degli usi civici.

Legge i file prodotti da scripts/usi_civici_catasto.py:

  data/processed/usi_civici/particelle.geojson          (campo "corrispondenza")
  data/processed/usi_civici/particelle_non_trovate.csv

e scrive

  data/processed/usi_civici/da_verificare.csv

con una riga per ogni voce da controllare a mano:
  * "da verificare: superficie diversa"          (stesso numero, superficie diversa)
  * "approssimata: solo posizione indicativa"    (porzioni agganciate a una madre fuori scala)
  * particelle non trovate nel catasto attuale.

Priorità (rapporto = superficie in mappa / superficie nell'atto):
  alta   non trovata, oppure rapporto < 0,1 o > 10
  media  rapporto tra 0,1 e 0,25 o tra 4 e 10, oppure non calcolabile
         (superficie non indicata nell'atto)
  bassa  rapporto tra 0,25 e 4 (differenza moderata: di solito un frazionamento)

Le colonne stato / esito / fonte si compilano a mano (vedi docs/verifica.md).
Se il file esiste già, lo script le conserva: per ogni riga con la stessa chiave
(comune + rif_catastale + particelle_atto) riprende i valori già scritti. Le righe
con un esito compilato che non compaiono più nella lista non vengono cancellate:
restano in fondo, segnalate nel motivo.

    python scripts/lista_verifica.py
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATI = ROOT / "data" / "processed" / "usi_civici"

DA_VERIFICARE = "da verificare: superficie diversa"
SOLO_POSIZIONE = "approssimata: solo posizione indicativa"

COLONNE = [
    "priorita", "comune", "foglio", "rif_catastale", "particelle_atto", "id_atto",
    "localita", "uso", "superficie_atto_mq", "superficie_mappa_mq", "rapporto",
    "motivo", "cosa_fare", "stato", "esito", "fonte",
]
CHIAVE = ["comune", "rif_catastale", "particelle_atto"]
MANUALI = ["stato", "esito", "fonte"]
STATO_INIZIALE = "da fare"
ORDINE_PRIORITA = {"alta": 0, "media": 1, "bassa": 2}
NON_PIU_IN_LISTA = "[non più in lista dopo l'ultimo aggiornamento] "


def priorita(rapporto: float | None, non_trovata: bool = False) -> str:
    """Regola documentata in testa al file e in docs/verifica.md."""
    if non_trovata:
        return "alta"
    if rapporto is None:
        return "media"
    if rapporto < 0.1 or rapporto > 10:
        return "alta"
    if rapporto < 0.25 or rapporto > 4:
        return "media"
    return "bassa"


def calcola_rapporto(mappa, atto) -> float | None:
    try:
        mappa, atto = float(mappa), float(atto)
    except (TypeError, ValueError):
        return None
    if math.isnan(mappa) or math.isnan(atto) or atto <= 0:
        return None
    return mappa / atto


def fmt_num(x) -> str:
    """Interi senza decimali, vuoto se mancante: il CSV resta stabile tra un'esecuzione e l'altra."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return ""
    return "" if math.isnan(x) else str(int(round(x)))


def fmt_rapporto(r: float | None) -> str:
    if r is None:
        return ""
    return f"{r:.3f}" if r < 1 else f"{r:.2f}"


def volte(r: float) -> str:
    """0.2 -> '5 volte più piccola', 12 -> '12 volte più grande'."""
    if r >= 1:
        return f"{r:.0f} volte più grande" if r >= 10 else f"{r:.1f} volte più grande".replace(".", ",")
    inv = 1 / r
    return f"{inv:.0f} volte più piccola" if inv >= 10 else f"{inv:.1f} volte più piccola".replace(".", ",")


def testo(v) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    return str(v).strip()


def voce_da_verificare(p: dict) -> dict:
    r = calcola_rapporto(p.get("area_mappa_mq"), p.get("superficie_mq"))
    foglio, rif = testo(p.get("foglio")), testo(p.get("rif_catastale"))
    if r is not None and r < 1:
        motivo = (f"Stesso numero nel catasto attuale, ma la particella oggi è {volte(r)} "
                  f"della superficie dell'atto: probabilmente frazionata.")
        cosa = (f"Visura catastale storica della particella {rif}: trovare il frazionamento e le "
                f"particelle attuali in cui è finita la superficie dell'atto; se serve, confronto "
                f"con la mappa d'impianto del foglio {foglio}.")
    else:
        motivo = (f"Stesso numero nel catasto attuale, ma la particella oggi è {volte(r)} "
                  f"della superficie dell'atto: forse fusa con altre o rettificata."
                  if r is not None else "Stesso numero nel catasto attuale, superficie diversa.")
        cosa = (f"Visura catastale storica della particella {rif}: controllare fusioni o "
                f"rettifiche di superficie; confronto con la mappa d'impianto del foglio {foglio} "
                f"per capire quale parte corrisponde all'atto.")
    return {"_r": r, "_non_trovata": False, "motivo": motivo, "cosa_fare": cosa}


def voce_solo_posizione(p: dict) -> dict:
    r = calcola_rapporto(p.get("area_mappa_mq"), p.get("superficie_mq"))
    foglio, rif = testo(p.get("foglio")), testo(p.get("rif_catastale"))
    n = int(p.get("n_particelle_atto") or 1)
    porzioni = "1 porzione dell'atto agganciata" if n == 1 else f"{n} porzioni dell'atto agganciate"
    if r is None:
        motivo = (f"{porzioni} alla particella madre {rif}, "
                  f"ma l'atto non ne indica la superficie: in mappa c'è solo un punto indicativo.")
    else:
        motivo = (f"{porzioni} alla particella madre {rif}, "
                  f"che oggi è {volte(r)}: in mappa c'è solo un punto indicativo.")
    cosa = (f"Confronto con la mappa d'impianto del foglio {foglio} per individuare le porzioni "
            f"({testo(p.get('particelle_atto'))}) e ridisegnarle; visura catastale storica della "
            f"particella {rif} per i frazionamenti successivi.")
    return {"_r": r, "_non_trovata": False, "motivo": motivo, "cosa_fare": cosa}


def voce_non_trovata(p: dict) -> dict:
    foglio, part = testo(p.get("foglio")), testo(p.get("particella"))
    motivo = (f"La particella {foglio}/{part} dell'atto non esiste nel catasto attuale "
              f"e non è stato possibile agganciarla a una particella madre: non è in mappa.")
    cosa = (f"Visura catastale storica della particella {foglio}/{part} per seguirne "
            f"frazionamenti, soppressioni o rinumerazioni; confronto con la mappa d'impianto "
            f"del foglio {foglio}.")
    return {"_r": None, "_non_trovata": True, "motivo": motivo, "cosa_fare": cosa}


def riga(p: dict, extra: dict, superficie_mappa) -> dict:
    r = extra["_r"]
    return {
        "priorita": priorita(r, extra["_non_trovata"]),
        "comune": testo(p.get("comune")),
        "foglio": testo(p.get("foglio")),
        "rif_catastale": testo(p.get("rif_catastale")),
        "particelle_atto": testo(p.get("particelle_atto")) or testo(p.get("particella_originale")),
        "id_atto": testo(p.get("id_atto")),
        "localita": testo(p.get("localita")),
        "uso": testo(p.get("uso")),
        # 0 negli atti vuol dire "non indicata"
        "superficie_atto_mq": "" if fmt_num(p.get("superficie_mq")) == "0" else fmt_num(p.get("superficie_mq")),
        "superficie_mappa_mq": fmt_num(superficie_mappa),
        "rapporto": fmt_rapporto(r),
        "motivo": extra["motivo"],
        "cosa_fare": extra["cosa_fare"],
        "stato": STATO_INIZIALE,
        "esito": "",
        "fonte": "",
    }


def chiave_ordine(r: dict):
    foglio = r["foglio"]
    num = r["rif_catastale"].split("/", 1)[-1]
    return (
        ORDINE_PRIORITA.get(r["priorita"], 9),
        r["comune"],
        (0, int(foglio), "") if foglio.isdigit() else (1, 0, foglio),
        (0, int(num), "") if num.isdigit() else (1, 0, num),
        r["rif_catastale"],
        r["particelle_atto"],
    )


def costruisci(geojson: Path, non_trovate: Path) -> list[dict]:
    with open(geojson, encoding="utf-8") as fh:
        props = [f["properties"] for f in json.load(fh)["features"]]
    righe = []
    for p in props:
        if p.get("corrispondenza") == DA_VERIFICARE:
            righe.append(riga(p, voce_da_verificare(p), p.get("area_mappa_mq")))
        elif p.get("corrispondenza") == SOLO_POSIZIONE:
            righe.append(riga(p, voce_solo_posizione(p), p.get("area_mappa_mq")))
    nt = pd.read_csv(non_trovate, dtype=str, keep_default_na=False)
    for p in nt.to_dict("records"):
        righe.append(riga(p, voce_non_trovata(p), None))
    righe.sort(key=chiave_ordine)
    return righe


def compilata(r: dict) -> bool:
    return r.get("stato", "") not in ("", STATO_INIZIALE) or bool(r.get("esito")) or bool(r.get("fonte"))


def conserva_esiti(righe: list[dict], precedente: Path) -> tuple[list[dict], int, int]:
    """Riprende stato/esito/fonte dal file già esistente. Restituisce (righe, riprese, orfane)."""
    if not precedente.exists():
        return righe, 0, 0
    vecchie = pd.read_csv(precedente, dtype=str, keep_default_na=False).to_dict("records")
    per_chiave = {tuple(v.get(c, "") for c in CHIAVE): v for v in vecchie}
    riprese = 0
    for r in righe:
        v = per_chiave.pop(tuple(r[c] for c in CHIAVE), None)
        if v is not None and compilata(v):
            for c in MANUALI:
                r[c] = v.get(c, "")
            riprese += 1
    # voci verificate che nel frattempo sono uscite dalla lista: non si buttano
    orfane = []
    for v in per_chiave.values():
        if compilata(v):
            v = {c: v.get(c, "") for c in COLONNE}
            if not v["motivo"].startswith(NON_PIU_IN_LISTA):
                v["motivo"] = NON_PIU_IN_LISTA + v["motivo"]
            orfane.append(v)
    orfane.sort(key=chiave_ordine)
    return righe + orfane, riprese, len(orfane)


def scrivi(righe: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLONNE, lineterminator="\n")
        w.writeheader()
        w.writerows(righe)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--geojson", type=Path, default=DATI / "particelle.geojson")
    ap.add_argument("--non-trovate", type=Path, default=DATI / "particelle_non_trovate.csv")
    ap.add_argument("--out", type=Path, default=DATI / "da_verificare.csv")
    a = ap.parse_args(argv)

    righe = costruisci(a.geojson, a.non_trovate)
    n_nuove = len(righe)
    righe, riprese, orfane = conserva_esiti(righe, a.out)
    scrivi(righe, a.out)

    conteggi = pd.Series([r["priorita"] for r in righe[:n_nuove]]).value_counts()
    print(f"Voci da verificare: {n_nuove} -> {a.out}")
    for p in ORDINE_PRIORITA:
        print(f"  {p:6s} {int(conteggi.get(p, 0))}")
    if riprese:
        print(f"Esiti già compilati ripresi: {riprese}")
    if orfane:
        print(f"Attenzione: {orfane} voci verificate non sono più in lista; restano in fondo al file.",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
