"""Convierte datos observados en una lectura útil para decidir sobre un local.

Reglas de honestidad:
- Lo observado (competidores, lugares cercanos) se reporta tal cual, con su fuente.
- Lo estimado (tipo de calle por nombre, referencia municipal) se etiqueta como estimado.
- Lo interpretado (ventajas, riesgos, índice) son criterios de 4site y así se dice.
- No hay pronóstico de ventas, ROI ni probabilidad de éxito.
"""
from __future__ import annotations

import datetime
import unicodedata
from dataclasses import dataclass, field

from .datos import Lugar, Ubicacion, tipo_de_calle
from .giros import ATRACTORES, GIROS, MODO_EXPLICACION

try:
    from .municipios import MUNICIPIOS_MX, PROMEDIOS_ESTADO
except Exception:  # pragma: no cover
    MUNICIPIOS_MX, PROMEDIOS_ESTADO = {}, {}

VERSION_METODO = "4site-lectura-1.1 (dic 2026)"
CONSOLIDADO_RATING = 4.5
CONSOLIDADO_RESENAS = 300


@dataclass
class Componente:
    nombre: str
    puntos: int
    maximo: int
    explicacion: str


@dataclass
class Lectura:
    giro_key: str
    ubicacion: Ubicacion
    fecha: str
    indice: int
    nivel: str                 # favorable | reservas | desfavorable
    titular: str
    resumen: str
    componentes: list
    ventajas: list
    riesgos: list
    que_significa: str
    revisar: list
    preguntas_arrendador: list
    siguientes_pasos: list
    competidores: list
    atractores: list
    conteo_atractores: dict
    calle_tipo: str
    contexto_municipal: dict | None
    limites: list
    fuentes: list
    avisos: list = field(default_factory=list)
    demografia: object = None   # foursite.inegi.Demografia (Censo 2020 por manzana)
    radio: int = 500            # radio de estudio elegido (vista); el índice siempre usa 300/600 m
    posicion: object = None     # foursite.esquina.Posicion: esquina / cerca de esquina / media cuadra
    competidores_todos: list = field(default_factory=list)   # hasta el radio mayor consultado
    atractores_todos: list = field(default_factory=list)
    uid: str = ""

    @property
    def giro_nombre(self):
        return GIROS[self.giro_key]["nombre"]

    @property
    def modo(self):
        return GIROS[self.giro_key]["modo"]


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def contexto_municipal(ub: Ubicacion) -> dict | None:
    mun = _norm(ub.municipio)
    datos, alcance = None, None
    if mun:
        if mun in MUNICIPIOS_MX:
            datos, alcance = MUNICIPIOS_MX[mun], f"municipio de {ub.municipio}"
        else:
            for k, v in MUNICIPIOS_MX.items():
                if k != "default" and len(k) > 4 and (k in mun or mun in k):
                    datos, alcance = v, f"municipio de {ub.municipio}"
                    break
    if datos is None and ub.estado:
        for k, v in PROMEDIOS_ESTADO.items():
            if _norm(k) == _norm(ub.estado) or (_norm(ub.estado) == "mexico" and k == "Estado de México"):
                datos, alcance = v, f"promedio del estado de {k}"
                break
    if datos is None:
        return None
    return {"alcance": alcance, "nse": datos.get("nse"), "ingreso_2020": datos.get("ingreso"),
            "personas_hogar": datos.get("personas_hogar")}


def _fmt_m(m: int) -> str:
    return f"{m:,} m".replace(",", ",")


def _es_consolidado(c: Lugar) -> bool:
    return (c.calificacion or 0) >= CONSOLIDADO_RATING and c.resenas >= CONSOLIDADO_RESENAS


def _puntos_competencia(modo: str, n150: int, n300: int, n600: int, consolidado_cerca: bool):
    if modo == "paso":
        tabla = [(0, 40), (1, 34), (2, 28), (4, 20), (7, 12)]
        n, base = n300, 6
    elif modo == "destino":
        tabla = [(0, 22), (2, 36), (4, 30), (7, 20)]
        n, base = n600, 10
    else:
        tabla = [(0, 30), (1, 36), (2, 32), (4, 24), (7, 14)]
        n, base = n300, 8
    pts = base
    for limite, p in tabla:
        if n <= limite:
            pts = p
            break
    if consolidado_cerca:
        pts -= 6 if modo == "paso" else 4
    return max(0, pts), n


def _puntos_atractores(giro: dict, conteo: dict):
    pts = 0.0
    for cat, peso in giro["atractores"].items():
        c = conteo.get(cat, 0)
        if c >= 1:
            pts += peso * (1.25 if c >= 3 else 1.0)
    return int(min(35, round(pts)))


_PUNTOS_CALLE = {
    "paso":    {"principal": 25, "avenida": 21, "local": 10, "desconocida": 14},
    "destino": {"principal": 18, "avenida": 22, "local": 16, "desconocida": 16},
    "mixto":   {"principal": 22, "avenida": 22, "local": 12, "desconocida": 15},
}

_NOMBRE_CALLE = {"principal": "vialidad principal", "avenida": "avenida", "local": "calle local",
                 "desconocida": "tipo de calle no identificado"}


def analizar(giro_key: str, ub: Ubicacion, competidores: list, comp_tope: bool,
             atractores: list | None, atr_tope: bool = False, avisos: list | None = None,
             posicion=None) -> Lectura:
    """posicion: resultado de foursite.esquina.consultar (o None si no se pudo saber)."""
    g = GIROS[giro_key]
    modo = g["modo"]
    avisos = list(avisos or [])
    hoy = datetime.date.today().strftime("%d/%m/%Y")

    # Registros sin ninguna reseña suelen ser fichas viejas, personales o mal clasificadas:
    # se muestran, pero no cuentan para el índice.
    activos = [c for c in competidores if c.resenas >= 1]
    sin_resenas = len(competidores) - len(activos)
    n150 = sum(1 for c in activos if c.distancia_m <= 150)
    n300 = sum(1 for c in activos if c.distancia_m <= 300)
    n600 = sum(1 for c in activos if c.distancia_m <= 600)
    consolidados = [c for c in activos if _es_consolidado(c)]
    consolidado_cerca = next((c for c in consolidados if c.distancia_m <= 150), None)
    mas_cercano = next((c for c in competidores if c.resenas >= 5), competidores[0] if competidores else None)

    conteo = {}
    for a in (atractores or []):
        conteo[a.categoria] = conteo.get(a.categoria, 0) + 1
    calle = tipo_de_calle(ub.calle)

    p_comp, n_ref = _puntos_competencia(modo, n150, n300, n600, bool(consolidado_cerca))
    # Cobertura limitada: si Google Maps casi no tiene lugares registrados alrededor, "no hay competencia"
    # puede ser falta de datos. No premiamos esa ausencia.
    cobertura_baja = atractores is not None and (len(competidores) + len(atractores)) < 6
    if cobertura_baja:
        p_comp = min(p_comp, 24)
        avisos.append("Cobertura limitada: Google Maps tiene muy pocos lugares registrados alrededor de esta "
                      "dirección. Puede haber negocios que no aparecen; la visita en persona pesa más que este análisis.")
    p_atr = _puntos_atractores(g, conteo) if atractores is not None else 0
    p_calle = _PUNTOS_CALLE[modo][calle]
    if posicion is not None:   # esquina: dos frentes de visibilidad y más fácil de encontrar
        p_calle += {"esquina": 3 if modo != "destino" else 2, "cerca_esquina": 1}.get(posicion.tipo, 0)
        p_calle = min(25, p_calle)
    indice = p_comp + p_atr + p_calle

    radio_txt = "300 m" if modo != "destino" else "600 m"
    componentes = [
        Componente("Competencia directa", p_comp, 40,
                   f"{n_ref} negocio(s) de tu giro con reseñas a menos de {radio_txt}"
                   + (f" (no contamos {sin_resenas} registro(s) sin reseñas)" if sin_resenas else "")
                   + (f"; uno muy consolidado a {consolidado_cerca.distancia_m} m" if consolidado_cerca else "")
                   + ". " + ("Para un negocio de destino, algo de competencia indica que sí hay demanda."
                             if modo == "destino" else "Menos competidores cerca suma más puntos.")),
        Componente("Lugares que atraen clientes", p_atr, 35,
                   ("No se pudo consultar." if atractores is None else
                    (", ".join(f"{ATRACTORES[k]['nombre'].lower()} ({v})" for k, v in
                               sorted(conteo.items(), key=lambda kv: -g['atractores'].get(kv[0], 0)))
                     or "No encontramos escuelas, transporte, plazas u otros atractores a 500 m.")
                    + ". Cada tipo suma según qué tanto ayuda a tu giro.")),
        Componente("Calle y esquina", p_calle, 25,
                   f"Parece {_NOMBRE_CALLE[calle]} (estimado por el nombre \"{ub.calle or 'sin nombre'}\")"
                   + (f"; el punto está {posicion.texto}" if posicion is not None else
                      "; no pudimos saber si es esquina o media cuadra")
                   + ". Compruébalo en tu visita."),
    ]

    # ── nivel y titular ──
    if indice >= 70:
        nivel, titular = "favorable", "Ubicación favorable, con puntos por comprobar"
    elif indice >= 50:
        nivel, titular = "reservas", "Ubicación con reservas: puede funcionar si resuelves los riesgos"
    else:
        nivel, titular = "desfavorable", "Con lo que podemos ver, esta ubicación juega en tu contra"

    # ── ventajas ──
    ventajas, riesgos = [], []
    if modo != "destino" and n300 == 0 and not cobertura_baja:
        ventajas.append("No encontramos otro negocio de tu giro a menos de 300 m en Google Maps.")
    if cobertura_baja:
        riesgos.append("Hay muy pocos datos de esta zona en Google Maps: no podemos confirmar si hay o no "
                       "competencia. Recorre 3–4 cuadras a la redonda y anota los negocios de tu giro.")
    if modo == "destino" and 1 <= n600 <= 4:
        ventajas.append(f"Hay {n600} negocio(s) de tu giro a menos de 600 m: indica que en la zona sí se busca "
                        "este servicio, sin estar saturada.")
    top_atr = sorted(((k, v) for k, v in conteo.items() if g["atractores"].get(k, 0) >= 6),
                     key=lambda kv: -g["atractores"][kv[0]])
    for k, v in top_atr[:2]:
        cerca = min(a.distancia_m for a in atractores if a.categoria == k)
        ventajas.append(f"{ATRACTORES[k]['nombre']}: {v} a menos de 500 m (distancia mínima {cerca} m). "
                        f"Suelen traer clientes a un negocio como el tuyo.")
    if calle in ("principal", "avenida") and modo in ("paso", "mixto"):
        ventajas.append(f"Está sobre {_NOMBRE_CALLE[calle]}: normalmente da más visibilidad (compruébalo en persona).")
    if calle == "local" and modo == "destino":
        ventajas.append("Calle local: suele ser más fácil estacionarse y la renta tiende a ser menor que en avenida.")
    if posicion is not None and posicion.tipo == "esquina":
        ventajas.append(f"Está en esquina ({' y '.join(posicion.calles_cruce[:2])}): se ve desde las dos calles y "
                        "tiene dos frentes para el letrero.")
    debiles = [c for c in competidores if c.distancia_m <= 300 and c.calificacion and c.calificacion < 4.0
               and c.resenas >= 20]
    if debiles:
        ventajas.append(f"{len(debiles)} competidor(es) cercano(s) con calificación menor a 4.0: hay clientes "
                        "insatisfechos que podrías atraer con mejor servicio.")

    # ── riesgos ──
    if consolidado_cerca:
        riesgos.append(f"\"{consolidado_cerca.nombre}\" está a {consolidado_cerca.distancia_m} m con "
                       f"{consolidado_cerca.calificacion}★ y {consolidado_cerca.resenas:,} reseñas: es un competidor "
                       "fuerte y conocido. Necesitas una razón clara para que te elijan.")
    if modo != "destino" and n300 >= 5:
        riesgos.append(f"{n300} negocios de tu giro a menos de 300 m: la zona está muy competida.")
    if modo == "destino" and n600 == 0:
        riesgos.append("No encontramos ningún negocio de tu giro a 600 m. Puede ser una oportunidad o una señal "
                       "de que aquí no hay demanda: averigua cuál de las dos antes de firmar.")
    if modo == "destino" and n600 >= 8:
        riesgos.append(f"{n600} negocios de tu giro a menos de 600 m: compites por los mismos clientes.")
    if atractores is not None and not top_atr:
        riesgos.append("Pocos lugares que atraigan a tus clientes en 500 m: dependerás de que te busquen o de "
                       "tu publicidad.")
    if calle == "local" and modo == "paso":
        riesgos.append("Parece calle local: un negocio de paso necesita visibilidad y tránsito de gente. "
                       "Cuenta personas antes de decidir.")
    if calle == "principal" and modo == "destino":
        riesgos.append("Sobre vialidad principal puede ser difícil detenerse o estacionarse. Revisa el acceso.")
    if posicion is not None and posicion.tipo == "media_cuadra" and modo in ("paso", "mixto"):
        riesgos.append(f"Está a media cuadra (a unos {posicion.distancia_m} m de la esquina): se ve menos que un "
                       "local en esquina. Revisa desde la esquina si se alcanza a ver tu letrero.")
    if ub.precision == "aproximada":
        riesgos.append("La dirección se ubicó solo de forma aproximada: los resultados pueden corresponder a "
                       "unas cuadras de distancia.")
    if sin_resenas >= 3:
        avisos.append(f"{sin_resenas} de los negocios encontrados no tienen reseñas en Google Maps. Pueden estar "
                      "cerrados o mal registrados: compruébalo en tu visita. No los contamos en el índice.")
    if comp_tope:
        riesgos.append("Google nos entregó el máximo de 20 resultados: puede haber todavía más competencia "
                       "de la que mostramos.")

    if not ventajas:
        ventajas.append("No encontramos ventajas claras con los datos disponibles. Eso no significa que no "
                        "existan: la visita en persona es clave.")
    if not riesgos:
        riesgos.append("No detectamos riesgos claros con los datos disponibles. Aun así, revisa la lista de "
                       "comprobaciones: renta, permisos y flujo real no se ven en un mapa.")

    # ── qué significa ──
    que_significa = f"Una {g['nombre'].lower()} es un negocio de tipo **{modo}**. {MODO_EXPLICACION[modo]}"
    if posicion is not None:
        que_significa += f" La ubicación está {posicion.texto}."
    if mas_cercano:
        que_significa += (f" El competidor más cercano es \"{mas_cercano.nombre}\", a {mas_cercano.distancia_m} m.")

    # ── qué revisar en persona ──
    revisar = list(g["revisar"])
    if consolidado_cerca:
        revisar.insert(0, f"Visita \"{consolidado_cerca.nombre}\" en su hora fuerte: cuenta clientes en 30 minutos, "
                          "anota precios y qué se quejan en sus reseñas.")
    if modo == "destino" and n600 == 0:
        revisar.insert(0, "Pregunta a 3–5 vecinos o negocios a dónde van hoy por este servicio y qué tan lejos les queda.")
    revisar += [
        "Cuenta personas que pasan frente al local durante 30 minutos en tu horario fuerte (usa el contador del celular). "
        "Compáralo con los clientes que necesitas al día (ver calculadora).",
        "Párate enfrente y en la esquina: ¿se ve el local? ¿hay árboles, puestos o postes que tapen el letrero?",
        "Pregunta a los negocios vecinos qué había antes en ese local y por qué se fue.",
    ]

    preguntas = [
        "¿El uso de suelo permite mi giro? ¿Me ayudan con la licencia de funcionamiento o el aviso de apertura?",
        "¿Cuánto es la renta, el depósito y cada cuánto sube? ¿Hay meses de gracia mientras adecúo el local?",
        "¿Qué adecuaciones puedo hacer y quién las paga (luz, agua, gas, baño, fachada, letrero)?",
        "¿Cuál es el plazo mínimo del contrato y qué pasa si necesito salir antes?",
        "¿Qué negocio estaba antes y cuánto tiempo duró?",
        "¿Hay estacionamiento o zona de carga? ¿Hay cuota de mantenimiento o reglas de horario (si es plaza)?",
    ]

    pasos = [
        "Usa la calculadora para saber cuántos clientes al día necesitas con la renta que te piden.",
        "Haz la visita con la lista de comprobaciones, idealmente en dos horarios distintos.",
        "Si tienes otro local en mente, compáralo con el mismo método antes de firmar.",
        "Antes de pagar depósito, confirma uso de suelo y permisos por escrito.",
    ]

    resumen = {
        "favorable": "Los datos que podemos observar desde Google Maps apoyan esta ubicación para tu giro. "
                     "Lo que falta comprobar (renta, flujo real de gente, permisos) puede cambiar la decisión.",
        "reservas": "Hay señales a favor y en contra. Puede funcionar, pero depende de cosas que hay que "
                    "comprobar en persona y de que tengas una propuesta distinta a la de tus vecinos.",
        "desfavorable": "Las señales que podemos observar son poco favorables para tu giro. No significa que "
                        "sea imposible, pero necesitarías una razón muy fuerte (precio de renta, clientela propia) "
                        "para elegir este local.",
    }[nivel]

    limites = [
        "No medimos cuánta gente pasa realmente por la calle: eso se cuenta en persona.",
        "No conocemos la renta, el estado del local ni los permisos.",
        "Google Maps no registra todos los negocios (sobre todo informales o nuevos) y entrega máximo 20 por búsqueda.",
        "El índice es un criterio de 4site para ordenar señales, no una probabilidad de éxito ni un pronóstico de ventas.",
    ]
    fuentes = [
        ("Ubicación y dirección", "Google Geocoding", hoy, "Observado"),
        ("Competidores, calificaciones y reseñas", "Google Places", hoy, "Observado"),
        ("Escuelas, transporte, plazas y otros atractores", "Google Places", hoy, "Observado"),
        ("Tipo de calle", "Nombre de la calle (regla de 4site)", hoy, "Estimado"),
        ("Esquina o media cuadra", "Calles de OpenStreetMap, medido desde el punto marcado", hoy, "Estimado"),
        ("Referencia municipal (NSE, ingreso)", "Tabla 4site basada en INEGI Censo 2020", "2020", "Estimado (promedio del municipio)"),
        ("Índice, ventajas y riesgos", f"Método {VERSION_METODO}", hoy, "Interpretación"),
    ]
    if atractores is None:
        avisos.append("No pudimos consultar los lugares cercanos (escuelas, transporte, etc.). El índice está incompleto.")

    return Lectura(
        giro_key=giro_key, ubicacion=ub, fecha=hoy, indice=indice, nivel=nivel, titular=titular,
        resumen=resumen, componentes=componentes, ventajas=ventajas[:4], riesgos=riesgos[:5],
        que_significa=que_significa, revisar=revisar, preguntas_arrendador=preguntas, siguientes_pasos=pasos,
        competidores=competidores, atractores=atractores or [], conteo_atractores=conteo, calle_tipo=calle,
        contexto_municipal=contexto_municipal(ub), limites=limites, fuentes=fuentes, avisos=avisos,
        posicion=posicion,
    )


def calculadora(renta: float, otros_fijos: float, margen_pct: float, ticket: float, dias_mes: int = 26) -> dict:
    """Aritmética con los números del cliente: cuánto hay que vender para cubrir gastos fijos."""
    margen = max(1.0, min(95.0, float(margen_pct))) / 100.0
    fijos = max(0.0, float(renta)) + max(0.0, float(otros_fijos))
    ventas_mes = fijos / margen
    ticket = max(1.0, float(ticket))
    clientes_mes = ventas_mes / ticket
    clientes_dia = clientes_mes / max(1, int(dias_mes))
    return {"fijos": round(fijos), "ventas_mes": round(ventas_mes), "clientes_mes": round(clientes_mes),
            "clientes_dia": round(clientes_dia, 1), "renta_pct_ventas": round(100 * renta / ventas_mes, 1) if ventas_mes else 0}


def vista_radio(lec: Lectura, radio: int) -> Lectura:
    """Copia de la lectura con competidores y atractores hasta `radio` (el índice no cambia)."""
    import dataclasses
    comp = [c for c in (lec.competidores_todos or lec.competidores) if c.distancia_m <= radio]
    atr = [a for a in (lec.atractores_todos or lec.atractores) if a.distancia_m <= radio]
    conteo = {}
    for a in atr:
        conteo[a.categoria] = conteo.get(a.categoria, 0) + 1
    return dataclasses.replace(lec, competidores=comp, atractores=atr, conteo_atractores=conteo, radio=radio)
