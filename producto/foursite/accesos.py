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

import json
import os
import time
import uuid

import requests

from . import planes as P

USOS_POR_PLAN = {"basic": 1, "basico": 1, "pro": 2, "premium": 3, "premium2": 3, "zona_elite": 3,
                 "reporte": 3, "reporte3": 3, "completo": 3}
CODIGOS_PRUEBA = {"BASICO-TEST": "basico", "BASIC-TEST": "basico", "REPORTE-TEST": "completo",
                  "COMPLETO-TEST": "completo", "PRO-TEST": "pro", "PREM-TEST": "pro", "ZONA-TEST": "pro"}


class Accesos:
    def __init__(self, sheet_csv_url: str = "", archivo_usos: str = "codigos_usos.json"):
        self.sheet_csv_url = sheet_csv_url
        self.archivo_usos = archivo_usos

    def _sheet(self) -> dict:
        if not self.sheet_csv_url:
            return {}
        try:
            import pandas as pd
            df = pd.read_csv(self.sheet_csv_url)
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
        es_prueba = c in CODIGOS_PRUEBA
        plan = CODIGOS_PRUEBA.get(c) or self._sheet().get(c)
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

    def consumir(self, codigo: str):
        c = (codigo or "").strip().upper()
        if not c or c in CODIGOS_PRUEBA:
            return
        conteo = self._conteo()
        conteo[c] = conteo.get(c, 0) + 1
        try:
            with open(self.archivo_usos, "w", encoding="utf-8") as f:
                json.dump(conteo, f)
        except Exception:
            pass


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

    def __init__(self, clave: str = "", monto_minimo_centavos: int = 14900, moneda: str = "mxn",
                 ubicaciones: int | None = None, demo: bool = False, precios: dict | None = None):
        """precios: {"basico": 149, "completo": 299, "pro": 999}. El paquete se decide por lo que se pagó.
        ubicaciones: si se da, sustituye las del paquete (compatibilidad con un solo plan)."""
        self.clave, self.minimo, self.moneda = clave, monto_minimo_centavos, moneda.lower()
        self.ubicaciones, self.demo, self.precios = ubicaciones, demo, precios
        self._demo_usos: dict = {}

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
        if not sid.startswith("cs_"):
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
        if s.get("payment_status") != "paid":
            return {"ok": False, "mensaje": "Stripe todavía no confirma el pago. Recarga la página en un minuto."}
        if (s.get("currency") or "").lower() != self.moneda or (s.get("amount_total") or 0) < self.minimo:
            # Evita que un pago de un enlace viejo más barato desbloquee un paquete
            return {"ok": False, "mensaje": "Este pago no corresponde a ningún paquete actual. Si crees que es un "
                                            "error, escríbenos con tu comprobante."}
        paquete = P.por_monto(s.get("amount_total") or 0, self.precios) or "basico"
        pi = s.get("payment_intent") or {}
        usados = int((pi.get("metadata") or {}).get(self.CAMPO_USOS, 0) or 0)
        return self._resultado(sid, usados, paquete)

    def _resultado(self, sid: str, usados: int, paquete: str) -> dict:
        total = self.ubicaciones or P.PLANES[paquete].ubicaciones
        restantes = max(0, total - usados)
        if not restantes:
            return {"ok": False, "restantes": 0, "mensaje": "Este pago ya se usó en todas las ubicaciones que incluía."}
        return {"ok": True, "codigo": f"STRIPE:{sid}", "restantes": restantes, "plan": paquete,
                "mensaje": f"¡Pago confirmado! Paquete {P.PLANES[paquete].nombre} activo: te quedan "
                           f"{restantes} ubicación(es)."}

    def buscar_por_correo(self, correo: str, dias: int = 30) -> dict:
        """Respaldo si el cliente no regresó a la app: busca en Stripe sus pagos con ese correo.

        Devuelve lo mismo que verificar() con la compra más reciente que aún tenga ubicaciones."""
        import time
        correo = (correo or "").strip().lower()
        if "@" not in correo or "." not in correo.split("@")[-1]:
            return {"ok": False, "mensaje": "Escribe el correo con el que pagaste en Stripe."}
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
        for s in sorted(sesiones, key=lambda x: -(x.get("created") or 0)):
            if s.get("payment_status") != "paid" or (s.get("currency") or "").lower() != self.moneda:
                continue
            if (s.get("amount_total") or 0) < self.minimo:
                continue
            paquete = P.por_monto(s.get("amount_total") or 0, self.precios) or "basico"
            usados = int(((s.get("payment_intent") or {}).get("metadata") or {}).get(self.CAMPO_USOS, 0) or 0)
            res = self._resultado(s["id"], usados, paquete)
            if res["ok"]:
                return res
        return {"ok": False, "mensaje": f"No encontramos un pago con ubicaciones disponibles para {correo} en los "
                                        f"últimos {dias} días. Revisa que sea el mismo correo que pusiste en Stripe."}

    def consumir(self, codigo: str) -> bool:
        sid = codigo.split(":", 1)[1] if self.es_codigo(codigo) else ""
        if not sid:
            return False
        if self.demo and sid.startswith("cs_demo"):
            self._demo_usos[sid] = self._demo_usos.get(sid, 0) + 1
            return True
        try:
            s = self._get(sid)
            pi = s.get("payment_intent") or {}
            usados = int((pi.get("metadata") or {}).get(self.CAMPO_USOS, 0) or 0)
            r = requests.post(f"{self.API}/payment_intents/{pi['id']}", auth=(self.clave, ""), timeout=10,
                              data={f"metadata[{self.CAMPO_USOS}]": str(usados + 1)})
            r.raise_for_status()
            return True
        except Exception:
            return False   # el análisis ya se mostró; no castigamos al cliente por un error de red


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
            requests.post(f"https://graph.facebook.com/v18.0/{self.pixel_id}/events",
                          params={"access_token": self.token}, json=payload, timeout=3)
        except Exception:
            pass
