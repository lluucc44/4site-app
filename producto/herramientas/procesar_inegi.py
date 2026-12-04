"""Convierte el Censo 2020 por manzana (INEGI) + Marco Geoestadístico 2020 en tablas ligeras por estado.

Entrada (descargadas de inegi.org.mx):
  <crudo>/censo/ageb_mza_urbana_NN_cpv2020_csv.zip
  <crudo>/mg/NN_nombre.zip         (contiene conjunto_de_datos/NNm.shp, manzanas en LCC metros)
Salida:
  producto/datos_inegi/manzanas_NN.parquet   una fila por manzana urbana: lat, lng y variables
  producto/datos_inegi/indice.json            caja de cada estado y promedios estatales/municipales

Uso:  python herramientas/procesar_inegi.py E:\\4site\\_inegi_crudo [NN NN ...]
"""
from __future__ import annotations

import io
import json
import math
import os
import sys
import zipfile

import numpy as np
import pandas as pd
import shapefile  # pyshp

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(os.path.dirname(AQUI), "datos_inegi")

# Variables que guardamos por manzana (todas del Censo 2020, sin transformar)
VARIABLES = ["POBTOT", "POBFEM", "POB0_14", "P_15A17", "P_18A24", "POB15_64", "POB65_MAS", "P_15YMAS",
             "GRAPROES", "PEA", "POCUPADA", "TOTHOG", "TVIVPARHAB", "VPH_AUTOM", "VPH_INTER", "VPH_PC",
             "VPH_CEL", "PDER_SS", "VPH_EXCSA", "VPH_1DOR", "VPH_2YMASD"]

# ── Lambert Conformal Cónica de INEGI (EPSG:6372, GRS80) → lat/lng ──────────────
_A, _F = 6378137.0, 1 / 298.257222101
_E = math.sqrt(2 * _F - _F * _F)


def _lcc_params(lat1, lat2, lat0, lon0):
    def m(phi):
        return math.cos(phi) / math.sqrt(1 - (_E * math.sin(phi)) ** 2)

    def t(phi):
        s = _E * math.sin(phi)
        return math.tan(math.pi / 4 - phi / 2) / ((1 - s) / (1 + s)) ** (_E / 2)
    p1, p2, p0 = map(math.radians, (lat1, lat2, lat0))
    n = (math.log(m(p1)) - math.log(m(p2))) / (math.log(t(p1)) - math.log(t(p2)))
    F = m(p1) / (n * t(p1) ** n)
    rho0 = _A * F * t(p0) ** n
    return n, F, rho0, math.radians(lon0)


def lcc_a_latlng(x, y, lat1=17.5, lat2=29.5, lat0=12.0, lon0=-102.0, x0=2500000.0, y0=0.0):
    n, F, rho0, l0 = _lcc_params(lat1, lat2, lat0, lon0)
    x = np.asarray(x, dtype=float) - x0
    y = rho0 - (np.asarray(y, dtype=float) - y0)
    rho = np.sign(n) * np.sqrt(x * x + y * y)
    theta = np.arctan2(x, y)
    t = (rho / (_A * F)) ** (1 / n)
    phi = np.pi / 2 - 2 * np.arctan(t)
    for _ in range(8):
        s = _E * np.sin(phi)
        phi = np.pi / 2 - 2 * np.arctan(t * ((1 - s) / (1 + s)) ** (_E / 2))
    return np.degrees(phi), np.degrees(theta / n + l0)


def _leer_prj(texto: str) -> dict:
    """Saca los parámetros LCC del .prj para no depender de supuestos."""
    import re
    def val(nombre, defecto):
        mm = re.search(rf'PARAMETER\["{nombre}",\s*([-0-9.]+)', texto, re.I)
        return float(mm.group(1)) if mm else defecto
    return dict(lat1=val("Standard_Parallel_1", 17.5), lat2=val("Standard_Parallel_2", 29.5),
                lat0=val("Latitude_Of_Origin", 12.0), lon0=val("Central_Meridian", -102.0),
                x0=val("False_Easting", 2500000.0), y0=val("False_Northing", 0.0))


# ── Lectura ────────────────────────────────────────────────────────────────────
def leer_censo(zip_censo: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    with zipfile.ZipFile(zip_censo) as z:
        nombre = next(n for n in z.namelist() if n.endswith(".csv") and "/conjunto_de_datos_ageb" in n)
        crudo = z.read(nombre)
    try:
        df = pd.read_csv(io.BytesIO(crudo), dtype=str, encoding="utf-8", keep_default_na=False)
    except UnicodeDecodeError:   # algunos estados (p. ej. Jalisco) vienen en Latin-1
        df = pd.read_csv(io.BytesIO(crudo), dtype=str, encoding="latin-1", keep_default_na=False)
    clave = df.ENTIDAD.str.zfill(2) + df.MUN.str.zfill(3) + df.LOC.str.zfill(4) + df.AGEB.str.zfill(4) + df.MZA.str.zfill(3)
    df["CVEGEO"] = clave
    # Totales por municipio (fila con LOC=0000, AGEB=0000, MZA=000) para comparar
    tot_mun = df[(df.LOC == "0000") & (df.AGEB == "0000") & (df.MZA == "000") & (df.MUN != "000")]
    mza = df[(df.MZA != "000") & (df.AGEB != "0000")].copy()
    for v in VARIABLES:
        # "*" = dato reservado por confidencialidad, "N/D" = no disponible → vacío
        mza[v] = pd.to_numeric(mza[v], errors="coerce")
    tot = tot_mun[["MUN", "NOM_MUN"] + VARIABLES].copy()
    for v in VARIABLES:
        tot[v] = pd.to_numeric(tot[v], errors="coerce")
    return mza[["CVEGEO", "NOM_MUN"] + VARIABLES], tot


def leer_centroides(zip_mg: str, ent: str) -> pd.DataFrame:
    with zipfile.ZipFile(zip_mg) as z:
        base = next(n[:-4] for n in z.namelist() if n.lower().endswith(f"/{ent}m.shp") or n.lower() == f"{ent}m.shp")
        shp, dbf, prj = (io.BytesIO(z.read(base + ext)) for ext in (".shp", ".dbf", ".prj"))
        prj_txt = prj.getvalue().decode("latin-1")
    r = shapefile.Reader(shp=shp, dbf=dbf, encoding="latin-1")
    campos = [f[0] for f in r.fields[1:]]
    i_cve = campos.index("CVEGEO")
    claves, xs, ys = [], [], []
    for sr in r.iterShapeRecords():
        pts = sr.shape.points
        if not pts:
            continue
        a = np.asarray(pts)
        # centroide de área (fórmula del polígono); si el área es ~0, promedio de vértices
        x, y = a[:, 0], a[:, 1]
        cr = x[:-1] * y[1:] - x[1:] * y[:-1]
        area = cr.sum() / 2
        if abs(area) > 1e-6:
            cx = ((x[:-1] + x[1:]) * cr).sum() / (6 * area)
            cy = ((y[:-1] + y[1:]) * cr).sum() / (6 * area)
        else:
            cx, cy = x.mean(), y.mean()
        claves.append(sr.record[i_cve])
        xs.append(cx)
        ys.append(cy)
    lat, lng = lcc_a_latlng(xs, ys, **_leer_prj(prj_txt))
    return pd.DataFrame({"CVEGEO": claves, "lat": lat.astype("float32"), "lng": lng.astype("float32")})


def procesar_estado(crudo: str, ent: str) -> dict:
    zc = os.path.join(crudo, "censo", f"ageb_mza_urbana_{ent}_cpv2020_csv.zip")
    zm = next(os.path.join(crudo, "mg", f) for f in os.listdir(os.path.join(crudo, "mg")) if f.startswith(ent + "_"))
    mza, tot = leer_censo(zc)
    cen = leer_centroides(zm, ent)
    df = mza.merge(cen, on="CVEGEO", how="inner")
    sin_mapa = len(mza) - len(df)
    df["MUN"] = df.CVEGEO.str[2:5]
    out = df[["lat", "lng", "MUN"] + VARIABLES].copy()
    for v in VARIABLES:
        out[v] = out[v].astype("float32") if v == "GRAPROES" else out[v].astype("Int32")
    os.makedirs(SALIDA, exist_ok=True)
    out.to_parquet(os.path.join(SALIDA, f"manzanas_{ent}.parquet"), index=False, compression="zstd")
    muns = {}
    for _, t in tot.iterrows():
        muns[t.MUN] = {"nombre": t.NOM_MUN, **{v: (None if pd.isna(t[v]) else float(t[v])) for v in VARIABLES}}
    return {"lat_min": float(out.lat.min()), "lat_max": float(out.lat.max()),
            "lng_min": float(out.lng.min()), "lng_max": float(out.lng.max()),
            "manzanas": int(len(out)), "sin_mapa": int(sin_mapa), "poblacion": int(out.POBTOT.sum()),
            "municipios": muns}


def main():
    crudo = sys.argv[1]
    estados = sys.argv[2:] or [f"{i:02d}" for i in range(1, 33)]
    ruta_idx = os.path.join(SALIDA, "indice.json")
    idx = json.load(open(ruta_idx, encoding="utf-8")) if os.path.exists(ruta_idx) else {}
    for ent in estados:
        try:
            info = procesar_estado(crudo, ent)
            idx[ent] = info
            print(f"{ent}: {info['manzanas']:,} manzanas · {info['poblacion']:,} hab · sin mapa {info['sin_mapa']}", flush=True)
        except Exception as ex:  # seguimos con los demás estados
            print(f"{ent}: ERROR {ex}", flush=True)
        json.dump(idx, open(ruta_idx, "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
