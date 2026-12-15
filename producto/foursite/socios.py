"""Versión con marca para socios (inmobiliarias, franquicias, asesores).

Cada socio entra con su enlace  https://<app>/?socio=<clave>  y su código de acceso.
- La app y el PDF muestran su logo, su nombre y su contacto ("con tecnología 4site").
- Puede analizar cualquier giro y armar reportes para varios clientes.
- Puede llenar una "ficha del local" (renta, superficie, notas) que sale en el PDF.

Los socios se configuran en  datos_socios/socios.json  o en el Secret SOCIOS_JSON (mismo formato):
{
  "inmobiliaria-demo": {"nombre": "Inmobiliaria Demo", "codigo": "SOCIO-DEMO-2026", "color": "#0E7C66",
                        "logo": "assets/socio_demo.png", "contacto": "ventas@demo.mx", "whatsapp": "",
                        "cupo_mensual": 40, "plan": "Pro"}
}
"""
from __future__ import annotations

import datetime
import json
import os
import threading
from dataclasses import dataclass

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO = os.path.join(BASE, "datos_socios", "socios.json")
ARCHIVO_USOS = os.path.join(BASE, "datos_socios", "usos_socios.json")
_CANDADO = threading.Lock()


@dataclass
class Socio:
    clave: str
    nombre: str
    codigo: str
    color: str = "#13243B"
    logo: str = ""            # ruta dentro de producto/ o URL https
    contacto: str = ""
    whatsapp: str = ""
    cupo_mensual: int = 10
    plan: str = "Básico"

    @property
    def logo_ruta(self) -> str | None:
        if not self.logo or self.logo.startswith("http"):
            return None
        ruta = os.path.join(BASE, self.logo)
        return ruta if os.path.exists(ruta) else None


def cargar(json_secreto: str = "", demo: bool = False) -> dict:
    """Secret SOCIOS_JSON > datos_socios/socios.json (local, no se sube) > ejemplo (solo en demostración)."""
    datos = {}
    ejemplo = os.path.join(BASE, "datos_socios", "socios.ejemplo.json")
    try:
        if json_secreto:
            datos = json.loads(json_secreto)
        elif os.path.exists(ARCHIVO):
            with open(ARCHIVO, encoding="utf-8-sig") as f:
                datos = json.load(f)
        elif demo and os.path.exists(ejemplo):
            with open(ejemplo, encoding="utf-8-sig") as f:
                datos = json.load(f)
    except Exception:
        datos = {}
    out = {}
    for clave, d in datos.items():
        try:
            out[clave.lower()] = Socio(clave=clave.lower(), **{k: v for k, v in d.items()
                                                                if k in Socio.__dataclass_fields__ and k != "clave"})
        except TypeError:
            continue
    return out


def _mes() -> str:
    return datetime.date.today().strftime("%Y-%m")


def _usos() -> dict:
    try:
        with open(ARCHIVO_USOS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def usados_mes(socio: Socio) -> int:
    return _usos().get(f"{socio.clave}|{_mes()}", 0)


def restantes(socio: Socio) -> int:
    return max(0, socio.cupo_mensual - usados_mes(socio))


def registrar_uso(socio: Socio) -> bool:
    """Cuenta un reporte del mes; False si ya no quedaba cupo. En Streamlit Cloud el archivo se borra al reiniciar la app:
    para cobrar, usa también el registro que se manda a Meta/Sheet o cuenta los PDF que te reporta el socio."""
    with _CANDADO:
        u = _usos()
        k = f"{socio.clave}|{_mes()}"
        if u.get(k, 0) >= socio.cupo_mensual:
            return False
        u[k] = u.get(k, 0) + 1
        try:
            os.makedirs(os.path.dirname(ARCHIVO_USOS), exist_ok=True)
            with open(ARCHIVO_USOS + ".tmp", "w", encoding="utf-8") as f:
                json.dump(u, f)
            os.replace(ARCHIVO_USOS + ".tmp", ARCHIVO_USOS)
        except Exception:
            pass
        return True
