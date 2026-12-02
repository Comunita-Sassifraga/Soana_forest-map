#!/usr/bin/env python3
"""Scarica la cartografia catastale vettoriale dei comuni della Valle Soana.

Usa il "download massivo" regionale dell'Agenzia delle Entrate (licenza CC-BY 4.0):
    https://wfs.cartografia.agenziaentrate.gov.it/inspire/wfs/GetDataset.php?dataset=PIEMONTE.zip

Il file regionale contiene zip annidati (regione -> provincia -> comune). Lo script
li apre uno dentro l'altro ed estrae in data/raw/catasto/ solo i file dei comuni
elencati in data/comuni.csv (riconosciuti dal codice catastale nel nome, es. H539).

Uso:
    python scripts/catasto_scarica.py                 # scarica e estrae
    python scripts/catasto_scarica.py --zip PIEMONTE.zip   # usa un file già scaricato
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = "https://wfs.cartografia.agenziaentrate.gov.it/inspire/wfs/GetDataset.php?dataset=PIEMONTE.zip"
CODICE = re.compile(r"(?<![A-Z0-9])([A-Z]\d{3})(?![0-9])")
ESTENSIONI_DATI = (".gml", ".gfs", ".xml", ".geojson", ".json", ".gpkg")
MAX_ZIP_IN_MEMORIA = 300 * 1024 * 1024


def codici_comuni(percorso: Path) -> set[str]:
    with open(percorso, encoding="utf-8") as fh:
        return {r["codice_catastale"].strip().upper() for r in csv.DictReader(fh)}


def codici_nel_nome(nome: str) -> set[str]:
    return set(CODICE.findall(Path(nome).name.upper()))


def scarica(url: str, dest: Path) -> None:
    print(f"Scarico {url}", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Soana_forest-map (github.com/Comunita-Sassifraga)"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as fh:
        tipo = r.headers.get("Content-Type", "")
        if "html" in tipo:
            sys.exit(f"Il server ha risposto con una pagina ({tipo}) invece dello zip")
        shutil.copyfileobj(r, fh, length=1024 * 1024)
    print(f"  {dest.stat().st_size / 1e6:.0f} MB", flush=True)


def estrai(zf: zipfile.ZipFile, codici: set[str], out: Path, percorso: str = "") -> list[Path]:
    """Visita lo zip e i suoi zip interni; estrae i file dei comuni voluti."""
    trovati: list[Path] = []
    for info in zf.infolist():
        if info.is_dir():
            continue
        nome = info.filename
        nel_nome = codici_nel_nome(nome)
        if nome.lower().endswith(".zip"):
            # zip di un altro comune: salta senza aprirlo
            if nel_nome and not (nel_nome & codici):
                continue
            with zf.open(info) as interno:
                if info.file_size <= MAX_ZIP_IN_MEMORIA:
                    dati = io.BytesIO(interno.read())
                    with zipfile.ZipFile(dati) as z2:
                        trovati += estrai(z2, codici, out, f"{percorso}{nome}/")
                else:
                    with tempfile.TemporaryFile() as tmp:
                        shutil.copyfileobj(interno, tmp, length=1024 * 1024)
                        tmp.seek(0)
                        with zipfile.ZipFile(tmp) as z2:
                            trovati += estrai(z2, codici, out, f"{percorso}{nome}/")
        elif nome.lower().endswith(ESTENSIONI_DATI):
            percorso_completo = f"{percorso}{nome}"
            miei = (codici_nel_nome(nome) | codici_nel_nome(percorso_completo.replace("/", " "))) & codici
            if miei:
                base = Path(nome).name
                # il codice comune deve stare nel nome del file, anche se era solo nella cartella
                dest = out / (base if codici_nel_nome(base) & codici else f"{sorted(miei)[0]}_{base}")
                with zf.open(info) as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                trovati.append(dest)
                print(f"  estratto {percorso_completo}", flush=True)
    return trovati


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", type=Path, help="PIEMONTE.zip già scaricato (altrimenti lo scarica)")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--comuni", type=Path, default=ROOT / "data" / "comuni.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "raw" / "catasto")
    a = ap.parse_args(argv)

    codici = codici_comuni(a.comuni)
    a.out.mkdir(parents=True, exist_ok=True)
    for vecchio in a.out.iterdir():
        if vecchio.name != ".gitkeep" and vecchio.is_file():
            vecchio.unlink()

    with tempfile.TemporaryDirectory() as tmp:
        zip_path = a.zip
        if zip_path is None:
            zip_path = Path(tmp) / "PIEMONTE.zip"
            scarica(a.url, zip_path)
        with zipfile.ZipFile(zip_path) as zf:
            trovati = estrai(zf, codici, a.out)

    mancanti = {c for c in codici if not any(c in f.name.upper() for f in trovati)}
    print(f"{len(trovati)} file estratti in {a.out}")
    if mancanti:
        sys.exit(f"Nessun file trovato per: {', '.join(sorted(mancanti))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
