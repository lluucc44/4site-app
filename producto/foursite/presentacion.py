"""Presentación descargable (PowerPoint, 16:9) con los mismos datos del reporte PDF.

Diseño limpio: fondo blanco, títulos grandes, una idea por diapositiva. Colores y tipografía
salen de foursite/marca.py (cámbialos ahí cuando llegue el manual de marca).
Etiquetas de origen en cada dato: OBSERVADO, ESTIMADO, INTERPRETACIÓN o TUS NÚMEROS.
"""
from __future__ import annotations

import math
import re
from io import BytesIO

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Inches, Pt

from .giros import ATRACTORES
from .marca import MARCA, logo_ruta
from . import mapas

COLOR_NIVEL = {"favorable": MARCA["verde"], "reservas": MARCA["ambar"], "desfavorable": MARCA["rojo"]}
TEXTO_NIVEL = {"favorable": "Favorable", "reservas": "Con reservas", "desfavorable": "Desfavorable"}
ETIQUETA = {"obs": ("OBSERVADO", MARCA["verde"]), "est": ("ESTIMADO", MARCA["ambar"]),
            "int": ("INTERPRETACIÓN", "#1F4FA3"), "tuyo": ("TUS NÚMEROS", "#6E6E73")}
FUENTE = "Helvetica Neue"   # en Windows cae en Arial; en Mac se ve como Apple
W, H = Inches(13.333), Inches(7.5)
M = Inches(0.7)             # margen


def _rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _limpio(t) -> str:
    return re.sub(r"\*\*|__|`", "", str(t or "")).strip()


def _texto(sl, x, y, w, h, texto, tam=16, color=None, negrita=False, alinear=PP_ALIGN.LEFT,
           ancla=MSO_ANCHOR.TOP, interlineado=1.15):
    caja = sl.shapes.add_textbox(x, y, w, h)
    tf = caja.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancla
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lineas = texto if isinstance(texto, list) else [texto]
    for i, ln in enumerate(lineas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = alinear
        p.line_spacing = interlineado
        r = p.add_run()
        r.text = _limpio(ln)
        r.font.size = Pt(tam)
        r.font.bold = negrita
        r.font.name = FUENTE
        r.font.color.rgb = _rgb(color or MARCA["texto"])
    return caja


def _caja(sl, x, y, w, h, fondo="#F5F5F7", forma=MSO_SHAPE.ROUNDED_RECTANGLE, radio=0.08, borde=None):
    s = sl.shapes.add_shape(forma, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(fondo)
    if borde:
        s.line.color.rgb = _rgb(borde)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radio
    return s


def _etiqueta(sl, x, y, tipo):
    txt, col = ETIQUETA[tipo]
    _texto(sl, x, y, Inches(3), Inches(.3), txt, 10, col, True)


def _diapo(prs, titulo=None, sobre=None, n=None):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    sl.background.fill.solid()
    sl.background.fill.fore_color.rgb = _rgb("#FFFFFF")
    if sobre:
        _texto(sl, M, Inches(.55), Inches(10), Inches(.35), sobre, 14, MARCA["acento"], True)
    if titulo:
        _texto(sl, M, Inches(.9), W - 2 * M, Inches(.9), titulo, 34, negrita=True, interlineado=1.0)
    # pie
    _texto(sl, M, H - Inches(.5), Inches(6), Inches(.3), f"{MARCA['nombre']} · {MARCA['lema']}", 10, MARCA["secundario"])
    if n:
        _texto(sl, W - M - Inches(1), H - Inches(.5), Inches(1), Inches(.3), str(n), 10, MARCA["secundario"],
               alinear=PP_ALIGN.RIGHT)
    return sl


def _lista(sl, x, y, w, h, items, tam=15, vineta="•", color_vineta=None):
    caja = sl.shapes.add_textbox(x, y, w, h)
    tf = caja.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(9)
        p.line_spacing = 1.12
        r1 = p.add_run()
        r1.text = f"{vineta}  "
        r1.font.size, r1.font.bold, r1.font.name = Pt(tam), True, FUENTE
        r1.font.color.rgb = _rgb(color_vineta or MARCA["acento"])
        r2 = p.add_run()
        r2.text = _limpio(it)
        r2.font.size, r2.font.name = Pt(tam), FUENTE
        r2.font.color.rgb = _rgb(MARCA["texto"])
    return caja


def _kpi(sl, x, y, w, valor, nombre, nota="", tipo=None, color=None):
    _caja(sl, x, y, w, Inches(1.55))
    _texto(sl, x + Inches(.25), y + Inches(.2), w - Inches(.5), Inches(.3), nombre, 12, MARCA["secundario"], True)
    _texto(sl, x + Inches(.25), y + Inches(.5), w - Inches(.5), Inches(.6), valor, 30, color, True)
    if nota:
        _texto(sl, x + Inches(.25), y + Inches(1.1), w - Inches(.5), Inches(.3), nota, 10, MARCA["secundario"])
    if tipo:
        txt, col = ETIQUETA[tipo]
        _texto(sl, x + w - Inches(1.75), y + Inches(.2), Inches(1.5), Inches(.3), txt, 9, col, True, PP_ALIGN.RIGHT)


def _barra(sl, x, y, w, frac, color, alto=Inches(.14)):
    _caja(sl, x, y, w, alto, "#EDEDF0", radio=.5)
    if frac > 0:
        _caja(sl, x, y, max(int(w * min(frac, 1)), int(alto)), alto, color, radio=.5)


def _tabla(sl, x, y, w, filas, anchos, tam=12):
    t = sl.shapes.add_table(len(filas), len(filas[0]), x, y, w, Inches(.38) * len(filas)).table
    tot = sum(anchos)
    for j, a in enumerate(anchos):
        t.columns[j].width = Emu(int(w * a / tot))
    for i, fila in enumerate(filas):
        for j, val in enumerate(fila):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = _rgb("#FFFFFF" if i else "#F5F5F7")
            c.margin_left = c.margin_right = Inches(.1)
            c.margin_top = c.margin_bottom = Inches(.04)
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = _limpio(val)
            r.font.size, r.font.name, r.font.bold = Pt(tam if i else tam - 1), FUENTE, i == 0
            r.font.color.rgb = _rgb(MARCA["secundario"] if i == 0 else MARCA["texto"])
    return t


# ══════════════════════════════════════════════════════════════════════════════
def _portada(prs, lecturas, marca):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    sl.background.fill.solid()
    sl.background.fill.fore_color.rgb = _rgb("#FFFFFF")
    l0 = lecturas[0]
    logo = (marca or {}).get("logo_ruta") or logo_ruta()
    if logo and not logo.lower().endswith(".svg"):
        sl.shapes.add_picture(logo, M, Inches(.7), height=Inches(.6))
    else:
        _texto(sl, M, Inches(.7), Inches(6), Inches(.6), (marca or {}).get("nombre") or MARCA["nombre"], 26,
               negrita=True)
    _texto(sl, M, Inches(2.4), Inches(11), Inches(.5), "Reporte de ubicación", 22, MARCA["acento"], True)
    _texto(sl, M, Inches(2.95), Inches(11.5), Inches(1.9),
           l0.giro_nombre if len(lecturas) > 1 else _limpio(l0.ubicacion.direccion), 46 if len(lecturas) > 1 else 38,
           negrita=True, interlineado=1.0)
    sub = (f"{len(lecturas)} ubicaciones comparadas · {l0.fecha}" if len(lecturas) > 1
           else f"{l0.giro_nombre} · {l0.fecha}")
    _texto(sl, M, Inches(5.0), Inches(11), Inches(.5), sub, 20, MARCA["secundario"])
    pie = (f"Preparado por {marca['nombre']} · con tecnología 4site" if marca
           else f"{MARCA['nombre']} · {MARCA['lema']}")
    _texto(sl, M, H - Inches(.8), Inches(11), Inches(.35), pie, 12, MARCA["secundario"])


def _comparacion(prs, lecturas, n):
    sl = _diapo(prs, "Comparación lado a lado", "Tus locales", n)
    filas = [["", *[f"Local {i}" for i in range(1, len(lecturas) + 1)]],
             ["Dirección", *[_limpio(l.ubicacion.direccion)[:60] for l in lecturas]],
             ["Índice 4site", *[f"{l.indice} · {TEXTO_NIVEL[l.nivel]}" for l in lecturas]]]
    for j, comp in enumerate(lecturas[0].componentes):
        filas.append([comp.nombre, *[f"{l.componentes[j].puntos} de {l.componentes[j].maximo}" for l in lecturas]])
    filas.append(["Competidores con reseñas a 300 m",
                  *[str(sum(1 for c in l.competidores if c.distancia_m <= 300 and c.resenas >= 1)) for l in lecturas]])
    _tabla(sl, M, Inches(2.0), W - 2 * M, filas, [2.2] + [3] * len(lecturas), 12)
    indices = sorted((l.indice for l in lecturas), reverse=True)
    mejor = max(lecturas, key=lambda l: l.indice)
    txt = ("Las señales son parecidas: la renta, el contrato y lo que veas en la visita deben decidir."
           if indices[0] - indices[1] < 5 else
           f"El local {lecturas.index(mejor) + 1} tiene mejores señales. Compara también renta, contrato y tu visita.")
    _texto(sl, M, H - Inches(1.25), W - 2 * M, Inches(.5), txt, 15, MARCA["secundario"])


def _veredicto(prs, lec, etiqueta, n):
    sl = _diapo(prs, None, etiqueta, n)
    col = COLOR_NIVEL[lec.nivel]
    _texto(sl, M, Inches(.95), Inches(11.8), Inches(.9), _limpio(lec.ubicacion.direccion), 26, negrita=True,
           interlineado=1.0)
    _texto(sl, M, Inches(1.75), Inches(11), Inches(.4), f"{lec.giro_nombre} · área de {lec.radio} m · {lec.fecha}",
           14, MARCA["secundario"])
    # índice grande
    _caja(sl, M, Inches(2.5), Inches(4.2), Inches(3.9))
    _texto(sl, M, Inches(2.75), Inches(4.2), Inches(.35), "ÍNDICE 4SITE", 12, MARCA["secundario"], True, PP_ALIGN.CENTER)
    _texto(sl, M, Inches(3.15), Inches(4.2), Inches(1.6), str(lec.indice), 96, col, True, PP_ALIGN.CENTER,
           interlineado=1.0)
    _texto(sl, M, Inches(4.75), Inches(4.2), Inches(.4), "de 100", 14, MARCA["secundario"], alinear=PP_ALIGN.CENTER)
    pill = _caja(sl, M + Inches(1.05), Inches(5.3), Inches(2.1), Inches(.5), col, radio=.5)
    pill.text_frame.text = TEXTO_NIVEL[lec.nivel]
    for p in pill.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size, r.font.bold, r.font.name = Pt(15), True, FUENTE
            r.font.color.rgb = _rgb("#FFFFFF")
    _etiqueta(sl, M + Inches(4.7), Inches(2.55), "int")
    _texto(sl, M + Inches(4.7), Inches(2.9), Inches(7.2), Inches(1.4), lec.titular, 28, negrita=True, interlineado=1.05)
    _texto(sl, M + Inches(4.7), Inches(4.35), Inches(7.2), Inches(2.0), lec.resumen, 16, MARCA["secundario"],
           interlineado=1.3)


def _favor_riesgos(prs, lec, n):
    sl = _diapo(prs, "Lo que juega a favor y lo que hay que revisar", "Interpretación", n)
    ancho = (W - 2 * M - Inches(.4)) / 2
    for i, (titulo, items, simbolo, col) in enumerate((
            ("A tu favor", lec.ventajas or ["Sin ventajas claras con los datos observables."], "+", MARCA["verde"]),
            ("Riesgos y dudas", lec.riesgos or ["Sin riesgos claros con los datos observables."], "!", MARCA["rojo"]))):
        x = M + i * (ancho + Inches(.4))
        _caja(sl, x, Inches(2.0), ancho, Inches(4.6))
        _texto(sl, x + Inches(.35), Inches(2.25), ancho - Inches(.7), Inches(.4), titulo, 20, col, True)
        _lista(sl, x + Inches(.35), Inches(2.85), ancho - Inches(.7), Inches(3.6), items[:5], 13, simbolo, col)


def _mapa(prs, lec, n):
    try:
        png = mapas.mapa_entorno(lec)
    except Exception:
        return _mapa_esquema(prs, lec, n)
    sl = _diapo(prs, "Lo que hay alrededor", f"Mapa de la zona · {lec.radio} m", n)
    ancho = Inches(7.7)
    sl.shapes.add_picture(BytesIO(png), M, Inches(1.95), width=ancho)
    x2 = M + ancho + Inches(.45)
    w2 = W - x2 - M
    _etiqueta(sl, x2, Inches(1.95), "obs")
    con = sum(1 for c in lec.competidores if c.resenas >= 1)
    filas = [(str(con), "competidores con reseñas"), (str(len(lec.competidores) - con), "registros sin reseñas"),
             (str(len(lec.atractores)), "lugares que atraen gente")]
    for i, (v, t) in enumerate(filas):
        y = Inches(2.35) + i * Inches(.5)
        _texto(sl, x2, y, Inches(.7), Inches(.4), v, 20, MARCA["acento"], True)
        _texto(sl, x2 + Inches(.75), y + Inches(.07), w2 - Inches(.75), Inches(.35), t, 14)
    conteo = {}
    for a in lec.atractores:
        conteo[a.categoria] = conteo.get(a.categoria, 0) + 1
    if conteo:
        _texto(sl, x2, Inches(4.0), w2, Inches(.35), "Lo que atrae gente", 15, negrita=True)
        top = sorted(conteo.items(), key=lambda kv: -kv[1])[:5]
        mx = max(v for _, v in top)
        for i, (k, v) in enumerate(top):
            y = Inches(4.45) + i * Inches(.38)
            _texto(sl, x2, y, Inches(2.2), Inches(.3), ATRACTORES.get(k, {}).get("nombre", k), 11)
            _barra(sl, x2 + Inches(2.25), y + Inches(.08), w2 - Inches(2.75), v / mx, "#0071E3")
            _texto(sl, W - M - Inches(.45), y, Inches(.45), Inches(.3), str(v), 11, negrita=True, alinear=PP_ALIGN.RIGHT)
    _texto(sl, x2, Inches(6.5), w2, Inches(.3), "Los números del mapa son los de la tabla de competencia.", 10,
           MARCA["secundario"])


def _mapa_esquema(prs, lec, n):
    sl = _diapo(prs, "Lo que hay alrededor", f"Mapa esquemático · {lec.radio} m", n)
    lado = Inches(4.9)
    cx, cy = M + lado / 2, Inches(2.0) + lado / 2
    escala = (lado / 2) / (lec.radio * 1.08)
    lat0, lng0 = lec.ubicacion.lat, lec.ubicacion.lng
    kx = 111_320 * math.cos(math.radians(lat0))

    def pos(lat, lng):
        return cx + int((lng - lng0) * kx * escala), cy - int((lat - lat0) * 110_574 * escala)

    _caja(sl, M, Inches(2.0), lado, lado, "#F5F5F7", radio=.04)
    r = int(lec.radio * escala)
    circ = sl.shapes.add_shape(MSO_SHAPE.OVAL, cx - r, cy - r, 2 * r, 2 * r)
    circ.fill.solid()
    circ.fill.fore_color.rgb = _rgb("#E8F1FC")
    circ.line.color.rgb = _rgb(MARCA["acento"])
    circ.line.width = Pt(1)
    circ.shadow.inherit = False

    def punto(lat, lng, color, d=Inches(.13)):
        x, y = pos(lat, lng)
        if abs(x - cx) > lado / 2 - d or abs(y - cy) > lado / 2 - d:
            return
        s = sl.shapes.add_shape(MSO_SHAPE.OVAL, x - d // 2, y - d // 2, d, d)
        s.fill.solid()
        s.fill.fore_color.rgb = _rgb(color)
        s.line.color.rgb = _rgb("#FFFFFF")
        s.line.width = Pt(.75)
        s.shadow.inherit = False

    for a in lec.atractores:
        punto(a.lat, a.lng, "#0071E3")
    for c in lec.competidores:
        punto(c.lat, c.lng, MARCA["rojo"] if c.resenas >= 1 else "#B0B0B8")
    yo = sl.shapes.add_shape(MSO_SHAPE.STAR_5_POINT, cx - Inches(.17), cy - Inches(.17), Inches(.34), Inches(.34))
    yo.fill.solid()
    yo.fill.fore_color.rgb = _rgb(MARCA["texto"])
    yo.line.fill.background()
    yo.shadow.inherit = False

    x2 = M + lado + Inches(.6)
    w2 = W - x2 - M
    _etiqueta(sl, x2, Inches(2.0), "obs")
    leyenda = [("★", MARCA["texto"], "Tu local"),
               ("●", MARCA["rojo"], f"Competencia con reseñas ({sum(1 for c in lec.competidores if c.resenas >= 1)})"),
               ("●", "#B0B0B8", f"Registros sin reseñas ({sum(1 for c in lec.competidores if c.resenas < 1)})"),
               ("●", "#0071E3", f"Lugares que atraen gente ({len(lec.atractores)})")]
    for i, (s, col, t) in enumerate(leyenda):
        y = Inches(2.4) + i * Inches(.45)
        _texto(sl, x2, y, Inches(.3), Inches(.35), s, 16, col, True)
        _texto(sl, x2 + Inches(.4), y + Inches(.02), w2, Inches(.35), t, 15)
    conteo = {}
    for a in lec.atractores:
        conteo[a.categoria] = conteo.get(a.categoria, 0) + 1
    if conteo:
        _texto(sl, x2, Inches(4.45), w2, Inches(.35), "Lo que atrae gente", 16, negrita=True)
        top = sorted(conteo.items(), key=lambda kv: -kv[1])[:5]
        mx = max(v for _, v in top)
        for i, (k, v) in enumerate(top):
            y = Inches(4.95) + i * Inches(.4)
            _texto(sl, x2, y, Inches(2.6), Inches(.3), ATRACTORES.get(k, {}).get("nombre", k), 13)
            _barra(sl, x2 + Inches(2.7), y + Inches(.08), w2 - Inches(3.3), v / mx, "#0071E3")
            _texto(sl, W - M - Inches(.5), y, Inches(.5), Inches(.3), str(v), 13, negrita=True, alinear=PP_ALIGN.RIGHT)


def _competencia(prs, lec, n):
    sl = _diapo(prs, f"Competencia directa · {len(lec.competidores)} encontrados", "Google Maps", n)
    act = [c for c in lec.competidores if c.resenas >= 1]
    cal = [c.calificacion for c in act if c.calificacion]
    y = Inches(2.0)
    w = (W - 2 * M - Inches(.6)) / 3
    _kpi(sl, M, y, w, str(sum(1 for c in act if c.distancia_m <= 300)), "Con reseñas a 300 m", "", "obs")
    _kpi(sl, M + w + Inches(.3), y, w, f"{lec.competidores[0].distancia_m} m" if lec.competidores else "—",
         "El más cercano", _limpio(lec.competidores[0].nombre)[:38] if lec.competidores else "", "obs")
    _kpi(sl, M + 2 * (w + Inches(.3)), y, w, f"{sum(cal) / len(cal):.1f} ★" if cal else "—", "Calificación promedio",
         f"{sum(c.resenas for c in act):,} reseñas en total", "obs")
    if lec.competidores:
        filas = [["#", "Negocio", "Distancia", "Calificación", "Reseñas"]]
        for i, c in enumerate(lec.competidores[:8], 1):
            filas.append([str(i), _limpio(c.nombre)[:55], f"{c.distancia_m} m",
                          f"{c.calificacion:.1f}" if c.calificacion else "—",
                          f"{c.resenas:,}" if c.resenas else "sin reseñas"])
        _tabla(sl, M, Inches(3.85), W - 2 * M, filas, [.5, 6, 1.4, 1.5, 1.5], 12)
    else:
        _texto(sl, M, Inches(4.0), W - 2 * M, Inches(.5),
               f"No encontramos negocios de tu giro en Google Maps a menos de {lec.radio} m.", 18)


def _poblacion(prs, lec, n):
    d = getattr(lec, "demografia", None)
    if d is None or d.vacio:
        return False
    sl = _diapo(prs, f"Quién vive alrededor · {d.radio_m} m", "INEGI · Censo 2020", n)
    w = (W - 2 * M - Inches(.9)) / 4
    y = Inches(2.0)
    _kpi(sl, M, y, w, f"{d.poblacion_2020:,}", "Personas", "Censo 2020", "obs")
    _kpi(sl, M + (w + Inches(.3)), y, w, f"{d.poblacion_2026:,}" if d.poblacion_2026 else "—", "Estimado 2026",
         "crecimiento del estado (CONAPO)", "est")
    _kpi(sl, M + 2 * (w + Inches(.3)), y, w, f"{d.hogares:,}", "Hogares", f"{d.densidad_km2:,} personas por km²", "obs")
    _kpi(sl, M + 3 * (w + Inches(.3)), y, w, d.nse["nivel"] if d.nse else "—", "Nivel socioeconómico",
         "regla AMAI, aproximado", "est")
    _texto(sl, M, Inches(3.9), Inches(5), Inches(.35), "Edades", 16, negrita=True)
    mx = max([v or 0 for v in d.edades.values()] + [1])
    for i, (k, v) in enumerate(list(d.edades.items())[:6]):
        yy = Inches(4.35) + i * Inches(.36)
        _texto(sl, M, yy, Inches(1.6), Inches(.3), k, 12)
        _barra(sl, M + Inches(1.7), yy + Inches(.08), Inches(3.4), (v or 0) / mx, MARCA["acento"])
        _texto(sl, M + Inches(5.2), yy, Inches(.7), Inches(.3), f"{v or 0}%", 12, negrita=True)
    from .inegi import filas_comparacion
    filas = [["Señal", "Zona", "Municipio"]]
    for nombre, z, m, _ in filas_comparacion(d)[:6]:
        fmt = (lambda v: "—" if v is None else (f"{v:.1f}" if "años" in nombre else f"{v:.0f}%"))
        filas.append([nombre, fmt(z), fmt(m)])
    _tabla(sl, M + Inches(6.3), Inches(3.9), W - 2 * M - Inches(6.3), filas, [3.2, 1, 1.2], 11)
    return True


def _indice(prs, lec, n):
    sl = _diapo(prs, "Cómo se calculó el Índice 4site", "Interpretación", n)
    paso = min(Inches(1.25), Inches(4.4) / max(len(lec.componentes[:6]), 1))
    for i, c in enumerate(lec.componentes[:6]):
        y = Inches(2.0) + i * paso
        _texto(sl, M, y, Inches(3.0), Inches(.35), c.nombre, 15, negrita=True)
        _barra(sl, M + Inches(3.1), y + Inches(.1), Inches(2.6), c.puntos / max(c.maximo, 1), MARCA["acento"])
        _texto(sl, M + Inches(5.85), y, Inches(1.1), Inches(.35), f"{c.puntos} de {c.maximo}", 14, negrita=True)
        _texto(sl, M + Inches(7.0), y, W - 2 * M - Inches(7.0), paso - Inches(.1), c.explicacion, 11,
               MARCA["secundario"])
    _texto(sl, M, H - Inches(1.1), W - 2 * M, Inches(.4),
           "70 o más: favorable · 50–69: con reservas · menos de 50: desfavorable. Ordena señales observables; "
           "no es pronóstico de ventas.", 12, MARCA["secundario"])


def _calculo(prs, calc, n):
    sl = _diapo(prs, "¿Cuánto necesitas vender para pagar el local?", "Tus números", n)
    pct = calc["renta_pct_ventas"]
    col = MARCA["verde"] if pct <= 10 else MARCA["ambar"] if pct <= 15 else MARCA["rojo"]
    w = (W - 2 * M - Inches(.6)) / 3
    _kpi(sl, M, Inches(2.0), w, f"{math.ceil(calc['clientes_dia']):,}", "Clientes al día", "para cubrir gastos", "tuyo")
    _kpi(sl, M + w + Inches(.3), Inches(2.0), w, f"${calc['ventas_mes']:,.0f}", "Ventas al mes", "", "tuyo")
    _kpi(sl, M + 2 * (w + Inches(.3)), Inches(2.0), w, f"{pct:.0f}%", "Renta / ventas", "referencia: 10–15%", "tuyo", col)
    _lista(sl, M, Inches(4.0), W - 2 * M, Inches(2.4), [
        f"Renta ${calc['renta']:,.0f} + otros gastos ${calc['otros']:,.0f} al mes.",
        f"Margen de {calc['margen']:.0f}% y gasto por cliente de ${calc['ticket']:,.0f}, {calc['dias']} días abiertos.",
        "Solo cubre gastos fijos, sin ganancia todavía. 4site hace la operación; no es un pronóstico."], 15)


def _visita(prs, lecturas, n):
    sl = _diapo(prs, "Antes de firmar", "Lista para tu visita", n)
    vistos = []
    for lec in lecturas:
        for r in lec.revisar:
            if r not in vistos:
                vistos.append(r)
    ancho = (W - 2 * M - Inches(.4)) / 2
    _caja(sl, M, Inches(2.0), ancho, Inches(4.6))
    _texto(sl, M + Inches(.35), Inches(2.25), ancho, Inches(.4), "Revisa en el lugar", 19, negrita=True)
    _lista(sl, M + Inches(.35), Inches(2.85), ancho - Inches(.7), Inches(3.6), vistos[:5], 12, "☐")
    x = M + ancho + Inches(.4)
    _caja(sl, x, Inches(2.0), ancho, Inches(4.6))
    _texto(sl, x + Inches(.35), Inches(2.25), ancho, Inches(.4), "Pregunta al dueño", 19, negrita=True)
    _lista(sl, x + Inches(.35), Inches(2.85), ancho - Inches(.7), Inches(3.6), lecturas[0].preguntas_arrendador[:5],
           12, "☐")


def _fuentes(prs, lec, n):
    sl = _diapo(prs, "Fuentes y límites", "Transparencia", n)
    filas = [["Dato", "Fuente", "Fecha", "Tipo"]] + [[a, b, c, d] for a, b, c, d in lec.fuentes[:8]]
    _tabla(sl, M, Inches(2.0), W - 2 * M, filas, [4, 4, 1.2, 1.6], 11)
    _texto(sl, M, H - Inches(1.6), W - 2 * M, Inches(1.0), " ".join(_limpio(x) for x in lec.limites[:3]), 11,
           MARCA["secundario"], interlineado=1.25)


def generar_pptx(lecturas: list, calculos: dict | None = None, marca: dict | None = None) -> bytes:
    """lecturas: lista de Lectura (vista al radio elegido). calculos: {indice: calculadora + entradas}."""
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    _portada(prs, lecturas, marca)
    n = 2
    if len(lecturas) > 1:
        _comparacion(prs, lecturas, n)
        n += 1
    for i, lec in enumerate(lecturas):
        etiqueta = f"Local {i + 1}" if len(lecturas) > 1 else "Resultado"
        for paso in (lambda: _veredicto(prs, lec, etiqueta, n), lambda: _favor_riesgos(prs, lec, n),
                     lambda: _mapa(prs, lec, n), lambda: _competencia(prs, lec, n), lambda: _poblacion(prs, lec, n),
                     lambda: _indice(prs, lec, n)):
            if paso() is not False:
                n += 1
        calc = (calculos or {}).get(i)
        if calc:
            _calculo(prs, calc, n)
            n += 1
    _visita(prs, lecturas, n)
    _fuentes(prs, lecturas[0], n + 1)
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()
