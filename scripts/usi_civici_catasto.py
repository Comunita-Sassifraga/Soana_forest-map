#!/usr/bin/env python3
"""Aggancia le particelle di data/processed/usi_civici/particelle.csv alla cartografia
catastale vettoriale dell'Agenzia delle Entrate e produce una mappa GeoJSON.

Prima scarica la cartografia dei comuni che ti interessano (vedi
docs/cartografia.md) e mettila in data/raw/catasto/ (esclusa da git) (GML, GeoJSON o GPKG;
anche più file). Poi:

    python scripts/usi_civici_catasto.py

Esce:
  data/processed/usi_civici/particelle.geojson          particelle trovate, con i dati dell'atto
  data/processed/usi_civici/particelle_non_trovate.csv particelle da cercare a mano

Come riconosce foglio e particella nella cartografia:
  * se c'è il campo INSPIRE NATIONALCADASTRALREFERENCE o INSPIREID_LOCALID
    (es. IT.AGE.PLA.H539_000600.92 = comune H539, foglio 6, particella 92) lo usa;
  * altrimenti indica tu le colonne con --col-comune, --col-foglio, --col-particella.

Molte particelle sono degli anni '30: nel frattempo possono essere state
frazionate o rinumerate, quindi è normale che una parte resti "non trovata".
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
# Esempi reali: H539_000600.92 · IT.AGE.PLA.H539_000600.92 · IT.AGE.PLA.G273_0033A0.673 (allegato A)
#               IT.AGE.PLA.B354A0018V0.2261 (comune con sezione A: niente "_")
RIF_NAZ = re.compile(
    r"^(?:IT\.AGE\.PLA\.)?(?P<cc>[A-Z]\d{3})(?:_|[A-Z])(?P<foglio>\d{4})[0-9A-Z]{2}\.(?P<particella>.+)$"
)
CAMPI_RIF = ("nationalcadastralreference", "inspireid_localid", "localid", "gml_id")


def campo_rif(colonne):
    """Primo campo che contiene il riferimento catastale, ignorando maiuscole/minuscole."""
    per_nome = {c.lower(): c for c in colonne}
    return next((per_nome[n] for n in CAMPI_RIF if n in per_nome), None)


def scomponi(rif):
    """'IT.AGE.PLA.H539_000600.92' -> ('H539', '6', '92'); None se non riconosciuto."""
    m = RIF_NAZ.match(str(rif).strip())
    if not m:
        return None
    return m["cc"], norm_foglio(m["foglio"]), norm_particella(m["particella"])


def norm_particella(s) -> str:
    s = str(s).strip().upper()
    return re.sub(r"^0+(?=[0-9A-Z])", "", s)


def norm_foglio(s) -> str:
    s = str(s).strip()
    return str(int(s)) if s.isdigit() else s.upper()


def leggi_catasto(cartella: Path, col_comune, col_foglio, col_particella):
    import geopandas as gpd

    file = [f for f in sorted(cartella.rglob("*")) if f.suffix.lower() in (".gml", ".geojson", ".json", ".gpkg", ".shp")]
    if not file:
        sys.exit(f"Nessun file cartografico in {cartella} (vedi docs/cartografia.md)")
    parti = []
    for f in file:
        try:
            # alcuni poligoni del catasto hanno anelli non chiusi: li ripariamo invece di perdere il comune
            g = gpd.read_file(f, engine="pyogrio", on_invalid="fix")
        except Exception as e:  # metadati o file non geografici dentro lo zip
            print(f"  salto {f.name}: {e}", file=sys.stderr)
            continue
        if g.empty or g.geometry is None or g.crs is None:
            print(f"  salto {f.name}: nessuna geometria", file=sys.stderr)
            continue
        if col_foglio and col_particella:
            g["_cc"] = g[col_comune].astype(str).str.strip().str.upper() if col_comune else ""
            g["_foglio"] = g[col_foglio].map(norm_foglio)
            g["_particella"] = g[col_particella].map(norm_particella)
        elif campo := campo_rif(g.columns):
            parti_rif = g[campo].map(scomponi)
            g = g[parti_rif.notna()].copy()  # scarta fogli (IT.AGE.MAP), strade, acque, codici ignoti
            if g.empty:
                print(f"  {f.name}: nessuna particella (file dei fogli?)", file=sys.stderr)
                continue
            parti_rif = parti_rif[parti_rif.notna()]
            g["_cc"] = [t[0] for t in parti_rif]
            g["_foglio"] = [t[1] for t in parti_rif]
            g["_particella"] = [t[2] for t in parti_rif]
        else:
            sys.exit(f"{f.name}: non trovo un campo con il riferimento catastale "
                     f"({', '.join(CAMPI_RIF)}); usa --col-foglio e --col-particella. "
                     f"Colonne disponibili: {list(g.columns)}")
        g = g[g.geometry.notna()].copy()
        g["geometry"] = g.geometry.make_valid()
        parti.append(g[["_cc", "_foglio", "_particella", "geometry"]].to_crs(4326))
    if not parti:
        sys.exit(f"Nessun file cartografico leggibile in {cartella}")
    tutto = pd.concat(parti, ignore_index=True)
    # controllo di buon senso: le particelle devono stare in Canavese / Valle Soana
    minx, miny, maxx, maxy = gpd.GeoSeries(tutto.geometry, crs=4326).total_bounds
    if not (6.5 < minx and maxx < 8.5 and 45.0 < miny and maxy < 46.2):
        sys.exit(f"Coordinate fuori zona ({minx:.3f},{miny:.3f},{maxx:.3f},{maxy:.3f}): "
                 "ordine degli assi lat/lon sbagliato?")
    return tutto


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catasto", type=Path, default=ROOT / "data" / "raw" / "catasto")
    ap.add_argument("--particelle", type=Path, default=ROOT / "data" / "processed" / "usi_civici" / "particelle.csv")
    ap.add_argument("--atti", type=Path, default=ROOT / "data" / "processed" / "usi_civici" / "atti.csv")
    ap.add_argument("--comuni", type=Path, default=ROOT / "data" / "comuni.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "processed" / "usi_civici" / "particelle.geojson")
    ap.add_argument("--non-trovate", type=Path, default=ROOT / "data" / "processed" / "usi_civici" / "particelle_non_trovate.csv")
    ap.add_argument("--col-comune", help="colonna con il codice catastale del comune (es. H539)")
    ap.add_argument("--col-foglio")
    ap.add_argument("--col-particella")
    a = ap.parse_args(argv)

    import geopandas as gpd

    part = pd.read_csv(a.particelle, dtype=str).fillna("")
    atti = pd.read_csv(a.atti, dtype=str).fillna("")[["id_atto", "data", "forma", "tipo"]]
    comuni = pd.read_csv(a.comuni, dtype=str)
    part = part.merge(comuni[["comune", "codice_catastale"]], on="comune", how="left")
    part["_cc"] = part["codice_catastale"].fillna("")
    part["_foglio"] = part["foglio"].map(norm_foglio)
    part["_particella"] = part["particella"].map(norm_particella)

    cat = leggi_catasto(a.catasto, a.col_comune, a.col_foglio, a.col_particella)
    if (cat["_cc"] == "").all():  # file senza codice comune: unisci solo per foglio/particella
        part["_cc"] = ""
    cat = cat.dissolve(by=["_cc", "_foglio", "_particella"], as_index=False)

    colonne = [c for c in part.columns if not c.startswith("_")]
    for c in ("superficie_mq", "superficie_parte_mq"):
        part[c] = pd.to_numeric(part[c], errors="coerce")

    # 1) corrispondenza esatta: stesso comune, foglio e numero di particella
    unite = part.merge(cat, on=["_cc", "_foglio", "_particella"], how="left", indicator=True)
    esatte = unite[unite["_merge"] == "both"].copy()
    resto = unite[unite["_merge"] == "left_only"][part.columns].copy()
    esatte["particelle_atto"] = esatte["particella_originale"]
    esatte["n_particelle_atto"] = 1

    # 2) porzioni storiche (26-a, 2AD, 218C...): si aggancia la particella "madre" (26, 2, 218)
    resto["_madre"] = resto["_particella"].str.extract(r"^(\d+)[-/]?[A-Z]{1,3}$", expand=False)
    madri = resto[resto["_madre"].notna()].merge(
        cat.rename(columns={"_particella": "_madre"}), on=["_cc", "_foglio", "_madre"], how="inner")
    aggr = {c: (lambda s: ", ".join(dict.fromkeys(x for x in s.astype(str) if x and x != "nan"))) for c in colonne}
    aggr.update({"superficie_mq": "sum", "superficie_parte_mq": "sum", "geometry": "first"})
    approssimate = madri.groupby(["_cc", "_foglio", "_madre"], as_index=False).agg(
        {**aggr, "particella_originale": lambda s: ", ".join(s)})
    if len(approssimate):
        approssimate["particelle_atto"] = approssimate["particella_originale"]
        approssimate["n_particelle_atto"] = madri.groupby(["_cc", "_foglio", "_madre"]).size().values
        approssimate["particella"] = approssimate["_madre"]
        approssimate["rif_catastale"] = approssimate["foglio"] + "/" + approssimate["_madre"]
    agganciate = set(zip(madri["id_atto"], madri["rif_catastale"]))
    mancanti = resto[[(i, r) not in agganciate for i, r in zip(resto["id_atto"], resto["rif_catastale"])]]

    campi = colonne + ["particelle_atto", "n_particelle_atto", "geometry"]
    gdf = gpd.GeoDataFrame(pd.concat([esatte[campi].assign(_tipo="esatta"),
                                      approssimate.reindex(columns=campi).assign(_tipo="madre")],
                                     ignore_index=True), geometry="geometry", crs=4326)
    gdf["area_mappa_mq"] = gdf.to_crs(32632).area.round().astype("Int64")
    rapporto = gdf["area_mappa_mq"].astype(float) / gdf["superficie_mq"]

    # quanto ci si può fidare dell'abbinamento
    gdf["corrispondenza"] = "da verificare: superficie diversa"
    gdf.loc[rapporto.between(0.8, 1.25), "corrispondenza"] = "esatta"
    gdf.loc[gdf["superficie_mq"].fillna(0) <= 0, "corrispondenza"] = "esatta: superficie non indicata nell'atto"
    gdf.loc[gdf["_tipo"] == "madre", "corrispondenza"] = "approssimata: porzione di questa particella"
    # se la particella madre è molto più grande (o piccola) di quanto citato negli atti,
    # il poligono intero sarebbe fuorviante: si tiene solo un punto indicativo
    fuori_scala = (gdf["_tipo"] == "madre") & ~rapporto.between(0.25, 4)
    gdf.loc[fuori_scala, "corrispondenza"] = "approssimata: solo posizione indicativa"
    gdf.loc[fuori_scala, "geometry"] = gdf.loc[fuori_scala].geometry.representative_point()
    gdf = gdf.drop(columns="_tipo")

    gdf = gdf.merge(atti, on="id_atto", how="left")  # id_atto multipli (aggregati) restano senza data
    gdf = gdf.sort_values(["comune", "rif_catastale"]).reset_index(drop=True)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    if a.out.exists():
        a.out.unlink()
    gdf.to_file(a.out, driver="GeoJSON", COORDINATE_PRECISION=6, RFC7946="YES")
    mancanti[colonne].to_csv(a.non_trovate, index=False)

    n_atto = int(gdf["n_particelle_atto"].sum())
    print(gdf["corrispondenza"].value_counts().to_string())
    print(f"Particelle degli atti collocate in mappa: {n_atto} su {len(part)} ({len(gdf)} poligoni) -> {a.out}")
    print(f"Non trovate {len(mancanti)} -> {a.non_trovate}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
