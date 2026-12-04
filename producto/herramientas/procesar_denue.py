"""Convierte el DENUE de INEGI (descarga masiva por sector, CSV) en tablas ligeras por estado.

Entrada:
  <crudo>/denue/denue_00_*_csv.zip       (inegi.org.mx → Descarga masiva → DENUE, por sector, todo el país)
  E:/4site/INEGI_DENUE_grandes/*.csv      (opcional: establecimientos de 251+ personas, todos los sectores)
Salida:
  producto/datos_denue/denue_NN.parquet   un renglón por establecimiento de los giros que usa 4site:
                                          lat, lng, act (código SCIAN), est (estrato de personal 0-6), mun
  producto/datos_denue/grandes.parquet    empleadores de 251+ personas de cualquier sector (con nombre)
  producto/datos_denue/indice.json        caja de cada estado y conteo por municipio y giro

Uso:  python herramientas/procesar_denue.py E:\\4site\\_inegi_crudo\\denue [carpeta_grandes]
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import zipfile

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from foursite.denue import CODIGOS_GUARDADOS, ESTRATOS, GIRO_SCIAN, NEVERIA, giro_de_codigo  # noqa: E402

SALIDA = os.path.join(os.path.dirname(AQUI), "datos_denue")
PATRON_NEVERIA = re.compile(r"NIEVE|NEVER|PALET|HELAD|ICE ?CREAM|MICHOACANA|YOGUR|RASPAD|GELAT", re.I)


def leer_zip(ruta: str) -> pd.DataFrame:
    with zipfile.ZipFile(ruta) as z:
        nombre = next(n for n in z.namelist() if n.startswith("conjunto_de_datos/") and n.endswith(".csv"))
        partes = []
        for ch in pd.read_csv(z.open(nombre), encoding="latin-1", dtype=str, chunksize=400_000,
                              usecols=["NOM_ESTAB", "CODIGO_ACT", "PER_OCU", "CVE_ENT", "CVE_MUN", "LATITUD", "LONGITUD"]):
            ch["act"] = pd.to_numeric(ch.CODIGO_ACT, errors="coerce")
            ch = ch[ch.act.isin(CODIGOS_GUARDADOS)].copy()
            nev = (ch.act == 722515) & ch.NOM_ESTAB.fillna("").str.contains(PATRON_NEVERIA)
            ch.loc[nev, "act"] = NEVERIA
            partes.append(ch)
    df = pd.concat(partes)
    out = pd.DataFrame({
        "lat": pd.to_numeric(df.LATITUD, errors="coerce").astype("float32"),
        "lng": pd.to_numeric(df.LONGITUD, errors="coerce").astype("float32"),
        "act": df.act.astype("int32"),
        "est": df.PER_OCU.map(ESTRATOS).fillna(0).astype("int8"),
        "ent": df.CVE_ENT.str.zfill(2),
        "mun": df.CVE_MUN.str.zfill(3),
    })
    return out.dropna(subset=["lat", "lng"])


def leer_grandes(carpeta: str) -> pd.DataFrame | None:
    csvs = glob.glob(os.path.join(carpeta, "*.csv"))
    if not csvs:
        return None
    df = pd.read_csv(csvs[0], encoding="latin-1", dtype=str)
    col = {c: c for c in df.columns}
    buscar = lambda pal: next(c for c in col if pal.lower() in c.lower())
    out = pd.DataFrame({
        "nombre": df[buscar("Nombre de la Unidad")].str.strip(),
        "actividad": df[buscar("Nombre de clase")].str.strip(),
        "lat": pd.to_numeric(df[buscar("Latitud")], errors="coerce").astype("float32"),
        "lng": pd.to_numeric(df[buscar("Longitud")], errors="coerce").astype("float32"),
        "ent": df[buscar("Clave entidad")].str.zfill(2),
        "mun": df[buscar("Clave municipio")].str.zfill(3),
    })
    return out.dropna(subset=["lat", "lng"])


def main():
    crudo = sys.argv[1]
    carpeta_grandes = sys.argv[2] if len(sys.argv) > 2 else r"E:\4site\INEGI_DENUE_grandes"
    os.makedirs(SALIDA, exist_ok=True)
    todos = []
    for z in sorted(glob.glob(os.path.join(crudo, "denue_00_*_csv.zip"))):
        df = leer_zip(z)
        print(f"{os.path.basename(z)}: {len(df):,} establecimientos de los giros de 4site", flush=True)
        todos.append(df)
    df = pd.concat(todos, ignore_index=True)
    df["giro"] = df.act.map(giro_de_codigo)
    idx = {}
    for ent, d in df.groupby("ent"):
        d = d.sort_values("lat")
        d[["lat", "lng", "act", "est"]].assign(mun=d.mun.astype("int16")).to_parquet(
            os.path.join(SALIDA, f"denue_{ent}.parquet"), index=False, compression="zstd")
        conteo = {}
        for (mun, giro), n in d.dropna(subset=["giro"]).groupby(["mun", "giro"]).size().items():
            conteo.setdefault(mun, {})[giro] = int(n)
        idx[ent] = {"lat_min": float(d.lat.min()), "lat_max": float(d.lat.max()), "lng_min": float(d.lng.min()),
                    "lng_max": float(d.lng.max()), "establecimientos": int(len(d)), "municipios": conteo}
        print(f"  estado {ent}: {len(d):,}", flush=True)
    g = leer_grandes(carpeta_grandes)
    if g is not None:
        g.to_parquet(os.path.join(SALIDA, "grandes.parquet"), index=False, compression="zstd")
        print(f"grandes: {len(g):,} empleadores de 251+ personas", flush=True)
    idx["_edicion"] = "DENUE INEGI 11/2026 (descarga masiva por sector); grandes empleadores 07/2026"
    with open(os.path.join(SALIDA, "indice.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False)
    print("listo:", sum(os.path.getsize(os.path.join(SALIDA, x)) for x in os.listdir(SALIDA)) // 1_000_000, "MB")


if __name__ == "__main__":
    main()
