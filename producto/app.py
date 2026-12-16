"""4site — Revisa un local antes de rentarlo.

Recorrido: ¿Qué negocio? → ¿Dónde? → Esto encontramos → Qué significa → Siguientes pasos.
Ejecutar:  streamlit run app.py
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from dataclasses import asdict

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foursite.accesos import Accesos, MedicionMeta, PagosStripe, codigos_iguales, leer_codigos, pase_temporal  # noqa: E402
from foursite.limites import Limites  # noqa: E402
from foursite.analisis import analizar, calculadora, vista_radio  # noqa: E402
from foursite.datos import ErrorDatos, FuenteGoogle, Lugar, Ubicacion, extraer_coordenadas  # noqa: E402
from foursite.giros import GIROS, MODO_EXPLICACION  # noqa: E402
from foursite.reporte_pdf import generar_pdf  # noqa: E402
from foursite import dashboard as db  # noqa: E402
from foursite import inegi  # noqa: E402
from foursite import denue, tablero  # noqa: E402
from foursite import marca  # noqa: E402
from foursite import planes  # noqa: E402
from foursite.presentacion import generar_pptx
from foursite import mapas  # noqa: E402
from foursite import esquina  # noqa: E402
from foursite import socios as socios_mod  # noqa: E402
import streamlit.components.v1 as components  # noqa: E402
import folium  # noqa: E402
from streamlit_folium import st_folium  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="4site · Revisa un local antes de rentarlo", page_icon="📍",
                   layout="wide" if st.session_state.get("lectura") is not None else "centered")
st.markdown(marca.css(), unsafe_allow_html=True)
st.markdown(planes.CSS, unsafe_allow_html=True)

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE, ".env"))
    load_dotenv(os.path.join(os.path.dirname(BASE), ".env"))
except Exception:
    pass


try:
    _HAY_SECRETS = st.secrets.load_if_toml_exists()
except Exception:
    _HAY_SECRETS = False


def cfg(nombre, defecto=""):
    if _HAY_SECRETS:
        try:
            if nombre in st.secrets:
                return str(st.secrets[nombre])
        except Exception:
            pass
    return os.getenv(nombre, defecto)


# ── Configuración de la oferta (editar en secrets, no en el código) ────────────
# Paquetes (foursite/planes.py). Precios y ligas de Stripe se cambian en Secrets.
PRECIOS = {"basico": int(float(cfg("PRECIO_BASICO", "149") or 149)),
           "completo": int(float(cfg("PRECIO_COMPLETO", "") or cfg("PRECIO_REPORTE_VALOR", "299") or 299)),
           "pro": int(float(cfg("PRECIO_PRO", "999") or 999))}
# Ligas de pago de Stripe (son públicas, no son claves). Los Secrets, si existen, tienen prioridad.
LIGAS_STRIPE = {"basico": cfg("STRIPE_LINK_BASICO", "") or "https://buy.stripe.com/cNi4gz1Qw4oz7WG4HG5Rm07",
                "completo": cfg("STRIPE_LINK_COMPLETO", "") or "https://buy.stripe.com/dRmeVdfHm08jel45LK5Rm06",
                "pro": cfg("STRIPE_LINK_PRO", "") or "https://buy.stripe.com/14AbJ166Mf3d0ueeig5Rm05"}
CORREO = cfg("CORREO_CONTACTO", "hola@4site.mx")
WHATSAPP = cfg("WHATSAPP_CONTACTO", "")  # ej. 5215512345678
DEMO = cfg("FOURSITE_DEMO", "0") == "1"
# Códigos vendidos a mano. Nunca en el código ni en una hoja pública: traen correos de clientes y abren paquetes.
CODIGOS_ACTIVOS = leer_codigos(cfg("CODIGOS_ACTIVOS"))     # Secret: "CODIGO:basico, OTRO:pro"
SHEET_ID = cfg("SHEET_ID", "")


def _entero(nombre: str, defecto: int) -> int:
    try:
        return max(1, int(cfg(nombre, "") or defecto))
    except ValueError:
        return defecto


GRATIS_POR_VISITA = _entero("LIMITE_GRATIS_VISITA", 3)   # análisis gratis por visita cada 24 h
GRATIS_POR_DIA = _entero("LIMITE_GRATIS_DIA", 150)       # análisis gratis de toda la app cada 24 h (cuida Google)

fuente = FuenteGoogle(
    api_key=cfg("GOOGLE_API_KEY"),
    carpeta_fixtures=os.path.join(BASE, "tests", "fixtures") if (DEMO or cfg("FOURSITE_GRABAR") == "1") else None,
    offline=DEMO,
)
accesos = Accesos(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv" if SHEET_ID else "",
                  archivo_usos=os.path.join(BASE, "codigos_usos.json"), demo=DEMO, codigos=CODIGOS_ACTIVOS)
meta = MedicionMeta(cfg("META_PIXEL_ID"), cfg("META_CAPI_TOKEN"), cfg("META_TEST_CODE"))


@st.cache_resource
def _pagos(clave: str, precios: tuple, demo: bool, version_clase: int):
    # version_clase: al publicar se recarga foursite y cambia la clase; así no queda un objeto viejo en caché
    pr = dict(precios)
    # 9900: la liga vieja de $99 sigue activa y equivale al Básico (planes.por_monto)
    return PagosStripe(clave, monto_minimo_centavos=min(9900, min(pr.values()) * 100), precios=pr, demo=demo)


pagos = _pagos(cfg("STRIPE_RESTRICTED_KEY"), tuple(sorted(PRECIOS.items())), DEMO, id(PagosStripe))


@st.cache_resource
def _limites():
    return Limites()


limites = _limites()
ss = st.session_state
ss.setdefault("visita", uuid.uuid4().hex)
ss.setdefault("guardados", [])         # análisis ya pagados que se pueden volver a abrir
ss.setdefault("giro", None)
ss.setdefault("candidatos", None)
ss.setdefault("ubicacion", None)
ss.setdefault("lectura", None)
ss.setdefault("codigo", "")
ss.setdefault("plan", None)
ss.setdefault("restantes", 0)
ss.setdefault("locales_pagados", [])   # lecturas con reporte completo
ss.setdefault("calculos", {})
ss.setdefault("ev_vista", False)

# ── Estilos mínimos (legibles en celular) ─────────────────────────────────────
st.markdown("""
<style>
.block-container {max-width: 1040px !important;}
.fs-paso {font-size: .78rem; font-weight: 700; letter-spacing: .08em; color: #8A6420; text-transform: uppercase; margin-bottom: -.4rem;}
.fs-veredicto {border-radius: 12px; padding: 16px 18px; margin: 6px 0 10px; border: 1.5px solid;}
.fs-favorable {border-color:#1E7F4F; background:#F1F8F4;}
.fs-reservas {border-color:#B26A00; background:#FFF8EC;}
.fs-desfavorable {border-color:#B42318; background:#FEF3F2;}
.fs-num {font-size: 2.3rem; font-weight: 800; line-height: 1;}
.fs-chip {display:inline-block; font-size:.74rem; padding:2px 9px; border-radius:99px; background:#EEF2F7; margin:2px 4px 2px 0;}
.fs-lock {border:1.5px dashed #C9B37E; border-radius:12px; padding:14px 16px; background:#FFFCF5;}
.fs-tag-obs {color:#1E7F4F; font-weight:700; font-size:.72rem;}
.fs-tag-est {color:#B26A00; font-weight:700; font-size:.72rem;}
.fs-tag-int {color:#1F4FA3; font-weight:700; font-size:.72rem;}
.fs-muted {color:#5C6B7A; font-size:.86rem;}
@media (max-width: 900px) {input, textarea {font-size: 16px !important;}}   /* menos de 16 px: el iPhone hace zoom */
@media (max-width: 640px) {   /* en el celular, opciones fáciles de tocar con el dedo */
  [data-testid="stRadio"] label[data-baseweb="radio"] {min-height: 40px; align-items: center;}
  .fs-muted a, [data-testid="stCaptionContainer"] a {display: inline-block; padding: 8px 0;}
}
</style>""", unsafe_allow_html=True)

NIVEL_TXT = {"favorable": "Favorable", "reservas": "Con reservas", "desfavorable": "Desfavorable"}
MENSAJES_ERROR = {
    "sin_clave": "El servicio no está configurado (falta la clave de Google Maps). Si eres el administrador, revisa los *secrets*.",
    "red": "No pudimos conectarnos con Google Maps. Revisa tu conexión e intenta de nuevo en un minuto.",
    "cuota": "Google Maps está recibiendo demasiadas consultas en este momento. Intenta de nuevo en unos minutos.",
    "rechazado": "Google Maps rechazó la consulta. Intenta de nuevo; si sigue pasando, escríbenos.",
    "offline": ("Modo demostración: solo hay datos grabados para las 3 direcciones de ejemplo, en su punto original y con "
                "área de 300 o 500 m. Si moviste el punto en el mapa o elegiste 800 m o 1 km, vuelve a buscar la dirección "
                "sin dar clic en el mapa."),
    "fuera_de_mexico": "Esas coordenadas están fuera de México. Por ahora 4site solo cubre ubicaciones en México.",
}


def tiene_pago() -> bool:
    return bool(ss.plan) and ss.restantes > 0


def paquete_activo() -> planes.Plan:
    """Paquete con el que se analizan los locales nuevos (gratis si no hay pago con ubicaciones)."""
    return planes.plan(ss.plan) if tiene_pago() else planes.PLANES["gratis"]


def paquete_comprado() -> planes.Plan:
    """Paquete pagado aunque ya se hayan usado sus ubicaciones (para PDF, comparación, etc.)."""
    return planes.plan(ss.plan) if ss.plan else planes.PLANES["gratis"]


def ligas_compra() -> dict:
    return {k: (LIGAS_STRIPE[k] or contacto_link(f"Quiero el paquete {planes.PLANES[k].nombre} de 4site"))
            for k in LIGAS_STRIPE}


def contacto_link(asunto: str) -> str:
    if WHATSAPP:
        from urllib.parse import quote
        return f"https://wa.me/{WHATSAPP}?text={quote(asunto)}"
    from urllib.parse import quote
    return f"mailto:{CORREO}?subject={quote(asunto)}"


def _distancia_m(lat1, lng1, lat2, lng2) -> float:
    import math
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(a))


def ubicacion_del_punto(ub: Ubicacion, lat: float, lng: float) -> Ubicacion:
    """Ubicación del punto marcado en el mapa. Si se movió poco, conserva la dirección escrita."""
    import dataclasses
    if _distancia_m(ub.lat, ub.lng, lat, lng) < 15:
        return dataclasses.replace(ub, lat=lat, lng=lng, precision="exacta")
    try:
        nueva = fuente.geocodificar_inversa(lat, lng)
        return dataclasses.replace(nueva, lat=lat, lng=lng, precision="exacta")
    except ErrorDatos:
        # Sin dirección para el punto: lo analizamos igual y lo decimos
        return dataclasses.replace(ub, lat=lat, lng=lng, precision="exacta",
                                   direccion=f"Punto marcado en el mapa ({lat:.5f}, {lng:.5f}), cerca de {ub.direccion}")


RADIOS = {300: "300 m · unas 4 cuadras", 500: "500 m · unos 6 min a pie",
          800: "800 m · unos 10 min a pie", 1000: "1 km · unos 12 min a pie o 3 en auto"}


@st.cache_data(show_spinner=False, ttl=60 * 60 * 6, max_entries=400)
def _consultar_lugares(giro_key: str, lat: float, lng: float, r_comp: int, r_atr: int, demo: bool):
    comp = fuente.competidores(lat, lng, giro_key, radio_m=r_comp)
    avisos = []
    try:
        atr = fuente.atractores(lat, lng, radio_m=r_atr)
        atr_l, atr_tope = atr.lugares, atr.tope_alcanzado
    except ErrorDatos:
        atr_l, atr_tope = None, False
        avisos.append("No pudimos consultar escuelas, transporte y otros lugares cercanos.")
    return ([asdict(x) for x in comp.lugares], comp.tope_alcanzado,
            None if atr_l is None else [asdict(x) for x in atr_l], atr_tope, avisos)


def correr_analisis(giro_key: str, ub: Ubicacion, radio: int = 500, uid: str = ""):
    """El índice usa siempre competencia a 600 m y atractores a 500 m; la vista usa el radio elegido."""
    comp, comp_tope, atr, atr_tope, avisos = _consultar_lugares(giro_key, ub.lat, ub.lng, max(600, radio),
                                                                max(500, radio), DEMO)
    comp = [Lugar(**c) for c in comp]
    atr = None if atr is None else [Lugar(**a) for a in atr]
    try:
        pos = esquina.consultar(ub.lat, ub.lng, carpeta_fixtures=os.path.join(BASE, "tests", "fixtures")
                                if (DEMO or cfg("FOURSITE_GRABAR") == "1") else None, offline=DEMO)
    except Exception:
        pos = None
    lec = analizar(giro_key, ub, [c for c in comp if c.distancia_m <= 600], comp_tope,
                   None if atr is None else [a for a in atr if a.distancia_m <= 500], atr_tope, avisos, posicion=pos)
    lec.competidores_todos, lec.atractores_todos = comp, (atr or [])
    lec.radio, lec.uid = radio, uid or uuid.uuid4().hex[:10]
    lec.radio_datos = max(600, radio)   # hasta dónde tenemos competidores y atractores
    try:
        lec.demografia = inegi.consultar(ub.lat, ub.lng, radio)
        if lec.demografia is not None and not lec.demografia.vacio:
            lec.fuentes.append((f"Personas, hogares, edades y viviendas a {radio} m", "INEGI, Censo 2020 por manzana", "2020", "Observado"))
            if lec.demografia.poblacion_2026:
                lec.fuentes.append(("Población estimada 2026", "Censo 2020 × crecimiento del estado (CONAPO 2023)", "2026", "Estimado"))
    except Exception:
        lec.demografia = None  # sin datos INEGI la lectura sigue completa
    return lec


# ── Regreso desde Stripe ──────────────────────────────────────────────────────
qp = st.query_params
sid = qp.get("session_id", "")


def activar_pago(r: dict):
    """Deja activo lo que confirmó Stripe, aunque ya solo queden análisis guardados."""
    ss.codigo, ss.plan, ss.restantes = r["codigo"], r["plan"], r["restantes"]
    ss.guardados = r.get("guardados") or []


if qp.get("pago") == "ok" and sid and ss.get("_sid_revisado") != sid:
    ss["_sid_revisado"] = sid      # una sola consulta a Stripe por visita, no en cada clic
    if limites.permitir(f"regreso:{ss.visita}", 10, 3600) and limites.permitir("regreso", 600, 3600):
        rp = pagos.verificar(sid)
    else:
        rp = {"ok": False, "mensaje": "Demasiados intentos. Espera unos minutos y recarga la página."}
    ss.pop("_aviso_pago", None)
    if rp["ok"]:
        activar_pago(rp)
        if not ss.get("_compra_registrada") and not rp.get("guardados"):   # al reabrir no es otra compra
            ss["_compra_registrada"] = True
            # event_id = sesión de Stripe: Meta no cuenta doble si el Pixel también la envía
            meta.evento("Purchase", valor=PRECIOS.get(rp["plan"]), contenido=f"paquete_{rp['plan']}", event_id=sid)
        st.success(f"**{rp['mensaje']}** Ya puedes analizar tus ubicaciones. Guarda el enlace de esta página y no lo "
                   "compartas: con él vuelves a tus análisis aunque cierres el navegador. También puedes reactivarlo con "
                   "tu correo y el nombre del titular.")
    elif rp.get("guardados"):
        activar_pago(rp)
        ss["_aviso_pago"] = "Ya usaste todas las ubicaciones de este paquete. Puedes volver a abrir tus análisis aquí abajo."
    else:
        ss["_aviso_pago"] = (rp["mensaje"] + " También puedes activarlo con tu correo de compra en "
                             "**¿Ya pagaste? Activa tu paquete**.")
elif qp.get("pago") == "ok" and not sid and not tiene_pago():
    st.info("**¡Gracias por tu compra!** Escribe abajo, en **¿Ya pagaste? Activa tu paquete**, el correo con el que "
            "pagaste en Stripe y tu paquete se activa al momento.")
if ss.get("_aviso_pago") and not tiene_pago():
    st.warning(ss["_aviso_pago"])

# Instagram, Facebook y TikTok abren las ligas en su propio navegador, que no siempre deja descargar archivos
try:
    _agente = st.context.headers.get("User-Agent", "")
except Exception:
    _agente = ""
if any(x in _agente for x in ("Instagram", "FBAN", "FBAV", "musical_ly", "BytedanceWebview", "TikTok")):
    st.info("Estás dentro del navegador de una red social. Para pagar y descargar tu reporte sin problemas, toca el menú "
            "**⋯** y elige **Abrir en Safari** o **Abrir en Chrome**.")

# ══════════════════════════════════════════════════════════════════════════════
# ENCABEZADO
# ══════════════════════════════════════════════════════════════════════════════
SOCIOS = socios_mod.cargar(cfg("SOCIOS_JSON"), DEMO)
if qp.get("socio", "").lower() in SOCIOS:
    ss.socio_clave = qp.get("socio").lower()
SOCIO = SOCIOS.get(ss.get("socio_clave", ""))
MODO_SOCIO = SOCIO is not None and ss.codigo == f"SOCIO:{SOCIO.clave}"

if SOCIO:   # los socios siguen mostrando su propio logo
    c_logo, c_tag = st.columns([1, 2.4])
    with c_logo:
        logo = SOCIO.logo if SOCIO.logo.startswith("http") else SOCIO.logo_ruta
        if logo:
            st.image(logo, width=190)
        else:
            st.markdown(f"<span class='mk-logo'>{SOCIO.nombre}</span>", unsafe_allow_html=True)
    with c_tag:
        st.markdown(f"<div class='mk-lema' style='text-align:right;padding-top:14px'>{SOCIO.nombre} · análisis con "
                    "tecnología 4site</div>", unsafe_allow_html=True)
elif ss.lectura is None:   # en el tablero el nombre ya va en su barra superior
    st.markdown(f"<div class='mk-top'>{marca.logo_html()}<span class='mk-lema'>{marca.MARCA['lema']}</span></div>",
                unsafe_allow_html=True)

if DEMO and ss.lectura is None:
    st.info("**Modo demostración.** Usa datos grabados el 24/11/2026. Direcciones disponibles (giro Cafetería, "
            "o Farmacia para la de Oaxaca):  \n• Av. Miguel Hidalgo Pte 300, Centro, Toluca, Estado de Mexico  \n"
            "• Calle Jesus Carranza 200, Moderna de la Cruz, Toluca, Estado de Mexico  \n"
            "• Calle Hidalgo 5, Centro, Santiago Pinotepa Nacional, Oaxaca  \nCódigos de prueba: BASICO-TEST, COMPLETO-TEST, PRO-TEST"
            + ("  \nSocio de prueba: abre `?socio=inmobiliaria-demo` y usa el código SOCIO-DEMO-2026" if SOCIOS else ""))

if ss.lectura is None and MODO_SOCIO:
    st.title(f"Análisis de ubicación · {SOCIO.nombre}")
    st.markdown(f"Plan {SOCIO.plan}: te quedan **{ss.restantes}** reporte(s) este mes. Analiza los locales de tu "
                "cliente (cualquier giro) y descarga el PDF con tu logo.")
elif ss.lectura is None and tiene_pago():
    st.title("Analiza tu siguiente ubicación")
    _pq = paquete_activo()
    st.markdown(f"Tu paquete **{_pq.nombre}** está activo: te quedan **{ss.restantes}** ubicación(es)."
                + (" Cada ubicación que analices se agrega a tu reporte con una comparación lado a lado."
                   if _pq.tiene(planes.COMPARACION) else ""))
elif ss.lectura is None and SOCIO:
    st.title(f"Análisis de ubicación · {SOCIO.nombre}")
    st.markdown("Escribe tu código de acceso para empezar.")
elif ss.lectura is None and not (ss.get("modo") or qp.get("modo")):
    st.markdown("""<div class='mk-hero'>
<div class='mk-eyebrow'>Para negocios en México</div>
<h1>Revisa la zona<br>antes de firmar.</h1>
<div class='mk-sub'><b>Valida una ubicación</b>, descubre <b>qué negocio conviene</b> en ella o encuentra
<b>las mejores zonas</b> para tu giro. Tu primera consulta es gratis y sin registro.</div>
<div class='mk-checks'><span>Google Maps e INEGI</span><span>Explicado sin tecnicismos</span><span>Resultado en 1 minuto</span></div>
</div>""", unsafe_allow_html=True)

def bloque_codigo():
    titulo_codigo = "Código de acceso del socio" if SOCIO else "¿Ya pagaste? Activa tu paquete"
    with st.expander(titulo_codigo, expanded=(bool(qp.get("pago") == "ok") or bool(SOCIO)) and not tiene_pago()):
        cc1, cc2 = st.columns([3, 1])
        with cc1:
            cod = st.text_input("Código", value="" if ss.codigo.startswith(("STRIPE:", "SOCIO:")) else ss.codigo,
                                placeholder=("Código del socio" if SOCIO else
                                             "Correo con el que pagaste, o tu código (4SITE-…)"),
                                label_visibility="collapsed", max_chars=200)
            titular = (st.text_input("Nombre del titular de la tarjeta", key="titular", max_chars=120,
                                     help="Como lo escribiste al pagar. Así nadie más puede usar tu paquete con tu correo.")
                       if "@" in cod and not SOCIO else "")
        with cc2:
            if st.button("Activar", use_container_width=True):
                correo = cod.strip().lower()
                if not (limites.permitir(f"activar:{ss.visita}", 8, 900) and limites.permitir("activar", 300, 3600)
                        and ("@" not in correo or limites.permitir(f"correo:{correo}", 6, 3600))):
                    st.error("Demasiados intentos. Espera unos minutos y vuelve a probar.")
                elif SOCIO and codigos_iguales(cod, SOCIO.codigo):
                    quedan = socios_mod.restantes(SOCIO)
                    if quedan:
                        ss.codigo, ss.plan, ss.restantes = f"SOCIO:{SOCIO.clave}", "socio", quedan
                        st.rerun()
                    else:
                        st.error(f"Ya usaste los {SOCIO.cupo_mensual} reportes de este mes. Escríbenos para ampliar tu plan.")
                elif "@" in cod and not SOCIO:
                    r = pagos.buscar_por_correo(cod, titular)
                    if r["ok"] or r.get("guardados"):
                        activar_pago(r)
                        ss["_aviso_pago"] = "" if r["ok"] else r["mensaje"] + " Puedes volver a abrir tus análisis."
                        st.rerun()
                    else:
                        st.error(r["mensaje"])
                else:
                    r = accesos.validar(cod)
                    if r["ok"]:
                        ss.codigo, ss.plan, ss.restantes = cod.strip().upper(), r["plan"], r["restantes"]
                        ss.guardados, ss["_aviso_pago"] = [], ""
                        st.success(r["mensaje"])
                    else:
                        st.error(r["mensaje"])
        if tiene_pago():
            st.caption(f"Paquete {paquete_activo().nombre} activo · te quedan {ss.restantes} "
                       + ("reporte(s) este mes." if MODO_SOCIO else "ubicación(es)."))
    if tiene_pago() and pase_temporal(ss.codigo):
        _ops = ["basico", "completo", "pro"]
        _ver = st.radio("Clave temporal: ver la app con el paquete", _ops, index=_ops.index(ss.plan), horizontal=True,
                           format_func=lambda k: planes.PLANES[k].nombre, key="pase_paquete")
        if _ver != ss.plan:     # repinta todo, también lo que ya salió arriba
            ss.plan = _ver
            st.rerun()


INICIO = ss.lectura is None and not (ss.get("modo") or qp.get("modo")) and not SOCIO and not tiene_pago()
if not INICIO:
    bloque_codigo()

MODOS = {
    "validar": ("Validar mi idea", "Ya tengo el giro y la ubicación. ¿Funcionaría ahí?"),
    "recomendar": ("¿Qué negocio pongo aquí?", "Tengo la ubicación, no el giro. Comparamos 15 giros ahí. "
                                                   f"Desde el paquete Básico (${PRECIOS['basico']:,})."),
    "zonas": ("¿Dónde abrir o reubicarme?", "Tengo el giro y busco zona, o voy a cerrar y quiero moverme. "
                                            "Exclusivo del paquete Pro."),
}
_IC = {  # íconos de línea, mismo trazo para los tres
    "validar": ("#E8F7EE", "#1F9D57", "<path d='M5 12.5l4.2 4.2L19 7'/>"),
    "recomendar": ("#FFF4E0", "#D98A1F", "<path d='M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.6.5 1.1 1.3 1.1 2.2h5c0-.9.5-1.7 1.1-2.2A6 6 0 0 0 12 3z'/>"),
    "zonas": ("#E8F1FC", "#0071E3", "<path d='M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0C18.5 15.4 12 21 12 21z'/><circle cx='12' cy='10' r='2.3'/>"),
}


def icono_modo(k: str) -> str:
    fondo, color, trazo = _IC[k]
    return (f"<div class='mk-card-ic' style='background:{fondo}'><svg width='24' height='24' viewBox='0 0 24 24' "
            f"fill='none' stroke='{color}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{trazo}</svg></div>")
RADIOS_BUSQUEDA = {2000: "2 km a la redonda", 3000: "3 km a la redonda", 5000: "5 km a la redonda"}
if qp.get("modo") in MODOS and not ss.get("modo"):
    ss.modo = qp.get("modo")
ss.setdefault("modo", None)
ss.setdefault("res_giros", None)
ss.setdefault("res_zonas", None)


def giro_fijo() -> str | None:
    """Giro al que está amarrado el paquete (Básico y Completo), también al volver otro día."""
    if paquete_comprado().tiene(planes.GIRO_LIBRE):
        return None
    if ss.locales_pagados:
        return ss.locales_pagados[0].giro_key
    return next((x["giro"] for x in ss.guardados if x["giro"] in GIROS), None) if tiene_pago() else None


def registro_de(lec) -> str:
    """Lo mínimo para volver a abrir este análisis otro día (se guarda en el pago, en Stripe)."""
    u = lec.ubicacion
    return json.dumps({"giro": lec.giro_key, "lat": round(u.lat, 6), "lng": round(u.lng, 6), "radio": lec.radio,
                       "dir": u.direccion[:150], "calle": u.calle[:60], "col": u.colonia[:50], "mun": u.municipio[:50],
                       "edo": u.estado[:40]}, ensure_ascii=False, separators=(",", ":"))


def _ya_abierto(g: dict) -> bool:
    return any(l.giro_key == g["giro"] and _distancia_m(l.ubicacion.lat, l.ubicacion.lng, g["lat"], g["lng"]) < 2
               for l in ss.locales_pagados)


def mostrar_guardados():
    """Análisis pagados en otra visita: se reabren sin descontar ubicaciones (el celular cierra la página solo)."""
    pend = [g for g in ss.guardados if g["giro"] in GIROS and not _ya_abierto(g)]
    if not pend:
        return
    with st.container(border=True):
        st.markdown("**Tus análisis pagados.** Vuelve a abrirlos sin gastar otra ubicación; los datos se consultan de nuevo.")
        for i, g in enumerate(pend):
            lugar_txt = str(g.get("dir") or f"{g['lat']:.5f}, {g['lng']:.5f}")
            if st.button(f"{GIROS[g['giro']]['nombre']} · {lugar_txt[:70]}", key=f"guardado_{i}", use_container_width=True):
                if not limites.permitir(f"reabrir:{ss.codigo}", 30, 86400):
                    st.error("Ya abriste tus análisis muchas veces hoy. Vuelve a intentar mañana.")
                    return
                ub = Ubicacion(g["lat"], g["lng"], lugar_txt, "exacta", calle=str(g.get("calle", "")),
                               colonia=str(g.get("col", "")), municipio=str(g.get("mun", "")), estado=str(g.get("edo", "")))
                try:
                    with st.spinner("Abriendo tu análisis…"):
                        lec = correr_analisis(g["giro"], ub, g["radio"] if g.get("radio") in RADIOS else 500)
                except ErrorDatos as e:
                    st.error(MENSAJES_ERROR.get(e.tipo, "No pudimos abrir el análisis. Intenta de nuevo."))
                    return
                ss.giro, ss.lectura = g["giro"], lec
                ss.locales_pagados.append(lec)
                st.rerun()


def ejecutar_analisis(giro_key: str, ub: Ubicacion, radio: int, punto=None, ub_original: Ubicacion | None = None):
    """Analiza un punto con Google + INEGI, descuenta la ubicación si hay pago y abre el tablero."""
    if not tiene_pago() and not DEMO:
        if not limites.permitir(f"gratis:{ss.visita}", GRATIS_POR_VISITA, 86400):
            st.warning(f"Ya usaste tus {GRATIS_POR_VISITA} consultas gratis de hoy. Para seguir, elige un paquete desde "
                       f"${PRECIOS['basico']:,}.")
            return
        if not limites.permitir("gratis", GRATIS_POR_DIA, 86400):
            st.warning("Hoy se agotaron las consultas gratis. Vuelve mañana o elige un paquete: esas no se detienen.")
            return
    try:
        with st.status("Revisando la ubicación…", expanded=True) as stt:
            if DEMO and radio > 500:
                raise ErrorDatos("offline", "radio no grabado")
            base = ub_original or ub
            if punto and DEMO and _distancia_m(base.lat, base.lng, *punto) <= 200:
                st.write("Demostración: usamos el punto grabado de esta dirección.")
                ub = base
            elif punto:
                st.write("Ubicando el punto que marcaste…")
                ub = ubicacion_del_punto(base, *punto)
            st.write("Buscando negocios de tu giro alrededor…")
            lec = correr_analisis(giro_key, ub, radio)
            st.write("Revisando qué hay cerca que atraiga clientes…")
            st.write("Preparando tu tablero…")
            stt.update(label="Listo", state="complete")
        ss.giro = giro_key
        ss.lectura = lec
        if tiene_pago():
            if MODO_SOCIO:
                descontado = socios_mod.registrar_uso(SOCIO)
            else:
                descontado = (pagos if PagosStripe.es_codigo(ss.codigo) else accesos).consumir(ss.codigo, registro_de(lec))
            if descontado:
                ss.restantes -= 1
                ss.locales_pagados.append(lec)
            else:   # se gastaron en otra pestaña o teléfono con el mismo paquete
                ss.restantes = 0
                lec.avisos.append("Tu paquete ya no tiene ubicaciones: se usaron en otra pestaña o dispositivo. Este "
                                  "análisis se muestra en versión gratis.")
        if not ss.ev_vista:
            meta.evento("ViewContent", contenido=f"lectura:{giro_key}")
            ss.ev_vista = True
        st.rerun()
    except ErrorDatos as e:
        st.error(MENSAJES_ERROR.get(e.tipo, "No pudimos completar el análisis.")
                 + " No te mostramos un resultado incompleto para no confundirte."
                 + (" No se descontó ninguna ubicación de tu código." if tiene_pago() else ""))


def punto_sin_google(ub: Ubicacion, punto) -> Ubicacion:
    """Para los modos con datos de INEGI no hace falta la dirección del punto: solo sus coordenadas."""
    import dataclasses
    if not punto:
        return ub
    return dataclasses.replace(ub, lat=punto[0], lng=punto[1], precision="exacta",
                               direccion=f"Punto marcado ({punto[0]:.5f}, {punto[1]:.5f}) cerca de {ub.direccion}")


def mostrar_giros(ub: Ubicacion, res: dict):
    st.markdown("<div class='fs-paso' style='margin-top:1.2rem'>Resultado</div>", unsafe_allow_html=True)
    st.subheader("Qué negocio conviene en este punto")
    st.markdown(f"A {res['radio']} m viven unas **{res['poblacion']:,} personas** (Censo 2020). Para cada giro "
                f"comparamos cuántas personas hay por cada negocio aquí contra el promedio de "
                f"**{res['municipio'] or 'tu municipio'}**. Más personas por negocio = menos competido.")
    ic = res.get("intensidad_comercial")
    if ic and ic >= 2:
        st.info(f"**Zona comercial o de paso.** Aquí hay {ic:.0f} veces más negocios por habitante que en el promedio "
                "del municipio: la gente viene de fuera a comprar o a trabajar. Por eso casi todos los giros salen "
                "\"competidos\" contra los vecinos. Usa el orden de la lista (de menos a más competido) y valida el "
                "que te interese: ahí sí contamos lo que atrae gente.")
    elif res["poblacion"] < 1500:
        st.warning("Aquí vive poca gente. Si el punto está en una zona de oficinas, comercios o paso, la demanda depende "
                   "de quien trabaja o pasa por ahí, y esta comparación se queda corta.")
    pq = paquete_activo() if tiene_pago() else paquete_comprado()
    fijo = giro_fijo()
    n_vis = len(res["giros"]) if pq.giros is None else pq.giros

    def fila(f, i):
        with st.container(border=True):
            c1, c2, c3 = st.columns([2.2, 2.2, 1.3])
            with c1:
                st.markdown(f"**{i}. {f['nombre']}**  \n<span style='color:{f['color']};font-weight:800'>● Oportunidad "
                            f"{f['nivel'].lower()}</span>", unsafe_allow_html=True)
            with c2:
                aqui = f"{f['hab_por_negocio']:,}" if f["hab_por_negocio"] else "sin competidores"
                mun = f"{f['hab_por_negocio_mun']:,}" if f["hab_por_negocio_mun"] else "—"
                st.markdown(f"<span class='fs-muted'>{f['n']} competidor(es) a {res['radio']} m<br>Personas por negocio: "
                            f"<b>{aqui}</b> · municipio {mun}</span>", unsafe_allow_html=True)
            with c3:
                dis = fijo is not None and f["giro"] != fijo
                if st.button("Validar aquí", key=f"val_{f['giro']}", use_container_width=True, disabled=dis,
                             help="Análisis completo de este giro en este punto (competencia en Google Maps, "
                                  "atractores, población). Usa tu ubicación gratis o una de tu reporte."):
                    ejecutar_analisis(f["giro"], ub, res["radio"])

    for i, f in enumerate(res["giros"][:min(6, n_vis)]):
        fila(f, i + 1)
    if n_vis > 6:
        with st.expander(f"Ver los otros {n_vis - 6} giros"):
            for i, f in enumerate(res["giros"][6:n_vis]):
                fila(f, i + 7)
    elif len(res["giros"]) > n_vis:
        st.markdown(f"<div class='pq-lock'>🔒 <b>{len(res['giros']) - n_vis} giros más</b> comparados en este punto, "
                    f"del más al menos conveniente. Se abren desde el paquete <b>Básico (${PRECIOS['basico']:,})</b>."
                    "</div>", unsafe_allow_html=True)
    with st.expander("¿Cómo se calcula y qué tan confiable es?"):
        st.markdown("**Personas por negocio** = gente que vive a la redonda (INEGI, Censo 2020 por manzana) ÷ negocios "
                    "de ese giro registrados en el DENUE de INEGI (11/2026); si no hay ninguno, contamos 1 para no "
                    "exagerar. Lo comparamos con el mismo número en todo tu "
                    "municipio: **Alta** si aquí hay al menos 40% más personas por negocio, **Baja** si hay 20% menos.  \n"
                    "No mide gente de paso ni a quien trabaja en la zona, y el DENUE puede tener negocios cerrados o "
                    "faltar los muy nuevos. Úsalo para elegir qué giros revisar a fondo, no para decidir solo con esto.")
        st.caption("OBSERVADO: población y negocios registrados. INTERPRETACIÓN: la comparación y los niveles.")


def mostrar_zonas(ub: Ubicacion, res: dict):
    st.markdown("<div class='fs-paso' style='margin-top:1.2rem'>Resultado</div>", unsafe_allow_html=True)
    st.subheader(f"Zonas con más oportunidad para {res['giro_nombre'].lower()}")
    if not res["zonas"]:
        st.warning("No encontramos zonas con suficiente población urbana en esa área. Prueba con un área más grande o "
                   "con otra ciudad.")
        return
    mun = res["hab_por_negocio_mun"]
    st.markdown(f"Revisamos {res['evaluadas']} puntos con al menos 2,000 vecinos a {res['captacion']} m. En "
                f"**{res['municipio'] or 'tu municipio'}** hay en promedio **{mun:,} personas por cada negocio** de tu giro"
                if mun else f"Revisamos {res['evaluadas']} puntos con al menos 2,000 vecinos.")
    pq = paquete_activo() if tiene_pago() else paquete_comprado()
    visibles = len(res["zonas"]) if pq.zonas is None else min(pq.zonas, len(res["zonas"]))
    components.html(tablero.mapa_zonas_html(ub.lat, ub.lng, res, visibles), height=430)
    for i, z in enumerate(res["zonas"][:visibles]):
        with st.container(border=True):
            c1, c2, c3 = st.columns([2.2, 2.4, 1.3])
            with c1:
                st.markdown(f"**Zona {i + 1}**  \n<span style='color:{z['color']};font-weight:800'>● Oportunidad "
                            f"{z['nivel'].lower()}</span> <span class='fs-muted'>· a {z['dist_centro'] / 1000:.1f} km del "
                            f"centro</span>", unsafe_allow_html=True)
            with c2:
                hpn = f"{z['hab_por_negocio']:,} personas por negocio" if z["hab_por_negocio"] else "sin competidores registrados"
                st.markdown(f"<span class='fs-muted'>{z['poblacion']:,} vecinos · {z['competidores']} competidor(es)<br>"
                            f"{hpn}{' · NSE ' + z['nse'] if z['nse'] else ''}</span>", unsafe_allow_html=True)
            with c3:
                if st.button("Analizar esta zona", key=f"zona_{i}", use_container_width=True,
                             help="Abre el tablero completo en el centro de esta zona. Después puedes mover el punto."):
                    ejecutar_analisis(res["giro"], ub, 500, punto=(z["lat"], z["lng"]), ub_original=ub)
    if len(res["zonas"]) > visibles:
        faltan = len(res["zonas"]) - visibles
        sig = "se abren con el paquete <b>Pro (${:,})</b>, que también busca hasta 5 km".format(PRECIOS["pro"])
        st.markdown(f"<div class='pq-lock'>🔒 <b>{faltan} zona(s) más</b> con buena oportunidad para tu giro: {sig}."
                    "</div>", unsafe_allow_html=True)
    with st.expander("¿Cómo se calcula?"):
        st.markdown(f"Dividimos el área en puntos cada 350 m. Para cada punto contamos la gente que vive a "
                    f"{res['captacion']} m (INEGI, Censo 2020) y los negocios de tu giro registrados en el DENUE (INEGI, "
                    "11/2026). Ordenamos por **personas por negocio** comparado con el promedio del municipio y dejamos "
                    "solo zonas separadas al menos 1 km. El NSE es estimado con la regla AMAI (aproximado).  \n"
                    "No mide gente de paso ni rentas. Es para saber **dónde buscar local**; después valida cada local.")


# ══════════════════════════════════════════════════════════════════════════════
# INICIO: ¿QUÉ NECESITAS? → GIRO → UBICACIÓN
# ══════════════════════════════════════════════════════════════════════════════
if ss.lectura is None:
    mostrar_guardados()
    if not ss.modo:
        st.markdown("<div class='mk-sec'>¿Qué necesitas?</div>", unsafe_allow_html=True)
        cols = st.columns(3, gap="medium")
        for col, (k, (t, d)) in zip(cols, MODOS.items()):
            with col, st.container(border=True):
                st.markdown(f"{icono_modo(k)}<div class='mk-card-t'>{t}</div><div class='mk-card-d'>{d}</div>",
                            unsafe_allow_html=True)
                if st.button("Empezar", key=f"modo_{k}", use_container_width=True,
                             type="primary" if k == "validar" else "secondary"):
                    ss.modo = k
                    st.rerun()
        if not SOCIO:
            muestra = os.path.join(BASE, "assets", "reporte_muestra_4site.pdf")
            st.write("")
            _, cm, _ = st.columns([1, 1.2, 1])
            with cm:
                if os.path.exists(muestra):
                    with open(muestra, "rb") as f:
                        st.download_button("Ver un reporte de ejemplo", f.read(), "reporte_muestra_4site.pdf",
                                           "application/pdf", use_container_width=True)
        if INICIO:
            st.write("")
            with st.expander("Paquetes y precios: qué incluye cada uno"):
                st.markdown(planes.tabla_html("gratis", PRECIOS, ligas_compra()), unsafe_allow_html=True)
                st.caption("Empieza gratis: el paquete lo eliges después de ver tu primer resultado.")
            bloque_codigo()
        st.stop()

    t_modo, d_modo = MODOS[ss.modo]
    cm1, cm2 = st.columns([3, 1])
    with cm1:
        st.markdown(f"<div style='display:flex;gap:14px;align-items:center'>{icono_modo(ss.modo)}<div>"
                    f"<div class='mk-card-t'>{t_modo}</div><div class='fs-muted'>{d_modo}</div></div></div>",
                    unsafe_allow_html=True)
    with cm2:
        if st.button("Cambiar", use_container_width=True, help="Volver a elegir qué necesitas"):
            ss.modo, ss.candidatos, ss.res_giros, ss.res_zonas = None, None, None, None
            if "modo" in st.query_params:
                del st.query_params["modo"]
            st.rerun()

    _CANDADO_MODO = {"zonas": (planes.ZONAS, "pro", "Exclusivo del paquete Pro",
                               "Busca en tu ciudad las zonas donde tu giro tiene más gente por negocio, hasta 5 km a "
                               "la redonda, con datos de INEGI."),
                     "recomendar": (planes.GIROS, "basico", "Desde el paquete Básico",
                                    "Comparamos 15 giros en tu ubicación con datos de INEGI y te decimos cuáles tienen más "
                                    "oportunidad ahí.")}
    if ss.modo in _CANDADO_MODO and not paquete_activo().tiene(_CANDADO_MODO[ss.modo][0]):
        _f, _k, _tit, _desc = _CANDADO_MODO[ss.modo]
        _pl = planes.PLANES[_k]
        with st.container(border=True):
            st.markdown(f"<div class='mk-card-t'>🔒 {_tit} · ${PRECIOS[_k]:,} MXN</div>"
                        f"<div class='fs-muted'>{_desc}</div><ul class='mk-checks' style='text-align:left'>"
                        + "".join(f"<li>{x}</li>" for x in _pl.incluye) + "</ul>", unsafe_allow_html=True)
            liga = ligas_compra().get(_k)
            if liga:
                st.link_button(f"Comprar {_pl.nombre} · ${PRECIOS[_k]:,}", liga, type="primary",
                               use_container_width=True)
            st.caption(f"¿Ya compraste el {_pl.nombre}? Activa tu código arriba. Mientras tanto puedes "
                       "**Validar mi idea** gratis.")
        st.stop()

    pide_giro = ss.modo in ("validar", "zonas")
    total_pasos = 2 if pide_giro else 1
    if pide_giro:
        st.markdown("<div class='fs-paso'>Paso 1 de 2</div>", unsafe_allow_html=True)
        st.subheader("¿Qué negocio quieres abrir?" if ss.modo == "validar" else "¿Qué negocio quieres abrir o mover?")
        opciones = list(GIROS.keys())
        if "giro_sel" not in ss:
            ss.giro_sel = ss.giro
        bloqueado = giro_fijo() is not None
        if bloqueado:
            ss.giro_sel = giro_fijo()
        giro = st.selectbox("Giro", opciones, index=None, key="giro_sel", disabled=bloqueado,
                            format_func=lambda k: GIROS[k]["nombre"], placeholder="Elige tu giro",
                            label_visibility="collapsed")
        if bloqueado:
            st.caption("Tu paquete compara ubicaciones del mismo giro. Para mezclar giros está el paquete Pro.")
        else:
            st.caption("¿No aparece tu giro? Elige el más parecido o "
                       f"[escríbenos]({contacto_link('Mi giro no aparece en 4site')}) y lo revisamos.")
        if giro:
            ss.giro = giro
            st.markdown(f"<span class='fs-muted'>{MODO_EXPLICACION[GIROS[giro]['modo']]}</span>", unsafe_allow_html=True)

    st.markdown(f"<div class='fs-paso' style='margin-top:1rem'>Paso {total_pasos} de {total_pasos}</div>",
                unsafe_allow_html=True)
    st.subheader("¿En qué ciudad, colonia o calle buscas?" if ss.modo == "zonas" else "¿Cuál es la ubicación?")
    with st.form("buscar"):
        texto = st.text_input("Dirección", placeholder=("Colonia y ciudad, o una calle de referencia" if ss.modo == "zonas"
                                                        else "Calle y número, colonia, ciudad"),
                              help="También puedes pegar un enlace de Google Maps o coordenadas (19.4326, -99.1332).",
                              label_visibility="collapsed", max_chars=600)
        st.caption("Mientras más completa la dirección, más preciso el resultado. También puedes pegar un enlace "
                   "de Google Maps.")
        buscar = st.form_submit_button("Buscar dirección", type="primary", use_container_width=True)
    if buscar:
        ss.candidatos, ss.ubicacion, ss.res_giros, ss.res_zonas = None, None, None, None
        if pide_giro and not ss.giro:
            st.warning("Primero elige qué negocio quieres abrir (paso 1).")
        elif len((texto or "").strip()) < 6:
            st.warning("Escribe la dirección: calle y número, colonia y ciudad.")
        elif not DEMO and not (limites.permitir(f"buscar:{ss.visita}", 40, 3600) and limites.permitir("buscar", 1500, 86400)):
            st.warning("Hiciste muchas búsquedas seguidas. Espera un rato y vuelve a intentar.")
        else:
            try:
                with st.spinner("Buscando la dirección…"):
                    coords = extraer_coordenadas(texto)
                    if coords:
                        ss.candidatos = [fuente.geocodificar_inversa(*coords)]
                    else:
                        ss.candidatos = fuente.geocodificar(texto)
                if not ss.candidatos:
                    st.error("No encontramos esa dirección. Prueba con calle, número, colonia y ciudad "
                             "(ej. *Av. Juárez 120, Centro, Toluca*) o pega el enlace de Google Maps.")
                    ss.candidatos = None
            except ErrorDatos as e:
                st.error(MENSAJES_ERROR.get(e.tipo, "Algo falló al buscar la dirección. Intenta de nuevo."))

    if ss.candidatos:
        cand = [c for c in ss.candidatos if c.pais in ("MX", "")]
        if not cand:
            st.error("Esa dirección está fuera de México. Por ahora 4site solo cubre ubicaciones en México.")
            st.stop()
        if len(cand) > 1:
            idx = st.radio("Encontramos varias coincidencias. ¿Cuál es?", range(len(cand)),
                           format_func=lambda i: cand[i].direccion)
        else:
            idx = 0
        ub = cand[idx]
        clave_pt = f"pt_{ub.lat:.6f}_{ub.lng:.6f}"
        if ss.get("pt_clave") != clave_pt:      # nueva dirección: el punto vuelve al de la búsqueda
            ss.pt_clave, ss.punto = clave_pt, None
        general = ub.precision == "general" and ss.modo != "zonas"
        if general:
            st.warning(f"Solo encontramos \"{ub.direccion}\", sin calle. **Da clic en el mapa justo donde está "
                       "el local** (acércate con + hasta ver las calles).")
        else:
            st.markdown(f"**Encontramos:** {ub.direccion}")
            st.caption("**Da clic en el mapa** para mover el centro de la búsqueda." if ss.modo == "zonas" else
                       "**Da clic en el mapa sobre el local exacto** si el punto no está bien. Analizamos el punto "
                       "marcado, no solo la dirección escrita.")
        if ss.modo == "zonas":
            radios_ok = [r for r in RADIOS_BUSQUEDA if r < 5000 or paquete_activo().tiene(planes.ZONAS_5KM)]
            radio = st.radio("¿Qué tan lejos buscamos?", radios_ok, index=1,
                             format_func=lambda r: RADIOS_BUSQUEDA[r], horizontal=True, key="radio_busqueda")
            if len(radios_ok) < len(RADIOS_BUSQUEDA):
                st.caption(f"Búsqueda a 5 km: paquete Pro (${PRECIOS['pro']:,}).")
        else:
            radio = st.radio("Área de estudio", list(RADIOS), index=list(RADIOS).index(ss.get("radio", 500)),
                             format_func=lambda r: RADIOS[r], horizontal=True, key="radio_previo",
                             help="Cambia lo que ves en el mapa, la competencia, lo que atrae gente y quién vive "
                                  "alrededor. El Índice 4site se calcula siempre igual para poder comparar locales.")
            ss.radio = radio
        if DEMO and ss.modo == "validar":
            st.caption("Modo demostración: analiza sin mover el punto y con 300 o 500 m (solo eso está grabado).")
        lat_p, lng_p = ss.punto or (ub.lat, ub.lng)
        m = folium.Map(location=[lat_p, lng_p], zoom_start=13 if (general and not ss.punto) else 16,
                       tiles=None, control_scale=True)
        folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
                         attr="Tiles © Esri — Esri, HERE, Garmin, © OpenStreetMap", name="Calles",
                         max_zoom=19).add_to(m)
        if not (general and not ss.punto):
            d = radio * 1.15 / 111_000
            dl = d / max(0.2, __import__("math").cos(__import__("math").radians(lat_p)))
            m.fit_bounds([[lat_p - d, lng_p - dl], [lat_p + d, lng_p + dl]])
        folium.Circle([lat_p, lng_p], radius=radio, color="#2A6FDB", weight=1.5, fill=True, fill_opacity=.06,
                      dash_array="6 6", tooltip="Área de búsqueda" if ss.modo == "zonas" else
                      f"Área de estudio: {RADIOS[radio]}").add_to(m)
        if not (general and not ss.punto):
            folium.Marker([lat_p, lng_p], tooltip="Centro de la búsqueda" if ss.modo == "zonas" else "Tu local",
                          icon=folium.Icon(color="darkblue", icon="star")).add_to(m)
        salida = st_folium(m, height=380, use_container_width=True, returned_objects=["last_clicked"],
                           key=f"mapa_{clave_pt}_{ss.modo}")
        clic = (salida or {}).get("last_clicked")
        if clic and (round(clic["lat"], 6), round(clic["lng"], 6)) != tuple(round(v, 6) for v in (ss.punto or (0, 0))):
            ss.punto = (clic["lat"], clic["lng"])
            ss.res_giros, ss.res_zonas = None, None
            st.rerun()
        if ss.punto:
            movido = _distancia_m(ub.lat, ub.lng, *ss.punto)
            st.caption(f"📍 Punto marcado: {ss.punto[0]:.5f}, {ss.punto[1]:.5f}"
                       + (f" · a {movido:,.0f} m de la dirección escrita" if not general else ""))
        elif ub.precision == "aproximada" and ss.modo != "zonas":
            st.warning("Solo pudimos ubicar la zona, no el local exacto. Da clic en el mapa sobre el local.")
        elif ub.precision == "calle" and ss.modo != "zonas":
            st.caption("Ubicamos la calle; el punto puede variar unos metros. Ajústalo con un clic si hace falta.")
        listo = bool(ss.punto) or not general

        if ss.modo == "validar":
            etiqueta = ("Analizar el punto marcado con reporte completo" if tiene_pago()
                        else "Analizar el punto marcado gratis")
            if st.button(etiqueta, type="primary", use_container_width=True, disabled=not listo):
                ejecutar_analisis(ss.giro, ub, radio, punto=ss.punto)
        elif ss.modo == "recomendar":
            if st.button("Ver qué negocio conviene aquí", type="primary", use_container_width=True,
                         disabled=not listo):
                p = punto_sin_google(ub, ss.punto)
                with st.spinner("Comparando 15 giros con datos de INEGI…"):
                    res = denue.oportunidad_giros(p.lat, p.lng, radio) if denue.disponible() else None
                if res is None:
                    st.error("Todavía no tenemos los datos de INEGI para este estado. Usa **Validar mi idea**.")
                else:
                    ss.res_giros = (p, res)
            if ss.res_giros:
                mostrar_giros(*ss.res_giros)
        else:
            if st.button("Buscar las mejores zonas", type="primary", use_container_width=True,
                         disabled=not ss.giro):
                p = punto_sin_google(ub, ss.punto)
                with st.spinner("Revisando cada zona con datos de INEGI…"):
                    res = denue.zonas(ss.giro, p.lat, p.lng, radio) if denue.disponible() else None
                if res is None:
                    st.error("Todavía no tenemos los datos de INEGI para esta zona.")
                else:
                    ss.res_zonas = (p, res)
            if ss.res_zonas:
                mostrar_zonas(*ss.res_zonas)
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# RESULTADOS
# ══════════════════════════════════════════════════════════════════════════════
def vista(l, radio):
    """Lectura recortada al radio elegido, con su demografía INEGI (se guarda para no recalcular)."""
    v = vista_radio(l, radio)
    cache = ss.setdefault("demo_cache", {})
    if (l.uid, radio) not in cache:
        try:
            cache[(l.uid, radio)] = inegi.consultar(l.ubicacion.lat, l.ubicacion.lng, radio)
        except Exception:
            cache[(l.uid, radio)] = None
    v.demografia = cache[(l.uid, radio)]
    v.fuentes = [f for f in l.fuentes if not f[0].startswith("Personas, hogares")]
    if v.demografia is not None and not v.demografia.vacio:
        v.fuentes.append((f"Personas, hogares, edades y viviendas a {radio} m", "INEGI, Censo 2020 por manzana",
                          "2020", "Observado"))
    return v


base = ss.lectura
completo = any(l.uid == base.uid for l in ss.locales_pagados)   # este local se analizó con un paquete pagado
PQ = paquete_comprado() if completo else planes.PLANES["gratis"]
g = GIROS[base.giro_key]
# En la versión gratis estas ventanas muestran su número, pero su explicación queda cerrada
CERRADAS = set() if completo else {"atractores", "poblacion", "renta", "visita", "negocios"}

st.markdown(db.CSS, unsafe_allow_html=True)
etiqueta_plan = (f"{SOCIO.nombre} · plan {SOCIO.plan}" if MODO_SOCIO else f"Paquete {PQ.nombre}" if completo
                 else "Vista gratis")
st.markdown(db.encabezado(base, etiqueta_plan), unsafe_allow_html=True)
if ss.get("_subido") != base.uid:   # resultado nuevo: en el celular la pantalla se quedaba hasta abajo
    ss["_subido"] = base.uid
    components.html("""<script>
const ir=()=>{try{const m=parent.document.querySelector('[data-testid="stMain"]');if(m)m.scrollTo(0,0);}catch(e){}};
ir();[300,900,1800].forEach(t=>setTimeout(ir,t));</script>""", height=0)
cr1, cr2 = st.columns([1.3, 2])
with cr1:
    R = st.radio("Área de estudio", list(RADIOS), index=list(RADIOS).index(base.radio), horizontal=True,
                 format_func=lambda r: f"{r} m" if r < 1000 else "1 km", key=f"radio_{base.uid}",
                 help="Cambia el mapa, la competencia, lo que atrae gente y quién vive alrededor. El Índice 4site "
                      "se calcula siempre a 300/600 m para que puedas comparar ubicaciones. No descuenta ubicaciones.")
with cr2:
    st.markdown(f"<div class='fs-muted' style='padding-top:30px'>{RADIOS[R]}. El índice no cambia con el radio.</div>",
                unsafe_allow_html=True)
if R != base.radio:
    if R > getattr(base, "radio_datos", 600):
        if not completo and not DEMO and not limites.permitir(f"radio:{ss.visita}", 6, 86400):
            st.warning("Ya ampliaste el área varias veces hoy. Con un paquete puedes hacerlo sin este tope.")
            st.stop()
        try:
            with st.spinner(f"Consultando hasta {R} m…"):
                nueva = correr_analisis(base.giro_key, base.ubicacion, R, uid=base.uid)
            ss.lectura = nueva
            ss.locales_pagados = [nueva if l.uid == base.uid else l for l in ss.locales_pagados]
        except ErrorDatos as e:
            st.error(MENSAJES_ERROR.get(e.tipo, "No pudimos ampliar el área.") + " Seguimos mostrando el área anterior.")
            st.stop()
    else:
        base.radio = R
    st.rerun()

lec = vista(base, base.radio)
VIS_COMP = len(lec.competidores) if PQ.competidores is None else PQ.competidores
cb1, cb2 = st.columns([1, 3])
with cb1:
    if st.button("← Revisar otra ubicación", use_container_width=True):
        ss.lectura, ss.candidatos = None, None
        st.rerun()
with cb2:
    if not completo and not SOCIO:
        st.markdown(f"<div style='padding-top:6px' class='fs-muted'>Estás en la <b>vista gratis</b>: ves el veredicto y "
                    "el número de cada ventana. La explicación, toda la competencia, quién vive cerca, la calculadora "
                    f"y el PDF se abren desde <b>${PRECIOS['basico']:,}</b>. <a href='#paquetes'>Ver paquetes ↓</a></div>",
                    unsafe_allow_html=True)

for a in lec.avisos:
    st.warning(a)

# ── Tablero en ventanas: cada una muestra el dato clave; "Ver qué significa" abre su interpretación ──
neg = None
if denue.disponible():
    try:
        neg = denue.negocios_zona(lec.ubicacion.lat, lec.ubicacion.lng, lec.radio, lec.giro_key)
    except Exception:
        neg = None
neg_html, neg_res = tablero.negocios_ventana(neg, lec)
VENTANAS = {v["clave"]: v for v in tablero.ventanas(lec, completo, VIS_COMP, neg_html, neg_res,
                                                    limite_lista=None if completo else PQ.riesgos)}
_TEASER = {"atractores": "escuelas, oficinas, transporte… se abre desde Básico",
           "poblacion": f"personas a {lec.radio} m · edades y nivel socioeconómico desde Básico",
           "renta": "cuántos clientes al día necesitas · desde Básico",
           "visita": "qué revisar en la calle y qué preguntar · desde Básico",
           "negocios": "registrados en INEGI · lista y empleadores grandes desde Básico"}
for _k in CERRADAS & set(VENTANAS):
    VENTANAS[_k]["sub"] = _TEASER[_k]
st.markdown(tablero.CSS, unsafe_allow_html=True)


def _dialogo_calculo(v):
    st.markdown(v["cuerpo"], unsafe_allow_html=True)
    k = f"calc_{lec.uid}"
    c1, c2 = st.columns(2)
    with c1:
        renta = st.number_input("Renta al mes que te piden ($)", min_value=0, step=500, value=15000, key=k + "r")
        otros = st.number_input("Otros gastos al mes: sueldos, luz, agua… ($)", min_value=0, step=500, value=20000,
                                key=k + "o")
    with c2:
        ticket = st.number_input("Lo que gasta cada cliente ($)", min_value=1, step=5, value=int(v["calc"]["ticket"]),
                                 key=k + "t")
        margen = st.number_input("Margen después del costo del producto (%)", min_value=5, max_value=90,
                                 value=int(v["calc"]["margen"]), key=k + "m")
    dias = st.select_slider("Días abiertos al mes", options=list(range(20, 31)), value=26, key=k + "d")
    calc = calculadora(renta, otros, margen, ticket, dias)
    cli = int(-(-calc["clientes_dia"] // 1))
    pct = calc["renta_pct_ventas"]
    col = "#1F9D57" if pct <= 10 else "#D98A1F" if pct <= 15 else "#E0524A"
    juicio = "Cómoda." if pct <= 10 else "Aceptable, sin mucho margen." if pct <= 15 else "Pesada: busca menos renta o más ventas."
    st.markdown(f"<div class='tb-res'><div class='db-h'>Tu resultado {db.tag('tuyo')}</div>"
                f"<div class='n'>{cli:,} clientes al día</div><div class='db-note' style='font-size:.9rem;color:#34465C'>"
                f"para cubrir renta y gastos: ventas de <b>${calc['ventas_mes']:,}</b> al mes.</div>"
                f"<div class='db-li' style='margin-top:10px'><span class='i' style='color:{col}'>●</span><span>La renta sería "
                f"el <b style='color:{col}'>{pct:.0f}%</b> de tus ventas. {juicio} Referencia común: que no pase de "
                f"10–15%.</span></div><div class='db-li'><span class='i' style='color:#2A6FDB'>●</span><span>En tu visita: si "
                f"abres 10 horas y entra 1 de cada 20 personas que pasan, deberían pasar unas <b>{round(cli / 10 / 2 * 20):,} "
                f"personas cada 30 minutos</b> frente al local.</span></div></div>", unsafe_allow_html=True)
    ss.calculos[lec.uid] = {**calc, "renta": renta, "otros": otros, "margen": margen, "ticket": ticket, "dias": dias}


def abrir(clave):
    v = VENTANAS.get(clave)
    titulo = v["titulo"] if v else "Cómo leer el mapa"

    def cuerpo():
        if clave in CERRADAS:
            st.markdown(planes.candado_html(clave, PRECIOS), unsafe_allow_html=True)
            lg = ligas_compra()
            b1, b2 = st.columns(2)
            with b1:
                st.link_button(f"Básico · ${PRECIOS['basico']:,} · 1 ubicación", lg["basico"], use_container_width=True)
            with b2:
                st.link_button(f"Completo · ${PRECIOS['completo']:,} · 3 ubicaciones", lg["completo"], type="primary",
                               use_container_width=True)
            st.caption("Pago único con tarjeta en Stripe. Al volver, tu paquete se activa solo; si no, escribe el "
                       "correo con el que pagaste en ¿Ya pagaste? Activa tu paquete.")
        elif clave == "mapa":
            st.markdown(tablero.interp_mapa(lec), unsafe_allow_html=True)
        elif v.get("calc"):
            _dialogo_calculo(v)
        else:
            st.markdown(v["cuerpo"], unsafe_allow_html=True)
    st.dialog(titulo, width="large")(cuerpo)()


def ventana(clave):
    v = VENTANAS[clave]
    st.markdown(tablero.ventana_html(v, boton=False), unsafe_allow_html=True)
    if st.button("🔒 Ver qué significa" if clave in CERRADAS else "Ver qué significa →", key=f"ab_{clave}_{lec.uid}",
                 use_container_width=True):
        abrir(clave)


col_mapa, col_ventanas = st.columns([1.15, 1], gap="small")
with col_mapa:
    components.html(db.mapa_html(lec, VIS_COMP), height=452)
    if st.button("Cómo leer el mapa y tiempos a pie →", key=f"ab_mapa_{lec.uid}", use_container_width=True):
        abrir("mapa")
with col_ventanas:
    for fila in (("diagnostico", "competencia"), ("atractores", "poblacion")):
        a, b = st.columns(2, gap="small")
        with a:
            ventana(fila[0])
        with b:
            ventana(fila[1])
resto = [k for k in VENTANAS if k not in ("diagnostico", "competencia", "atractores", "poblacion")]
for i in range(0, len(resto), 4):
    cols = st.columns(4, gap="small")
    for c, k in zip(cols, resto[i:i + 4]):
        with c:
            ventana(k)

# ── Comparación y reporte ──
if len(ss.locales_pagados) >= 2 and paquete_comprado().tiene(planes.COMPARACION):
    st.markdown("<div class='db-sec'>Comparación</div>", unsafe_allow_html=True)
    st.markdown(db.tabla_comparacion([vista(l, l.radio) for l in ss.locales_pagados]), unsafe_allow_html=True)

st.markdown("<div id='reporte' class='db-sec'>Tu reporte</div>", unsafe_allow_html=True)
if ss.locales_pagados:
    calcs, fichas, marca = {}, {}, None
    if MODO_SOCIO and completo:
        st.markdown("**Ficha del local** (sale en el PDF con tu logo)")
        fk = f"ficha_{lec.uid}"
        f1, f2, f3 = st.columns(3)
        with f1:
            st.text_input("Cliente o prospecto", key=fk + "c", placeholder="Ej. Juan Pérez · Cafetería")
            st.text_input("Asesor que lo prepara", key=fk + "a", value=ss.get("asesor_socio", ""))
        with f2:
            st.number_input("Renta mensual del local ($)", min_value=0, step=500, key=fk + "r")
            st.number_input("Superficie (m²)", min_value=0, step=5, key=fk + "m")
        with f3:
            st.text_area("Notas para el cliente", key=fk + "n", height=122,
                         placeholder="Ej. Incluye 2 cajones, mantenimiento $1,200, entrega en enero.")
        ss.asesor_socio = ss.get(fk + "a", "")
    for i, l in enumerate(ss.locales_pagados):
        if l.uid in ss.calculos:
            calcs[i] = ss.calculos[l.uid]
        fk = f"ficha_{l.uid}"
        fichas[i] = {"cliente": ss.get(fk + "c", ""), "asesor": ss.get(fk + "a", ""), "renta": ss.get(fk + "r", 0),
                     "m2": ss.get(fk + "m", 0), "notas": ss.get(fk + "n", "")}
    if MODO_SOCIO:
        marca = {"nombre": SOCIO.nombre, "logo_ruta": SOCIO.logo_ruta, "color": SOCIO.color, "contacto": SOCIO.contacto}
    vistas_pagadas = [vista(l, l.radio) for l in ss.locales_pagados]
    # Los archivos se arman una vez y se guardan: rehacerlos en cada toque hacía lenta la página en el celular
    _clave_arch = repr(([(l.uid, l.radio) for l in ss.locales_pagados], calcs, fichas, marca))
    if ss.get("_archivos", {}).get("clave") != _clave_arch:
        ss["_archivos"] = {"clave": _clave_arch}
    arch = ss["_archivos"]
    if "pdf" not in arch:
        arch["pdf"] = generar_pdf(vistas_pagadas, calcs, marca=marca, fichas=fichas)
    pdf = arch["pdf"]
    n = len(ss.locales_pagados)
    nombre_arch = f"reporte_{'socio' if MODO_SOCIO else '4site'}_{lec.giro_key}"
    dp1, dp2 = st.columns(2)
    with dp1:
        st.download_button(f"Descargar PDF ({n} ubicaci{'ones' if n > 1 else 'ón'})", pdf, nombre_arch + ".pdf",
                           "application/pdf", type="primary", use_container_width=True)
    with dp2:
        if not paquete_comprado().tiene(planes.PPTX):
            st.markdown(f"<div class='fs-muted' style='padding-top:8px'>La presentación en PowerPoint y la "
                        f"comparación de ubicaciones vienen en el paquete Completo (${PRECIOS['completo']:,}).</div>",
                        unsafe_allow_html=True)
        else:
            try:
                if "ppt" not in arch:
                    arch["ppt"] = generar_pptx(vistas_pagadas, calcs, marca=marca)
                st.download_button("Descargar presentación (PowerPoint)", arch["ppt"], nombre_arch + ".pptx",
                                   "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                                   use_container_width=True,
                                   help="Para presentar a tu socio, familia o inversionista. Mismos datos que el PDF.")
            except Exception:
                st.caption("No pudimos preparar la presentación; el PDF tiene la misma información.")
    try:
        if "zip" not in arch:
            arch["zip"] = mapas.zip_mapas(vistas_pagadas)
        st.download_button(f"Descargar mapas ({n} ubicaci{'ones' if n > 1 else 'ón'}, imágenes PNG)",
                           arch["zip"], nombre_arch + "_mapas.zip", "application/zip",
                           use_container_width=True,
                           help="Mapa de la zona con la competencia numerada y mapa de ubicación de cada análisis.")
    except Exception:
        pass
    if MODO_SOCIO:
        st.caption(f"Te quedan **{ss.restantes}** reporte(s) este mes. Cada ubicación que analices se agrega a este PDF; "
                   "para otro cliente, empieza un reporte nuevo.")
        if st.button("Empezar reporte nuevo (otro cliente)", use_container_width=True):
            ss.locales_pagados, ss.lectura, ss.candidatos, ss.guardados = [], None, None, []
            st.rerun()
    elif ss.restantes > 0:
        st.info(f"Te quedan **{ss.restantes}** ubicación(es)."
                + (" Analiza otra ubicación y aparecerá una comparación lado a lado."
                   if paquete_comprado().tiene(planes.COMPARACION) else ""))
    if not completo:
        st.caption("Esta ubicación se analizó en modo gratis y no está en tu reporte. Vuelve a analizarla con tu "
                   "código para incluirla.")
elif SOCIO:
    st.info(f"Escribe el código de acceso de {SOCIO.nombre} arriba para analizar con reporte completo y "
            "descargar el PDF con tu logo.")
else:
    st.markdown(f"<div class='fs-muted'>El reporte en PDF se descarga desde el paquete Básico (${PRECIOS['basico']:,}) "
                f"y la presentación en PowerPoint desde el Completo (${PRECIOS['completo']:,}).</div>",
                unsafe_allow_html=True)

if not SOCIO:
    st.markdown("<div id='paquetes' class='mk-sec' style='margin-top:1.6rem'>Elige tu paquete</div>",
                unsafe_allow_html=True)
    st.markdown(planes.tabla_html(paquete_comprado().clave, PRECIOS, ligas_compra()), unsafe_allow_html=True)
    st.caption("Pago único con tarjeta en Stripe, sin suscripción. Al volver se activa solo. Si no volviste a la "
               "app, escribe arriba el correo con el que pagaste, en **¿Ya pagaste? Activa tu paquete**. "
               "Ningún paquete incluye pronóstico de ventas: te ayudamos a decidir con lo que sí se puede comprobar.")

st.divider()
st.markdown("<span class='fs-muted'><b>Límites de este análisis.</b> " + " ".join(lec.limites) +
            f"</span>", unsafe_allow_html=True)
st.markdown(f"<span class='fs-muted'><a href='{contacto_link('Estudio a la medida 4site')}'>"
            f"<b>Pregunta por estudios a la medida</b></a>."
            f"</span>", unsafe_allow_html=True)
