"""Negocios registrados en el DENUE de INEGI: competencia por giro, oportunidad por giro y zonas.

Fuentes (sin costo por consulta):
- DENUE (Directorio Estadístico Nacional de Unidades Económicas), INEGI, edición 11/2026.
- Censo 2020 por manzana (foursite.inegi) para la gente que vive alrededor.

La "oportunidad" es una comparación simple y explicable: cuántas personas viven cerca por cada
negocio de tu giro, contra ese mismo número en todo tu municipio. No es pronóstico de ventas.
"""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache

import numpy as np

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos_denue")

NEVERIA = 7225159   # código interno: 722515 (cafeterías, neverías…) cuyo nombre indica nevería o paletería
ESTRATOS = {"0 a 5 personas": 0, "6 a 10 personas": 1, "11 a 30 personas": 2, "31 a 50 personas": 3,
            "51 a 100 personas": 4, "101 a 250 personas": 5, "251 y más personas": 6}

# Giro de 4site → clases SCIAN del DENUE que cuentan como competencia directa
GIRO_SCIAN = {
    "cafeteria": [722515],
    "comida_rapida": [722513, 722514, 722517, 722518, 722519],
    "restaurante": [722511, 722512, 722516],
    "panaderia": [311811, 311812],
    "abarrotes": [461110, 462112],
    "farmacia": [464111, 464112],
    "estetica": [812110],
    "gimnasio": [713941, 713942, 713943, 713944],
    "consultorio": [621111, 621112, 621113, 621115, 621116, 621211, 621311, 621331, 621341, 621391, 621398],
    "guarderia": [624411, 624412, 611111, 611112],
    "ferreteria": [467111],
    "veterinaria": [541941, 465911],
    "lavanderia": [812210],
    "ropa": [463211, 463212, 463213, 463214, 463215, 463216, 463218, 463310],
    "neveria": [NEVERIA, 461170, 311520],
}
# Lugares que atraen gente, con el mismo nombre de categoría que usa el análisis con Google
ATRACTOR_SCIAN = {
    "escuela": [611121, 611122, 611131, 611132, 611141, 611142, 611151, 611152, 611161, 611162, 611171, 611172],
    "universidad": [611311, 611312],
    "salud": [622111, 622112, 622211, 622212, 621115, 621116],
    "plaza_super": [462111, 462210],
    "oficinas_bancos": [522110],
}
_A_GIRO = {c: g for g, cs in GIRO_SCIAN.items() for c in cs}
_A_ATR = {c: a for a, cs in ATRACTOR_SCIAN.items() for c in cs}
CODIGOS_GUARDADOS = sorted(set(_A_GIRO) | set(_A_ATR))


def giro_de_codigo(c) -> str | None:
    return _A_GIRO.get(int(c))


# ══════════════════════════════════════════════════════════════════════════════
# Carga
# ══════════════════════════════════════════════════════════════════════════════
@lru_cache(maxsize=1)
def _indice() -> dict:
    try:
        with open(os.path.join(CARPETA, "indice.json"), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def disponible() -> bool:
    return any(k != "_edicion" for k in _indice())


@lru_cache(maxsize=4)
def _estado(ent: str):
    import pandas as pd
    return pd.read_parquet(os.path.join(CARPETA, f"denue_{ent}.parquet"))


@lru_cache(maxsize=1)
def _grandes():
    import pandas as pd
    ruta = os.path.join(CARPETA, "grandes.parquet")
    return pd.read_parquet(ruta) if os.path.exists(ruta) else None


def _dist(lat, lng, la, lo):
    la1, lo1 = math.radians(lat), math.radians(lng)
    la2, lo2 = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float))
    a = np.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6_371_000 * np.arcsin(np.sqrt(a))


def _caja(df, lat, lng, radio):
    dlat = radio / 111_000
    dlng = dlat / max(0.2, math.cos(math.radians(lat)))
    return df[df.lat.between(lat - dlat, lat + dlat) & df.lng.between(lng - dlng, lng + dlng)]


def cerca(lat: float, lng: float, radio: int):
    """Establecimientos guardados a menos de `radio` metros (columna dist en metros), o None sin datos."""
    import pandas as pd
    idx = _indice()
    m = radio / 111_000 * 1.5
    ents = [e for e, b in idx.items() if e != "_edicion" and
            b["lat_min"] - m <= lat <= b["lat_max"] + m and b["lng_min"] - m <= lng <= b["lng_max"] + m]
    if not ents:
        return None
    partes = []
    for e in ents:
        sub = _caja(_estado(e), lat, lng, radio)
        if len(sub):
            sub = sub.assign(dist=_dist(lat, lng, sub.lat, sub.lng), ent=e)
            partes.append(sub[sub.dist <= radio])
    if not partes:
        return pd.DataFrame(columns=["lat", "lng", "act", "est", "mun", "dist", "ent"])
    return pd.concat(partes, ignore_index=True)


def _mask_giro(df, giro):
    return df.act.isin(GIRO_SCIAN[giro])


# ══════════════════════════════════════════════════════════════════════════════
# Negocios de la zona (ventana del tablero)
# ══════════════════════════════════════════════════════════════════════════════
def negocios_zona(lat: float, lng: float, radio: int, giro: str) -> dict | None:
    df = cerca(lat, lng, radio)
    if df is None:
        return None
    por_giro = {g: int(df.act.isin(cs).sum()) for g, cs in GIRO_SCIAN.items()}
    atr = {a: int(df.act.isin(cs).sum()) for a, cs in ATRACTOR_SCIAN.items()}
    del_giro = df[_mask_giro(df, giro)]
    grandes = []
    gd = _grandes()
    if gd is not None:
        sub = _caja(gd, lat, lng, max(radio, 1000))
        if len(sub):
            sub = sub.assign(dist=_dist(lat, lng, sub.lat, sub.lng))
            sub = sub[sub.dist <= max(radio, 1000)].sort_values("dist")
            grandes = [{"nombre": r.nombre, "actividad": r.actividad, "dist": int(r.dist)} for r in sub.itertuples()]
    return {"radio": radio, "total": int(len(df)), "por_giro": por_giro, "atractores": atr,
            "giro_n": int(len(del_giro)), "giro_por_estrato": del_giro.est.value_counts().sort_index().to_dict(),
            "grandes": grandes, "giro_lugares": [(float(a), float(b), int(c)) for a, b, c in
                                                 zip(del_giro.lat, del_giro.lng, del_giro.dist)]}


# ══════════════════════════════════════════════════════════════════════════════
# ¿Qué negocio pongo aquí? (oportunidad por giro en un punto)
# ══════════════════════════════════════════════════════════════════════════════
def _municipio_dominante(manz):
    dom = manz.groupby(["ENT", "MUN"]).POBTOT.sum().sort_values(ascending=False)
    return dom.index[0] if len(dom) else (None, None)


def _bench(ent, mun, giro):
    """Personas por negocio del giro en todo el municipio (Censo 2020 / DENUE)."""
    from . import inegi
    idx_i, _ = inegi._indice()
    pob_mun = (idx_i.get(ent, {}).get("municipios", {}).get(mun, {}) or {}).get("POBTOT")
    n_mun = _indice().get(ent, {}).get("municipios", {}).get(mun, {}).get(giro, 0)
    if not pob_mun:
        return None, n_mun, None
    return (pob_mun / n_mun if n_mun else None), n_mun, pob_mun


def nivel_oportunidad(ratio: float | None) -> tuple:
    if ratio is None:
        return "Sin dato", "#9AA5B1"
    if ratio >= 1.4:
        return "Alta", "#1F9D57"
    if ratio >= 0.8:
        return "Media", "#D98A1F"
    return "Baja", "#E0524A"


def oportunidad_giros(lat: float, lng: float, radio: int = 500) -> dict | None:
    """Ranking de giros para un punto. None si faltan datos DENUE o INEGI para ese estado."""
    from . import inegi
    from .giros import GIROS
    df = cerca(lat, lng, radio)
    manz = inegi.manzanas_cerca(lat, lng, radio)
    if df is None or manz is None:
        return None
    pob = int(manz.POBTOT.fillna(0).sum()) if len(manz) else 0
    ent, mun = _municipio_dominante(manz) if len(manz) else (None, None)
    if ent is None:
        ent, mun = (df.ent.iloc[0], f"{int(df.mun.iloc[0]):03d}") if len(df) else (None, None)
    filas = []
    for g in GIRO_SCIAN:
        n = int(_mask_giro(df, g).sum())
        bench, n_mun, pob_mun = _bench(ent, mun, g) if ent else (None, 0, None)
        zona = pob / max(n, 1) if pob else None   # sin competidores cuenta como 1, para no exagerar
        ratio = (zona / bench) if (zona and bench and n_mun >= 3) else None
        nivel, color = nivel_oportunidad(ratio)
        filas.append({"giro": g, "nombre": GIROS[g]["nombre"], "modo": GIROS[g]["modo"], "n": n, "n_mun": n_mun,
                      "hab_por_negocio": round(pob / n) if n else None, "hab_por_negocio_mun": round(bench) if bench else None,
                      "ratio": round(ratio, 2) if ratio else None, "nivel": nivel, "color": color})
    filas.sort(key=lambda f: (f["ratio"] is None, -(f["ratio"] or 0)))
    idx_i, _ = inegi._indice()
    info_mun = (idx_i.get(ent, {}).get("municipios", {}).get(mun, {}) or {}) if ent else {}
    # ¿Zona comercial? Negocios por habitante aquí contra el municipio (si es mucho mayor, la gente viene de fuera)
    n_zona = sum(f["n"] for f in filas)
    n_mun_tot = sum(f["n_mun"] for f in filas)
    intensidad = ((n_zona / pob) / (n_mun_tot / info_mun["POBTOT"])
                  if pob and n_mun_tot and info_mun.get("POBTOT") else None)
    return {"radio": radio, "poblacion": pob, "municipio": info_mun.get("nombre", ""), "giros": filas,
            "total_negocios": int(len(df)), "intensidad_comercial": round(intensidad, 1) if intensidad else None}


# ══════════════════════════════════════════════════════════════════════════════
# ¿Dónde me conviene abrir? (zonas con más oportunidad para un giro)
# ══════════════════════════════════════════════════════════════════════════════
def zonas(giro: str, lat: float, lng: float, radio_busqueda: int = 3000, captacion: int = 500,
          paso: int = 350, minimo_personas: int = 2000, cuantas: int = 8) -> dict | None:
    """Divide el área en puntos cada `paso` m; para cada uno cuenta personas y competidores a `captacion` m."""
    from . import inegi
    from .giros import GIROS
    total = radio_busqueda + captacion
    df = cerca(lat, lng, total)
    manz = inegi.manzanas_cerca(lat, lng, total)
    if df is None or manz is None or not len(manz):
        return None
    ent, mun = _municipio_dominante(manz)
    bench, n_mun, _ = _bench(ent, mun, giro)
    comp = df[_mask_giro(df, giro)]
    atr_df = df[df.act.isin(set(_A_ATR))]
    k = math.cos(math.radians(lat))
    pasos = np.arange(-radio_busqueda, radio_busqueda + 1, paso)
    cel = [(lat + dy / 110_540, lng + dx / (111_320 * k)) for dy in pasos for dx in pasos if dx * dx + dy * dy <= radio_busqueda ** 2]
    mla, mlo, mpob = manz.lat.to_numpy(float), manz.lng.to_numpy(float), manz.POBTOT.fillna(0).to_numpy(float)
    candidatos = []
    for (cla, clo) in cel:
        d = _dist(cla, clo, mla, mlo)
        pob = float(mpob[d <= captacion].sum())
        if pob < minimo_personas:
            continue
        n = int((_dist(cla, clo, comp.lat, comp.lng) <= captacion).sum()) if len(comp) else 0
        ratio = (pob / max(n, 1)) / bench if bench and n_mun >= 3 else None
        candidatos.append((ratio or 0, pob, n, cla, clo))
    candidatos.sort(key=lambda c: (-c[0], -c[1]))
    elegidas = []
    for c in candidatos:   # zonas separadas al menos 1 km para no repetir la misma colonia
        if all(_dist(c[3], c[4], [z[3]], [z[4]])[0] >= 1000 for z in elegidas):
            elegidas.append(c)
        if len(elegidas) >= cuantas:
            break
    salida = []
    for ratio, pob, n, cla, clo in elegidas:
        d = _dist(cla, clo, mla, mlo)
        sub = manz[d <= captacion]
        nse = inegi.nse_estimado(sub) if len(sub) else None
        atr = {}
        if len(atr_df):
            da = _dist(cla, clo, atr_df.lat, atr_df.lng) <= captacion
            for a, cs in ATRACTOR_SCIAN.items():
                atr[a] = int((da & atr_df.act.isin(cs).to_numpy()).sum())
        nivel, color = nivel_oportunidad(ratio or None)
        salida.append({"lat": cla, "lng": clo, "poblacion": int(pob), "competidores": n,
                       "hab_por_negocio": round(pob / n) if n else None, "ratio": round(ratio, 2) if ratio else None,
                       "nivel": nivel, "color": color, "nse": nse["nivel"] if nse else None, "atractores": atr,
                       "dist_centro": int(_dist(lat, lng, [cla], [clo])[0])})
    idx_i, _ = inegi._indice()
    nom_mun = (idx_i.get(ent, {}).get("municipios", {}).get(mun, {}) or {}).get("nombre", "")
    return {"giro": giro, "giro_nombre": GIROS[giro]["nombre"], "radio_busqueda": radio_busqueda, "captacion": captacion,
            "municipio": nom_mun, "hab_por_negocio_mun": round(bench) if bench else None, "n_mun": n_mun,
            "zonas": salida, "evaluadas": len(candidatos),
            "competidores": [(float(a), float(b)) for a, b in zip(comp.lat, comp.lng)]}
