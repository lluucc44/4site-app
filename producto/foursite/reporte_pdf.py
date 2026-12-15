"""Reporte PDF del cliente (ReportLab). Una o varias ubicaciones (comparativa)."""
from __future__ import annotations

import math
import os
import re
from io import BytesIO

from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from .analisis import VERSION_METODO, Lectura
from .giros import ATRACTORES
from . import mapas

AZUL = colors.HexColor("#1F4FA3")
MARINO = colors.HexColor("#13243B")
GRIS = colors.HexColor("#5C6B7A")
GRIS_CLARO = colors.HexColor("#EEF2F7")
VERDE = colors.HexColor("#1E7F4F")
AMBAR = colors.HexColor("#B26A00")
ROJO = colors.HexColor("#B42318")
NIVEL_COLOR = {"favorable": VERDE, "reservas": AMBAR, "desfavorable": ROJO}
NIVEL_TXT = {"favorable": "Favorable", "reservas": "Con reservas", "desfavorable": "Desfavorable"}

_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(_DIR, "assets", "logo_4site.png")


def _t(s: str) -> str:
    """Texto seguro para Helvetica + mini markdown (**negritas**)."""
    s = (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = s.replace("★", "/5").replace("→", "->").replace("≥", ">=").replace("≤", "<=")
    s = s.encode("cp1252", "ignore").decode("cp1252").strip()  # Helvetica solo dibuja Latin-1/cp1252
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s


def _estilos():
    ss = getSampleStyleSheet()
    base = ParagraphStyle("base", parent=ss["Normal"], fontName="Helvetica", fontSize=9.5, leading=13.5,
                          textColor=MARINO)
    return {
        "base": base,
        "peq": ParagraphStyle("peq", parent=base, fontSize=8, leading=11, textColor=GRIS),
        "h1": ParagraphStyle("h1", parent=base, fontName="Helvetica-Bold", fontSize=20, leading=24),
        "h2": ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=13, leading=17,
                             spaceBefore=10, spaceAfter=4, textColor=AZUL),
        "h3": ParagraphStyle("h3", parent=base, fontName="Helvetica-Bold", fontSize=10.5, leading=14,
                             spaceBefore=6, spaceAfter=2),
        "item": ParagraphStyle("item", parent=base, leftIndent=12, bulletIndent=2, spaceAfter=2),
        "centro": ParagraphStyle("centro", parent=base, alignment=TA_CENTER),
    }


def _lista(items, s, viñeta="•"):
    return [Paragraph(_t(x), s["item"], bulletText=viñeta) for x in items]


def _pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(18 * mm, 10 * mm, _t(doc.pie_4site))
    canvas.drawRightString(198 * mm, 10 * mm, f"Página {doc.page}")
    canvas.restoreState()


def mapa_esquematico(lec: Lectura, ancho=170 * mm, alto=105 * mm) -> Drawing:
    d = Drawing(ancho, alto)
    d.add(Rect(0, 0, ancho, alto, fillColor=colors.HexColor("#F7F9FC"), strokeColor=GRIS_CLARO))
    cx, cy = ancho * 0.38, alto / 2
    radio_max = getattr(lec, "radio", 500) or 500
    anillos = {300: (100, 200, 300), 500: (150, 300, 500), 800: (200, 400, 800),
               1000: (250, 500, 1000)}.get(radio_max, (radio_max // 3, 2 * radio_max // 3, radio_max))
    esc = (alto / 2 - 8) / radio_max
    lat0, lng0 = lec.ubicacion.lat, lec.ubicacion.lng
    for r in anillos:
        d.add(Circle(cx, cy, r * esc, fillColor=None, strokeColor=colors.HexColor("#C9D3E0"), strokeWidth=0.6,
                     strokeDashArray=[2, 2]))
        d.add(String(cx + r * esc * 0.71 + 2, cy + r * esc * 0.71, f"{r} m", fontName="Helvetica", fontSize=6.5,
                     fillColor=GRIS))

    def xy(lat, lng):
        dx = (lng - lng0) * 111320 * math.cos(math.radians(lat0))
        dy = (lat - lat0) * 110540
        dist = math.hypot(dx, dy)
        if dist > radio_max:
            dx, dy = dx * radio_max / dist, dy * radio_max / dist
        return cx + dx * esc, cy + dy * esc

    for a in lec.atractores:
        x, y = xy(a.lat, a.lng)
        d.add(Rect(x - 2.2, y - 2.2, 4.4, 4.4, fillColor=colors.HexColor("#2A6FDB"), strokeColor=colors.white,
                   strokeWidth=0.4))
    for i, c in enumerate(lec.competidores[:20], 1):
        x, y = xy(c.lat, c.lng)
        d.add(Circle(x, y, 4.2, fillColor=ROJO, strokeColor=colors.white, strokeWidth=0.5))
        d.add(String(x - 2.2 if i < 10 else x - 3.6, y - 2.3, str(i), fontName="Helvetica", fontSize=6, fillColor=colors.white))
    d.add(Circle(cx, cy, 5.5, fillColor=MARINO, strokeColor=colors.white, strokeWidth=1))
    d.add(Line(cx, cy - 2.5, cx, cy + 2.5, strokeColor=colors.white))
    d.add(Line(cx - 2.5, cy, cx + 2.5, cy, strokeColor=colors.white))
    # leyenda
    lx = ancho * 0.74
    d.add(Circle(lx, alto - 18, 5, fillColor=MARINO, strokeColor=None))
    d.add(String(lx + 9, alto - 21, "Tu local", fontName="Helvetica", fontSize=8, fillColor=MARINO))
    d.add(Circle(lx, alto - 34, 4.2, fillColor=ROJO, strokeColor=None))
    d.add(String(lx + 9, alto - 37, "Competidor (número = tabla)", fontName="Helvetica", fontSize=8, fillColor=MARINO))
    d.add(Rect(lx - 2.2, alto - 52.2, 4.4, 4.4, fillColor=colors.HexColor("#2A6FDB"), strokeColor=None))
    d.add(String(lx + 9, alto - 53, "Lugar que atrae gente", fontName="Helvetica", fontSize=8, fillColor=MARINO))
    d.add(String(lx - 4, alto - 70, "Norte hacia arriba.", fontName="Helvetica", fontSize=7, fillColor=GRIS))
    d.add(String(lx - 4, alto - 80, "Esquema a escala, no es un", fontName="Helvetica", fontSize=7, fillColor=GRIS))
    d.add(String(lx - 4, alto - 89, "plano de calles.", fontName="Helvetica", fontSize=7, fillColor=GRIS))
    return d


def _tabla(filas, anchos, cab=True):
    t = Table(filas, colWidths=anchos, repeatRows=1 if cab else 0)
    estilo = [("FONT", (0, 0), (-1, -1), "Helvetica", 8.5), ("TEXTCOLOR", (0, 0), (-1, -1), MARINO),
              ("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#D5DCE6")),
              ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if cab:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), GRIS_CLARO), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5)]
    t.setStyle(TableStyle(estilo))
    return t


def _bloque_ubicacion(lec: Lectura, s, calc: dict | None, num: int | None, ficha: dict | None = None):
    st = []
    pref = f"Local {num}: " if num else ""
    st.append(Paragraph(_t(pref + lec.ubicacion.direccion), s["h2"]))
    col = NIVEL_COLOR[lec.nivel]
    caja = Table([[Paragraph(f"<font size=26 color='{col.hexval()}'><b>{lec.indice}</b></font>"
                             f"<font size=9 color='#5C6B7A'> /100</font>", s["base"]),
                   Paragraph(f"<font color='{col.hexval()}'><b>{_t(NIVEL_TXT[lec.nivel])}</b></font><br/>"
                             f"<b>{_t(lec.titular)}</b><br/>{_t(lec.resumen)}", s["base"])]],
                 colWidths=[32 * mm, 138 * mm])
    caja.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, col), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                              ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FBFCFE")),
                              ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    st += [caja, Spacer(1, 4)]
    try:
        st += [Image(BytesIO(mapas.mapa_ubicacion(lec)), width=170 * mm, height=170 * mm * 500 / 1400),
               Paragraph(_t(f"Ubicación del local en la ciudad. El círculo azul es la zona de estudio ({lec.radio} m)."),
                         s["peq"]), Spacer(1, 4)]
    except Exception:
        pass
    if ficha and any(ficha.get(k) for k in ("renta", "m2", "notas")):
        filas = [["Ficha del local", ""]]
        if ficha.get("renta"):
            filas.append(["Renta mensual", f"${float(ficha['renta']):,.0f}"])
        if ficha.get("m2"):
            filas.append(["Superficie", f"{float(ficha['m2']):,.0f} m2"])
            if ficha.get("renta"):
                filas.append(["Renta por m2", f"${float(ficha['renta']) / float(ficha['m2']):,.0f}"])
        if ficha.get("notas"):
            filas.append(["Notas", Paragraph(_t(ficha["notas"]), s["base"])])
        st += [_tabla(filas, [40 * mm, 130 * mm]), Paragraph("Datos capturados por el asesor.", s["peq"]),
               Spacer(1, 4)]
    st.append(Paragraph(_t(f"Giro evaluado: {lec.giro_nombre}. {lec.que_significa}"), s["base"]))
    for a in lec.avisos:
        st.append(Paragraph(_t("Aviso: " + a), s["peq"]))

    st.append(Paragraph("Qué juega a tu favor", s["h3"]))
    st += _lista(lec.ventajas, s, "+")
    st.append(Paragraph("Riesgos y dudas", s["h3"]))
    st += _lista(lec.riesgos, s, "!")

    try:
        st.append(KeepTogether([
            Paragraph("Mapa de lo que hay alrededor", s["h3"]),
            Image(BytesIO(mapas.mapa_entorno(lec)), width=170 * mm, height=170 * mm * 875 / 1400),
            Paragraph(_t("Los números son los de la tabla de competencia y el color indica su calificación en Google "
                         "Maps. Mapa base: OpenStreetMap."), s["peq"])]))
    except Exception:
        st.append(KeepTogether([Paragraph("Mapa de lo que hay alrededor", s["h3"]), mapa_esquematico(lec)]))

    st.append(Paragraph(f"Competencia directa encontrada ({len(lec.competidores)})", s["h3"]))
    if lec.competidores:
        filas = [["#", "Negocio", "Distancia", "Calificación", "Reseñas"]]
        for i, c in enumerate(lec.competidores[:20], 1):
            filas.append([str(i), Paragraph(_t(c.nombre), s["base"]), f"{c.distancia_m} m",
                          f"{c.calificacion:.1f}" if c.calificacion else "—",
                          f"{c.resenas:,}" if c.resenas else "sin reseñas"])
        tabla = _tabla(filas, [8 * mm, 92 * mm, 22 * mm, 24 * mm, 24 * mm])
        tabla.setStyle(TableStyle([st_ for i, c in enumerate(lec.competidores[:20], 1) for st_ in (
            ("BACKGROUND", (0, i), (0, i), colors.HexColor(mapas.color_competidor(c))),
            ("TEXTCOLOR", (0, i), (0, i), colors.white), ("FONT", (0, i), (0, i), "Helvetica-Bold", 8.5),
            ("ALIGN", (0, i), (0, i), "CENTER"))]))
        st.append(tabla)
    else:
        st.append(Paragraph(f"No encontramos negocios de tu giro registrados en Google Maps a menos de {getattr(lec, 'radio', 500)} m.",
                            s["base"]))
    st.append(Paragraph("Fuente: Google Places, consulta del " + lec.fecha + ". Dato observado. Incluye los "
                        "negocios que Google clasifica en tu giro (algunos lo ofrecen como parte de otra oferta). "
                        "Una calificación alta con muchas reseñas indica un competidor consolidado; los registros "
                        "sin reseñas pueden estar cerrados y no cuentan en el índice.", s["peq"]))

    st.append(Paragraph(f"Lugares que atraen gente (a {getattr(lec, 'radio', 500)} m)", s["h3"]))
    if lec.atractores:
        filas = [["Tipo", "Lugar", "Distancia"]]
        for a in lec.atractores[:15]:
            filas.append([ATRACTORES[a.categoria]["nombre"], Paragraph(_t(a.nombre), s["base"]), f"{a.distancia_m} m"])
        st.append(_tabla(filas, [45 * mm, 100 * mm, 25 * mm]))
    else:
        st.append(Paragraph(f"No encontramos escuelas, transporte, plazas, hospitales u otros atractores a {getattr(lec, 'radio', 500)} m.",
                            s["base"]))

    d = getattr(lec, "demografia", None)
    if d is not None:
        from .inegi import filas_comparacion
        st.append(Paragraph(f"Quién vive alrededor (a {d.radio_m} m)", s["h3"]))
        if d.vacio:
            st.append(Paragraph(_t(d.nota), s["base"]))
        else:
            txt = (f"Viven **{d.poblacion_2020:,} personas** en {d.manzanas} manzanas urbanas (Censo 2020), en "
                   f"**{d.hogares:,} hogares**. Densidad: {d.densidad_km2:,} personas por km².")
            if d.poblacion_2026:
                txt += f" Estimado 2026: {d.poblacion_2026:,} (crecimiento del estado según CONAPO)."
            st.append(Paragraph(_t(txt), s["base"]))
            filas = [["Edades", "%"]] + [[k, f"{v or 0}%"] for k, v in d.edades.items()]
            filas2 = [["Señal", "Zona", "Municipio"]] + [
                [n, (f"{z:.0f}%" if "años" not in n else f"{z:.1f}"),
                 ("—" if m is None else (f"{m:.0f}%" if "años" not in n else f"{m:.1f}"))]
                for n, z, m, _ in filas_comparacion(d)]
            par = Table([[_tabla(filas, [28 * mm, 18 * mm]), _tabla(filas2, [58 * mm, 20 * mm, 24 * mm])]],
                        colWidths=[52 * mm, 118 * mm])
            par.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            st.append(par)
            if d.nse:
                rep = " · ".join(f"{n}: {v:.0f}%" for n, v in d.nse["reparto"].items() if v > 0)
                st.append(Paragraph(_t(
                    f"**Nivel socioeconómico estimado: {d.nse['nivel']}** (hogares por nivel: {rep}). Estimación de "
                    "4site con la regla AMAI aplicada a promedios por manzana del Censo 2020; no es el NSE oficial de "
                    "AMAI. Sin datos de 2+ baños o 2+ autos no se distingue A/B de C+ y puede subestimar zonas de "
                    "ingreso alto."), s["base"]))
            st.append(Paragraph(_t(
                "Fuente: INEGI, Censo de Población y Vivienda 2020, resultados por manzana urbana, y Marco "
                "Geoestadístico 2020. Dato observado: suma de las manzanas cuyo centro está dentro del radio. "
                "El estimado 2026 multiplica por el crecimiento 2020-2026 del estado (CONAPO, proyecciones 2023); "
                f"no existe proyección oficial por colonia. {d.nota}"), s["peq"]))

    st.append(Paragraph("Cómo se calculó el Índice 4site", s["h3"]))
    filas = [["Componente", "Puntos", "Por qué"]]
    for c in lec.componentes:
        filas.append([c.nombre, f"{c.puntos} de {c.maximo}", Paragraph(_t(c.explicacion), s["base"])])
    st.append(_tabla(filas, [42 * mm, 22 * mm, 106 * mm]))
    st.append(Paragraph("El índice ordena señales observables desde un mapa. No es probabilidad de éxito ni "
                        "pronóstico de ventas. 70 o más: favorable · 50–69: con reservas · menos de 50: desfavorable.",
                        s["peq"]))

    if calc:
        st.append(Paragraph("¿Cuánto necesitas vender para pagar el local?", s["h3"]))
        st.append(Paragraph(_t(
            f"Con renta de ${calc['renta']:,.0f}, otros gastos fijos de ${calc['otros']:,.0f}, margen de "
            f"{calc['margen']:.0f}% y gasto por cliente de ${calc['ticket']:,.0f}: necesitas vender "
            f"**${calc['ventas_mes']:,.0f} al mes**, es decir **{calc['clientes_dia']} clientes al día** "
            f"({calc['dias']} días abiertos). Solo para cubrir gastos fijos, sin ganancia todavía. "
            f"La renta sería el {calc['renta_pct_ventas']}% de esas ventas."), s["base"]))
        st.append(Paragraph("Números capturados por ti. 4site solo hace la operación; no es un pronóstico.",
                            s["peq"]))

    if lec.contexto_municipal:
        cm = lec.contexto_municipal
        st.append(Paragraph("Contexto general de la zona (referencia)", s["h3"]))
        st.append(Paragraph(_t(
            f"Nivel socioeconómico predominante: {cm['nse']} · Ingreso mensual por hogar de referencia (2020): "
            f"${cm['ingreso_2020']:,} · Personas por hogar: {cm['personas_hogar']}. Es el {cm['alcance']}, "
            "no de tu cuadra: dentro de un mismo municipio hay colonias muy distintas. No se usa en el índice."),
            s["base"]))
    return st


def generar_pdf(lecturas: list, calculos: dict | None = None, es_muestra: bool = False,
                marca: dict | None = None, fichas: dict | None = None) -> bytes:
    """marca: {nombre, logo_ruta, color, contacto} de un socio. fichas: {indice: {cliente, renta, m2, notas, asesor}}."""
    pie = (f"{marca['nombre']} · {marca.get('contacto', '')} · con tecnología 4site" if marca
           else "4site · Don't guess. Foresee. · hola@4site.mx")
    """lecturas: lista de Lectura. calculos: {indice_lectura: dict calculadora + entradas}."""
    s = _estilos()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=18 * mm, title="Reporte de ubicación 4site", author="4site")
    doc.pie_4site = pie    # en el documento y no en el módulo: dos clientes a la vez no mezclan su pie de página
    st = []
    if marca and marca.get("logo_ruta") and os.path.exists(marca["logo_ruta"]):
        st.append(Image(marca["logo_ruta"], width=55 * mm, height=55 * mm / 3, kind="proportional"))
    elif marca:
        st.append(Paragraph(_t(marca["nombre"]), s["h2"]))
    else:   # 4site solo como texto mientras llega el logo nuevo
        st.append(Paragraph("4site", s["h1"]))
    st.append(Spacer(1, 6))
    st.append(Paragraph("Reporte de ubicación", s["h1"]))
    l0 = lecturas[0]
    st.append(Paragraph(_t(f"{l0.giro_nombre} · {len(lecturas)} ubicación(es) · {l0.fecha}"), s["base"]))
    f0 = (fichas or {}).get(0) or {}
    if marca:
        quien = " · ".join(x for x in (f"Preparado por {f0['asesor']}" if f0.get("asesor") else "",
                                       f"para {f0['cliente']}" if f0.get("cliente") else "") if x)
        st.append(Paragraph(_t(f"{marca['nombre']}" + (f" · {quien}" if quien else "")
                               + " · Análisis con tecnología 4site"), s["peq"]))
    if es_muestra:
        st.append(Spacer(1, 4))
        st.append(Paragraph("<b>REPORTE DE MUESTRA.</b> Generado con datos reales de Google Maps para una "
                            "ubicación de ejemplo elegida por 4site; no corresponde a un cliente.", s["base"]))
    st.append(Spacer(1, 8))
    st.append(Paragraph(
        "Este reporte te ayuda a decidir si rentar un local y qué comprobar antes de firmar. Distinguimos "
        "tres tipos de información: <b>observado</b> (lo que registra Google Maps hoy), <b>estimado</b> "
        "(aproximaciones, como el tipo de calle) e <b>interpretación</b> (criterio de 4site: índice, ventajas "
        "y riesgos). No incluye pronóstico de ventas ni garantiza resultados.", s["base"]))

    if len(lecturas) > 1:
        st.append(Paragraph("Comparación rápida", s["h2"]))
        filas = [["", *[f"Local {i}" for i in range(1, len(lecturas) + 1)]]]
        filas.append(["Dirección", *[Paragraph(_t(l.ubicacion.direccion[:70]), s["peq"]) for l in lecturas]])
        filas.append(["Índice 4site", *[f"{l.indice} ({NIVEL_TXT[l.nivel]})" for l in lecturas]])
        for j, comp in enumerate(lecturas[0].componentes):
            filas.append([comp.nombre, *[f"{l.componentes[j].puntos}/{l.componentes[j].maximo}" for l in lecturas]])
        filas.append(["Competidores a 300 m*", *[str(sum(1 for c in l.competidores
                                                         if c.distancia_m <= 300 and c.resenas >= 1))
                                                 for l in lecturas]])
        filas.append(["Competidor más cercano", *[f"{l.competidores[0].distancia_m} m" if l.competidores else "—"
                                                  for l in lecturas]])
        filas.append(["Principal riesgo", *[Paragraph(_t(l.riesgos[0][:140]), s["peq"]) for l in lecturas]])
        ancho_col = (170 * mm - 40 * mm) / len(lecturas)
        st.append(_tabla(filas, [40 * mm] + [ancho_col] * len(lecturas)))
        mejor = max(lecturas, key=lambda l: l.indice)
        st.append(Paragraph("* Con al menos una reseña en Google Maps.", s["peq"]))
        st.append(Spacer(1, 4))
        indices = sorted((l.indice for l in lecturas), reverse=True)
        if indices[0] - indices[1] < 5:
            txt = "Con los datos observables, los locales tienen señales parecidas: la renta, el contrato y lo que veas en la visita deben decidir."
        else:
            txt = (f"Con los datos observables, el local {lecturas.index(mejor) + 1} tiene mejores señales. Antes de "
                   "decidir, compara también renta, condiciones del contrato y lo que veas en la visita.")
        st.append(Paragraph(_t(txt), s["base"]))

    for i, lec in enumerate(lecturas):
        st.append(PageBreak())
        calc = (calculos or {}).get(i)
        st += _bloque_ubicacion(lec, s, calc, i + 1 if len(lecturas) > 1 else None, (fichas or {}).get(i))

    st.append(PageBreak())
    st.append(Paragraph("Lista para tu visita", s["h2"]))
    st.append(Paragraph("Imprime esta página o tenla en el celular. Ve en dos horarios distintos.", s["peq"]))
    vistos = []
    for lec in lecturas:
        for r in lec.revisar:
            if r not in vistos:
                vistos.append(r)
    st += _lista(vistos, s, "[ ]")
    st.append(Paragraph("Preguntas para el dueño o la inmobiliaria", s["h2"]))
    st += _lista(lecturas[0].preguntas_arrendador, s, "[ ]")
    st.append(Paragraph("Tus siguientes pasos", s["h2"]))
    st += _lista(lecturas[0].siguientes_pasos, s, "->")

    st.append(Paragraph("Fuentes, fechas y límites", s["h2"]))
    filas = [["Dato", "Fuente", "Fecha", "Tipo"]] + [[Paragraph(_t(a), s["peq"]), Paragraph(_t(b), s["peq"]), c,
                                                      Paragraph(_t(d), s["peq"])] for a, b, c, d in l0.fuentes]
    st.append(_tabla(filas, [55 * mm, 60 * mm, 20 * mm, 35 * mm]))
    st.append(Spacer(1, 4))
    st += _lista(l0.limites, s)
    st.append(Spacer(1, 6))
    st.append(Paragraph(_t(f"Método: {VERSION_METODO}. Este reporte es una herramienta de apoyo y no sustituye "
                           "asesoría legal, fiscal ni la verificación en persona."), s["peq"]))
    doc.build(st, onFirstPage=_pie, onLaterPages=_pie)
    return buf.getvalue()
