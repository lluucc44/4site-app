"""Códigos de acceso (compatibles con el sistema actual: Google Sheet + webhook de Stripe)
y medición server-side para Meta (Conversions API).

Cambios frente a la app anterior:
- Un uso se descuenta solo cuando el reporte de una ubicación se genera con éxito,
  no al escribir el código.
- Cada código o pago corresponde a un paquete (foursite/planes.py: básico, completo, pro);
  los códigos vendidos antes se traducen al paquete equivalente.
- El token de Meta nunca se envía al navegador y el código de prueba es opcional.
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import io
import json
import logging
import os
import re
import threading
import time
import unicodedata
import uuid

import requests

from . import planes as P

USOS_POR_PLAN = {"basic": 1, "basico": 1, "pro": 2, "premium": 3, "premium2": 3, "zona_elite": 3,
                 "reporte": 3, "reporte3": 3, "completo": 3}
CODIGOS_PRUEBA = {"BASICO-TEST": "basico", "BASIC-TEST": "basico", "REPORTE-TEST": "completo",
                  "COMPLETO-TEST": "completo", "PRO-TEST": "pro", "PREM-TEST": "pro", "ZONA-TEST": "pro"}


_log = logging.getLogger("foursite")
_CANDADO = threading.Lock()     # dos pestañas a la vez no pueden gastar la misma ubicación


def leer_codigos(texto: str) -> dict:
    """Secret CODIGOS_ACTIVOS: "CODIGO:paquete, OTRO:paquete" (o uno por renglón) → {CODIGO: paquete}."""
    out = {}
    for parte in re.split(r"[,;\n]+", texto or ""):
        cod, _, paquete = parte.partition(":")
        if cod.strip() and paquete.strip():
            out[cod.strip().upper()] = paquete.strip().lower()
    return out


# Pases temporales para explorar todos los paquetes sin pagar. Aquí solo va la huella SHA-256 de la clave (el
# repositorio es público): {huella: (primer día, último día, análisis en total)}. Horario del centro de México.
PASES_TEMPORALES = {
    "9767dcfa3c1011f0c4f06c5fd510aa8391882215a0a7ebac115aed3190c055bb": ("2026-12-16", "2026-12-24", 40),
}
_CENTRO = datetime.timezone(datetime.timedelta(hours=-6))


def _hoy() -> str:
    return datetime.datetime.now(_CENTRO).date().isoformat()


def pase_temporal(codigo: str) -> tuple | None:
    return PASES_TEMPORALES.get(hashlib.sha256((codigo or "").strip().upper().encode()).hexdigest())


class Accesos:
    def __init__(self, sheet_csv_url: str = "", archivo_usos: str = "codigos_usos.json", demo: bool = False,
                 codigos: dict | None = None):
        """demo: solo así funcionan los códigos *-TEST (el repositorio es público, cualquiera los puede leer)."""
        self.sheet_csv_url = sheet_csv_url
        self.archivo_usos = archivo_usos
        self.demo, self.codigos = demo, codigos or {}

    def _sheet(self) -> dict:
        if not self.sheet_csv_url:
            return {}
        try:
            import pandas as pd
            resp = requests.get(self.sheet_csv_url, timeout=8)
            resp.raise_for_status()
            df = pd.read_csv(io.BytesIO(resp.content))
            df.columns = [c.strip().lower() for c in df.columns]
            out = {}
            for _, row in df.iterrows():
                cod = str(row.get("codigo", "")).strip().upper()
                tier = str(row.get("tier", "")).strip().lower()
                estado = str(row.get("estado", "")).strip().lower()
                if cod and tier and estado == "activo":
                    out[cod] = tier
            return out
        except Exception:
            return {}

    @staticmethod
    def _usos_maximos(codigo: str, plan: str) -> int:
        c = codigo.upper()
        for pref, _, n in P.PREFIJOS:
            if c.startswith(pref):
                return n
        return USOS_POR_PLAN.get(plan, P.plan(plan).ubicaciones)

    @staticmethod
    def _paquete(codigo: str, plan: str) -> str:
        c = codigo.upper()
        for pref, paquete, _ in P.PREFIJOS:
            if c.startswith(pref):
                return paquete
        return P.normalizar(plan)

    def _conteo(self) -> dict:
        try:
            with open(self.archivo_usos, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def validar(self, codigo: str) -> dict:
        """Devuelve {'ok': bool, 'plan': str, 'restantes': int, 'mensaje': str}. No consume usos."""
        c = (codigo or "").strip().upper()
        if not c:
            return {"ok": False, "mensaje": "Escribe el código que recibiste por correo."}
        pase = pase_temporal(c)
        if pase:
            desde, hasta, maximo = pase
            if not desde <= _hoy() <= hasta:
                return {"ok": False, "mensaje": "Esta clave temporal " + ("todavía no está activa." if _hoy() < desde
                                                                          else "ya venció.")}
            restantes = max(0, maximo - self._conteo().get(c, 0))
            if not restantes:
                return {"ok": False, "plan": "pro", "restantes": 0, "mensaje": "Esta clave temporal ya usó todos sus análisis."}
            return {"ok": True, "plan": "pro", "restantes": restantes, "maximo": maximo, "prueba": True,
                    "mensaje": f"Clave temporal activa. Puedes explorar todos los paquetes; quedan {restantes} análisis."}
        es_prueba = self.demo and c in CODIGOS_PRUEBA
        plan = CODIGOS_PRUEBA[c] if es_prueba else self.codigos.get(c) or self._sheet().get(c)
        if not plan:
            return {"ok": False, "mensaje": "No encontramos ese código. Revisa que esté completo (incluye guiones) "
                                            "o escríbenos a hola@4site.mx con tu comprobante de pago."}
        maximo = 99 if es_prueba else self._usos_maximos(c, plan)
        plan = self._paquete(c, plan)
        usados = 0 if es_prueba else self._conteo().get(c, 0)
        restantes = max(0, maximo - usados)
        if restantes <= 0:
            return {"ok": False, "plan": plan, "restantes": 0,
                    "mensaje": "Este código ya se usó en todas las ubicaciones que incluía."}
        return {"ok": True, "plan": plan, "restantes": restantes, "maximo": maximo, "prueba": es_prueba,
                "mensaje": f"Código válido: paquete {P.PLANES[plan].nombre}. Te quedan {restantes} ubicación(es)."}

    def consumir(self, codigo: str, registro: str = "") -> bool:
        """Descuenta una ubicación. False si entre tanto se acabaron (por ejemplo, en otra pestaña)."""
        c = (codigo or "").strip().upper()
        if not c:
            return False
        if self.demo and c in CODIGOS_PRUEBA:
            return True
        with _CANDADO:
            if not self.validar(c)["ok"]:
                return False
            conteo = self._conteo()
            conteo[c] = conteo.get(c, 0) + 1
            try:
                tmp = self.archivo_usos + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(conteo, f)
                os.replace(tmp, self.archivo_usos)
            except Exception:
                _log.error("No se pudo guardar el uso de un código de compra.")
            return True


def codigos_iguales(a: str, b: str) -> bool:
    """Compara códigos sin revelar por el tiempo de respuesta cuántas letras coinciden."""
    a, b = (a or "").strip().upper(), (b or "").strip().upper()
    return bool(b) and hmac.compare_digest(a.encode(), b.encode())


def _palabras(nombre: str) -> set:
    t = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    return {p for p in re.split(r"[^a-z0-9]+", t) if len(p) >= 2}


def mismo_nombre(escrito: str, en_stripe: str) -> bool:
    """True si lo escrito coincide con el nombre de la tarjeta: al menos dos palabras (o la única que haya)."""
    e, s = _palabras(escrito), _palabras(en_stripe)
    return bool(s) and e <= s and len(e) >= min(2, len(s))


class PagosStripe:
    """Desbloqueo inmediato al regresar de Stripe, sin esperar el correo con el código.

    El Payment Link redirige a  https://<app>/?pago=ok&session_id={CHECKOUT_SESSION_ID}
    La app pregunta a Stripe si esa sesión está pagada y por cuánto. Los usos se guardan en la
    metadata del PaymentIntent (en Stripe), así no se pierden si la app se reinicia.

    Clave recomendada: una clave restringida (rk_...) con permiso de LECTURA en Checkout Sessions y
    ESCRITURA en PaymentIntents. Nunca la clave secreta completa.
    """
    API = "https://api.stripe.com/v1"
    CAMPO_USOS = "4site_ubicaciones_usadas"
    CAMPO_ANALISIS = "4site_analisis_"      # + número: JSON de la ubicación, para reabrirla sin pagar otra vez
    _SESION = re.compile(r"cs_[A-Za-z0-9_]{1,250}")

    def __init__(self, clave: str = "", monto_minimo_centavos: int = 14900, moneda: str = "mxn",
                 ubicaciones: int | None = None, demo: bool = False, precios: dict | None = None):
        """precios: {"basico": 149, "completo": 299, "pro": 999}. El paquete se decide por lo que se pagó.
        ubicaciones: si se da, sustituye las del paquete (compatibilidad con un solo plan)."""
        self.clave, self.minimo, self.moneda = clave, monto_minimo_centavos, moneda.lower()
        self.ubicaciones, self.demo, self.precios = ubicaciones, demo, precios
        self._demo_usos: dict = {}
        self._usos_local: dict = {}    # respaldo si Stripe no deja escribir: no regala usos en esta ejecución

    @property
    def activo(self) -> bool:
        return bool(self.clave) or self.demo

    @staticmethod
    def es_codigo(codigo: str) -> bool:
        return (codigo or "").startswith("STRIPE:")

    def _get(self, sid: str) -> dict:
        r = requests.get(f"{self.API}/checkout/sessions/{sid}", params={"expand[]": "payment_intent"},
                         auth=(self.clave, ""), timeout=10)
        if r.status_code == 404:
            raise ValueError("no_existe")
        r.raise_for_status()
        return r.json()

    def verificar(self, session_id: str) -> dict:
        """{'ok', 'codigo', 'restantes', 'mensaje'}. No consume usos."""
        sid = (session_id or "").strip()
        if not self._SESION.fullmatch(sid):
            return {"ok": False, "mensaje": "El enlace de regreso de Stripe no es válido."}
        if self.demo and sid.startswith("cs_demo"):
            usados = self._demo_usos.get(sid, 0)
            return self._resultado(sid, usados, "completo")
        if not self.clave:
            return {"ok": False, "mensaje": "El pago se recibió, pero el desbloqueo automático no está configurado. "
                                            "Escribe el correo con el que pagaste para activarlo."}
        try:
            s = self._get(sid)
        except ValueError:
            return {"ok": False, "mensaje": "No encontramos ese pago en Stripe."}
        except Exception:
            return {"ok": False, "mensaje": "No pudimos confirmar tu pago con Stripe en este momento. Recarga esta "
                                            "página en un minuto o escribe el correo con el que pagaste."}
        return self._de_sesion(s, sid)

    def _de_sesion(self, s: dict, sid: str) -> dict:
        if s.get("payment_status") != "paid":
            return {"ok": False, "mensaje": "Stripe todavía no confirma el pago. Recarga la página en un minuto."}
        if (s.get("currency") or "").lower() != self.moneda or (s.get("amount_total") or 0) < self.minimo:
            # Evita que un pago de un enlace viejo más barato desbloquee un paquete
            return {"ok": False, "mensaje": "Este pago no corresponde a ningún paquete actual. Si crees que es un "
                                            "error, escríbenos con tu comprobante."}
        pi = s.get("payment_intent") or {}
        if self._devuelto(pi):
            return {"ok": False, "mensaje": "Este pago fue reembolsado o está en disputa, por eso su paquete ya no está "
                                            "activo. Si es un error, escríbenos."}
        paquete = P.por_monto(s.get("amount_total") or 0, self.precios) or "basico"
        meta = pi.get("metadata") or {}
        return self._resultado(sid, self._usados(sid, meta), paquete, self._guardados(meta))

    def _usados(self, sid: str, meta: dict) -> int:
        try:
            n = int(meta.get(self.CAMPO_USOS, 0) or 0)
        except (TypeError, ValueError):
            n = 0
        return max(n, self._usos_local.get(sid, 0))

    def _guardados(self, meta: dict) -> list:
        """Análisis ya pagados, tal como los armó la app al descontar la ubicación."""
        out = []
        for i in range(1, 21):
            try:
                d = json.loads(meta.get(f"{self.CAMPO_ANALISIS}{i}") or "")
                out.append({**d, "lat": float(d["lat"]), "lng": float(d["lng"]), "giro": str(d["giro"])})
            except (KeyError, TypeError, ValueError):
                continue
        return out

    def _devuelto(self, pi: dict) -> bool:
        """Reembolso total o disputa. Necesita el permiso Charges: Lectura; sin él no se puede saber."""
        cargo = pi.get("latest_charge")
        if not isinstance(cargo, str) or not re.fullmatch(r"(ch|py)_[A-Za-z0-9]+", cargo):
            return False
        try:
            r = requests.get(f"{self.API}/charges/{cargo}", auth=(self.clave, ""), timeout=10)
            if r.status_code in (401, 403):
                _log.warning("Stripe: la clave no puede leer Charges; no se detectan reembolsos.")
                return False
            r.raise_for_status()
            c = r.json()
            return bool(c.get("refunded") or c.get("disputed"))
        except Exception:
            return False

    def _resultado(self, sid: str, usados: int, paquete: str, guardados: list | None = None) -> dict:
        total = self.ubicaciones or P.PLANES[paquete].ubicaciones
        restantes = max(0, total - usados)
        base = {"codigo": f"STRIPE:{sid}", "restantes": restantes, "plan": paquete, "guardados": guardados or []}
        if not restantes:
            return {**base, "ok": False, "mensaje": "Este pago ya se usó en todas las ubicaciones que incluía."}
        return {**base, "ok": True, "mensaje": f"¡Pago confirmado! Paquete {P.PLANES[paquete].nombre} activo: te quedan "
                                               f"{restantes} ubicación(es)."}

    def buscar_por_correo(self, correo: str, nombre: str, dias: int = 30) -> dict:
        """Respaldo si el cliente no regresó a la app: busca en Stripe sus pagos con ese correo.

        Pide también el nombre del titular: con el puro correo, cualquiera que lo conozca gastaría el paquete ajeno.
        Devuelve lo mismo que verificar(), de preferencia una compra que aún tenga ubicaciones."""
        correo = (correo or "").strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo) or len(correo) > 200:
            return {"ok": False, "mensaje": "Escribe el correo con el que pagaste en Stripe."}
        if not _palabras(nombre):
            return {"ok": False, "mensaje": "Escribe también el nombre del titular de la tarjeta, como lo pusiste al pagar."}
        if not self.clave:
            return {"ok": False, "mensaje": "La activación por correo no está configurada todavía. Escríbenos con tu "
                                            "comprobante de pago y te activamos el paquete."}
        try:
            r = requests.get(f"{self.API}/checkout/sessions", auth=(self.clave, ""), timeout=15,
                             params={"customer_details[email]": correo, "status": "complete", "limit": 20,
                                     "created[gte]": int(time.time()) - dias * 86400,
                                     "expand[]": "data.payment_intent"})
            r.raise_for_status()
            sesiones = r.json().get("data", [])
        except Exception:
            return {"ok": False, "mensaje": "No pudimos consultar Stripe en este momento. Intenta en un minuto."}
        usada = None
        for s in sorted(sesiones, key=lambda x: -(x.get("created") or 0)):
            if not mismo_nombre(nombre, (s.get("customer_details") or {}).get("name") or ""):
                continue
            res = self._de_sesion(s, s.get("id") or "")
            if res["ok"]:
                return res
            if res.get("guardados") and usada is None:
                usada = res
        # El mismo mensaje si falla el correo o el nombre: no revelamos quién es cliente
        return usada or {"ok": False, "mensaje": f"No encontramos una compra con esos datos en los últimos {dias} días. "
                                                 "Revisa que el correo y el nombre sean los que pusiste en Stripe, o "
                                                 "escríbenos con tu comprobante."}

    def consumir(self, codigo: str, registro: str = "") -> bool:
        """Descuenta una ubicación y guarda cuál fue. False si ya no quedaban (por ejemplo, en otra pestaña)."""
        sid = codigo.split(":", 1)[1] if self.es_codigo(codigo) else ""
        if not self._SESION.fullmatch(sid):
            return False
        with _CANDADO:
            if self.demo and sid.startswith("cs_demo"):
                if not self.verificar(sid)["ok"]:
                    return False
                self._demo_usos[sid] = self._demo_usos.get(sid, 0) + 1
                return True
            contado = False
            try:
                s = self._get(sid)
                res = self._de_sesion(s, sid)
                if not res["ok"]:
                    return False
                pi = s.get("payment_intent") or {}
                usados = self._usados(sid, pi.get("metadata") or {})
                self._usos_local[sid], contado = usados + 1, True
                datos = {f"metadata[{self.CAMPO_USOS}]": str(usados + 1)}
                if registro and len(registro) <= 500:     # tope de Stripe por campo
                    datos[f"metadata[{self.CAMPO_ANALISIS}{usados + 1}]"] = registro
                r = requests.post(f"{self.API}/payment_intents/{pi['id']}", auth=(self.clave, ""), timeout=10, data=datos)
                r.raise_for_status()
            except Exception as ex:
                # El análisis ya se hizo: no castigamos al cliente por un error de red, pero queda en el registro
                if not contado:
                    self._usos_local[sid] = self._usos_local.get(sid, 0) + 1
                _log.error("Stripe: no se guardó el uso (%s). Revisa el permiso PaymentIntents: Escritura.",
                           type(ex).__name__)
            return True


class MedicionMeta:
    """Eventos server-side. Si falta el token, no hace nada."""

    def __init__(self, pixel_id: str = "", token: str = "", test_code: str = "",
                 url_origen: str = "https://4site-app-mx.streamlit.app"):
        self.pixel_id, self.token, self.test_code, self.url = pixel_id, token, test_code, url_origen

    def evento(self, nombre: str, valor: float | None = None, contenido: str | None = None,
               event_id: str | None = None):
        if not (self.pixel_id and self.token):
            return
        datos = {"event_name": nombre, "event_time": int(time.time()), "event_id": event_id or str(uuid.uuid4()),
                 "action_source": "website", "event_source_url": self.url, "custom_data": {}}
        if valor is not None:
            datos["custom_data"].update({"value": valor, "currency": "MXN"})
        if contenido:
            datos["custom_data"]["content_name"] = contenido[:60]
        payload = {"data": [datos]}
        if self.test_code:
            payload["test_event_code"] = self.test_code
        try:
            requests.post(f"https://graph.facebook.com/v23.0/{self.pixel_id}/events",
                          json={**payload, "access_token": self.token}, timeout=3)   # en el cuerpo, no en la URL
        except Exception:
            pass
