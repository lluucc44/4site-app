"""Quién vive alrededor del local: suma real de manzanas urbanas del Censo 2020 (INEGI).

- Dato observado: suma de las manzanas cuyo centro cae dentro del radio (Censo 2020).
- Estimado 2026: esa suma × crecimiento 2020→2026 del estado según CONAPO (proyecciones 2023).
- Comparaciones contra el municipio: totales del mismo Censo.

Solo cubre manzanas urbanas (localidades de 2,500+ habitantes y cabeceras municipales). En zonas
rurales el resultado sale vacío y se dice así, en lugar de inventar un promedio.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos_inegi")
AREA_KM2 = lambda r: math.pi * (r / 1000) ** 2


@dataclass
class Demografia:
    radio_m: int
    manzanas: int
    poblacion_2020: int
    poblacion_2026: int | None
    factor_conapo: float | None
    hogares: int
    viviendas: int
    densidad_km2: int
    edades: dict                 # banda -> % de la población
    mujeres_pct: float | None
    escolaridad: float | None    # años promedio, 15 años o más
    pct_auto: float | None       # % de viviendas habitadas
    pct_internet: float | None
    pct_pc: float | None
    pct_seguridad_social: float | None
    pct_ocupada: float | None    # de la población económicamente activa
    municipio: dict = field(default_factory=dict)   # mismos indicadores del municipio
    municipio_nombre: str = ""
    reservadas: int = 0          # manzanas con datos protegidos por confidencialidad
    nse: dict | None = None      # NSE estimado con la regla AMAI (aproximado)
    nota: str = ""

    @property
    def vacio(self) -> bool:
        return self.manzanas == 0 or self.poblacion_2020 == 0


@lru_cache(maxsize=1)
def _indice():
    try:
        with open(os.path.join(CARPETA, "indice.json"), encoding="utf-8") as f:
            idx = json.load(f)
    except FileNotFoundError:
        idx = {}
    try:
        with open(os.path.join(CARPETA, "conapo_2020_2026.json"), encoding="utf-8") as f:
            conapo = json.load(f)
    except FileNotFoundError:
        conapo = {}
    return idx, conapo


@lru_cache(maxsize=6)
def _estado(ent: str):
    import pandas as pd
    df = pd.read_parquet(os.path.join(CARPETA, f"manzanas_{ent}.parquet"))
    return df


def disponible() -> bool:
    return bool(_indice()[0])


def _pct(a, b):
    return round(100 * a / b, 1) if b else None


def _indicadores(s: dict) -> dict:
    """s: sumas de variables. Devuelve porcentajes comparables."""
    pob = s.get("POBTOT") or 0
    viv = s.get("TVIVPARHAB") or 0
    p15 = s.get("P_15YMAS") or 0
    return {
        "pct_auto": _pct(s.get("VPH_AUTOM", 0), viv),
        "pct_internet": _pct(s.get("VPH_INTER", 0), viv),
        "pct_pc": _pct(s.get("VPH_PC", 0), viv),
        "pct_seguridad_social": _pct(s.get("PDER_SS", 0), pob),
        "pct_ocupada": _pct(s.get("POCUPADA", 0), s.get("PEA", 0)),
        "mujeres_pct": _pct(s.get("POBFEM", 0), pob),
        "escolaridad": round(s["_ESC"] / p15, 1) if p15 and s.get("_ESC") else None,
        "pct_0_14": _pct(s.get("POB0_14", 0), pob),
        "pct_65": _pct(s.get("POB65_MAS", 0), pob),
    }


def manzanas_cerca(lat: float, lng: float, radio_m: int):
    """Manzanas urbanas cuyo centro está a menos de radio_m (con columnas ENT y dist), o None sin datos."""
    import pandas as pd
    idx, _ = _indice()
    margen = radio_m / 111_000 * 1.5
    estados = [e for e, b in idx.items() if b.get("manzanas") and
               b["lat_min"] - margen <= lat <= b["lat_max"] + margen and
               b["lng_min"] - margen <= lng <= b["lng_max"] + margen]
    if not estados:
        return None
    partes = []
    dlat = radio_m / 111_000
    dlng = dlat / max(0.2, math.cos(math.radians(lat)))
    for e in estados:
        df = _estado(e)
        sub = df[(df.lat.between(lat - dlat, lat + dlat)) & (df.lng.between(lng - dlng, lng + dlng))]
        if sub.empty:
            continue
        la1, lo1 = np.radians(lat), np.radians(lng)
        la2, lo2 = np.radians(sub.lat.to_numpy(float)), np.radians(sub.lng.to_numpy(float))
        a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
        dist = 2 * 6_371_000 * np.arcsin(np.sqrt(a))
        partes.append(sub[dist <= radio_m].assign(ENT=e, dist=dist[dist <= radio_m]))
    if not partes:
        return pd.DataFrame(columns=list(_estado(estados[0]).columns) + ["ENT", "dist"])
    return pd.concat(partes, ignore_index=True)


def consultar(lat: float, lng: float, radio_m: int = 500) -> Demografia | None:
    """None si no hay datos INEGI instalados. Demografia vacía si no hay manzanas urbanas cerca."""
    idx, conapo = _indice()
    if not idx:
        return None
    margen = radio_m / 111_000 * 1.5
    estados = [e for e, b in idx.items() if b.get("manzanas") and
               b["lat_min"] - margen <= lat <= b["lat_max"] + margen and
               b["lng_min"] - margen <= lng <= b["lng_max"] + margen]
    if not estados:
        return None  # estado sin datos instalados: no decimos "zona rural" si no lo sabemos
    import pandas as pd
    partes = []
    for e in estados:
        df = _estado(e)
        # filtro rápido por caja y luego distancia real
        dlat = radio_m / 111_000
        dlng = dlat / max(0.2, math.cos(math.radians(lat)))
        sub = df[(df.lat.between(lat - dlat, lat + dlat)) & (df.lng.between(lng - dlng, lng + dlng))]
        if sub.empty:
            continue
        la1, lo1 = np.radians(lat), np.radians(lng)
        la2, lo2 = np.radians(sub.lat.to_numpy(float)), np.radians(sub.lng.to_numpy(float))
        a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
        dist = 2 * 6_371_000 * np.arcsin(np.sqrt(a))
        sel = sub[dist <= radio_m].copy()
        if not sel.empty:
            sel["ENT"] = e
            partes.append(sel)
    if not partes:
        return Demografia(radio_m, 0, 0, None, None, 0, 0, 0, {}, None, None, None, None, None, None, None,
                          nota="No hay manzanas urbanas del Censo 2020 a esta distancia: la zona puede ser rural, "
                               "industrial o de reciente construcción.")
    m = pd.concat(partes)
    s = {c: float(m[c].fillna(0).sum()) for c in m.columns if c not in ("lat", "lng", "MUN", "ENT", "GRAPROES")}
    s["_ESC"] = float((m.GRAPROES.fillna(0) * m.P_15YMAS.fillna(0)).sum())
    # Ponderar escolaridad solo con manzanas que sí reportan escolaridad
    p15_con = float(m.loc[m.GRAPROES.notna(), "P_15YMAS"].fillna(0).sum())
    ind = _indicadores({**s, "P_15YMAS": p15_con})

    def pct_valido(num, den):  # el denominador solo cuenta manzanas que sí publican el numerador
        ok = m[num].notna()
        return _pct(float(m.loc[ok, num].sum()), float(m.loc[ok, den].fillna(0).sum()))
    ind.update(pct_auto=pct_valido("VPH_AUTOM", "TVIVPARHAB"), pct_internet=pct_valido("VPH_INTER", "TVIVPARHAB"),
               pct_pc=pct_valido("VPH_PC", "TVIVPARHAB"), pct_seguridad_social=pct_valido("PDER_SS", "POBTOT"),
               pct_ocupada=pct_valido("POCUPADA", "PEA"), mujeres_pct=pct_valido("POBFEM", "POBTOT"))
    pob = int(s["POBTOT"])
    # Estado y municipio dominantes (por población) para comparar y proyectar
    dom = m.groupby(["ENT", "MUN"]).POBTOT.sum().sort_values(ascending=False).index[0]
    ent, mun = dom
    fac = conapo.get(ent, {}).get("factor")
    tot_mun = idx.get(ent, {}).get("municipios", {}).get(mun, {})
    ind_mun = {}
    if tot_mun:
        sm = {k: (v or 0) for k, v in tot_mun.items() if k != "nombre"}
        sm["_ESC"] = (tot_mun.get("GRAPROES") or 0) * (tot_mun.get("P_15YMAS") or 0)
        ind_mun = _indicadores(sm)
    # Edades solo con manzanas que publican todas las bandas (las demás están reservadas)
    ed = m[m[["POB0_14", "P_15A17", "P_18A24", "POB15_64", "POB65_MAS"]].notna().all(axis=1)]
    se = {c: float(ed[c].sum()) for c in ("POBTOT", "POB0_14", "P_15A17", "P_18A24", "POB15_64", "POB65_MAS")}
    base = se["POB0_14"] + se["POB15_64"] + se["POB65_MAS"]   # sin "edad no especificada"
    p15_24 = se["P_15A17"] + se["P_18A24"]
    edades = {"0 a 14": _pct(se["POB0_14"], base), "15 a 24": _pct(p15_24, base),
              "25 a 64": _pct(max(0, se["POB15_64"] - p15_24), base), "65 o más": _pct(se["POB65_MAS"], base)}
    reservadas = int(m.VPH_INTER.isna().sum())
    return Demografia(
        radio_m=radio_m, manzanas=int(len(m)), poblacion_2020=pob,
        poblacion_2026=int(round(pob * fac)) if fac else None, factor_conapo=fac,
        hogares=int(s.get("TOTHOG", 0)), viviendas=int(s.get("TVIVPARHAB", 0)),
        densidad_km2=int(pob / AREA_KM2(radio_m)), edades=edades,
        mujeres_pct=ind["mujeres_pct"], escolaridad=ind["escolaridad"], pct_auto=ind["pct_auto"],
        pct_internet=ind["pct_internet"], pct_pc=ind["pct_pc"], pct_seguridad_social=ind["pct_seguridad_social"],
        pct_ocupada=ind["pct_ocupada"], municipio=ind_mun, municipio_nombre=tot_mun.get("nombre", ""),
        reservadas=reservadas, nse=nse_estimado(m),
        nota=("Algunas manzanas tienen datos protegidos por confidencialidad (INEGI no los publica cuando hay "
              "muy pocas viviendas); no entran en los porcentajes." if reservadas else ""),
    )


def filas_comparacion(d: Demografia) -> list:
    """(indicador, valor zona, valor municipio, qué indica) para tablero y PDF."""
    m = d.municipio or {}
    filas = [
        ("Viviendas con internet", d.pct_internet, m.get("pct_internet"), "poder de compra y uso de pago digital"),
        ("Viviendas con auto", d.pct_auto, m.get("pct_auto"), "capacidad de gasto; clientes que llegan en auto"),
        ("Viviendas con computadora", d.pct_pc, m.get("pct_pc"), "nivel de ingreso del hogar"),
        ("Con seguridad social", d.pct_seguridad_social, m.get("pct_seguridad_social"), "empleo formal"),
        ("Escolaridad promedio (años)", d.escolaridad, m.get("escolaridad"), "nivel educativo de 15 años o más"),
    ]
    return [f for f in filas if f[1] is not None]


# ══════════════════════════════════════════════════════════════════════════════
# NSE estimado con la regla AMAI (aproximación con promedios por manzana)
# ══════════════════════════════════════════════════════════════════════════════
# Tabla de puntos y cortes de la regla AMAI NSE 2018 (6 variables). VERIFICAR contra el documento
# oficial vigente de AMAI antes de publicar; si cambia, solo se editan estas constantes.
AMAI_ESCOLARIDAD = [(0, 0), (3, 6), (6, 11), (7.5, 12), (9, 18), (10.5, 23), (12, 27), (14, 36), (16, 59), (18, 85)]
AMAI_OCUPADOS = [(0, 0), (1, 15), (2, 31), (3, 46), (4, 61)]
AMAI_BANO_1, AMAI_AUTO_1, AMAI_INTERNET = 24, 22, 32
AMAI_DORM_1, AMAI_DORM_2 = 8, 16
AMAI_CORTES = [(205, "A/B"), (166, "C+"), (136, "C"), (112, "C-"), (90, "D+"), (48, "D"), (0, "E")]
AMAI_ORDEN = ["A/B", "C+", "C", "C-", "D+", "D", "E"]


def _interp(x, tabla):
    if x is None or x != x:
        return None
    if x <= tabla[0][0]:
        return tabla[0][1]
    for (x0, y0), (x1, y1) in zip(tabla, tabla[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return tabla[-1][1]


def puntos_amai_manzana(r) -> float | None:
    """Puntos AMAI esperados del hogar promedio de una manzana.

    Aproximaciones (todas conservadoras, tienden a subestimar en zonas de ingreso alto):
    - Escolaridad del jefe ≈ escolaridad promedio de la población de 15+ (GRAPROES).
    - Baños: % de viviendas con sanitario × puntos de 1 baño (el censo por manzana no publica 2+ baños).
    - Autos: % de viviendas con auto × puntos de 1 auto (no se publica 2+ autos).
    - Internet: % de viviendas con internet × puntos.
    - Personas ocupadas por hogar = población ocupada / hogares.
    - Cuartos para dormir: 1 dormitorio y 2 o más (no se publica 3+).
    """
    viv = r.get("TVIVPARHAB")
    if not viv or viv != viv or r.get("GRAPROES") is None or r.get("VPH_INTER") is None:
        return None
    def frac(c):
        v = r.get(c)
        return None if v is None or v != v else max(0.0, min(1.0, v / viv))
    f_int, f_auto, f_san = frac("VPH_INTER"), frac("VPH_AUTOM"), frac("VPH_EXCSA")
    f_1d, f_2d = frac("VPH_1DOR"), frac("VPH_2YMASD")
    if None in (f_int, f_auto):
        return None
    esc = _interp(float(r["GRAPROES"]), AMAI_ESCOLARIDAD) or 0
    hog = r.get("TOTHOG") or viv
    ocup = _interp((r.get("POCUPADA") or 0) / hog if hog else 0, AMAI_OCUPADOS) or 0
    pts = esc + ocup + AMAI_INTERNET * f_int + AMAI_AUTO_1 * f_auto
    pts += AMAI_BANO_1 * (f_san if f_san is not None else 1.0)
    if f_1d is not None and f_2d is not None:
        pts += AMAI_DORM_1 * f_1d + AMAI_DORM_2 * f_2d
    return pts


def nivel_amai(pts: float) -> str:
    return next(n for c, n in AMAI_CORTES if pts >= c)


def nse_estimado(m) -> dict | None:
    """m: DataFrame de manzanas dentro del radio. Devuelve nivel dominante, puntos y % de hogares por nivel."""
    cols = set(m.columns)
    if not {"VPH_EXCSA", "VPH_1DOR", "VPH_2YMASD"} <= cols:
        return None   # datos procesados sin estas variables: no estimamos
    filas = []
    for r in m.to_dict("records"):
        r = {k: (None if (v is None or (isinstance(v, float) and v != v) or str(v) == "<NA>") else float(v))
             for k, v in r.items() if k not in ("MUN", "ENT")}
        p = puntos_amai_manzana(r)
        if p is not None:
            filas.append((p, r.get("TOTHOG") or r.get("TVIVPARHAB") or 0))
    tot = sum(h for _, h in filas)
    if not filas or not tot:
        return None
    reparto = {n: 0.0 for n in AMAI_ORDEN}
    for p, h in filas:
        reparto[nivel_amai(p)] += h
    # Sin 2+ baños ni 2+ autos por manzana no se puede separar A/B de C+: se reportan juntos.
    reparto["C+"] += reparto.pop("A/B")
    reparto = {("C+ o superior" if n == "C+" else n): round(100 * v / tot, 1) for n, v in reparto.items()}
    prom = sum(p * h for p, h in filas) / tot
    niv = nivel_amai(prom)
    return {"nivel": "C+ o superior" if niv in ("A/B", "C+") else niv, "puntos": round(prom), "reparto": reparto,
            "manzanas": len(filas), "hogares": int(tot)}
