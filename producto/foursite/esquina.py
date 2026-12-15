"""¿El local está en esquina o a media cuadra?

Usa las calles de OpenStreetMap (API Overpass, gratis). Busca los cruces de calles alrededor del punto marcado
y mide la distancia al cruce más cercano. Dato ESTIMADO: depende de qué tan bien se marcó el punto en el mapa
y de cómo están dibujadas las calles; se confirma en la visita.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass, field
from functools import lru_cache

URLS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
OSM_API = "https://api.openstreetmap.org/api/0.6/map.json"   # respaldo: datos crudos de un área pequeña
AGENTE = "4site/1.0 (+https://4site-app-mx.streamlit.app)"
TIPOS = "trunk|primary|secondary|tertiary|unclassified|residential|living_street"
ESQUINA_M = 18        # medido sobre la calle del frente: lote de esquina típico (≈12 m) + media calle
CERCA_M = 35          # hasta aquí: cerca de la esquina (segundo o tercer local)


@dataclass
class Posicion:
    tipo: str                     # esquina | cerca_esquina | media_cuadra
    distancia_m: int              # al cruce de calles más cercano
    calles_cruce: list = field(default_factory=list)   # nombres de las calles que se cruzan
    calle_frente: str = ""        # calle más cercana al punto

    @property
    def texto(self) -> str:
        cruce = " y ".join(self.calles_cruce[:2]) if self.calles_cruce else "dos calles"
        if self.tipo == "esquina":
            return f"en esquina ({cruce})"
        if self.tipo == "cerca_esquina":
            return f"cerca de la esquina, a unos {self.distancia_m} m del cruce de {cruce}"
        if not self.calles_cruce or self.distancia_m >= 999:   # sin cruces en el área: no inventamos una distancia
            return "a media cuadra, sin cruces de calles cerca del punto"
        return f"a media cuadra, a unos {self.distancia_m} m de la esquina más cercana ({cruce})"


def _dist(lat1, lng1, lat2, lng2) -> float:
    kx = 111_320 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot((lng2 - lng1) * kx, (lat2 - lat1) * 110_540)


def _dist_segmento(p, a, b) -> float:
    """Distancia en metros del punto p al segmento a-b (proyección local plana)."""
    kx = 111_320 * math.cos(math.radians(p[0]))
    ax, ay = (a[1] - p[1]) * kx, (a[0] - p[0]) * 110_540
    bx, by = (b[1] - p[1]) * kx, (b[0] - p[0]) * 110_540
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
    return math.hypot(ax + t * dx, ay + t * dy)


def _proyectar(p, a, b):
    """Punto del segmento a-b más cercano a p (lat, lng)."""
    kx = 111_320 * math.cos(math.radians(p[0]))
    ax, ay = (a[1] - p[1]) * kx, (a[0] - p[0]) * 110_540
    bx, by = (b[1] - p[1]) * kx, (b[0] - p[0]) * 110_540
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
    return a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])


def clasificar(lat: float, lng: float, datos: dict) -> Posicion | None:
    """datos: JSON de Overpass o de la API de OSM (ways con 'nodes' y 'tags'; nodes con lat/lon).

    1) La calle del frente es la más cercana al punto. 2) Proyectamos el punto sobre esa calle (la banqueta
    no cuenta). 3) Medimos, sobre esa calle, la distancia al cruce más cercano con OTRA calle.
    """
    import re
    nodos = {e["id"]: (e["lat"], e["lon"]) for e in datos.get("elements", []) if e.get("type") == "node"}
    es_calle = re.compile(rf"^({TIPOS})(_link)?$")
    calles = [e for e in datos.get("elements", []) if e.get("type") == "way" and e.get("nodes")
              and es_calle.match((e.get("tags") or {}).get("highway", ""))]
    if not calles or not nodos:
        return None
    # nombre de cada calle (sin nombre: su id, para no juntarla con otra)
    nombre = {w["id"]: (w.get("tags", {}).get("name") or f"#{w['id']}") for w in calles}
    por_nodo: dict = {}
    for w in calles:
        for n in w["nodes"]:
            por_nodo.setdefault(n, set()).add(nombre[w["id"]])
    # calle del frente y el punto proyectado sobre ella
    frente, d_frente, proy = "", 1e9, (lat, lng)
    for w in calles:
        pts = [nodos[n] for n in w["nodes"] if n in nodos]
        for a, b in zip(pts, pts[1:]):
            d = _dist_segmento((lat, lng), a, b)
            if d < d_frente:
                frente, d_frente, proy = nombre[w["id"]], d, _proyectar((lat, lng), a, b)
    if d_frente > 80:
        return None   # el punto está lejos de cualquier calle dibujada: no podemos decir
    # cruces que están sobre la calle del frente (nodo compartido con otra calle de distinto nombre)
    cruces = [(n, sorted(c for c in noms if not c.startswith("#")) or ["calle sin nombre"])
              for n, noms in por_nodo.items() if frente in noms and len(noms) >= 2 and n in nodos]
    limpio = "" if frente.startswith("#") else frente
    if not cruces:
        return Posicion("media_cuadra", 999, [], limpio)
    n, noms = min(cruces, key=lambda c: _dist(*proy, *nodos[c[0]]))
    d = int(round(_dist(*proy, *nodos[n])))
    tipo = "esquina" if d <= ESQUINA_M else ("cerca_esquina" if d <= CERCA_M else "media_cuadra")
    # la calle del frente primero
    noms = sorted(noms, key=lambda x: x != frente)
    return Posicion(tipo, d, noms, limpio)


def _consulta(lat: float, lng: float, radio: int = 150) -> str:
    return (f'[out:json][timeout:20];way(around:{radio},{lat:.6f},{lng:.6f})["highway"~"^({TIPOS})(_link)?$"];'
            "out body;>;out skel qt;")


@lru_cache(maxsize=256)
def _descargar(lat: float, lng: float) -> dict:
    """Lanza ConnectionError si nadie responde: así una falla momentánea no se queda guardada en la memoria."""
    import requests
    for url in URLS:
        try:
            r = requests.post(url, data={"data": _consulta(lat, lng)}, headers={"User-Agent": AGENTE}, timeout=5)
            if r.ok and "json" in r.headers.get("content-type", ""):
                return r.json()
        except Exception:
            continue
    try:  # Overpass caído o saturado: pedimos el área (unos 260 × 260 m) a la API de OpenStreetMap
        d = 0.0012
        r = requests.get(OSM_API, params={"bbox": f"{lng - d:.6f},{lat - d:.6f},{lng + d:.6f},{lat + d:.6f}"},
                         headers={"User-Agent": AGENTE}, timeout=8)
        if r.ok:
            return r.json()
    except Exception:
        pass
    raise ConnectionError("calles no disponibles")


def solo_calles(datos: dict) -> dict:
    """Deja solo lo que se usa: OpenStreetMap también trae negocios con teléfonos y correos."""
    out, usados = [], set()
    for w in datos.get("elements", []):
        t = w.get("tags") or {}
        if w.get("type") == "way" and t.get("highway"):
            out.append({"type": "way", "id": w["id"], "nodes": w.get("nodes", []),
                        "tags": {k: t[k] for k in ("highway", "name") if k in t}})
            usados.update(w.get("nodes", []))
    out += [{"type": "node", "id": n["id"], "lat": n["lat"], "lon": n["lon"]} for n in datos.get("elements", [])
            if n.get("type") == "node" and n["id"] in usados]
    return {"elements": out}


def consultar(lat: float, lng: float, carpeta_fixtures: str | None = None, offline: bool = False) -> Posicion | None:
    """Posición del punto respecto a la esquina. None si no hay datos (no rompe el análisis)."""
    lat, lng = round(lat, 6), round(lng, 6)
    ruta = None
    if carpeta_fixtures:
        h = hashlib.sha1(f"{lat:.6f},{lng:.6f}".encode()).hexdigest()[:16]
        ruta = os.path.join(carpeta_fixtures, f"calles_{h}.json")
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                return clasificar(lat, lng, json.load(f))
    if offline:
        return None
    try:
        datos = _descargar(lat, lng)
    except ConnectionError:
        return None
    if ruta:
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(solo_calles(datos), f)
        except OSError:
            pass
    return clasificar(lat, lng, datos)
