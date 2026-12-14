"""Paquetes de 4site: precio, qué abre cada uno y qué incluye / no incluye.

Todo lo que la app muestra u oculta según el paquete sale de aquí. Para cambiar un precio,
cambia también la liga de Stripe en Secrets (STRIPE_LINK_BASICO / _COMPLETO / _PRO).

Escalera pensada para que el Completo sea la compra natural:
- Gratis contesta "¿vale la pena investigar este local?" y deja ver qué hay detrás de cada ventana.
- Básico ($149) abre todo para UN local: decisión rápida y barata.
- Completo ($299) cuesta el doble y da el triple de locales + comparación + PowerPoint.
- ¿Qué negocio pongo aquí? se abre desde el Básico (la versión gratis no lo tiene).
- Pro ($999) es el único que abre "¿Dónde abrir o reubicarme?" (las 8 zonas), además de muchos locales y
  cualquier giro. Los demás paquetes no tienen ese modo (ni siquiera de muestra).
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Funciones que se pueden abrir o cerrar
TABLERO = "tablero"            # todas las ventanas con su interpretación completa
CALCULADORA = "calculadora"    # ¿te alcanza la renta?
VISITA = "visita"              # lista de la visita y preguntas al dueño
NEGOCIOS = "negocios"          # DENUE y empleadores grandes
PDF = "pdf"
PPTX = "pptx"
COMPARACION = "comparacion"
GIRO_LIBRE = "giro_libre"      # puede analizar locales de giros distintos con el mismo pago
GIROS = "giros"            # modo ¿Qué negocio pongo aquí?
ZONAS = "zonas"            # modo ¿Dónde abrir o reubicarme?
ZONAS_5KM = "zonas_5km"


@dataclass(frozen=True)
class Plan:
    clave: str
    nombre: str
    precio: int                 # MXN, pago único
    ubicaciones: int
    funciones: frozenset
    competidores: int | None    # cuántos competidores con nombre (None = todos)
    riesgos: int | None
    giros: int | None           # ¿qué negocio pongo aquí?: cuántos giros se ven
    zonas: int | None           # ¿dónde abrir?: cuántas zonas se ven
    para_quien: str
    incluye: tuple
    no_incluye: tuple
    destacado: bool = False
    visible: bool = True        # se muestra en la tabla de precios
    secret_link: str = ""       # nombre del Secret con la liga de Stripe
    extra: dict = field(default_factory=dict)

    def tiene(self, funcion: str) -> bool:
        return funcion in self.funciones


_BASICAS = frozenset({TABLERO, CALCULADORA, VISITA, NEGOCIOS, PDF, GIROS})

PLANES: dict[str, Plan] = {
    "gratis": Plan(
        "gratis", "Gratis", 0, 1, frozenset(), competidores=3, riesgos=1, giros=0, zonas=0,
        para_quien="Para saber si vale la pena investigar una ubicación.",
        incluye=("Veredicto e Índice 4site de la ubicación",
                 "Los 3 competidores más cercanos en el mapa",
                 "1 ventaja y 1 riesgo principal",
                 "Cuántas personas viven cerca y cuántos lugares atraen gente (solo el número)",
                 ),
        no_incluye=("Explicación de cada ventana", "Toda la competencia con calificaciones",
                    "Quién vive cerca: edades, hogares y nivel socioeconómico",
                    "Negocios registrados en INEGI", "Calculadora de renta", "Lista para la visita",
                    "PDF y PowerPoint", "¿Qué negocio pongo aquí?",
                    "¿Dónde abrir o reubicarme?")),
    "basico": Plan(
        "basico", "Básico", 149, 1, _BASICAS, competidores=None, riesgos=None, giros=None, zonas=0,
        para_quien="Ya tienes una ubicación en mente y quieres decidir con datos.",
        incluye=("1 ubicación, con el tablero completo y la explicación de cada ventana",
                 "Toda la competencia: nombres, distancia, calificación y reseñas",
                 "Todas las ventajas y riesgos",
                 "Quién vive cerca: población, edades, hogares y nivel socioeconómico",
                 "Negocios registrados en INEGI y empleadores grandes",
                 "Calculadora: cuántos clientes al día necesitas para pagar la renta",
                 "Lista para la visita y preguntas para el dueño",
                 "¿Qué negocio pongo aquí?: los 15 giros comparados",
                 "Reporte en PDF con mapas, y mapas descargables"),
        no_incluye=("Comparar varias ubicaciones", "Presentación en PowerPoint",
                    "¿Dónde abrir o reubicarme?"),
        secret_link="STRIPE_LINK_BASICO"),
    "completo": Plan(
        "completo", "Completo", 299, 3, _BASICAS | {PPTX, COMPARACION}, competidores=None, riesgos=None,
        giros=None, zonas=0, destacado=True,
        para_quien="Estás eligiendo entre varias ubicaciones.",
        incluye=("Todo lo del Básico para hasta 3 ubicaciones del mismo giro",
                 "Comparación lado a lado para elegir el mejor",
                 "Reporte en PDF y presentación en PowerPoint para tu socio o familia"),
        no_incluye=("Ubicaciones de giros distintos", "¿Dónde abrir o reubicarme?"),
        secret_link="STRIPE_LINK_COMPLETO"),
    "pro": Plan(
        "pro", "Pro", 999, 8, _BASICAS | {PPTX, COMPARACION, GIRO_LIBRE, ZONAS, ZONAS_5KM}, competidores=None,
        riesgos=None, giros=None, zonas=None,
        para_quien="Vas a abrir varias sucursales, inviertes o buscas en toda la ciudad.",
        incluye=("Todo lo del Completo para hasta 8 ubicaciones",
                 "¿Dónde abrir o reubicarme?: las 8 zonas con más oportunidad para tu giro, hasta 5 km",
                 "Puedes mezclar giros (por ejemplo cafetería y farmacia)",
                 "PDF y PowerPoint con la comparación de todas tus ubicaciones"),
        no_incluye=("Estudio a la medida con datos de campo y pronóstico de ventas (servicio aparte, se cotiza)",),
        secret_link="STRIPE_LINK_PRO"),
    # Inmobiliarias (?socio=clave): se cobra aparte, por mes. Abre todo.
    "socio": Plan(
        "socio", "Socio", 0, 0, _BASICAS | {PPTX, COMPARACION, GIRO_LIBRE, ZONAS, ZONAS_5KM}, competidores=None,
        riesgos=None, giros=None, zonas=None, para_quien="Inmobiliarias y asesores.", incluye=(), no_incluye=(),
        visible=False),
}

ORDEN_VENTA = ("gratis", "basico", "completo", "pro")

# Planes con los que se vendió antes (Google Sheet / códigos ya entregados) → paquete actual
_EQUIVALENCIAS = {"basic": "basico", "basico": "basico", "pro": "completo", "reporte": "completo",
                  "reporte3": "completo", "completo": "completo", "premium": "pro", "premium2": "pro",
                  "zona_elite": "pro", "socio": "socio"}

# Prefijo del código que manda el webhook → (paquete, ubicaciones)
PREFIJOS = (("4SITE-149-", "basico", 1), ("4SITE-299-", "completo", 3), ("4SITE-999-", "pro", 8),
            ("4SITE-349-", "completo", 3), ("4SITE-99-", "basico", 1), ("4SITE-499-", "completo", 2),
            ("4SITE-899-", "pro", 8))


def normalizar(plan: str | None) -> str:
    """Nombre de plan (nuevo o viejo) → clave de PLANES. Desconocido → completo (lo que se vendía)."""
    if not plan:
        return "gratis"
    p = str(plan).strip().lower()
    return p if p in PLANES else _EQUIVALENCIAS.get(p, "completo")


def plan(clave: str | None) -> Plan:
    return PLANES[normalizar(clave)]


def por_monto(centavos: int, precios: dict | None = None) -> str | None:
    """Paquete que corresponde a un pago (el más caro que cubre). None si no alcanza para ninguno."""
    precios = precios or {k: PLANES[k].precio for k in ("basico", "completo", "pro")}
    mejor = None
    for k in ("basico", "completo", "pro"):
        if centavos >= precios[k] * 100:
            mejor = k
    if mejor is None and centavos >= 9900:   # liga vieja de $99 en Stripe: equivale al Básico
        mejor = "basico"
    return mejor


def tabla_html(actual: str = "gratis", precios: dict | None = None, ligas: dict | None = None) -> str:
    """Tarjetas de precios con lo que incluye y no incluye. ligas: {clave: url} para los botones."""
    precios = precios or {}
    ligas = ligas or {}
    tarjetas = []
    for k in ORDEN_VENTA:
        p = PLANES[k]
        precio = precios.get(k, p.precio)
        es_actual = normalizar(actual) == k
        sello = ("<div class='pq-sello'>Recomendado</div>" if p.destacado else
                 "<div class='pq-sello actual'>Tu paquete</div>" if es_actual and k != "gratis" else "")
        inc = "".join(f"<li class='si'>{x}</li>" for x in p.incluye)
        noi = "".join(f"<li class='no'>{x}</li>" for x in p.no_incluye)
        if k == "gratis":
            boton = "<span class='pq-btn ghost'>Lo que ves ahora</span>" if es_actual else ""
        elif es_actual:
            boton = "<span class='pq-btn ghost'>Activo</span>"
        else:
            url = ligas.get(k, "")
            boton = (f"<a class='pq-btn{' prim' if p.destacado else ''}' href='{url}' target='_blank'>"
                     f"Comprar {p.nombre} · ${precio:,}</a>") if url else ""
        ubic = "Vista previa de 1 ubicación" if k == "gratis" else (
            f"{p.ubicaciones} ubicaci" + ("ones" if p.ubicaciones > 1 else "ón"))
        tarjetas.append(
            f"<div class='pq{' dest' if p.destacado else ''}'>{sello}<div class='pq-n'>{p.nombre}</div>"
            f"<div class='pq-p'>{'Gratis' if not precio else f'${precio:,}'}"
            f"<span>{'' if not precio else ' MXN · pago único'}</span></div>"
            f"<div class='pq-u'>{ubic}</div><div class='pq-q'>{p.para_quien}</div>"
            f"<ul>{inc}{noi}</ul>{boton}</div>")
    return f"<div class='pq-grid'>{''.join(tarjetas)}</div>"


CSS = """<style>
.pq-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:8px 0 6px}
.pq{position:relative;background:#fff;border-radius:18px;padding:22px 18px 18px;box-shadow:0 1px 2px rgba(0,0,0,.04),0 6px 24px rgba(0,0,0,.05);display:flex;flex-direction:column}
.pq.dest{box-shadow:0 0 0 2px #0071E3,0 10px 30px rgba(0,113,227,.15)}
.pq-sello{position:absolute;top:-11px;left:18px;background:#0071E3;color:#fff;font-size:.72rem;font-weight:600;border-radius:99px;padding:3px 10px}
.pq-sello.actual{background:#1F9D57}
.pq-n{font-size:1.05rem;font-weight:600;color:#1D1D1F}
.pq-p{font-size:2rem;font-weight:700;letter-spacing:-.02em;color:#1D1D1F;margin:4px 0 0}
.pq-p span{font-size:.78rem;font-weight:400;color:#6E6E73;letter-spacing:0}
.pq-u{font-size:.86rem;font-weight:600;color:#0071E3;margin-top:2px}
.pq-q{font-size:.84rem;color:#6E6E73;line-height:1.4;margin:6px 0 10px;min-height:2.4em}
.pq ul{list-style:none;padding:0;margin:0 0 14px;flex:1}
.pq li{font-size:.82rem;line-height:1.4;padding:4px 0 4px 20px;position:relative;color:#1D1D1F}
.pq li.si::before{content:'✓';position:absolute;left:0;color:#1F9D57;font-weight:700}
.pq li.no{color:#A1A1A6}.pq li.no::before{content:'—';position:absolute;left:0;color:#C7C7CC}
.pq-btn{display:block;text-align:center;border-radius:980px;padding:10px 12px;font-size:.9rem;font-weight:500;background:#E8E8ED;color:#1D1D1F !important;text-decoration:none !important}
.pq-btn.prim{background:#0071E3;color:#fff !important}
.pq-btn.ghost{background:transparent;color:#6E6E73 !important;border:1px solid #D2D2D7}
.pq-lock{background:#F5F8FD;border-radius:14px;padding:16px 18px;margin:6px 0 12px}
.pq-lock b{color:#1D1D1F}.pq-lock ul{margin:8px 0 0 18px;padding:0}.pq-lock li{font-size:.9rem;margin-bottom:3px}
@media (max-width:1100px){.pq-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.pq-grid{grid-template-columns:1fr}}
</style>"""


# Qué verías en cada ventana cerrada (para el aviso del candado)
DETRAS = {
    "competencia": ("Toda tu competencia", ["Nombre, distancia, calificación y reseñas de cada negocio",
                                            "Quién es fuerte y quién tiene clientes insatisfechos",
                                            "Cuántos hay casi enfrente y qué hacer al respecto"]),
    "atractores": ("Lo que atrae gente", ["Escuelas, oficinas, transporte, plazas y hospitales cercanos",
                                          "Cuáles ayudan a tu giro y en qué horario"]),
    "poblacion": ("Quién vive cerca", ["Personas, hogares y edades (INEGI, Censo 2020)",
                                       "Nivel socioeconómico estimado y comparación con tu municipio"]),
    "renta": ("¿Te alcanza la renta?", ["Cuántos clientes al día necesitas para pagar renta y gastos",
                                        "Si la renta es cómoda o pesada para tus ventas",
                                        "Cuánta gente debe pasar frente al local"]),
    "visita": ("Qué averiguar en la visita", ["Lista para revisar en la calle, en tu horario fuerte",
                                              "Preguntas para el dueño: renta, depósito, plazo y adecuaciones"]),
    "negocios": ("Negocios de la zona", ["Negocios de tu giro registrados en INEGI, también los que no salen en Google",
                                         "Empleadores grandes que traen gente todos los días"]),
    "diagnostico": ("El diagnóstico completo", ["Todas las ventajas y riesgos", "Cómo se calculó el índice"]),
}


def candado_html(clave: str, precios: dict | None = None) -> str:
    titulo, lista = DETRAS.get(clave, ("Esta ventana", []))
    precio = (precios or {}).get("basico", PLANES["basico"].precio)
    lis = "".join(f"<li>{x}</li>" for x in lista)
    return (f"<div class='pq-lock'>🔒 <b>{titulo}</b> se abre desde el paquete <b>Básico (${precio:,})</b>."
            f"<ul>{lis}</ul></div>")
