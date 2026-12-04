"""Acceso a datos externos (Google Geocoding + Google Places API New).

- Todas las consultas pasan por `_consultar`, que puede grabar y reproducir respuestas
  en disco (carpeta de "fixtures"). Sirve para pruebas sin gastar consultas y para
  el modo de demostración.
- Si una consulta falla se lanza ErrorDatos con un tipo entendible; la app decide
  qué decirle a la persona. Nunca se devuelven ceros silenciosos.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from dataclasses import dataclass, field

import requests

from .giros import ATRACTORES, GIROS, TIPOS_SEGUROS_ATRACTORES

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"
CAMPOS_LUGAR = ("places.id,places.displayName,places.types,places.location,places.rating,"
                "places.userRatingCount,places.businessStatus,places.formattedAddress,places.googleMapsUri")


class ErrorDatos(Exception):
    def __init__(self, tipo: str, detalle: str = ""):
        super().__init__(f"{tipo}: {detalle}")
        self.tipo = tipo          # sin_clave | red | cuota | rechazado | sin_resultado | offline
        self.detalle = detalle


@dataclass
class Ubicacion:
    lat: float
    lng: float
    direccion: str
    precision: str            # exacta | calle | aproximada
    calle: str = ""
    colonia: str = ""
    municipio: str = ""
    estado: str = ""
    pais: str = "MX"
    fuente: str = "Google Geocoding"


@dataclass
class Lugar:
    id: str
    nombre: str
    tipos: list
    lat: float
    lng: float
    distancia_m: int
    calificacion: float | None = None
    resenas: int = 0
    estado: str = "OPERATIONAL"
    direccion: str = ""
    url_maps: str = ""
    categoria: str = ""       # para atractores


@dataclass
class ResultadoConsulta:
    lugares: list = field(default_factory=list)
    tope_alcanzado: bool = False
    nota: str = ""


def distancia_m(lat1, lng1, lat2, lng2) -> int:
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return int(2 * r * math.asin(math.sqrt(a)))


_RE_COORDS = re.compile(r"(-?\d{1,2}\.\d{3,})\s*,\s*(-?\d{2,3}\.\d{3,})")


def extraer_coordenadas(texto: str):
    """Acepta '19.4326, -99.1332' o un enlace de Google Maps con @lat,lng o ?q=lat,lng."""
    if not texto:
        return None
    m = re.search(r"@(-?\d{1,2}\.\d+),(-?\d{2,3}\.\d+)", texto) or _RE_COORDS.search(texto)
    if not m:
        return None
    lat, lng = float(m.group(1)), float(m.group(2))
    if not (14.0 <= lat <= 33.5 and -118.5 <= lng <= -86.0):
        raise ErrorDatos("fuera_de_mexico", f"{lat},{lng}")
    return lat, lng


class FuenteGoogle:
    def __init__(self, api_key: str, carpeta_fixtures: str | None = None, offline: bool = False,
                 timeout: int = 12):
        self.api_key = api_key or ""
        self.carpeta = carpeta_fixtures
        self.offline = offline
        self.timeout = timeout
        self.consultas_reales = 0

    # ── infraestructura ────────────────────────────────────────────
    def _ruta_fixture(self, clave: dict) -> str | None:
        if not self.carpeta:
            return None
        h = hashlib.sha1(json.dumps(clave, sort_keys=True).encode()).hexdigest()[:16]
        return os.path.join(self.carpeta, f"{clave['tipo']}_{h}.json")

    def _consultar(self, clave: dict, hacer):
        ruta = self._ruta_fixture(clave)
        if ruta and os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                return json.load(f)
        if self.offline:
            raise ErrorDatos("offline", "No hay datos grabados para esta consulta (modo demostración).")
        if not self.api_key:
            raise ErrorDatos("sin_clave", "Falta GOOGLE_API_KEY.")
        try:
            data = hacer()
        except requests.Timeout:
            raise ErrorDatos("red", "La consulta tardó demasiado.")
        except requests.RequestException as e:
            raise ErrorDatos("red", str(e)[:200])
        self.consultas_reales += 1
        if ruta:
            os.makedirs(self.carpeta, exist_ok=True)
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        return data

    # ── geocodificación ───────────────────────────────────────────
    def geocodificar(self, texto: str) -> list[Ubicacion]:
        clave = {"tipo": "geocode", "q": texto.strip().lower()}

        def hacer():
            r = requests.get(GEOCODE_URL, params={"address": texto, "components": "country:MX",
                                                  "language": "es", "key": self.api_key},
                             timeout=self.timeout)
            return r.json()

        data = self._consultar(clave, hacer)
        return self._parsear_geocode(data)

    def geocodificar_inversa(self, lat: float, lng: float) -> Ubicacion:
        clave = {"tipo": "reverse", "lat": round(lat, 5), "lng": round(lng, 5)}

        def hacer():
            r = requests.get(GEOCODE_URL, params={"latlng": f"{lat},{lng}", "language": "es",
                                                  "key": self.api_key}, timeout=self.timeout)
            return r.json()

        data = self._consultar(clave, hacer)
        res = self._parsear_geocode(data)
        if not res:
            return Ubicacion(lat, lng, f"{lat:.5f}, {lng:.5f}", "exacta")
        u = res[0]
        u.lat, u.lng, u.precision = lat, lng, "exacta"
        return u

    @staticmethod
    def _parsear_geocode(data: dict) -> list[Ubicacion]:
        status = data.get("status")
        if status == "ZERO_RESULTS":
            return []
        if status in ("OVER_QUERY_LIMIT", "OVER_DAILY_LIMIT"):
            raise ErrorDatos("cuota", status)
        if status == "REQUEST_DENIED":
            raise ErrorDatos("rechazado", data.get("error_message", status))
        if status != "OK":
            raise ErrorDatos("rechazado", data.get("error_message", str(status)))
        salida = []
        for r in data.get("results", [])[:3]:
            comp = {}
            for c in r.get("address_components", []):
                for t in c.get("types", []):
                    comp.setdefault(t, c.get("long_name", ""))
            pais = (next((c.get("short_name") for c in r.get("address_components", [])
                          if "country" in c.get("types", [])), "") or "")
            loc_type = r.get("geometry", {}).get("location_type", "APPROXIMATE")
            tipos = r.get("types", [])
            generales = {"country", "administrative_area_level_1", "administrative_area_level_2", "locality",
                         "postal_code", "colloquial_area", "political"}
            if loc_type == "ROOFTOP" or "street_address" in tipos or "premise" in tipos or "establishment" in tipos:
                precision = "exacta"
            elif loc_type == "RANGE_INTERPOLATED" or "route" in tipos or "intersection" in tipos:
                precision = "calle"
            elif set(tipos) and set(tipos) <= generales:
                precision = "general"     # solo ciudad, municipio, estado o país: no sirve para evaluar un local
            else:
                precision = "aproximada"  # colonia o zona
            loc = r["geometry"]["location"]
            salida.append(Ubicacion(
                lat=loc["lat"], lng=loc["lng"], direccion=r.get("formatted_address", ""),
                precision=precision, calle=comp.get("route", ""),
                colonia=comp.get("sublocality_level_1") or comp.get("sublocality") or comp.get("neighborhood", ""),
                municipio=comp.get("administrative_area_level_2") or comp.get("locality", ""),
                estado=comp.get("administrative_area_level_1", ""), pais=pais,
            ))
        return salida

    # ── lugares cercanos ──────────────────────────────────────────
    def _nearby(self, lat, lng, tipos, radio_m) -> list[dict]:
        clave = {"tipo": "nearby", "lat": round(lat, 5), "lng": round(lng, 5),
                 "tipos": sorted(tipos), "r": int(radio_m)}

        def hacer():
            body = {"includedTypes": tipos, "maxResultCount": 20, "rankPreference": "DISTANCE",
                    "languageCode": "es",
                    "locationRestriction": {"circle": {"center": {"latitude": lat, "longitude": lng},
                                                       "radius": float(radio_m)}}}
            r = requests.post(NEARBY_URL, json=body, timeout=self.timeout,
                              headers={"Content-Type": "application/json", "X-Goog-Api-Key": self.api_key,
                                       "X-Goog-FieldMask": CAMPOS_LUGAR})
            if r.status_code == 429:
                raise ErrorDatos("cuota", r.text[:200])
            if r.status_code == 400:
                raise ErrorDatos("tipo_invalido", r.text[:300])
            if r.status_code != 200:
                raise ErrorDatos("rechazado", f"HTTP {r.status_code}: {r.text[:200]}")
            return r.json()

        data = self._consultar(clave, hacer)
        return data.get("places", [])

    def _a_lugar(self, p, lat, lng) -> Lugar:
        loc = p.get("location", {})
        return Lugar(
            id=p.get("id", ""), nombre=p.get("displayName", {}).get("text", "(sin nombre)"),
            tipos=p.get("types", []), lat=loc.get("latitude", lat), lng=loc.get("longitude", lng),
            distancia_m=distancia_m(lat, lng, loc.get("latitude", lat), loc.get("longitude", lng)),
            calificacion=p.get("rating"), resenas=int(p.get("userRatingCount", 0) or 0),
            estado=p.get("businessStatus", "OPERATIONAL"), direccion=p.get("formattedAddress", ""),
            url_maps=p.get("googleMapsUri", ""),
        )

    def competidores(self, lat, lng, giro_key, radio_m=600) -> ResultadoConsulta:
        g = GIROS[giro_key]
        try:
            crudos = self._nearby(lat, lng, g["tipos_google"], radio_m)
            nota = ""
        except ErrorDatos as e:
            if e.tipo != "tipo_invalido":
                raise
            # Algún tipo no es aceptado por Google: reintentar con el primero (siempre válido).
            crudos = self._nearby(lat, lng, g["tipos_google"][:1], radio_m)
            nota = "Búsqueda con categorías reducidas."
        lugares = []
        for p in crudos:
            lu = self._a_lugar(p, lat, lng)
            n = lu.nombre.lower()
            if lu.estado == "CLOSED_PERMANENTLY":
                continue
            if any(x in n for x in g["excluir"]):
                continue
            tipo_ok = any(t in g["tipos_google"] for t in lu.tipos)
            palabra_ok = any(w in n for w in g["palabras"])
            # "restaurant" es muy genérico: para cafetería exigir tipo café o palabra de café.
            if giro_key == "cafeteria" and not (palabra_ok or "cafe" in lu.tipos or "coffee_shop" in lu.tipos):
                continue
            if tipo_ok or palabra_ok:
                lugares.append(lu)
        lugares.sort(key=lambda x: x.distancia_m)
        return ResultadoConsulta(lugares=lugares, tope_alcanzado=len(crudos) >= 20, nota=nota)

    def atractores(self, lat, lng, radio_m=500) -> ResultadoConsulta:
        tipos = sorted({t for a in ATRACTORES.values() for t in a["tipos"]})
        nota = ""
        try:
            crudos = self._nearby(lat, lng, tipos, radio_m)
        except ErrorDatos as e:
            if e.tipo != "tipo_invalido":
                raise
            crudos = self._nearby(lat, lng, TIPOS_SEGUROS_ATRACTORES, radio_m)
            nota = "Búsqueda con categorías reducidas."
        lugares = []
        for p in crudos:
            lu = self._a_lugar(p, lat, lng)
            for cat, info in ATRACTORES.items():
                if any(t in info["tipos"] for t in lu.tipos):
                    lu.categoria = cat
                    break
            if lu.categoria:
                lugares.append(lu)
        lugares.sort(key=lambda x: x.distancia_m)
        return ResultadoConsulta(lugares=lugares, tope_alcanzado=len(crudos) >= 20, nota=nota)


# ── tipo de calle (heurística por nombre) ──────────────────────────
_PRINCIPAL = ["periférico", "periferico", "viaducto", "circuito", "anillo", "carretera", "autopista",
              "eje ", "calzada", "insurgentes", "reforma", "tlalpan", "vía ", "via ", "libramiento", "paseo"]
_AVENIDA = ["avenida", "av.", "av ", "blvd", "boulevard", "bulevar", "prolongación", "prolongacion"]
_LOCAL = ["calle", "privada", "cerrada", "callejón", "callejon", "andador", "retorno", "cda.", "priv."]


def tipo_de_calle(nombre_calle: str) -> str:
    n = f" {(nombre_calle or '').lower()} "
    if not nombre_calle:
        return "desconocida"
    if any(k in n for k in _PRINCIPAL):
        return "principal"
    if any(k in n for k in _AVENIDA):
        return "avenida"
    if any(k in n for k in _LOCAL):
        return "local"
    return "desconocida"
