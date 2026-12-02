#!/usr/bin/env python3
"""Converte i report "Atti" del servizio Usi Civici della Regione Piemonte
(file .xls in data/raw/usi_civici/) in due tabelle CSV pulite:

  data/processed/usi_civici/atti.csv        un atto amministrativo per riga
  data/processed/usi_civici/particelle.csv  una particella catastale per riga, legata al suo atto

La località di ogni particella resta com'è scritta nell'atto (colonna `localita`);
accanto si aggiungono `toponimo` e `toponimo_prefisso`, presi dalla tabella curata
data/toponimi.csv tramite (comune, localita_originale).

Uso:
    python scripts/usi_civici_estrai.py
    python scripts/usi_civici_estrai.py --raw DIR --out DIR --toponimi FILE

Il report ha questa forma: una riga "Atto" (data, comune, forma, tipo) seguita
dalle righe delle particelle che quell'atto riguarda; la prima di queste ha
l'etichetta "Particelle" nella seconda colonna, le successive l'hanno vuota.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

import xlrd

ROOT = Path(__file__).resolve().parent.parent

INTESTAZIONE_ATTESA = [
    "DATA", "COMUNE", "FORMA", "TIPO", "FOGLIO", "PARTICELLA", "TIPO MAPPA",
    "SUPERFICIE", "PARTE", "SUP.PARTE", "LOCALITA'", "USO", "STATUS", "NOTE",
]

CAMPI_ATTI = [
    "id_atto", "comune", "data", "forma", "tipo", "n_particelle",
    "superficie_totale_mq", "file_origine",
]
CAMPI_PARTICELLE = [
    "id_atto", "comune", "foglio", "particella", "particella_originale", "rif_catastale", "tipo_mappa",
    "superficie_mq", "parte", "superficie_parte_mq", "localita", "toponimo", "toponimo_prefisso", "uso",
    "uso_originale", "status", "note",
]


def pulisci(v) -> str:
    """Testo senza spazi superflui (il report riempie le celle con spazi)."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def numero(v) -> str:
    """'11929.0000 ' -> '11929'; '78.5000' -> '78.5'; vuoto -> ''."""
    s = pulisci(v)
    if not s:
        return ""
    n = float(s.replace(",", "."))
    return str(int(n)) if n.is_integer() else f"{n:g}"


def data_iso(v) -> str:
    s = pulisci(v)
    return datetime.strptime(s, "%d/%m/%Y").date().isoformat() if s else ""


def foglio_pulito(v) -> str:
    """'0006' -> '6' (resta testo se non numerico)."""
    s = pulisci(v)
    return str(int(s)) if s.isdigit() else s


def particella_pulita(v) -> str:
    """Toglie gli zeri iniziali: '0092' -> '92', '0026-a' -> '26-a', '002H' -> '2H'."""
    s = pulisci(v)
    return re.sub(r"^0+(?=[0-9A-Za-z])", "", s)


def uso_pulito(v) -> str:
    """'.N. PRATO' -> 'PRATO'."""
    return re.sub(r"^\.?N\.\s*", "", pulisci(v))


def slug(comune: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "-", comune.upper()).strip("-")


def leggi_report(percorso: Path):
    """Restituisce (atti, particelle) come liste di dizionari."""
    foglio = xlrd.open_workbook(str(percorso)).sheet_by_index(0)
    righe = [foglio.row_values(r) for r in range(foglio.nrows)]

    # trova l'intestazione invece di assumere che sia alla riga 2
    try:
        i_int = next(i for i, r in enumerate(righe) if [pulisci(x) for x in r[2:16]] == INTESTAZIONE_ATTESA)
    except StopIteration:
        sys.exit(f"{percorso.name}: intestazione non riconosciuta, il formato del report è cambiato?")

    atti, particelle = [], []
    atto = None
    for n, r in enumerate(righe[i_int + 1:], start=i_int + 2):
        r = (list(r) + [""] * 16)[:16]
        etichetta = pulisci(r[1])
        if etichetta == "Atto":
            comune = pulisci(r[3])
            atto = {
                "id_atto": "",  # assegnato dopo, quando conosciamo l'ordine
                "comune": comune,
                "data": data_iso(r[2]),
                "forma": pulisci(r[4]),
                "tipo": pulisci(r[5]),
                "n_particelle": 0,
                "superficie_totale_mq": 0.0,
                "file_origine": percorso.name,
            }
            atti.append(atto)
        elif etichetta in ("Particelle", "") and pulisci(r[7]):
            if atto is None:
                sys.exit(f"{percorso.name} riga {n}: particella senza un atto che la preceda")
            sup = numero(r[9])
            p = {
                "_atto": atto,
                "comune": atto["comune"],
                "foglio": foglio_pulito(r[6]),
                "particella": particella_pulita(r[7]),
                "particella_originale": pulisci(r[7]),
                "tipo_mappa": pulisci(r[8]),
                "superficie_mq": sup,
                "parte": pulisci(r[10]),
                "superficie_parte_mq": numero(r[11]),
                "localita": pulisci(r[12]),
                "uso": uso_pulito(r[13]),
                "uso_originale": pulisci(r[13]),
                "status": pulisci(r[14]),
                "note": pulisci(r[15]),
            }
            p["rif_catastale"] = f"{p['foglio']}/{p['particella']}"
            particelle.append(p)
            atto["n_particelle"] += 1
            atto["superficie_totale_mq"] += float(sup or 0)
        elif any(pulisci(x) for x in r):
            sys.exit(f"{percorso.name} riga {n}: riga non riconosciuta: {r}")
    return atti, particelle


def leggi_toponimi(percorso: Path) -> dict[tuple[str, str], dict]:
    """(comune, localita_originale) -> riga di data/toponimi.csv."""
    if not percorso.exists():
        sys.exit(f"Tabella dei toponimi non trovata: {percorso}")
    with open(percorso, encoding="utf-8", newline="") as fh:
        righe = list(csv.DictReader(fh))
    tabella: dict[tuple[str, str], dict] = {}
    for r in righe:
        chiave = (r["comune"], r["localita_originale"])
        if chiave in tabella:
            sys.exit(f"{percorso.name}: riga ripetuta per {chiave}")
        tabella[chiave] = r
    return tabella


def aggiungi_toponimi(particelle: list[dict], tabella: dict, percorso: Path) -> None:
    """Aggiunge toponimo e toponimo_prefisso; si ferma se manca qualche località."""
    mancanti = sorted({(p["comune"], p["localita"]) for p in particelle
                       if p["localita"] and (p["comune"], p["localita"]) not in tabella})
    if mancanti:
        elenco = "\n".join(f"  {c},{loc}" for c, loc in mancanti)
        sys.exit(f"Località non presenti in {percorso}: aggiungile (comune,localita_originale,"
                 f"toponimo,toponimo_prefisso,note) e rilancia lo script.\n{elenco}")
    for p in particelle:
        r = tabella.get((p["comune"], p["localita"]), {}) if p["localita"] else {}
        p["toponimo"] = r.get("toponimo", "")
        p["toponimo_prefisso"] = r.get("toponimo_prefisso", "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "raw" / "usi_civici")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "processed" / "usi_civici")
    ap.add_argument("--toponimi", type=Path, default=ROOT / "data" / "toponimi.csv",
                    help="tabella curata delle località (default: data/toponimi.csv)")
    a = ap.parse_args(argv)

    file_xls = sorted(a.raw.glob("*.xls"))
    if not file_xls:
        sys.exit(f"Nessun .xls in {a.raw}")

    tutti_atti, tutte_particelle = [], []
    for f in file_xls:
        atti, particelle = leggi_report(f)
        tutti_atti += atti
        tutte_particelle += particelle

    aggiungi_toponimi(tutte_particelle, leggi_toponimi(a.toponimi), a.toponimi)

    # id stabili: COMUNE-AAAAMMGG-n (n distingue atti dello stesso comune e giorno)
    tutti_atti.sort(key=lambda x: (x["comune"], x["data"], x["forma"], x["tipo"]))
    visti: dict[str, int] = {}
    for at in tutti_atti:
        base = f"{slug(at['comune'])}-{at['data'].replace('-', '')}"
        visti[base] = visti.get(base, 0) + 1
        at["id_atto"] = f"{base}-{visti[base]}"
        at["superficie_totale_mq"] = numero(at["superficie_totale_mq"]) if at["n_particelle"] else ""
    for p in tutte_particelle:
        p["id_atto"] = p.pop("_atto")["id_atto"]

    def chiave_p(p):
        f = int(p["foglio"]) if p["foglio"].isdigit() else 10**6
        num = re.match(r"\d*", p["particella"]).group()
        return (p["comune"], p["id_atto"], f, int(num) if num else 10**9, p["particella"])

    tutte_particelle.sort(key=chiave_p)

    a.out.mkdir(parents=True, exist_ok=True)
    for nome, campi, righe in (("atti.csv", CAMPI_ATTI, tutti_atti),
                               ("particelle.csv", CAMPI_PARTICELLE, tutte_particelle)):
        with open(a.out / nome, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=campi, lineterminator="\n")
            w.writeheader()
            w.writerows(righe)

    print(f"{len(file_xls)} file, {len(tutti_atti)} atti, {len(tutte_particelle)} particelle -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
