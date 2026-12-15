"""Tablero principal en ventanas.

Cada ventana muestra solo el dato clave y una frase. Al dar clic se abre su interpretación completa
(qué significa para ti, el detalle y las gráficas). Lo usan la app (con st.dialog) y la página de
ejemplo (con una ventana emergente en JavaScript), así que el contenido sale de un solo lugar.
"""
from __future__ import annotations

import json

from . import dashboard as db
from .giros import ATRACTORES, GIROS

e = db.e

CSS = """<style>
.tb-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:12px}
.tb-map{grid-column:span 2;grid-row:span 2;background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:8px;display:flex;flex-direction:column;min-height:400px}
.tb-map .mapa,.tb-map iframe,.tb-map svg{flex:1;width:100%;border:0;border-radius:10px;min-height:340px}
.tb-tile{background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:14px 16px;cursor:pointer;text-align:left;font:inherit;color:#13243B;display:flex;flex-direction:column;gap:3px;min-height:150px;position:relative;transition:border-color .15s,box-shadow .15s;width:100%;box-sizing:border-box}
.tb-tile:hover,.tb-tile:focus-visible{border-color:#2A6FDB;box-shadow:0 4px 14px rgba(42,111,219,.12);outline:none}
.tb-tile::before{content:'';position:absolute;left:0;top:14px;bottom:14px;width:4px;border-radius:0 4px 4px 0;background:var(--c,#2A6FDB)}
.tb-t{font-size:.7rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#5C6B7A;display:flex;justify-content:space-between;gap:6px;align-items:center}
.tb-big{font-size:1.55rem;font-weight:900;line-height:1.15;color:var(--c,#13243B);margin-top:4px}
.tb-sub{font-size:.84rem;color:#34465C;line-height:1.4}
.tb-more{margin-top:auto;padding-top:8px;font-size:.78rem;color:#2A6FDB;font-weight:700}
.tb-maphead{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:4px 6px 8px;flex-wrap:wrap}
.tb-maphead b{font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;color:#5C6B7A}
.tb-link{background:none;border:0;color:#2A6FDB;font:700 .78rem system-ui,sans-serif;cursor:pointer;padding:0}
.tb-int{background:#F6F9FE;border-left:4px solid #2A6FDB;border-radius:0 12px 12px 0;padding:12px 14px;margin:0 0 14px;font-size:.92rem;line-height:1.55;color:#22344A}
.tb-int b{color:#13243B}
.tb-int ul{margin:6px 0 0 18px;padding:0}.tb-int li{margin-bottom:4px}
.tb-modal{position:fixed;inset:0;background:rgba(19,36,59,.45);z-index:9999;display:flex;align-items:flex-start;justify-content:center;padding:4vh 12px;overflow-y:auto}
.tb-modal[hidden]{display:none}
.tb-panel{background:#F3F5F9;border-radius:16px;max-width:880px;width:100%;padding:18px;box-shadow:0 20px 60px rgba(0,0,0,.25)}
.tb-panel h2{margin:0 0 12px;font-size:1.2rem;color:#13243B;display:flex;justify-content:space-between;align-items:center;gap:10px}
.tb-x{border:1px solid #C9D3E0;background:#fff;border-radius:99px;padding:6px 14px;font-weight:700;cursor:pointer;color:#13243B}
.tb-calc{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.tb-calc label{font-size:.8rem;color:#5C6B7A;font-weight:700;display:block}
.tb-calc input{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:9px;border:1px solid #D5DCE6;background:#fff;font:700 1.05rem system-ui,sans-serif;color:#13243B;margin-top:4px}
.tb-res{background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:16px;margin-top:12px}
.tb-res .n{font-size:2.3rem;font-weight:900;line-height:1.05}
@media (max-width:1100px){.tb-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.tb-grid{grid-template-columns:1fr}.tb-map{grid-column:auto;grid-row:auto;min-height:360px}.tb-calc{grid-template-columns:1fr}}
</style>"""


# ══════════════════════════════════════════════════════════════════════════════
# Interpretaciones (texto que se lee al abrir cada ventana)
# ══════════════════════════════════════════════════════════════════════════════
def _comp(lec, nombre):
    return next((c for c in lec.componentes if c.nombre.startswith(nombre)), None)


def _color_pct(c) -> str:
    if not c or not c.maximo:
        return "#2A6FDB"
    p = c.puntos / c.maximo
    return "#1F9D57" if p >= .7 else "#D98A1F" if p >= .45 else "#E0524A"


def _int(parrafos: list, lista: list | None = None, titulo_lista: str = "Qué hacer") -> str:
    h = "".join(f"<p style='margin:0 0 8px'>{p}</p>" for p in parrafos if p)
    if lista:
        h += f"<b>{e(titulo_lista)}:</b><ul>" + "".join(f"<li>{x}</li>" for x in lista) + "</ul>"
    return f"<div class='tb-int'>{h}</div>"


def interp_diagnostico(lec) -> str:
    v, t = db.RECOMENDACION[lec.nivel]
    return _int([f"<b>{e(v.capitalize())}.</b> {e(t)}", db._md(lec.resumen),
                 "El Índice 4site suma tres señales que sí se ven en un mapa: tu competencia, lo que atrae gente y el "
                 "tipo de calle. No es probabilidad de éxito ni pronóstico de ventas: te dice si vale la pena seguir "
                 "revisando este local."],
                ["Lee <b>En tu contra</b>: cada punto es algo que debes comprobar en persona.",
                 "Si el resultado es de precaución, compara con otro local antes de decidir."])


def interp_competencia(lec) -> str:
    r = db.resumen_numeros(lec)
    R = db._r(lec)
    p = []
    if not r["nR"]:
        p.append(f"No encontramos negocios de tu giro con reseñas a {R}. Puede ser una oportunidad o una señal de que "
                 "aquí no se busca este servicio.")
    else:
        p.append(f"Hay <b>{r['nR']}</b> negocio(s) de tu giro a {R}; <b>{r['n300']}</b> a menos de 300 m y "
                 f"<b>{r['n150']}</b> casi enfrente (menos de 150 m).")
    modo = lec.modo
    if modo == "paso":
        p.append("Tu negocio vive de la gente que pasa: lo que más pesa son los competidores a menos de 300 m, porque "
                 "se reparten a la misma gente.")
    elif modo == "destino":
        p.append("A tu negocio lo buscan a propósito: tener competidores cerca no es malo por sí solo, incluso confirma "
                 "que aquí se busca el servicio. Lo importante es tener una razón clara para que te elijan.")
    else:
        p.append("Tu negocio combina gente que pasa y clientes que llegan a propósito: importa que te vean y tener una "
                 "razón para elegirte frente al vecino.")
    if r["prom"]:
        if r["prom"] >= 4.4:
            p.append(f"Tu competencia está bien calificada ({r['prom']}★ en promedio): tendrás que igualar su calidad.")
        elif r["prom"] < 4.0:
            p.append(f"La calificación promedio es baja ({r['prom']}★): hay clientes insatisfechos que podrías ganar.")
    if r["fuertes"]:
        f = max(r["fuertes"], key=lambda c: c.resenas)
        p.append(f"El más fuerte es <b>{e(f.nombre)}</b> ({f.calificacion}★, {f.resenas:,} reseñas, a {f.distancia_m} m).")
    return _int(p, ["Visita a los 2 o 3 más cercanos en su hora fuerte y cuenta cuánta gente atienden.",
                    "Lee sus reseñas malas: ahí está lo que la gente no encuentra hoy."])


def interp_atractores(lec) -> str:
    g = GIROS[lec.giro_key]
    R = db._r(lec)
    claves = sorted(g["atractores"], key=lambda k: -g["atractores"][k])
    fuertes = [k for k in claves if g["atractores"][k] >= 6]
    hay = [f"{ATRACTORES[k]['nombre'].lower()} ({lec.conteo_atractores.get(k, 0)})" for k in fuertes
           if lec.conteo_atractores.get(k, 0)]
    faltan = [ATRACTORES[k]["nombre"].lower() for k in fuertes if not lec.conteo_atractores.get(k, 0)]
    p = [f"Para {e(g['nombre'].lower())}, lo que más suele traer clientes es: "
         f"{e(', '.join(ATRACTORES[k]['nombre'].lower() for k in fuertes))}."]
    if hay:
        p.append(f"A {R} encontramos: <b>{e(', '.join(hay))}</b>.")
    if faltan:
        p.append(f"No hay {e(', '.join(faltan))} a {R}: tus clientes tendrían que venir de otro lado.")
    p.append("Son criterios de 4site sobre qué ayuda a cada giro, no estadísticas medidas.")
    return _int(p, ["En tu visita, fíjate a qué hora sale la gente de esos lugares y si pasa frente al local."])


def interp_poblacion(lec) -> str:
    from .inegi import filas_comparacion
    d = lec.demografia
    R = db._r(lec)
    if d is None or d.vacio:
        cm = lec.contexto_municipal
        base = (f"El nivel socioeconómico promedio del municipio es <b>{e(cm['nse'])}</b>." if cm else "")
        return _int([e(d.nota) if d is not None else "No tenemos datos del Censo por manzana para este punto.", base])
    p = [f"A {R} viven unas <b>{(d.poblacion_2026 or d.poblacion_2020):,} personas</b> en {d.hogares:,} hogares "
         f"({'estimado 2026' if d.poblacion_2026 else 'Censo 2020'})."]
    dens = d.densidad_km2 or 0
    nivel = "alta" if dens >= 10000 else "media" if dens >= 5000 else "baja"
    p.append(f"Densidad {nivel}: {dens:,} personas por km². "
             + ("Hay mucha gente a pie cerca, bueno para negocios de paso." if nivel == "alta" else
                "Para un negocio de paso conviene que la gente camine frente al local; confírmalo en la visita."
                if nivel == "baja" else ""))
    if d.nse:
        p.append(f"El nivel socioeconómico estimado que más se repite es <b>{e(d.nse['nivel'])}</b>. Úsalo para fijar "
                 "precios que la gente de aquí pueda pagar.")
    difs = [(n, z - m) for n, z, m, _ in filas_comparacion(d) if m is not None and "años" not in n]
    if difs:
        n, dif = max(difs, key=lambda x: abs(x[1]))
        if abs(dif) >= 5:
            p.append(f"{e(n)}: {abs(dif):.0f} puntos {'más' if dif > 0 else 'menos'} que el promedio del municipio.")
    return _int(p)


def interp_renta(giro_key) -> str:
    g = GIROS[giro_key]
    return _int(["Esta cuenta responde una sola pregunta: <b>¿cuántos clientes al día necesitas para pagar la renta y "
                 "tus demás gastos?</b>",
                 f"Escribe la renta que te piden y lo que gasta cada cliente. El margen ya viene llenado con una "
                 f"referencia para {e(g['nombre'].lower())} ({g['margen_ref']}%); cámbialo si conoces el tuyo.",
                 "Solo hacemos la cuenta con tus números: no es un pronóstico de ventas."])


def interp_visita(lec) -> str:
    return _int(["El mapa no ve todo. Antes de firmar, comprueba en persona lo que de verdad decide si el local "
                 "funciona: cuánta gente pasa, el estado del local y las condiciones del contrato.",
                 "Marca cada punto conforme lo revises."])


# ══════════════════════════════════════════════════════════════════════════════
# Ventanas: resumen corto + contenido al abrir
# ══════════════════════════════════════════════════════════════════════════════
def _checks(items, ocultos=0, nota=""):
    h = "".join(f"<label class='chk' style='display:flex;gap:8px;font-size:.88rem;line-height:1.45;margin-bottom:8px'>"
                f"<input type='checkbox' style='margin-top:3px'> {e(x)}</label>" for x in items)
    if ocultos:
        h += f"<div class='db-lock'>🔒 {ocultos} más desde el paquete Básico{e(nota)}</div>"
    return h


def ventanas(lec, completo: bool, visibles: int, negocios_html: str = "", negocios_resumen: tuple | None = None,
             limite_lista: int | None = None) -> list:
    """Lista de ventanas: dict(clave, titulo, grande, sub, color, cuerpo).
    limite_lista: cuántas ventajas y riesgos se ven en la versión gratis (None = los de siempre)."""
    r = db.resumen_numeros(lec)
    R = db._r(lec)
    v, _ = db.RECOMENDACION[lec.nivel]
    n_r = limite_lista if limite_lista is not None else (None if completo else 2)
    riesgos = lec.riesgos if n_r is None else lec.riesgos[:n_r]
    ventajas = lec.ventajas if limite_lista is None else lec.ventajas[:limite_lista]
    out = [{
        "clave": "diagnostico", "titulo": "Diagnóstico", "grande": v.capitalize(),
        "sub": f"Índice 4site {lec.indice} de 100 · {db.TEXTO_NIVEL[lec.nivel].lower()}"
               + ({"esquina": " · en esquina", "cerca_esquina": " · cerca de esquina", "media_cuadra": " · a media cuadra"}
                  .get(getattr(getattr(lec, "posicion", None), "tipo", ""), "")),
        "color": db.COLOR_NIVEL[lec.nivel],
        "cuerpo": interp_diagnostico(lec) + db.tarjeta_indice(lec)
        + db.tarjeta_lista("A tu favor", ventajas, "+", "#1F9D57", len(lec.ventajas) - len(ventajas))
        + db.tarjeta_lista("En tu contra", riesgos, "−", "#E0524A", len(lec.riesgos) - len(riesgos)),
    }]
    cc = _comp(lec, "Competencia")
    out.append({
        "clave": "competencia", "titulo": "Competencia", "grande": f"{r['nR']} a {R}",
        "sub": (f"{r['n150']} casi enfrente · " if r["n150"] else "ninguno casi enfrente · ")
        + (f"{r['prom']}★ promedio" if r["prom"] else "sin calificaciones"),
        "color": _color_pct(cc),
        "cuerpo": interp_competencia(lec) + db.tarjeta_competencia(lec, visibles) + db.grafica_distancias(lec)
        + db.grafica_fuerza(lec, visibles),
    })
    ca = _comp(lec, "Lugares")
    top = sorted(lec.conteo_atractores.items(), key=lambda x: -x[1])[:2]
    out.append({
        "clave": "atractores", "titulo": "Lo que atrae gente", "grande": f"{len(lec.atractores)} lugares",
        "sub": " · ".join(f"{n} {ATRACTORES[k]['nombre'].lower()}" for k, n in top) or f"nada registrado a {R}",
        "color": _color_pct(ca),
        "cuerpo": interp_atractores(lec) + db.grafica_atractores(lec),
    })
    d = lec.demografia
    if d is not None and not d.vacio:
        pob = {"grande": f"{(d.poblacion_2026 or d.poblacion_2020):,}",
               "sub": f"personas a {R}" + (f" · NSE {d.nse['nivel']}" if d.nse else "")}
    else:
        cm = lec.contexto_municipal
        pob = {"grande": cm["nse"] if cm else "—", "sub": "nivel socioeconómico del municipio" if cm else "sin datos"}
    out.append({"clave": "poblacion", "titulo": "Quién vive cerca", "color": "#2A6FDB", **pob,
                "cuerpo": interp_poblacion(lec) + db.tarjeta_demografia(lec, completo)})
    g = GIROS[lec.giro_key]
    out.append({"clave": "renta", "titulo": "¿Te alcanza la renta?", "grande": "Haz la cuenta",
                "sub": "cuántos clientes al día necesitas para pagar renta y gastos", "color": "#6B4FBB",
                "cuerpo": interp_renta(lec.giro_key), "calc": {"margen": g["margen_ref"], "ticket": g["ticket_ref"]}})
    n_vis = len(lec.revisar) + len(lec.preguntas_arrendador) + len(lec.siguientes_pasos)
    rev = lec.revisar if completo else lec.revisar[:3]
    preg = lec.preguntas_arrendador if completo else lec.preguntas_arrendador[:1]
    cuerpo_v = (interp_visita(lec)
                + "<div class='db-card'><div class='db-h'>En la calle</div>"
                + _checks(rev, len(lec.revisar) - len(rev)) + "</div>"
                + "<div class='db-card'><div class='db-h'>Al dueño del local</div>"
                + _checks(preg, len(lec.preguntas_arrendador) - len(preg), " (renta, depósito, plazo, adecuaciones)")
                + "</div><div class='db-card'><div class='db-h'>Antes de firmar</div>" + _checks(lec.siguientes_pasos)
                + "</div>")
    out.append({"clave": "visita", "titulo": "Qué averiguar en la visita", "grande": f"{n_vis} puntos",
                "sub": "qué revisar en la calle y qué preguntar al dueño", "color": "#8A6420", "cuerpo": cuerpo_v})
    if negocios_resumen:
        out.append({"clave": "negocios", "titulo": "Negocios de la zona", "grande": negocios_resumen[0],
                    "sub": negocios_resumen[1], "color": "#0E7C86", "cuerpo": negocios_html})
    out.append({"clave": "fuentes", "titulo": "De dónde salen los datos", "grande": "Sin datos inventados",
                "sub": "cada cifra dice si es observada, estimada o interpretación", "color": "#5C6B7A",
                "cuerpo": fuentes_html(lec)})
    return out


ESTRATO_TXT = ["0 a 5", "6 a 10", "11 a 30", "31 a 50", "51 a 100", "101 a 250", "251 o más"]


def negocios_ventana(neg: dict | None, lec) -> tuple:
    """(html, (grande, sub)) de la ventana "Negocios de la zona" con datos del DENUE. (\"\", None) sin datos."""
    if not neg:
        return "", None
    from .giros import GIROS
    R = db._r(lec)
    r = db.resumen_numeros(lec)
    nombre = GIROS[lec.giro_key]["nombre"].lower()
    p = [f"El directorio oficial de negocios de INEGI (DENUE) registra <b>{neg['giro_n']}</b> negocio(s) de "
         f"{e(nombre)} a {R}. Google Maps muestra <b>{r['nR']}</b> con reseñas."]
    if neg["giro_n"] > r["nR"] + 2:
        p.append("La diferencia suele ser negocios pequeños de barrio que no aparecen en Google: también son tu "
                 "competencia, aunque no se vean en el mapa. Algunos registros pueden ser de negocios que ya cerraron.")
    elif r["nR"] > neg["giro_n"] + 2:
        p.append("Google muestra más que INEGI: puede haber negocios nuevos que aún no están en el directorio.")
    grandes = neg.get("grandes") or []
    if grandes:
        p.append(f"A 1 km hay <b>{len(grandes)}</b> empleador(es) de 251 personas o más: traen trabajadores a la zona "
                 "todos los días, posibles clientes a la hora de entrada, comida o salida.")
    est = neg.get("giro_por_estrato") or {}
    grandes_comp = sum(v for k, v in est.items() if int(k) >= 2)
    if grandes_comp:
        p.append(f"De tu competencia, {grandes_comp} tiene(n) 11 empleados o más: negocios ya establecidos.")
    h = _int(p, ["En tu visita, busca los negocios de tu giro que no salen en Google: pregunta a vecinos dónde "
                 "compran hoy."])
    filas = "".join(f"<tr><td>{e(GIROS[g]['nombre'])}</td><td style='text-align:right'><b>{n}</b></td></tr>"
                    for g, n in sorted(neg["por_giro"].items(), key=lambda x: -x[1]) if n)
    atr_nom = {"escuela": "Escuelas (primaria a prepa)", "universidad": "Universidades", "salud": "Hospitales y clínicas",
               "plaza_super": "Supermercados y tiendas departamentales", "oficinas_bancos": "Bancos"}
    atr = "".join(f"<tr><td>{e(atr_nom[a])}</td><td style='text-align:right'><b>{n}</b></td></tr>"
                  for a, n in neg["atractores"].items())
    h += ("<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px'>"
          f"<div class='db-card'><div class='db-h'>Negocios registrados a {R} {db.tag('obs')}</div>"
          f"<table class='db-tbl'>{filas}</table></div>"
          f"<div class='db-card'><div class='db-h'>Lugares que atraen gente a {R} {db.tag('obs')}</div>"
          f"<table class='db-tbl'>{atr}</table></div></div>")
    if grandes:
        lis = "".join(f"<tr><td>{e(x['nombre'].title())}</td><td>{e(x['actividad'][:60])}</td>"
                      f"<td style='text-align:right'>{x['dist']} m</td></tr>" for x in grandes[:12])
        h += (f"<div class='db-card'><div class='db-h'>Empleadores grandes a 1 km (251+ personas) {db.tag('obs')}</div>"
              f"<div style='overflow-x:auto'><table class='db-tbl'>{lis}</table></div></div>")
    h += ("<div class='db-note'>Fuente: INEGI, DENUE edición 11/2026 y empleadores de 251+ personas (07/2026). El DENUE "
          "registra establecimientos visitados por INEGI; puede tener negocios cerrados o faltar los muy nuevos.</div>")
    return h, (f"{neg['giro_n']} de tu giro", f"registrados en INEGI a {R}" +
               (f" · {len(grandes)} empleadores grandes a 1 km" if grandes else ""))


def fuentes_html(lec) -> str:
    filas = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td><td>{e(d)}</td></tr>" for a, b, c, d in lec.fuentes)
    return (_int(["<b>OBSERVADO</b>: lo que está registrado hoy (Google Maps, INEGI). <b>ESTIMADO</b>: cálculo "
                  "aproximado con reglas conocidas (por ejemplo el NSE o la población 2026). <b>INTERPRETACIÓN</b>: "
                  "criterio de 4site para ordenar esas señales. <b>TUS NÚMEROS</b>: cuentas solo con lo que escribes."])
            + "<div class='db-card'><div class='db-h'>Fuentes</div><div style='overflow-x:auto'><table class='db-tbl'>"
              "<tr><th>Dato</th><th>Fuente</th><th>Fecha</th><th>Tipo</th></tr>" + filas + "</table></div></div>"
            + "<div class='db-card'><div class='db-h'>Límites</div>"
            + "".join(f"<div class='db-li'><span class='i'>·</span><span>{e(x)}</span></div>" for x in lec.limites)
            + "</div>")


def ventana_html(v: dict, boton: bool = True) -> str:
    """Resumen de una ventana. Con boton=True es un <button> que abre su interpretación (página HTML)."""
    tag = "button" if boton else "div"
    attr = f" type='button' data-abre='{v['clave']}'" if boton else ""
    mas = "<span class='tb-more'>Ver qué significa →</span>" if boton else ""
    return (f"<{tag} class='tb-tile' style='--c:{v['color']}'{attr}><span class='tb-t'>{e(v['titulo'])}</span>"
            f"<span class='tb-big'>{e(v['grande'])}</span><span class='tb-sub'>{e(v['sub'])}</span>{mas}</{tag}>")


def interp_mapa(lec) -> str:
    return (_int([db.lectura_mapa(lec).replace("<div class='db-read'>💬 ", "").replace("</div>", ""),
                  "<b>Cómo leerlo:</b> la estrella es tu local. Los círculos con número son tu competencia (verde = bien "
                  "calificada, rojo = mal calificada). Los puntos morados son escuelas, transporte, plazas y otros lugares "
                  "que atraen gente.",
                  "<b>Tiempo a pie:</b> activa la capa para ver hasta dónde llegas en 5, 10 y 15 minutos caminando. Son "
                  "círculos aproximados (80 m por minuto en línea recta): las calles reales pueden alargar el camino."]))


# ══════════════════════════════════════════════════════════════════════════════
# Página HTML (ejemplo para compartir): ventanas + ventana emergente con JavaScript
# ══════════════════════════════════════════════════════════════════════════════
_JS = """
(function(){
const raiz=document.currentScript.parentElement;
const modal=raiz.querySelector('.tb-modal'), cuerpo=raiz.querySelector('.tb-mbody'), tit=raiz.querySelector('.tb-mtit');
let ultimo=null;
function abrir(k,btn){const src=raiz.querySelector('[data-cuerpo="'+k+'"]'); if(!src)return;
  tit.textContent=src.dataset.titulo; cuerpo.innerHTML=src.innerHTML; modal.hidden=false; ultimo=btn;
  document.body.style.overflow='hidden'; raiz.querySelector('.tb-x').focus(); if(k==='renta')calc();}
function cerrar(){modal.hidden=true;document.body.style.overflow='';if(ultimo)ultimo.focus();}
raiz.querySelectorAll('[data-abre]').forEach(b=>b.addEventListener('click',()=>abrir(b.dataset.abre,b)));
raiz.querySelector('.tb-x').addEventListener('click',cerrar);
modal.addEventListener('click',ev=>{if(ev.target===modal)cerrar();});
document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&!modal.hidden)cerrar();});
function calc(){
  const q=s=>cuerpo.querySelector(s); if(!q('#c-renta'))return;
  const f=()=>{const renta=+q('#c-renta').value||0, otros=+q('#c-otros').value||0, ticket=Math.max(1,+q('#c-ticket').value||1),
    margen=Math.min(95,Math.max(1,+q('#c-margen').value||1))/100, dias=Math.max(1,+q('#c-dias').value||26);
    const ventas=(renta+otros)/margen, cli=Math.ceil(ventas/ticket/dias), pct=ventas?100*renta/ventas:0;
    const col=pct<=10?'#1F9D57':pct<=15?'#D98A1F':'#E0524A';
    const por30=Math.round(cli/10/2*20);
    q('#c-out').innerHTML="<div class='db-h'>Tu resultado <span class='db-tag' style='color:#6B4FBB;border-color:#6B4FBB33'>● TUS NÚMEROS</span></div>"+
      "<div class='n' style='color:#13243B'>"+cli.toLocaleString('es-MX')+" clientes al día</div>"+
      "<div class='db-note' style='margin-top:4px;font-size:.9rem;color:#34465C'>para cubrir renta y gastos: ventas de <b>$"+Math.round(ventas).toLocaleString('es-MX')+"</b> al mes.</div>"+
      "<div class='db-li' style='margin-top:10px'><span class='i' style='color:"+col+"'>●</span><span>La renta sería el <b style='color:"+col+"'>"+pct.toFixed(0)+"%</b> de tus ventas. "+(pct<=10?'Cómoda.':pct<=15?'Aceptable, sin mucho margen.':'Pesada: busca menos renta o más ventas.')+" Referencia común: que no pase de 10–15%.</span></div>"+
      "<div class='db-li'><span class='i' style='color:#2A6FDB'>●</span><span>En tu visita: si abres 10 horas y entra 1 de cada 20 personas que pasan, deberían pasar unas <b>"+por30.toLocaleString('es-MX')+" personas cada 30 minutos</b> frente al local.</span></div>";};
  cuerpo.querySelectorAll('input').forEach(i=>i.addEventListener('input',f)); f();
}
})();
"""


def calc_html(margen: int, ticket: int) -> str:
    return (f"<div class='tb-calc'>"
            f"<div><label for='c-renta'>Renta al mes que te piden ($)</label><input id='c-renta' type='number' min='0' step='500' value='15000'></div>"
            f"<div><label for='c-ticket'>Lo que gasta cada cliente ($)</label><input id='c-ticket' type='number' min='1' step='5' value='{ticket}'></div>"
            f"<div><label for='c-otros'>Otros gastos al mes: sueldos, luz, agua… ($)</label><input id='c-otros' type='number' min='0' step='500' value='20000'></div>"
            f"<div><label for='c-margen'>Margen después del costo del producto (%)</label><input id='c-margen' type='number' min='1' max='95' value='{margen}'></div>"
            f"<div><label for='c-dias'>Días abiertos al mes</label><input id='c-dias' type='number' min='1' max='31' value='26'></div>"
            f"</div><div class='tb-res' id='c-out'></div>")


def pagina(lec, completo: bool, visibles: int, mapa_bloque: str, negocios_html: str = "",
           negocios_resumen: tuple | None = None) -> str:
    """Bloque HTML autónomo del tablero (para la página de ejemplo)."""
    vs = ventanas(lec, completo, visibles, negocios_html, negocios_resumen)
    por = {v["clave"]: v for v in vs}
    arriba = "".join(ventana_html(por[k]) for k in ("diagnostico", "competencia", "atractores", "poblacion"))
    abajo = "".join(ventana_html(v) for v in vs if v["clave"] not in ("diagnostico", "competencia", "atractores", "poblacion"))
    cuerpos = ""
    for v in vs:
        extra = calc_html(**v["calc"]) if v.get("calc") else ""
        cuerpos += (f"<template data-cuerpo='{v['clave']}' data-titulo='{e(v['titulo'])}'>{v['cuerpo']}{extra}</template>")
    cuerpos += f"<template data-cuerpo='mapa' data-titulo='Cómo leer el mapa'>{interp_mapa(lec)}</template>"
    return (f"<div class='tb-root'>"
            f"<div class='tb-grid'><div class='tb-map'><div class='tb-maphead'><b>Mapa · {db._r(lec)}</b>"
            f"<button class='tb-link' type='button' data-abre='mapa'>Cómo leer el mapa →</button></div>{mapa_bloque}</div>"
            f"{arriba}</div><div class='tb-grid'>{abajo}</div>{cuerpos}"
            f"<div class='tb-modal' hidden role='dialog' aria-modal='true'><div class='tb-panel'><h2><span class='tb-mtit'>"
            f"</span><button class='tb-x' type='button'>Cerrar ✕</button></h2><div class='tb-mbody'></div></div></div>"
            f"<script>{_JS}</script></div>")


_MAPA_ZONAS = r"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" integrity="sha384-c6Rcwz4e4CITMbu/NBmnNS8yN2sC3cUElMEMfP3vqqKFp7GOYaaBBCqmaWBjmkjb" crossorigin="anonymous">
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO" crossorigin="anonymous"></script>
<style>html,body,#m{height:100%;margin:0;font-family:system-ui,sans-serif}#m{border-radius:14px;border:1px solid #E3E8EF}
.z{width:26px;height:26px;border-radius:50%;color:#fff;font:800 12px system-ui;display:flex;align-items:center;justify-content:center;border:2px solid #fff;box-shadow:0 1px 5px rgba(0,0,0,.35)}
.lg{position:absolute;bottom:10px;left:10px;z-index:500;background:#fff;border:1px solid #E3E8EF;border-radius:10px;padding:7px 10px;font-size:11px;line-height:1.7}
.lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}</style></head>
<body><div id="m"></div><div class="lg"><div><i style="background:#1F9D57"></i>Zona con oportunidad (número = lugar)</div>
<div><i style="background:#7C8794"></i>Competidor registrado en INEGI</div><div><i style="border:2px dashed #2A6FDB;width:7px;height:7px"></i>Área revisada</div></div>
<script>const D=__DATA__;
const m=L.map('m',{zoomSnap:.25}).setView([D.lat,D.lng],13);L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Tiles © Esri'}).addTo(m);
const area=L.circle([D.lat,D.lng],{radius:D.r,color:'#2A6FDB',weight:1.5,dashArray:'6 6',fill:false}).addTo(m);
D.comp.forEach(c=>L.circleMarker(c,{radius:3,color:'#7C8794',weight:0,fillOpacity:.75}).addTo(m));
D.z.forEach((z,i)=>{L.circle([z.lat,z.lng],{radius:D.cap,color:z.color,weight:1.5,fillColor:z.color,fillOpacity:.10}).addTo(m);
 L.marker([z.lat,z.lng],{icon:L.divIcon({className:'',html:'<div class="z" style="background:'+z.color+'">'+(i+1)+'</div>',iconSize:[26,26],iconAnchor:[13,13]})})
 .bindTooltip('Zona '+(i+1)+': '+z.poblacion.toLocaleString('es-MX')+' vecinos · '+z.competidores+' competidor(es)').addTo(m);});
m.fitBounds(area.getBounds(),{padding:[10,10]});setTimeout(()=>{m.invalidateSize();m.fitBounds(area.getBounds(),{padding:[10,10]});},300);
</script></body></html>"""


def mapa_zonas_html(lat: float, lng: float, res: dict, visibles: int | None = None) -> str:
    zs = res["zonas"][:visibles] if visibles else res["zonas"]
    data = {"lat": lat, "lng": lng, "r": res["radio_busqueda"], "cap": res["captacion"],
            "z": [{"lat": float(z["lat"]), "lng": float(z["lng"]), "color": z["color"], "poblacion": z["poblacion"],
                   "competidores": z["competidores"]} for z in zs],
            "comp": [[round(a, 5), round(b, 5)] for a, b in res["competidores"]]}
    return _MAPA_ZONAS.replace("__DATA__", datos_json(data))


def datos_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")
