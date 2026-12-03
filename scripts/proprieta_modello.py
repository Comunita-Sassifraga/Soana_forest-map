#!/usr/bin/env python3
"""Prepara e tiene aggiornata la tabella data/proprieta.csv: il TIPO di proprietà
attuale di ogni particella che compare nella mappa degli usi civici.

La tabella si compila a mano (vedi docs/proprieta.md). Contiene solo categorie
(comune, ente pubblico, privato, misto) e MAI nomi di persone fisiche.

Lo script:
  - aggiunge una riga vuota per ogni particella della mappa che ancora non c'è;
  - conserva tutto quello che è già stato compilato;
  - non cancella righe: se una particella esce dalla mappa (es. nuovo catasto)
    la riga resta e viene segnalata, così nessuna verifica va persa.

Uso:
    python scripts/proprieta_modello.py
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CAMPI = ["comune", "foglio", "particella", "tipo_proprieta", "ente", "fonte", "data_verifica", "note"]
TIPI = {
    "comune": "di proprietà di un Comune",
    "ente_pubblico": "di un altro ente pubblico (Stato, Regione, Città metropolitana, Parco, …)",
    "privato": "di uno o più privati (persone o società)",
    "misto": "intestatari di tipo diverso (es. Comune e privati)",
}


def chiave(r: dict) -> tuple:
    num = re.match(r"\d*", r["particella"]).group()
    return (r["comune"], int(r["foglio"]) if r["foglio"].isdigit() else 10**6,
            int(num) if num else 10**9, r["particella"])


def particelle_mappa(geojson: Path) -> set[tuple[str, str, str]]:
    with open(geojson, encoding="utf-8") as fh:
        feats = json.load(fh)["features"]
    return {(f["properties"]["comune"], str(f["properties"]["foglio"]), str(f["properties"]["particella"]))
            for f in feats}


def leggi(percorso: Path) -> list[dict]:
    if not percorso.exists():
        return []
    with open(percorso, encoding="utf-8", newline="") as fh:
        righe = list(csv.DictReader(fh))
    return [{c: (r.get(c) or "").strip() for c in CAMPI} for r in righe]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--geojson", type=Path, default=ROOT / "data" / "processed" / "usi_civici" / "particelle.geojson")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "proprieta.csv")
    a = ap.parse_args(argv)

    esistenti = leggi(a.out)
    per_chiave = {(r["comune"], r["foglio"], r["particella"]): r for r in esistenti}
    if len(per_chiave) != len(esistenti):
        sys.exit(f"{a.out}: particelle ripetute, correggi a mano prima di rilanciare")

    mappa = particelle_mappa(a.geojson)
    nuove = 0
    for comune, foglio, particella in mappa:
        if (comune, foglio, particella) not in per_chiave:
            per_chiave[(comune, foglio, particella)] = {
                "comune": comune, "foglio": foglio, "particella": particella,
                **{c: "" for c in CAMPI[3:]},
            }
            nuove += 1

    fuori = sorted(k for k in per_chiave if k not in mappa)
    righe = sorted(per_chiave.values(), key=chiave)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPI, lineterminator="\n")
        w.writeheader()
        w.writerows(righe)

    compilate = sum(1 for r in righe if r["tipo_proprieta"])
    print(f"{a.out}: {len(righe)} particelle, {compilate} compilate, {nuove} aggiunte ora")
    for k in fuori:
        print(f"  attenzione: {k[0]} {k[1]}/{k[2]} non è più nella mappa (riga conservata)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
