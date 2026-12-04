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
sys.path.insert(0, carpeta)
runpy.run_path(os.path.join(carpeta, archivo), run_name="__main__")
