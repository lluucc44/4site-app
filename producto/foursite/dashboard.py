"""Tablero visual de resultados (estilo dashboard) para la app de Streamlit.

Todo sale de la Lectura: no hay tráfico, demografía por radio, pronóstico de ventas ni ROI inventados.
Cada cifra lleva su etiqueta: OBSERVADO (Google Maps hoy), ESTIMADO (regla o promedio municipal),
INTERPRETACIÓN (criterio de 4site).

Las piezas son HTML/SVG estático (st.markdown) para que se acomoden solas en celular. Solo el mapa
es un iframe con Leaflet (mapa base de Esri, sin clave ni costo).
"""
from __future__ import annotations

import html
import json
import math
import re

from .giros import ATRACTORES, GIROS

COLOR_NIVEL = {"favorable": "#1F9D57", "reservas": "#D98A1F", "desfavorable": "#E0524A"}
TEXTO_NIVEL = {"favorable": "Favorable", "reservas": "Con reservas", "desfavorable": "Desfavorable"}
RECOMENDACION = {
    "favorable": ("ADELANTE, CON VISITA", "Vale la pena seguir: comprueba en persona lo que el mapa no ve."),
    "reservas": ("PRECAUCIÓN", "Puede funcionar si resuelves los riesgos de abajo antes de firmar."),
    "desfavorable": ("BUSCA OTRA OPCIÓN", "Solo conviene si tienes una razón fuerte: renta muy baja o clientela propia."),
}


def e(t) -> str:
    return html.escape(str(t if t is not None else ""), quote=True)


def _md(t: str) -> str:
    """Quita ** de markdown y escapa."""
    return e(re.sub(r"\*\*(.+?)\*\*", r"\1", t or ""))


def _una_linea(h: str) -> str:
    # st.markdown convierte en código las líneas con sangría: todo el HTML va en una línea.
    return re.sub(r"\s*\n\s*", " ", h).strip()


def color_calif(r) -> str:
    if not r:
        return "#9AA5B1"
    return "#1F9D57" if r >= 4.3 else "#D98A1F" if r >= 3.8 else "#E0524A"


def tag(tipo: str) -> str:
    t = {"obs": ("OBSERVADO", "#1F9D57"), "est": ("ESTIMADO", "#B26A00"), "int": ("INTERPRETACIÓN", "#1F4FA3"),
         "tuyo": ("TUS NÚMEROS", "#6B4FBB")}[tipo]
    return f"<span class='db-tag' style='color:{t[1]};border-color:{t[1]}33;background:{t[1]}0F'>● {t[0]}</span>"


# ══════════════════════════════════════════════════════════════════════════════
# Estilos
# ══════════════════════════════════════════════════════════════════════════════
CSS = """<style>
.block-container{max-width:1380px !important;padding-top:1rem !important}
.db-card{background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:14px 16px;margin-bottom:12px;color:#13243B}
.db-h{font-size:.72rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#5C6B7A;margin:0 0 10px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.db-h small{font-weight:500;letter-spacing:0;text-transform:none;color:#8C99A8;font-size:.72rem}
.db-tag{display:inline-block;font-size:.62rem;font-weight:800;letter-spacing:.05em;border:1px solid;border-radius:99px;padding:1px 7px;white-space:nowrap}
.db-top{display:flex;align-items:center;gap:14px;flex-wrap:wrap;background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:12px 16px;margin-bottom:12px}
.db-logo{font-weight:900;font-size:1.25rem;color:#13243B;letter-spacing:-.02em}.db-logo b{color:#2A6FDB}
.db-addr{flex:1;min-width:220px}.db-addr .a{font-weight:800;font-size:1rem;color:#13243B}.db-addr .s{font-size:.8rem;color:#5C6B7A;margin-top:2px}
.db-pill{border-radius:99px;padding:6px 14px;font-weight:800;font-size:.78rem;color:#fff;white-space:nowrap}
.db-pill.soft{background:#EEF3FB;color:#2A6FDB}
.db-gauge{display:flex;align-items:center;gap:12px}
.db-gauge .nv{font-weight:800;font-size:1.05rem;line-height:1.2}
.db-gauge .gi{font-size:.78rem;color:#5C6B7A;margin-top:3px}
.db-bar{margin-top:10px}.db-bar .l{display:flex;justify-content:space-between;font-size:.8rem;margin-bottom:4px;gap:8px}
.db-bar .l b{white-space:nowrap}
.db-track{height:7px;background:#EDF1F6;border-radius:4px;overflow:hidden}.db-fill{height:100%;border-radius:4px}
.db-bar .x{font-size:.72rem;color:#8C99A8;margin-top:3px;line-height:1.35}
.db-kpis{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.db-kpi{border:1px solid #E3E8EF;border-radius:10px;padding:9px 10px;background:#FBFCFE;min-width:0}
.db-kpi .k{font-size:.64rem;color:#5C6B7A;font-weight:700;text-transform:uppercase;letter-spacing:.04em;line-height:1.25}
.db-kpi .v{font-size:1.2rem;font-weight:800;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.db-kpi .n{font-size:.68rem;color:#8C99A8;margin-top:2px;line-height:1.3}
.db-kpi .t{margin-top:5px}
.db-verdict{border-radius:14px;padding:15px 16px;color:#fff;margin-bottom:12px}
.db-verdict .k{font-size:.68rem;font-weight:800;letter-spacing:.08em;opacity:.85}
.db-verdict .v{font-size:1.35rem;font-weight:900;margin:3px 0 6px;line-height:1.15}
.db-verdict .t{font-size:.86rem;line-height:1.5}
.db-verdict .c{font-size:.74rem;margin-top:8px;opacity:.9}
.db-li{display:grid;grid-template-columns:18px 1fr;gap:6px;font-size:.84rem;line-height:1.45;margin-bottom:7px}
.db-li .i{font-weight:900}
.db-lock{font-size:.76rem;color:#2A6FDB;font-weight:700;background:#EEF3FB;border-radius:8px;padding:6px 9px;margin-top:4px}
.db-cp{display:grid;grid-template-columns:24px 1fr auto;gap:8px;align-items:center;padding:7px 2px;border-bottom:1px solid #F0F3F7}
.db-cp:last-child{border-bottom:0}
.db-num{width:22px;height:22px;border-radius:50%;color:#fff;font-weight:800;font-size:.68rem;display:flex;align-items:center;justify-content:center}
.db-cp .nm{font-weight:700;font-size:.83rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.db-cp .mt{font-size:.7rem;color:#8C99A8}
.db-cp .rt{font-weight:800;font-size:.9rem;text-align:right}
.db-hb{display:grid;grid-template-columns:118px 1fr 26px;gap:8px;align-items:center;font-size:.78rem;margin-bottom:7px}
.db-hb .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.db-hb b{text-align:right}
.db-chip{display:inline-block;font-size:.62rem;font-weight:700;border-radius:6px;padding:1px 6px;margin-left:4px}
.db-cols{display:flex;align-items:flex-end;gap:14px;height:120px;padding:0 6px;border-bottom:1px solid #E3E8EF}
.db-cols div.c{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.db-cols div.c b{font-size:1rem;margin-bottom:4px}
.db-cols div.c i{display:block;width:100%;max-width:60px;border-radius:6px 6px 0 0;min-height:3px}
.db-colx{display:flex;gap:14px;padding:5px 6px 0}.db-colx span{flex:1;text-align:center;font-size:.7rem;color:#5C6B7A;line-height:1.25}
.db-note{font-size:.74rem;color:#8C99A8;line-height:1.45;margin-top:8px}
.db-read{background:#F6F9FE;border-left:3px solid #2A6FDB;border-radius:0 10px 10px 0;padding:9px 12px;font-size:.84rem;line-height:1.5;color:#34465C;margin:0 0 12px}
.db-stack{display:flex;height:30px;border-radius:8px;overflow:hidden;margin:8px 0 6px}
.db-stack div{display:flex;align-items:center;justify-content:center;color:#fff;font-size:.72rem;font-weight:800;white-space:nowrap;overflow:hidden}
.db-leg{display:flex;gap:12px;flex-wrap:wrap;font-size:.72rem;color:#5C6B7A}.db-leg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px}
.db-big{font-size:1.9rem;font-weight:900;line-height:1.1}
.db-sec{font-size:.72rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#8A6420;margin:18px 0 6px}
.db-tbl{width:100%;border-collapse:collapse;font-size:.82rem}
.db-tbl th{text-align:left;font-size:.66rem;text-transform:uppercase;letter-spacing:.05em;color:#5C6B7A;padding:6px;border-bottom:1px solid #E3E8EF}
.db-tbl td{padding:8px 6px;border-bottom:1px solid #F0F3F7}
@media (max-width:640px){.db-hb{grid-template-columns:92px 1fr 22px}.db-big{font-size:1.5rem}}
</style>"""


# ══════════════════════════════════════════════════════════════════════════════
# Datos derivados
# ══════════════════════════════════════════════════════════════════════════════
def _r(lec) -> str:
    r = getattr(lec, "radio", 500)
    return "1 km" if r >= 1000 else f"{r} m"


def ordenados(lec):
    """Competidores con reseñas primero (por distancia) y después los registros sin reseñas.
    La misma numeración se usa en la lista, el mapa y la gráfica."""
    return sorted(lec.competidores, key=lambda c: (c.resenas < 1, c.distancia_m))


def _activos(lec):
    return [c for c in lec.competidores if c.resenas >= 1]


def resumen_numeros(lec) -> dict:
    act = _activos(lec)
    con_cal = [c for c in act if c.calificacion]
    return {
        "n150": sum(1 for c in act if c.distancia_m <= 150),
        "n300": sum(1 for c in act if c.distancia_m <= 300),
        "nR": len(act),   # la vista ya viene recortada al radio elegido
        "sin_resenas": len(lec.competidores) - len(act),
        "cercano": next((c for c in lec.competidores if c.resenas >= 5), lec.competidores[0] if lec.competidores else None),
        "prom": round(sum(c.calificacion for c in con_cal) / len(con_cal), 1) if con_cal else None,
        "resenas": sum(c.resenas for c in act),
        "fuertes": [c for c in act if (c.calificacion or 0) >= 4.5 and c.resenas >= 300],
    }


# ══════════════════════════════════════════════════════════════════════════════
# Piezas
# ══════════════════════════════════════════════════════════════════════════════
def encabezado(lec, etiqueta_plan: str) -> str:
    col = COLOR_NIVEL[lec.nivel]
    prec = {"exacta": "dirección exacta", "calle": "ubicada por calle", "aproximada": "ubicación aproximada"}.get(
        lec.ubicacion.precision, "")
    return _una_linea(f"""
<div class='db-top'>
  <div class='db-logo'>4site</div>
  <div class='db-addr'><div class='a'>{e(lec.ubicacion.direccion)}</div>
    <div class='s'>{e(lec.giro_nombre)} · negocio de {e(lec.modo)} · consulta del {e(lec.fecha)} · {e(prec)}</div></div>
  <span class='db-pill soft'>{e(etiqueta_plan)}</span>
  <span class='db-pill' style='background:{col}'>● {TEXTO_NIVEL[lec.nivel].upper()}</span>
</div>""")


def _arco(valor: int) -> str:
    s = max(0, min(100, valor))
    r, cx, cy = 50, 60, 60
    p = lambda a: (cx + r * math.cos(a), cy - r * math.sin(a))
    x0, y0 = p(math.pi)
    xe, ye = p(0)
    x1, y1 = p(math.pi * (1 - s / 100))
    col = "#1F9D57" if s >= 70 else "#D98A1F" if s >= 50 else "#E0524A"
    fondo = f"<path d='M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {xe:.1f} {ye:.1f}' stroke='#EDF1F6' stroke-width='12' fill='none' stroke-linecap='round'/>"
    frente = (f"<path d='M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}' stroke='{col}' stroke-width='12' "
              f"fill='none' stroke-linecap='round'/>") if s > 0 else ""
    # marcas de 50 y 70
    marcas = ""
    for m in (50, 70):
        a = math.pi * (1 - m / 100)
        xa, ya = cx + 42 * math.cos(a), cy - 42 * math.sin(a)
        xb, yb = cx + 58 * math.cos(a), cy - 58 * math.sin(a)
        marcas += f"<line x1='{xa:.1f}' y1='{ya:.1f}' x2='{xb:.1f}' y2='{yb:.1f}' stroke='#fff' stroke-width='2'/>"
    return (f"<svg viewBox='0 0 120 74' width='132' height='82' role='img' aria-label='Índice {s} de 100'>{fondo}{frente}"
            f"{marcas}<text x='60' y='58' text-anchor='middle' font-size='28' font-weight='800' fill='{col}' "
            f"font-family='sans-serif'>{s}</text><text x='60' y='72' text-anchor='middle' font-size='8' fill='#8C99A8' "
            f"font-family='sans-serif'>de 100</text></svg>")


def tarjeta_indice(lec) -> str:
    col = COLOR_NIVEL[lec.nivel]
    barras = ""
    for c in lec.componentes:
        pct = round(100 * c.puntos / c.maximo) if c.maximo else 0
        cc = "#1F9D57" if pct >= 70 else "#D98A1F" if pct >= 45 else "#E0524A"
        barras += (f"<div class='db-bar'><div class='l'><span>{e(c.nombre)}</span><b>{c.puntos} / {c.maximo}</b></div>"
                   f"<div class='db-track'><div class='db-fill' style='width:{pct}%;background:{cc}'></div></div>"
                   f"<div class='x'>{_md(c.explicacion)}</div></div>")
    return _una_linea(f"""
<div class='db-card'>
  <div class='db-h'>Índice 4site <small>70+ favorable · 50–69 con reservas</small></div>
  <div class='db-gauge'>{_arco(lec.indice)}
    <div><div class='nv' style='color:{col}'>{TEXTO_NIVEL[lec.nivel]}</div>
    <div class='gi'>{e(lec.giro_nombre)}</div><div style='margin-top:6px'>{tag('int')}</div></div></div>
  {barras}
  <div class='db-note'>Suma señales que sí se ven en un mapa. No es probabilidad de éxito ni pronóstico de ventas.</div>
</div>""")


def tarjeta_numeros(lec) -> str:
    r = resumen_numeros(lec)
    cm = lec.contexto_municipal
    calle = {"principal": "Vialidad principal", "avenida": "Avenida", "local": "Calle local",
             "desconocida": "Sin identificar"}[lec.calle_tipo]
    kpis = [
        ("De tu giro a 300 m", r["n300"], "con reseñas en Google Maps", "obs"),
        (f"De tu giro a {_r(lec)}", r["nR"], (f"+{r['sin_resenas']} sin reseñas, no cuentan" if r["sin_resenas"] else "con reseñas"), "obs"),
        ("El más cercano", f"{r['cercano'].distancia_m} m" if r["cercano"] else "—",
         r["cercano"].nombre if r["cercano"] else "sin competidores", "obs"),
        ("Calificación de tu competencia", f"{r['prom']} ★" if r["prom"] else "—", f"promedio a {_r(lec)}", "obs"),
        ("Reseñas de tu competencia", f"{r['resenas']:,}", "señal de cuánta gente ya compra este giro aquí", "obs"),
        ("Lugares que atraen gente", len(lec.atractores), f"escuelas, transporte, plazas… a {_r(lec)}", "obs"),
        ("Tipo de calle", calle, "por el nombre de la calle", "est"),
    ]
    pos = getattr(lec, "posicion", None)
    if pos is not None:
        kpis.append(("Posición en la cuadra", {"esquina": "Esquina", "cerca_esquina": "Cerca de esquina",
                                                "media_cuadra": "Media cuadra"}[pos.tipo],
                     (f"a {pos.distancia_m} m del cruce con " + (pos.calles_cruce[-1] if pos.calles_cruce else "otra calle"))
                     if pos.distancia_m < 999 else "sin cruces cerca", "est"))
    if cm and (lec.demografia is None or lec.demografia.vacio):
        kpis.append(("Nivel socioeconómico", cm["nse"], f"ingreso por hogar ${cm['ingreso_2020']:,} (2020) · "
                     f"{cm['alcance']}", "est"))
    cajas = "".join(f"<div class='db-kpi'><div class='k'>{e(k)}</div><div class='v'>{e(v)}</div>"
                    f"<div class='n'>{e(n)}</div><div class='t'>{tag(t)}</div></div>" for k, v, n, t in kpis)
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>Los números de tu zona <small>Google Maps, {e(lec.fecha)}</small></div>
<div class='db-kpis'>{cajas}</div>
<div class='db-note'>El nivel socioeconómico es el promedio del municipio, no de tu cuadra. No usamos datos de tráfico
ni de población por radio porque no podemos comprobarlos.</div></div>""")


def tarjeta_veredicto(lec) -> str:
    col = COLOR_NIVEL[lec.nivel]
    v, t = RECOMENDACION[lec.nivel]
    conf = "media"
    if lec.ubicacion.precision == "aproximada" or any("Cobertura limitada" in a for a in lec.avisos):
        conf = "baja: pocos datos o ubicación aproximada"
    elif lec.ubicacion.precision == "exacta" and len(lec.competidores) + len(lec.atractores) >= 12:
        conf = "media-alta para lo que se ve en el mapa"
    return _una_linea(f"""
<div class='db-verdict' style='background:linear-gradient(135deg,{col},{col}D9)'>
  <div class='k'>QUÉ SIGNIFICA PARA TI</div><div class='v'>{e(v)}</div>
  <div class='t'>{e(t)} {e(lec.resumen)}</div>
  <div class='c'>Confianza de los datos: {e(conf)}. Faltan renta, flujo real de gente y permisos.</div>
</div>""")


def tarjeta_lista(titulo: str, items: list, simbolo: str, color: str, ocultos: int = 0) -> str:
    li = "".join(f"<div class='db-li'><span class='i' style='color:{color}'>{simbolo}</span><span>{_md(x)}</span></div>"
                 for x in items)
    lock = f"<div class='db-lock'>🔒 {ocultos} más desde el paquete Básico</div>" if ocultos else ""
    return _una_linea(f"<div class='db-card'><div class='db-h'>{e(titulo)} {tag('int')}</div>{li}{lock}</div>")


def tarjeta_competencia(lec, visibles: int) -> str:
    cs = ordenados(lec)
    if not cs:
        cuerpo = "<div class='db-note'>No encontramos negocios de tu giro registrados en Google Maps a " + _r(lec) + ".</div>"
    else:
        cuerpo = ""
        for i, c in enumerate(cs[:visibles]):
            col = color_calif(c.calificacion)
            extra = " · <b style='color:#E0524A'>casi enfrente</b>" if c.distancia_m <= 150 else ""
            res = f"{c.resenas:,} reseñas" if c.resenas else "sin reseñas"
            cuerpo += (f"<div class='db-cp'><div class='db-num' style='background:{col}'>{i + 1}</div>"
                       f"<div style='min-width:0'><div class='nm'>{e(c.nombre)}</div><div class='mt'>{c.distancia_m} m · "
                       f"{res}{extra}</div></div><div class='rt' style='color:{col}'>"
                       f"{f'{c.calificacion:.1f}★' if c.calificacion else '—'}</div></div>")
        if len(cs) > visibles:
            cuerpo += f"<div class='db-lock'>🔒 {len(cs) - visibles} competidor(es) más desde el paquete Básico</div>"
    return _una_linea(f"<div class='db-card'><div class='db-h'>Tu competencia <small>{len(cs)} a {_r(lec)}</small></div>"
                      f"{cuerpo}<div class='db-note'>Verde: 4.3★ o más · Ámbar: 3.8–4.2 · Rojo: menos de 3.8 · "
                      f"Gris: sin calificación. {tag('obs')}</div></div>")


def grafica_distancias(lec) -> str:
    r = resumen_numeros(lec)
    bandas = [("Menos de 150 m", r["n150"], "#E0524A", "casi enfrente"),
              ("150 a 300 m", r["n300"] - r["n150"], "#D98A1F", "a 3–4 cuadras"),
              ] + ([(f"300 m a {_r(lec)}", r["nR"] - r["n300"], "#2A6FDB", "más allá de 4 cuadras")] if lec.radio > 300 else [])
    mx = max(1, max(b[1] for b in bandas))
    cols = "".join(f"<div class='c'><b style='color:{c}'>{n}</b><i style='height:{max(3, 85 * n / mx):.0f}%;background:{c}'></i></div>"
                   for _, n, c, _ in bandas)
    ejes = "".join(f"<span><b>{e(l)}</b><br>{e(s)}</span>" for l, _, _, s in bandas)
    radio = "300 m" if lec.modo != "destino" else "600 m"
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>¿Qué tan cerca está tu competencia? {tag('obs')}</div>
<div class='db-cols'>{cols}</div><div class='db-colx'>{ejes}</div>
<div class='db-note'>Para un negocio de {e(lec.modo)} lo que más pesa es lo que hay a {radio}.
Solo contamos negocios con reseñas.</div></div>""")


def grafica_atractores(lec) -> str:
    g = GIROS[lec.giro_key]
    filas = []
    for k, info in ATRACTORES.items():
        peso = g["atractores"].get(k, 0)
        filas.append((info["nombre"], lec.conteo_atractores.get(k, 0), peso))
    filas.sort(key=lambda f: (-f[2], -f[1]))
    mx = max(1, max(f[1] for f in filas))
    h = ""
    for nombre, n, peso in filas:
        if peso >= 6:
            chip, cc = ("ayuda mucho", "#1F9D57")
        elif peso >= 3:
            chip, cc = ("ayuda algo", "#D98A1F")
        else:
            chip, cc = ("poco relevante", "#9AA5B1")
        h += (f"<div class='db-hb'><span class='nm'>{e(nombre)}</span><div><div class='db-track' style='height:9px'>"
              f"<div class='db-fill' style='width:{100 * n / mx:.0f}%;background:{cc}'></div></div>"
              f"<span class='db-chip' style='background:{cc}1A;color:{cc}'>{chip}</span></div><b>{n}</b></div>")
    nota = "No pudimos consultar estos lugares." if not lec.atractores and any(
        "No pudimos consultar" in a for a in lec.avisos) else f"Para {e(g['nombre'].lower())}, según criterio de 4site."
    return _una_linea(f"<div class='db-card'><div class='db-h'>¿Qué atrae gente a {_r(lec)}? {tag('obs')}</div>{h}"
                      f"<div class='db-note'>{nota}</div></div>")


def grafica_fuerza(lec, visibles: int) -> str:
    """Calificación contra número de reseñas: quién es competidor fuerte."""
    act = [(i, c) for i, c in enumerate(ordenados(lec)) if c.resenas >= 1 and c.calificacion]
    if not act:
        return ""
    W, H, ml, mb = 320, 190, 34, 26
    mxr = max(c.resenas for _, c in act)
    lx = lambda v: ml + (W - ml - 10) * (math.log10(v + 1) / math.log10(max(mxr, 300) + 1))
    ly = lambda r: 10 + (H - mb - 10) * (1 - (max(3.0, min(5.0, r)) - 3.0) / 2.0)
    x300, y45 = lx(300), ly(4.5)
    svg = (f"<rect x='{x300:.0f}' y='10' width='{W - 10 - x300:.0f}' height='{y45 - 10:.0f}' fill='#E0524A' opacity='.07'/>"
           f"<text x='{W - 14}' y='22' text-anchor='end' font-size='9' fill='#E0524A' font-weight='700'>competidor fuerte</text>"
           f"<line x1='{ml}' y1='{H - mb}' x2='{W - 10}' y2='{H - mb}' stroke='#C9D3E0'/>"
           f"<line x1='{ml}' y1='10' x2='{ml}' y2='{H - mb}' stroke='#C9D3E0'/>")
    for r in (3.0, 3.5, 4.0, 4.5, 5.0):
        svg += f"<text x='{ml - 5}' y='{ly(r) + 3:.0f}' text-anchor='end' font-size='9' fill='#8C99A8'>{r:.1f}</text>"
    for v in (10, 100, 1000):
        if v <= max(mxr, 300) * 1.2:
            svg += f"<text x='{lx(v):.0f}' y='{H - mb + 13}' text-anchor='middle' font-size='9' fill='#8C99A8'>{v:,}</text>"
    for i, c in act:
        col = color_calif(c.calificacion)
        cx, cy = lx(c.resenas), ly(c.calificacion)
        etiqueta = str(i + 1) if i < visibles else "·"
        svg += (f"<circle cx='{cx:.0f}' cy='{cy:.0f}' r='8' fill='{col}' stroke='#fff' stroke-width='1.5'/>"
                f"<text x='{cx:.0f}' y='{cy + 3:.0f}' text-anchor='middle' font-size='8' font-weight='800' fill='#fff'>{etiqueta}</text>")
    svg += f"<text x='{(W + ml) / 2:.0f}' y='{H - 2}' text-anchor='middle' font-size='9' fill='#5C6B7A'>reseñas (más a la derecha = más clientes)</text>"
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>¿Quién es tu competidor fuerte? {tag('obs')}</div>
<svg viewBox='0 0 {W} {H}' width='100%' style='max-height:230px' font-family='sans-serif'>{svg}</svg>
<div class='db-note'>Arriba a la derecha están los negocios bien calificados y con muchas reseñas: los que más
clientes ya tienen. Abajo están los que dejan clientes insatisfechos que podrías ganar.</div></div>""")


def tarjeta_demografia(lec, completo: bool) -> str:
    """Quién vive a 500 m: suma de manzanas del Censo 2020 + estimado 2026 con CONAPO."""
    from .inegi import filas_comparacion
    d = lec.demografia
    if d is None:
        return ""
    if d.vacio:
        return _una_linea(f"<div class='db-card'><div class='db-h'>¿Quién vive alrededor? {tag('obs')}</div>"
                          f"<div class='db-note' style='margin-top:0'>{e(d.nota)} Fuente: INEGI, Censo 2020 por "
                          "manzana.</div></div>")
    p26 = (f"<div class='db-kpi'><div class='k'>Estimado 2026</div><div class='v'>{d.poblacion_2026:,}</div>"
           f"<div class='n'>{'+' if d.factor_conapo >= 1 else ''}{(d.factor_conapo - 1) * 100:.1f}% crecimiento del "
           f"estado (CONAPO)</div><div class='t'>{tag('est')}</div></div>") if d.poblacion_2026 else ""
    kpis = (f"<div class='db-kpis' style='grid-template-columns:repeat(auto-fit,minmax(130px,1fr))'>"
            f"<div class='db-kpi'><div class='k'>Personas a {d.radio_m} m</div><div class='v'>{d.poblacion_2020:,}</div>"
            f"<div class='n'>Censo 2020 · {d.manzanas} manzanas</div><div class='t'>{tag('obs')}</div></div>{p26}"
            f"<div class='db-kpi'><div class='k'>Hogares</div><div class='v'>{d.hogares:,}</div>"
            f"<div class='n'>{d.viviendas:,} viviendas habitadas</div><div class='t'>{tag('obs')}</div></div>"
            f"<div class='db-kpi'><div class='k'>Densidad</div><div class='v'>{d.densidad_km2:,}</div>"
            f"<div class='n'>personas por km²</div><div class='t'>{tag('obs')}</div></div></div>")
    nse_html = ""
    if d.nse:
        colores = {"C+ o superior": "#1F9D57", "C": "#2A6FDB", "C-": "#7FA9EE", "D+": "#D98A1F", "D": "#E0524A", "E": "#9A3B35"}
        barra = "".join(f"<div title='{n}: {v}%' style='width:{v}%;background:{colores.get(n, '#999')}'>"
                        f"{n if v >= 12 else ''}</div>" for n, v in d.nse["reparto"].items() if v > 0)
        leyenda = "".join(f"<span><i style='background:{colores.get(n)}'></i>{e(n)} {v:.0f}%</span>"
                          for n, v in d.nse["reparto"].items() if v > 0)
        detalle = (f"<div class='db-stack'>{barra}</div><div class='db-leg'>{leyenda}</div>" if completo else
                   "<div class='db-lock'>🔒 Desde el paquete Básico: qué parte de los hogares está en cada nivel.</div>")
        nse_html = (f"<div style='margin-top:12px;border-top:1px dashed #E3E8EF;padding-top:10px'>"
                    f"<div class='db-note' style='margin:0 0 4px;font-weight:700;color:#5C6B7A'>NIVEL SOCIOECONÓMICO "
                    f"ESTIMADO {tag('est')}</div><div style='display:flex;align-items:baseline;gap:10px'>"
                    f"<span class='db-big' style='color:#2A6FDB'>{e(d.nse['nivel'])}</span><span class='db-note' "
                    f"style='margin:0'>nivel que más se repite en {d.nse['hogares']:,} hogares</span></div>{detalle}"
                    f"<div class='db-note'>Calculado por 4site con la regla AMAI aplicada a los promedios de cada manzana "
                    f"del Censo 2020 (escolaridad, internet, auto, sanitario, dormitorios y personas que trabajan). No es "
                    f"el NSE oficial de AMAI. El censo no publica 2 o más baños ni 2 o más autos por manzana, así que no "
                    f"distinguimos A/B de C+ y en zonas de ingreso alto el resultado puede quedar corto.</div></div>")
    if not completo:
        return _una_linea(f"""
<div class='db-card'><div class='db-h'>¿Quién vive alrededor? <small>INEGI, Censo 2020 por manzana</small></div>{kpis}{nse_html}
<div class='db-lock'>🔒 Desde el paquete Básico: edades de la gente que vive cerca y señales de poder de compra
(internet, auto, computadora, escolaridad), comparadas con el promedio de tu municipio.</div></div>""")
    mx = max([v for v in d.edades.values() if v] or [1])
    edades = "".join(f"<div class='db-hb' style='grid-template-columns:70px 1fr 44px'><span>{e(k)}</span>"
                     f"<div class='db-track' style='height:10px'><div class='db-fill' style='width:{100 * (v or 0) / mx:.0f}%;"
                     f"background:#2A6FDB'></div></div><b>{v or 0}%</b></div>" for k, v in d.edades.items())
    comp = ""
    for nombre, zona, mun, que in filas_comparacion(d):
        es_pct = "años" not in nombre
        mxv = 100 if es_pct else 16
        dif = (zona - mun) if mun is not None else None
        col = "#1F9D57" if dif is not None and dif > (3 if es_pct else .5) else \
              "#E0524A" if dif is not None and dif < -(3 if es_pct else .5) else "#2A6FDB"
        fmt = (lambda v: f"{v:.0f}%") if es_pct else (lambda v: f"{v:.1f}")
        marca = (f"<i style='position:absolute;left:{min(100, 100 * mun / mxv):.0f}%;top:-3px;width:2px;height:15px;"
                 f"background:#13243B'></i>") if mun is not None else ""
        comp += (f"<div style='margin-bottom:9px'><div class='db-bar' style='margin:0'><div class='l'><span>{e(nombre)}"
                 f"</span><b style='color:{col}'>{fmt(zona)}<span style='color:#8C99A8;font-weight:500'>"
                 f"{' · municipio ' + fmt(mun) if mun is not None else ''}</span></b></div>"
                 f"<div class='db-track' style='position:relative;overflow:visible;height:9px'><div class='db-fill' "
                 f"style='width:{min(100, 100 * zona / mxv):.0f}%;background:{col}'></div>{marca}</div>"
                 f"<div class='x'>{e(que)}</div></div></div>")
    nota = (f"La línea oscura es el promedio del municipio de {e(d.municipio_nombre)}. "
            if d.municipio_nombre else "") + e(d.nota)
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>¿Quién vive alrededor? <small>INEGI, Censo 2020 por manzana</small></div>{kpis}
<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;margin-top:12px'>
<div><div class='db-note' style='margin:0 0 6px;font-weight:700;color:#5C6B7A'>EDADES {tag('obs')}</div>{edades}
<div class='db-note'>{f'{d.mujeres_pct:.0f}% mujeres. ' if d.mujeres_pct else ''}Útil para saber si tu cliente vive aquí
(familias con niños, jóvenes, adultos mayores).</div></div>
<div><div class='db-note' style='margin:0 0 6px;font-weight:700;color:#5C6B7A'>SEÑALES DE PODER DE COMPRA {tag('obs')}</div>{comp}</div>
</div>{nse_html}
<div class='db-note'>Sumamos las manzanas urbanas cuyo centro está a menos de {d.radio_m} m. El estimado 2026 aplica el
crecimiento del estado según CONAPO; no hay proyección oficial por colonia. {nota}</div></div>""")


def lectura_mapa(lec) -> str:
    r = resumen_numeros(lec)
    if not r["nR"]:
        t = ("No encontramos negocios de tu giro con reseñas a " + _r(lec) + ". Puede ser una oportunidad o falta de demanda: "
             "pregunta a vecinos a dónde van hoy por este servicio.")
    else:
        t = f"{r['nR']} negocio(s) de tu giro a {_r(lec)}"
        t += f"; {r['n150']} casi enfrente (menos de 150 m). " if r["n150"] else "; ninguno casi enfrente. "
        if r["fuertes"]:
            f = max(r["fuertes"], key=lambda c: c.resenas)
            t += f"El más fuerte es {f.nombre} ({f.calificacion}★, {f.resenas:,} reseñas, a {f.distancia_m} m)."
        else:
            t += "Ninguno tiene a la vez calificación muy alta y muchas reseñas: nadie domina la zona."
    return f"<div class='db-read'>💬 {e(t)}</div>"


def tarjeta_calculo(calc: dict, renta: float, otros: float, margen: float) -> str:
    ventas = calc["ventas_mes"] or 1
    costo = ventas - (renta + otros)
    partes = [("Costo de producto", costo, "#93A0AF"), ("Renta", renta, "#2A6FDB"), ("Otros gastos fijos", otros, "#13243B")]
    barra = "".join(f"<div style='width:{max(0, 100 * v / ventas):.1f}%;background:{c}'>"
                    f"{'$' + format(round(v), ',') if v / ventas > .14 else ''}</div>" for _, v, c in partes)
    leyenda = "".join(f"<span><i style='background:{c}'></i>{e(n)}</span>" for n, _, c in partes)
    pct = calc["renta_pct_ventas"]
    col = "#1F9D57" if pct <= 10 else "#D98A1F" if pct <= 15 else "#E0524A"
    juicio = ("cómoda" if pct <= 10 else "aceptable, sin mucho margen" if pct <= 15 else "pesada para tus números")
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>Lo mínimo que tienes que vender {tag('tuyo')}</div>
<div class='db-kpis' style='grid-template-columns:repeat(3,1fr)'>
 <div class='db-kpi'><div class='k'>Ventas al mes</div><div class='v'>${calc['ventas_mes']:,}</div><div class='n'>para no perder</div></div>
 <div class='db-kpi'><div class='k'>Clientes al día</div><div class='v'>{calc['clientes_dia']}</div><div class='n'>{calc['clientes_mes']:,} al mes</div></div>
 <div class='db-kpi'><div class='k'>La renta es</div><div class='v' style='color:{col}'>{pct}%</div><div class='n'>de esas ventas: {juicio}</div></div>
</div>
<div class='db-note' style='margin-top:10px'>Así se reparte cada peso que necesitas vender:</div>
<div class='db-stack'>{barra}</div><div class='db-leg'>{leyenda}</div>
<div class='db-note'>Regla práctica común: que la renta no pase de 10–15% de tus ventas. Es una referencia general,
no una ley. Solo hacemos la cuenta con tus números: no es un pronóstico.</div></div>""")


def tarjeta_renta_maxima(renta_max: float, ventas: float, renta: float) -> str:
    ok = renta_max >= renta
    col = "#1F9D57" if ok else "#E0524A"
    txt = ("La renta que te piden cabe en ese escenario." if ok else
           "Con esos clientes, la renta que te piden no alcanza a cubrirse.")
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>¿Cuánta renta aguanta tu negocio? {tag('tuyo')}</div>
<div class='db-big' style='color:{col}'>{'$' + format(round(max(0, renta_max)), ',') if renta_max > 0 else '$0'}</div>
<div class='db-note' style='margin-top:2px'>renta máxima al mes sin perder, si vendes ${round(ventas):,} al mes.</div>
<div class='db-li' style='margin-top:8px'><span class='i' style='color:{col}'>{'✓' if ok else '!'}</span><span>{e(txt)}</span></div>
</div>""")


def tarjeta_trafico_necesario(clientes_dia: float, horas: int, uno_de: int) -> str:
    por_hora = clientes_dia / max(1, horas)
    en_30 = por_hora / 2 * uno_de
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>Qué contar en tu visita {tag('tuyo')}</div>
<div class='db-big'>{round(en_30):,} personas</div>
<div class='db-note' style='margin-top:2px'>deberían pasar frente al local cada 30 minutos (≈{por_hora:.1f} clientes por hora,
si entra 1 de cada {uno_de}).</div>
<div class='db-note'>Cuéntalas con el celular en tu horario fuerte. Si pasan muchas menos, dependerás de que te busquen
a propósito. "1 de cada {uno_de}" es un supuesto tuyo, no un dato medido.</div></div>""")


def tabla_comparacion(lecturas: list) -> str:
    filas = ""
    for i, l in enumerate(lecturas):
        r = resumen_numeros(l)
        col = COLOR_NIVEL[l.nivel]
        filas += (f"<tr><td><b>{i + 1}</b></td><td>{e(l.ubicacion.direccion)}</td>"
                  f"<td><b style='color:{col}'>{l.indice}</b> <span style='color:{col}'>{TEXTO_NIVEL[l.nivel]}</span></td>"
                  f"<td>{r['n300']}</td><td>{r['nR']} <small style='color:#8C99A8'>({_r(l)})</small></td><td>{len(l.atractores)}</td>"
                  f"<td>{e({'principal': 'Principal', 'avenida': 'Avenida', 'local': 'Local', 'desconocida': '—'}[l.calle_tipo])}</td>"
                  f"<td>{f'{(l.demografia.poblacion_2026 or l.demografia.poblacion_2020):,}' if l.demografia and not l.demografia.vacio else '—'}</td></tr>")
    return _una_linea(f"""
<div class='db-card'><div class='db-h'>Tus locales lado a lado <small>mismo giro, mismo método</small></div>
<div style='overflow-x:auto'><table class='db-tbl'><tr><th>#</th><th>Dirección</th><th>Índice</th><th>Giro a 300 m</th>
<th>Giro en el área</th><th>Atractores</th><th>Calle</th><th>Personas en el área (2026 est.)</th></tr>{filas}</table></div></div>""")


# ══════════════════════════════════════════════════════════════════════════════
# Mapa interactivo (iframe)
# ══════════════════════════════════════════════════════════════════════════════
_MAPA = r"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" integrity="sha384-c6Rcwz4e4CITMbu/NBmnNS8yN2sC3cUElMEMfP3vqqKFp7GOYaaBBCqmaWBjmkjb" crossorigin="anonymous">
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO" crossorigin="anonymous"></script>
<style>
*{box-sizing:border-box;margin:0;padding:0}html,body{height:100%;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#13243B}
#wrap{position:relative;height:100%;border:1px solid #E3E8EF;border-radius:14px;overflow:hidden;background:#E9EEF4}
#map{position:absolute;inset:0}
.layers{position:absolute;top:10px;left:10px;right:10px;z-index:500;display:flex;flex-wrap:wrap;gap:6px}
.lyr{border:1px solid #E3E8EF;background:rgba(255,255,255,.97);border-radius:99px;padding:6px 11px;font:600 12px system-ui,sans-serif;cursor:pointer;display:flex;align-items:center;gap:6px;color:#13243B;box-shadow:0 1px 4px rgba(19,36,59,.1)}
.lyr i{width:9px;height:9px;border-radius:50%;background:#C4CDD8}.lyr.on{border-color:#2A6FDB;color:#2A6FDB}
.legend{position:absolute;bottom:10px;left:10px;z-index:500;background:rgba(255,255,255,.97);border:1px solid #E3E8EF;border-radius:10px;padding:8px 10px;font-size:11px;line-height:1.7}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.site{width:24px;height:24px;border-radius:50%;background:#13243B;border:3px solid #fff;box-shadow:0 0 0 3px #2A6FDB,0 3px 10px rgba(0,0,0,.3);color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center}
.pin{width:22px;height:22px;border-radius:50%;color:#fff;font-weight:800;font-size:10px;display:flex;align-items:center;justify-content:center;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.35)}
.leaflet-popup-content{font-size:12px;margin:10px 12px;line-height:1.45}
</style></head><body><div id="wrap"><div id="map"></div><div class="layers" id="layers"></div><div class="legend" id="legend"></div></div>
<script>
const D=__DATA__;
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const col=r=>!r?'#9AA5B1':r>=4.3?'#1F9D57':r>=3.8?'#D98A1F':'#E0524A';
const map=L.map('map',{zoomControl:false,zoomSnap:0.25}).setView([D.lat,D.lng],16);
L.control.zoom({position:'bottomright'}).addTo(map);L.control.scale({position:'bottomright',imperial:false}).addTo(map);
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,maxNativeZoom:16,attribution:'Tiles © Esri — Esri, HERE, Garmin, © OpenStreetMap'}).addTo(map);
const pn=map.createPane('ref');pn.style.zIndex=450;pn.style.pointerEvents='none';
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,maxNativeZoom:16,pane:'ref'}).addTo(map);
L.marker([D.lat,D.lng],{icon:L.divIcon({className:'',html:'<div class="site">★</div>',iconSize:[24,24],iconAnchor:[12,12]}),zIndexOffset:1000})
 .bindPopup('<b>Tu local</b><br>'+esc(D.dir)).addTo(map);
const G={
 area:L.layerGroup([L.circle([D.lat,D.lng],{radius:300,color:'#2A6FDB',weight:1.5,dashArray:'5 5',fillOpacity:.04}).bindTooltip('300 m: unas 4 cuadras'),
                    L.circle([D.lat,D.lng],{radius:D.radio,color:'#13243B',weight:1.5,dashArray:'2 6',fill:false}).bindTooltip('Área de estudio: '+D.radio+' m')]),
 cerca:L.layerGroup([L.circle([D.lat,D.lng],{radius:150,color:'#E0524A',weight:2,dashArray:'4 4',fillColor:'#E0524A',fillOpacity:.08}).bindTooltip('Menos de 150 m: casi enfrente')]),
 iso:L.layerGroup([[1200,'#E0524A',15],[800,'#D98A1F',10],[400,'#1F9D57',5]].map(([r,c,m])=>L.circle([D.lat,D.lng],{radius:r,color:c,weight:1.5,fillColor:c,fillOpacity:.06}).bindTooltip('Llegas en unos '+m+' min caminando (aprox.)'))),
 comp:L.layerGroup(), atr:L.layerGroup()};
D.comp.forEach((c,i)=>{const visible=i<D.visibles;
 L.marker([c.lat,c.lng],{icon:L.divIcon({className:'',html:`<div class="pin" style="background:${col(c.r)}">${visible?i+1:''}</div>`,iconSize:[22,22],iconAnchor:[11,11]})})
 .bindPopup(visible?`<b>${esc(c.n)}</b><br>${c.r?c.r+' ★':'Sin calificación'} · ${c.rv?c.rv.toLocaleString('es-MX')+' reseñas':'sin reseñas'}<br>A ${c.d} m de tu local`:`Competidor a ${c.d} m<br><b>🔒 Nombre y datos en el paquete Básico</b>`).addTo(G.comp);});
D.atr.forEach(a=>L.circleMarker([a.lat,a.lng],{radius:5,color:'#fff',weight:1.5,fillColor:'#7C5CD6',fillOpacity:.95})
 .bindTooltip(`${esc(a.n)}<br><span style="color:#5C6B7A">${esc(a.c)} · ${a.d} m</span>`).addTo(G.atr));
const LAY=[{k:'area',l:'Área analizada',on:true},{k:'comp',l:'Competencia ('+D.comp.length+')',on:true},{k:'atr',l:'Lo que atrae gente ('+D.atr.length+')',on:true},{k:'iso',l:'Tiempo a pie 5·10·15 min',on:false},{k:'cerca',l:'Demasiado cerca',on:false}];
function sync(){LAY.forEach(x=>x.on?G[x.k].addTo(map):map.removeLayer(G[x.k]));}
function draw(){document.getElementById('layers').innerHTML=LAY.map(x=>`<button class="lyr ${x.on?'on':''}" data-k="${x.k}"><i style="${x.on?'background:#2A6FDB':''}"></i>${x.l}</button>`).join('');
 document.querySelectorAll('.lyr').forEach(b=>b.onclick=()=>{const x=LAY.find(y=>y.k===b.dataset.k);x.on=!x.on;sync();draw();
  if(x.k==='iso'){x.on?map.setView([D.lat,D.lng],document.getElementById('map').clientWidth<480?13.75:14.25):fit();}});}
draw();sync();
document.getElementById('legend').innerHTML='<div><i style="background:#13243B;box-shadow:0 0 0 2px #2A6FDB"></i>Tu local</div><div><i style="background:#1F9D57"></i>Competidor bien calificado</div><div><i style="background:#D98A1F"></i>Calificación regular</div><div><i style="background:#E0524A"></i>Mal calificado</div><div><i style="background:#9AA5B1"></i>Sin calificación</div><div><i style="background:#7C5CD6"></i>Escuela, transporte, plaza…</div>';
const Z={300:16.75,500:16,800:15.35,1000:15}[D.radio]||16;const fit=()=>map.setView([D.lat,D.lng],document.getElementById('map').clientWidth<480?Z-.5:Z);fit();[200,600,1200].forEach(ms=>setTimeout(()=>{map.invalidateSize();fit();},ms));
</script></body></html>"""


def mapa_html(lec, visibles: int) -> str:
    data = {
        "lat": lec.ubicacion.lat, "lng": lec.ubicacion.lng, "dir": lec.ubicacion.direccion, "visibles": visibles,
        "radio": lec.radio,
        # Los que están cerrados van sin nombre ni reseñas: lo que llega al navegador se puede leer
        "comp": [{"n": c.nombre if i < visibles else "", "lat": c.lat, "lng": c.lng, "d": c.distancia_m,
                  "r": c.calificacion, "rv": c.resenas if i < visibles else 0} for i, c in enumerate(ordenados(lec))],
        "atr": [{"n": a.nombre, "lat": a.lat, "lng": a.lng, "d": a.distancia_m,
                 "c": ATRACTORES.get(a.categoria, {}).get("nombre", "")} for a in lec.atractores],
    }
    return _MAPA.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
