"""Lanzador: Streamlit Cloud abre este archivo (así la dirección de la app no cambia).

VERSION = "nueva"     → la app actual, en producto/app.py
VERSION = "anterior"  → la app de antes, en legacy/app_4site_v2_anterior.py (para volver atrás)
"""
import os
import runpy
import sys

VERSION = "nueva"

RAIZ = os.path.dirname(os.path.abspath(__file__))
if VERSION == "anterior":
    carpeta, archivo = os.path.join(RAIZ, "legacy"), "app_4site_v2_anterior.py"
    os.chdir(carpeta)   # la app anterior busca sus imágenes junto a ella
else:
    carpeta, archivo = os.path.join(RAIZ, "producto"), "app.py"
    # Al publicar, Streamlit Cloud baja los archivos nuevos pero deja en memoria los módulos viejos de
    # foursite/. Si algún archivo cambió, los olvidamos para que se carguen de nuevo.
    _paq = os.path.join(carpeta, "foursite")
    _firma = max((os.path.getmtime(os.path.join(_paq, f)) for f in os.listdir(_paq) if f.endswith(".py")), default=0)
    if getattr(sys, "_foursite_firma", None) != _firma:
        for _m in [m for m in sys.modules if m == "foursite" or m.startswith("foursite.")]:
            del sys.modules[_m]
        sys._foursite_firma = _firma
if carpeta not in sys.path:
    sys.path.insert(0, carpeta)
runpy.run_path(os.path.join(carpeta, archivo), run_name="__main__")
