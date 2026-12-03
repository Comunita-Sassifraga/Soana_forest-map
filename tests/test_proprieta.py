"""Controlli su data/proprieta.csv: categorie ammesse e niente nomi di privati."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import proprieta_modello as pm  # noqa: E402

TABELLA = ROOT / "data" / "proprieta.csv"
GEOJSON = ROOT / "data" / "processed" / "usi_civici" / "particelle.geojson"


def righe():
    with open(TABELLA, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_intestazione():
    with open(TABELLA, encoding="utf-8", newline="") as fh:
        assert next(csv.reader(fh)) == pm.CAMPI, "colonne diverse da quelle previste: niente colonne in più (es. nomi)"


def test_categorie_ammesse():
    for r in righe():
        assert r["tipo_proprieta"] in ("", *pm.TIPI), f"{r['comune']} {r['foglio']}/{r['particella']}: " \
            f"tipo '{r['tipo_proprieta']}' non ammesso ({', '.join(pm.TIPI)})"


def test_ente_solo_per_soggetti_pubblici():
    """Il nome si scrive solo per Comuni ed enti pubblici, mai per privati."""
    for r in righe():
        if r["tipo_proprieta"] in ("privato", "misto", ""):
            assert not r["ente"], f"{r['comune']} {r['foglio']}/{r['particella']}: " \
                "'ente' va lasciato vuoto per privato/misto/non verificato"


def test_compilate_hanno_fonte_e_data():
    for r in righe():
        if r["tipo_proprieta"]:
            assert r["fonte"], f"{r['foglio']}/{r['particella']}: manca la fonte"
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["data_verifica"]), \
                f"{r['foglio']}/{r['particella']}: data_verifica deve essere AAAA-MM-GG"


def test_note_senza_dati_personali_evidenti():
    """Controllo grossolano: niente codici fiscali né titoli seguiti da nomi."""
    cf = re.compile(r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", re.I)
    titolo = re.compile(r"\b(sig\.?|sig\.ra|signor|signora|dott\.?|eredi)\s+[A-Z]", re.I)
    for r in righe():
        testo = f"{r['note']} {r['fonte']}"
        assert not cf.search(testo), f"{r['foglio']}/{r['particella']}: sembra un codice fiscale"
        assert not titolo.search(testo), f"{r['foglio']}/{r['particella']}: sembra un nome di persona"


def test_una_riga_per_ogni_particella_della_mappa():
    with open(GEOJSON, encoding="utf-8") as fh:
        feats = json.load(fh)["features"]
    in_mappa = {(f["properties"]["comune"], str(f["properties"]["foglio"]), str(f["properties"]["particella"]))
                for f in feats}
    chiavi = [(r["comune"], r["foglio"], r["particella"]) for r in righe()]
    assert len(chiavi) == len(set(chiavi)), "particelle ripetute"
    mancanti = in_mappa - set(chiavi)
    assert not mancanti, f"{len(mancanti)} particelle della mappa mancano: lancia python scripts/proprieta_modello.py"


def test_rilancio_conserva_il_compilato(tmp_path):
    out = tmp_path / "proprieta.csv"
    pm.main(["--out", str(out)])
    with open(out, encoding="utf-8", newline="") as fh:
        r = list(csv.DictReader(fh))
    r[0].update(tipo_proprieta="comune", ente="Comune di prova", fonte="visura catastale", data_verifica="2026-12-03")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=pm.CAMPI, lineterminator="\n")
        w.writeheader()
        w.writerows(r)
    pm.main(["--out", str(out)])
    with open(out, encoding="utf-8", newline="") as fh:
        dopo = list(csv.DictReader(fh))
    assert dopo[0]["tipo_proprieta"] == "comune" and dopo[0]["ente"] == "Comune di prova"
    assert len(dopo) == len(r)
