"""Topes de intentos y consultas, en memoria del servidor.

Evitan que alguien adivine códigos o dispare la cuenta de Google con consultas gratis. Se reinician cuando la app
se reinicia; el tope definitivo del gasto se pone en Google Cloud (cuotas por día).
"""
from __future__ import annotations

import threading
import time
from collections import deque


class Limites:
    def __init__(self, reloj=time.time):
        self._reloj, self._golpes, self._candado = reloj, {}, threading.Lock()

    def permitir(self, clave: str, maximo: int, segundos: int) -> bool:
        """True y cuenta un intento si en la ventana hay menos de `maximo`; False si ya se llegó al tope."""
        ahora = self._reloj()
        with self._candado:
            if len(self._golpes) > 5000:   # limpia claves viejas para no crecer sin fin
                self._golpes = {k: v for k, v in self._golpes.items() if v and ahora - v[-1] < 86400}
            q = self._golpes.setdefault(clave, deque())
            while q and ahora - q[0] >= segundos:
                q.popleft()
            if len(q) >= maximo:
                return False
            q.append(ahora)
            return True
