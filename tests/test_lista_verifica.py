"""Controlli sulla lista di verifica manuale (scripts/lista_verifica.py)."""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATI = ROOT / "data" / "processed" / "usi_civici"
SCRIPT = ROOT / "scripts" / "lista_verifica.py"
sys.path.insert(0, str(ROOT / "scripts"))

import lista_verifica as lv  # noqa: E402


def leggi(percorso):
    with open(percorso, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def genera(out, *altri):
    """Lancia lo script come da riga di comando, scrivendo in `out` (mai nella repo)."""
    r = subprocess.run([sys.executable, str(SCRIPT), "--out", str(out), *altri],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return r


def test_lo_script_gira(tmp_path):
    out = tmp_path / "da_verificare.csv"
    r = genera(out)
    assert out.exists()
    assert "Voci da verificare" in r.stdout


def test_csv_committato_aggiornato(tmp_path):
    # si parte dal file committato, così gli esiti già compilati vengono ripresi come nell'uso reale
    out = tmp_path / "da_verificare.csv"
    shutil.copy(DATI / "da_verificare.csv", out)
    genera(out)
    assert (DATI / "da_verificare.csv").read_text(encoding="utf-8") == out.read_text(encoding="utf-8"), \
        "da_verificare.csv non aggiornato: rilancia python scripts/lista_verifica.py"


def test_deterministico(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    genera(a)
    genera(b)
    assert a.read_bytes() == b.read_bytes()


def test_campi_obbligatori():
    righe = leggi(DATI / "da_verificare.csv")
    assert righe
    assert list(righe[0].keys()) == lv.COLONNE
    for r in righe:
        for campo in ("priorita", "motivo", "cosa_fare", "comune", "rif_catastale", "stato"):
            assert r[campo].strip(), f"{campo} vuoto in {r['comune']} {r['rif_catastale']}"
        assert r["priorita"] in ("alta", "media", "bassa")


def test_numero_righe_come_sorgenti():
    with open(DATI / "particelle.geojson", encoding="utf-8") as fh:
        corr = [f["properties"]["corrispondenza"] for f in json.load(fh)["features"]]
    attese = (corr.count("da verificare: superficie diversa")
              + corr.count("approssimata: solo posizione indicativa")
              + len(leggi(DATI / "particelle_non_trovate.csv")))
    righe = [r for r in leggi(DATI / "da_verificare.csv") if not r["motivo"].startswith(lv.NON_PIU_IN_LISTA)]
    assert len(righe) == attese


def test_ordinamento_e_chiave_unica():
    righe = [r for r in leggi(DATI / "da_verificare.csv") if not r["motivo"].startswith(lv.NON_PIU_IN_LISTA)]
    assert righe == sorted(righe, key=lv.chiave_ordine)
    chiavi = [tuple(r[c] for c in lv.CHIAVE) for r in righe]
    assert len(chiavi) == len(set(chiavi)), "chiave comune + rif_catastale + particelle_atto ripetuta"


def test_regola_priorita():
    assert lv.priorita(None, non_trovata=True) == "alta"
    assert lv.priorita(0.05) == "alta"
    assert lv.priorita(12) == "alta"
    assert lv.priorita(0.2) == "media"
    assert lv.priorita(5) == "media"
    assert lv.priorita(None) == "media"
    assert lv.priorita(0.5) == "bassa"
    assert lv.priorita(2) == "bassa"


def test_esiti_conservati(tmp_path):
    out = tmp_path / "da_verificare.csv"
    shutil.copy(DATI / "da_verificare.csv", out)
    righe = leggi(out)
    # compila a mano due righe, e aggiungine una che non è più in lista
    righe[0].update(stato="fatto", esito="frazionata nel 1962 in 2/43 e 2/210", fonte="visura storica 2026")
    righe[-1].update(stato="in corso", esito="", fonte="")
    sparita = dict(righe[1], rif_catastale="99/999", particelle_atto="0999",
                   stato="fatto", esito="particella soppressa", fonte="archivio comunale")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=lv.COLONNE, lineterminator="\n")
        w.writeheader()
        w.writerows(righe + [sparita])

    genera(out)
    nuove = leggi(out)
    per_chiave = {tuple(r[c] for c in lv.CHIAVE): r for r in nuove}

    r0 = per_chiave[tuple(righe[0][c] for c in lv.CHIAVE)]
    assert (r0["stato"], r0["esito"], r0["fonte"]) == ("fatto", "frazionata nel 1962 in 2/43 e 2/210",
                                                       "visura storica 2026")
    assert per_chiave[tuple(righe[-1][c] for c in lv.CHIAVE)]["stato"] == "in corso"
    # la voce verificata che non è più in lista resta, in fondo e segnalata
    assert nuove[-1]["rif_catastale"] == "99/999"
    assert nuove[-1]["esito"] == "particella soppressa"
    assert nuove[-1]["motivo"].startswith(lv.NON_PIU_IN_LISTA)
    # le altre righe sono quelle di sempre
    assert len(nuove) == len(righe) + 1

    # rilanciando ancora non cambia nulla (il segnale non si ripete)
    prima = out.read_text(encoding="utf-8")
    genera(out)
    assert out.read_text(encoding="utf-8") == prima
