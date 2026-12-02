"""Controlli sui dati: girano in locale con `pytest` e su GitHub a ogni push."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import usi_civici_estrai as ea  # noqa: E402


def leggi(nome):
    with open(ROOT / "data" / "processed" / "usi_civici" / nome, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_csv_aggiornati_rispetto_ai_raw(tmp_path):
    """I CSV nel repo devono essere quelli che lo script produce dai .xls."""
    ea.main(["--out", str(tmp_path)])
    for nome in ("atti.csv", "particelle.csv"):
        atteso = (tmp_path / nome).read_text(encoding="utf-8")
        attuale = (ROOT / "data" / "processed" / "usi_civici" / nome).read_text(encoding="utf-8")
        assert attuale == atteso, f"{nome} non aggiornato: rilancia python scripts/usi_civici_estrai.py"


def test_integrita():
    atti = leggi("atti.csv")
    part = leggi("particelle.csv")
    id_atti = {a["id_atto"] for a in atti}
    assert len(id_atti) == len(atti), "id_atto duplicati"
    assert all(p["id_atto"] in id_atti for p in part), "particelle legate a un atto inesistente"
    for a in atti:
        n = sum(p["id_atto"] == a["id_atto"] for p in part)
        assert n == int(a["n_particelle"]), a["id_atto"]
    chiavi = [(p["id_atto"], p["rif_catastale"]) for p in part]
    assert len(chiavi) == len(set(chiavi)), "particella ripetuta nello stesso atto"


def test_valori_ammessi():
    part = leggi("particelle.csv")
    assert {p["status"] for p in part} <= {"LEGITTIMATO", "AFFRANCATO", "DEMANIO CIVICO", "DA DEFINIRE"}
    assert all(p["foglio"].isdigit() for p in part)
    assert all(p["superficie_mq"] == "" or float(p["superficie_mq"]) >= 0 for p in part)


@pytest.mark.parametrize("grezzo,atteso", [("0092", "92"), ("0026-a", "26-a"), ("002H", "2H"), ("0", "0")])
def test_particella_pulita(grezzo, atteso):
    assert ea.particella_pulita(grezzo) == atteso


def test_unione_catasto(tmp_path):
    """Cartografia finta con 2 particelle di Ronco: devono essere trovate entrambe."""
    pytest.importorskip("geopandas")
    cat = tmp_path / "catasto"
    cat.mkdir()
    quadrato = [[[7.5, 45.5], [7.5001, 45.5], [7.5001, 45.5001], [7.5, 45.5001], [7.5, 45.5]]]
    feat = [
        {"type": "Feature", "properties": {"nationalCadastralReference": ref},
         "geometry": {"type": "Polygon", "coordinates": quadrato}}
        for ref in ("H539_000600.92", "H539_000700.26-a")
    ]
    (cat / "finto.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feat}))
    out = tmp_path / "out.geojson"
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "usi_civici_catasto.py"), "--catasto", str(cat),
         "--out", str(out), "--non-trovate", str(tmp_path / "nt.csv")],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    g = json.loads(out.read_text())
    assert sorted(f["properties"]["rif_catastale"] for f in g["features"]) == ["6/92", "7/26-a"]
