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


@pytest.mark.parametrize("rif,atteso", [
    ("H539_000600.92", ("H539", "6", "92")),
    ("IT.AGE.PLA.H539_000600.92", ("H539", "6", "92")),
    ("IT.AGE.PLA.M011_000200.2", ("M011", "2", "2")),
    ("IT.AGE.PLA.G273_0033A0.673", ("G273", "33", "673")),
    ("IT.AGE.PLA.B354A0018V0.2261", ("B354", "18", "2261")),
    ("IT.AGE.PLA.E301_000300.02AD", ("E301", "3", "2AD")),
    ("IT.AGE.MAP.H539_000600", None),
])
def test_riferimento_catastale(rif, atteso):
    pytest.importorskip("pandas")
    import usi_civici_catasto as uc
    assert uc.scomponi(rif) == atteso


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
        {"type": "Feature", "properties": {"INSPIREID_LOCALID": ref},
         "geometry": {"type": "Polygon", "coordinates": quadrato}}
        for ref in ("IT.AGE.PLA.H539_000600.92", "IT.AGE.PLA.H539_000700.26-a", "IT.AGE.PLA.H539_000700.26",
                "IT.AGE.PLA.H539_0006A0.STRADA")
    ]
    (cat / "finto.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feat}))
    # come i *_map.gml veri: solo fogli, nessuna particella
    fogli = [{"type": "Feature", "properties": {"INSPIREID_LOCALID": "IT.AGE.MAP.H539_000600"},
              "geometry": {"type": "Polygon", "coordinates": quadrato}}]
    (cat / "H539_map.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": fogli}))
    out = tmp_path / "out.geojson"
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "usi_civici_catasto.py"), "--catasto", str(cat),
         "--out", str(out), "--non-trovate", str(tmp_path / "nt.csv")],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    g = json.loads(out.read_text())
    per_rif = {f["properties"]["rif_catastale"]: f["properties"] for f in g["features"]}
    assert sorted(per_rif) == ["6/92", "7/26", "7/26-a"]
    # 26-b e 26-c dell'atto non esistono più: finiscono sulla particella madre 26
    assert per_rif["7/26"]["particelle_atto"] == "0026-b, 0026-c"
    assert per_rif["7/26"]["n_particelle_atto"] == 2
    assert per_rif["7/26"]["corrispondenza"].startswith("approssimata")
    assert per_rif["7/26-a"]["n_particelle_atto"] == 1
    nt = (tmp_path / "nt.csv").read_text()
    assert "7/26-b" not in nt and "6/92" not in nt


def _zip_bytes(files: dict) -> bytes:
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for nome, dati in files.items():
            z.writestr(nome, dati)
    return buf.getvalue()


def test_estrazione_zip_annidati(tmp_path):
    """Regione -> provincia -> comune: estrae solo i 3 comuni della valle."""
    import catasto_scarica as cs
    comune = lambda cc: _zip_bytes({f"{cc}_ple.gml": f"<gml {cc}/>", f"{cc}_ple.gfs": "gfs"})
    provincia_to = _zip_bytes({
        "H539_RONCO CANAVESE.zip": comune("H539"),
        "A222_ALPIGNANO.zip": comune("A222"),       # altro comune: da saltare
        "E301/particelle.gml": "<gml E301/>",        # codice solo nella cartella
        "B510.zip": comune("B510"),
    })
    regione = tmp_path / "PIEMONTE.zip"
    regione.write_bytes(_zip_bytes({"PIEMONTE/TO.zip": provincia_to, "PIEMONTE/CN.zip": _zip_bytes({"D205.zip": comune("D205")})}))
    out = tmp_path / "catasto"
    assert cs.main(["--zip", str(regione), "--out", str(out)]) == 0
    nomi = sorted(p.name for p in out.iterdir())
    assert nomi == ["B510_ple.gfs", "B510_ple.gml", "E301_particelle.gml", "H539_ple.gfs", "H539_ple.gml"]


def leggi_toponimi():
    with open(ROOT / "data" / "toponimi.csv", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_toponimi_coprono_tutte_le_localita():
    """Ogni località non vuota di particelle.csv deve avere una riga in data/toponimi.csv."""
    chiavi = {(t["comune"], t["localita_originale"]) for t in leggi_toponimi()}
    mancanti = {(p["comune"], p["localita"]) for p in leggi("particelle.csv") if p["localita"]} - chiavi
    assert not mancanti, f"aggiungi a data/toponimi.csv: {sorted(mancanti)}"


def test_toponimi_tabella_pulita():
    top = leggi_toponimi()
    assert list(top[0]) == ["comune", "localita_originale", "toponimo", "toponimo_prefisso", "note"]
    chiavi = [(t["comune"], t["localita_originale"]) for t in top]
    assert len(chiavi) == len(set(chiavi)), "righe ripetute in toponimi.csv"
    assert all(t["localita_originale"] for t in top), "le celle vuote non vanno in toponimi.csv"
    assert not [t["toponimo"] for t in top if t["toponimo"].lower().startswith("reg")], "prefisso Reg. rimasto"
    assert not [t["toponimo"] for t in top if t["toponimo"].isupper()], "toponimo tutto maiuscolo"
    # i valori che non sono toponimi (rimandi, "idem") restano senza toponimo ma con una nota
    assert all(t["note"] for t in top if not t["toponimo"])


def test_toponimi_in_particelle():
    top = {(t["comune"], t["localita_originale"]): t for t in leggi_toponimi()}
    for p in leggi("particelle.csv"):
        t = top.get((p["comune"], p["localita"]), {})
        assert p["toponimo"] == t.get("toponimo", ""), p["rif_catastale"]
        assert p["toponimo_prefisso"] == t.get("toponimo_prefisso", ""), p["rif_catastale"]
        assert not p["toponimo"].startswith("Reg")


def test_localita_invariata_rispetto_ai_report():
    """La colonna localita resta il dato grezzo dei .xls: la normalizzazione sta solo in toponimo."""
    grezze = []
    for f in sorted((ROOT / "data" / "raw" / "usi_civici").glob("*.xls")):
        grezze += [(p["comune"], p["rif_catastale"], p["localita"]) for p in ea.leggi_report(f)[1]]
    csv_ = [(p["comune"], p["rif_catastale"], p["localita"]) for p in leggi("particelle.csv")]
    assert sorted(csv_) == sorted(grezze)


def test_localita_mancante_fa_fallire(tmp_path):
    ridotta = tmp_path / "toponimi.csv"
    righe = [t for t in leggi_toponimi() if t["localita_originale"] != "Reg.Molino"]
    with open(ridotta, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(righe[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(righe)
    with pytest.raises(SystemExit) as e:
        ea.main(["--out", str(tmp_path / "out"), "--toponimi", str(ridotta)])
    assert "Reg.Molino" in str(e.value) and "aggiungi" in str(e.value)
