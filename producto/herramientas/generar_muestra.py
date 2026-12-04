"""Genera el reporte de muestra (assets/reporte_muestra_4site.pdf) a partir de datos grabados.

Uso:  python herramientas/generar_muestra.py
No hace consultas a Google: usa tests/fixtures (modo offline).
"""
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from foursite.analisis import analizar, calculadora  # noqa: E402
from foursite.datos import FuenteGoogle  # noqa: E402
from foursite.reporte_pdf import generar_pdf  # noqa: E402

DIRECCIONES = [
    "Av. Miguel Hidalgo Pte 300, Centro, Toluca, Estado de Mexico",
    "Calle Jesus Carranza 200, Moderna de la Cruz, Toluca, Estado de Mexico",
]
GIRO = "cafeteria"


def main():
    f = FuenteGoogle("", os.path.join(BASE, "tests", "fixtures"), offline=True)
    lecturas, calcs = [], {}
    for i, d in enumerate(DIRECCIONES):
        ub = f.geocodificar(d)[0]
        comp = f.competidores(ub.lat, ub.lng, GIRO, 600)
        atr = f.atractores(ub.lat, ub.lng, 500)
        lecturas.append(analizar(GIRO, ub, comp.lugares, comp.tope_alcanzado, atr.lugares, atr.tope_alcanzado))
        entradas = {"renta": 18000 if i == 0 else 12000, "otros": 22000, "margen": 65, "ticket": 85, "dias": 26}
        calcs[i] = {**calculadora(entradas["renta"], entradas["otros"], entradas["margen"], entradas["ticket"],
                                  entradas["dias"]), **entradas}
    pdf = generar_pdf(lecturas, calcs, es_muestra=True)
    salida = os.path.join(BASE, "assets", "reporte_muestra_4site.pdf")
    with open(salida, "wb") as fh:
        fh.write(pdf)
    for l in lecturas:
        print(l.ubicacion.direccion, "->", l.indice, l.nivel)
    print("Escrito:", salida, len(pdf), "bytes")

    # Muestra con marca de socio (inmobiliaria ficticia) para vender el plan a inmobiliarias
    from foursite import socios
    s = socios.cargar("", demo=True)["inmobiliaria-demo"]
    fichas = {0: {"cliente": "Cliente de ejemplo · Cafetería", "asesor": "Asesor de ejemplo", "renta": 18000,
                  "m2": 55, "notas": "Local en esquina, incluye 1 cajón. Mantenimiento $900 al mes."},
              1: {"renta": 12000, "m2": 48, "notas": "Planta baja, entrega inmediata."}}
    pdf2 = generar_pdf(lecturas, calcs, es_muestra=True, fichas=fichas,
                       marca={"nombre": s.nombre, "logo_ruta": s.logo_ruta, "contacto": s.contacto})
    salida2 = os.path.join(BASE, "assets", "reporte_muestra_socio.pdf")
    with open(salida2, "wb") as fh:
        fh.write(pdf2)
    print("Escrito:", salida2, len(pdf2), "bytes")


if __name__ == "__main__":
    main()
