"""Identidad visual de 4site en un solo lugar.

Cuando llegue el manual de marca de la agencia, cambia aquí colores, tipografía y logo:
la app, el tablero y la presentación (PPT) toman sus valores de este archivo.
"""
import base64
import os

_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MARCA = {
    "nombre": "4site",
    "lema": "Don't guess. Foresee.",
    # Logo: pon el archivo de la agencia en assets/ y escribe su nombre aquí (PNG o SVG). Vacío = solo texto.
    "logo": "",
    "texto": "#1D1D1F",        # títulos y texto principal
    "secundario": "#6E6E73",   # texto de apoyo
    "acento": "#0071E3",       # botones y enlaces
    "acento_hover": "#0077ED",
    "fondo": "#F5F5F7",        # fondo de la página
    "tarjeta": "#FFFFFF",      # fondo de ventanas y tarjetas
    "linea": "#E5E5EA",
    "verde": "#1F9D57", "ambar": "#D98A1F", "rojo": "#E0524A",
    "fuente": ('-apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", "Helvetica Neue", '
               'Helvetica, Arial, sans-serif'),
    "radio": "18px",
}


def logo_ruta() -> str | None:
    if not MARCA["logo"]:
        return None
    ruta = os.path.join(_DIR, "assets", MARCA["logo"])
    return ruta if os.path.exists(ruta) else None


def logo_html(alto: int = 30) -> str:
    """Logo como imagen si existe; si no, el nombre en texto."""
    ruta = logo_ruta()
    if ruta:
        tipo = "svg+xml" if ruta.lower().endswith(".svg") else "png"
        with open(ruta, "rb") as f:
            datos = base64.b64encode(f.read()).decode()
        return f"<img src='data:image/{tipo};base64,{datos}' alt='{MARCA['nombre']}' style='height:{alto}px'>"
    return f"<span class='mk-logo'>{MARCA['nombre']}</span>"


def css() -> str:
    m = MARCA
    return f"""<style>
/* ── Ocultar los controles de Streamlit (menú, barra superior, Fork, GitHub, pie) ── */
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], #MainMenu, footer, .viewerBadge_container__1QSob,
[class*="viewerBadge"], [data-testid="stAppDeployButton"] {{display:none !important; visibility:hidden !important;}}

/* ── Base ── */
html, body, .stApp, [data-testid="stAppViewContainer"] {{background:{m['fondo']} !important;}}
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp select,
.stMarkdown, [data-testid="stMarkdownContainer"] {{font-family:{m['fuente']} !important; -webkit-font-smoothing:antialiased;}}
.stApp {{color:{m['texto']};}}
.block-container {{padding-top:2.2rem !important; padding-bottom:4rem !important;}}
h1 {{font-size:clamp(2rem, 4.2vw, 3.1rem) !important; line-height:1.07 !important; font-weight:700 !important;
     letter-spacing:-.025em !important; color:{m['texto']} !important;}}
h2 {{font-size:1.6rem !important; font-weight:700 !important; letter-spacing:-.02em !important; color:{m['texto']} !important;}}
h3 {{font-size:1.25rem !important; font-weight:600 !important; letter-spacing:-.015em !important; color:{m['texto']} !important;}}
a {{color:{m['acento']} !important; text-decoration:none !important;}}
a:hover {{text-decoration:underline !important;}}

/* ── Encabezado propio ── */
.mk-top {{display:flex; justify-content:space-between; align-items:center; padding:0 2px 18px; margin-bottom:6px;}}
.mk-logo {{font-weight:700; font-size:1.45rem; letter-spacing:-.03em; color:{m['texto']};}}
.mk-lema {{font-size:.86rem; color:{m['secundario']};}}
.mk-hero {{text-align:center; max-width:820px; margin:1.2rem auto 2.2rem;}}
.mk-eyebrow {{font-size:1.05rem; font-weight:600; color:{m['acento']}; margin-bottom:.4rem;}}
.mk-hero h1 {{margin:0 0 .9rem !important; padding:0 !important;}}
.mk-sub {{font-size:clamp(1.05rem, 1.8vw, 1.32rem); line-height:1.45; color:{m['secundario']}; font-weight:400;}}
.mk-sub b {{color:{m['texto']}; font-weight:600;}}
.mk-checks {{display:flex; gap:22px; justify-content:center; flex-wrap:wrap; margin-top:1.1rem; font-size:.9rem; color:{m['secundario']};}}
.mk-checks span::before {{content:"✓ "; color:{m['verde']}; font-weight:700;}}
.mk-card-ic {{width:44px; height:44px; border-radius:12px; display:flex; align-items:center; justify-content:center; margin-bottom:12px;}}
.mk-card-t {{font-size:1.18rem; font-weight:600; letter-spacing:-.015em; color:{m['texto']}; margin-bottom:4px;}}
.mk-card-d {{font-size:.94rem; line-height:1.45; color:{m['secundario']}; min-height:2.9em;}}
.mk-sec {{text-align:center; font-size:1.55rem; font-weight:700; letter-spacing:-.02em; margin:.4rem 0 1.1rem;}}

/* ── Tarjetas: solo los st.container(border=True). Los bloques sin borde llevan la clase
   st-emotion-cache-0 en Streamlit 1.40.2; si actualizas Streamlit, revisa este selector. ── */
[data-testid="stVerticalBlockBorderWrapper"]:not(.st-emotion-cache-0) {{
    background:{m['tarjeta']}; border:0 !important; border-radius:{m['radio']} !important;
    box-shadow:0 1px 2px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.05); transition:box-shadow .2s, transform .2s;}}
[data-testid="stVerticalBlockBorderWrapper"]:not(.st-emotion-cache-0):hover {{
    box-shadow:0 2px 4px rgba(0,0,0,.05), 0 12px 32px rgba(0,0,0,.08);}}
[data-testid="stExpander"] details {{background:{m['tarjeta']}; border:0 !important; border-radius:14px !important;
    box-shadow:0 1px 2px rgba(0,0,0,.04), 0 4px 16px rgba(0,0,0,.04);}}
[data-testid="stExpander"] summary {{font-weight:500;}}
[data-testid="stForm"] {{background:{m['tarjeta']}; border:0 !important; border-radius:{m['radio']} !important;
    box-shadow:0 1px 2px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.05); padding:1.2rem 1.2rem .6rem !important;}}

/* ── Botones tipo píldora ── */
.stButton > button, .stDownloadButton > button, .stLinkButton > a, [data-testid="stFormSubmitButton"] > button {{
    border-radius:980px !important; font-weight:500 !important; font-size:.97rem !important; padding:.55rem 1.3rem !important;
    border:0 !important; transition:background .15s, transform .1s !important; min-height:2.6rem;}}
.stButton > button[kind="secondary"], .stDownloadButton > button[kind="secondary"], .stLinkButton > a[kind="secondary"] {{
    background:#E8E8ED !important; color:{m['texto']} !important;}}
.stButton > button[kind="secondary"]:hover, .stDownloadButton > button[kind="secondary"]:hover {{background:#DCDCE1 !important;}}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"], .stLinkButton > a[kind="primary"],
[data-testid="stFormSubmitButton"] > button {{background:{m['acento']} !important; color:#fff !important;}}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover,
.stLinkButton > a[kind="primary"]:hover, [data-testid="stFormSubmitButton"] > button:hover {{background:{m['acento_hover']} !important;}}
.stButton > button:active, .stDownloadButton > button:active {{transform:scale(.98);}}
.stButton > button:disabled {{opacity:.45 !important;}}

/* ── Campos ── */
.stTextInput input, .stNumberInput input, .stTextArea textarea, [data-baseweb="select"] > div {{
    border-radius:12px !important; background:#fff !important; font-size:1rem !important;}}
[data-baseweb="input"], [data-baseweb="select"] > div, .stTextArea [data-baseweb="textarea"] {{
    border-radius:12px !important; border-color:#D2D2D7 !important;}}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {{
    border-color:{m['acento']} !important; box-shadow:0 0 0 4px rgba(0,113,227,.15) !important;}}
[data-testid="stAlert"] {{border-radius:14px !important; border:0 !important;}}
[data-testid="stDialog"] [role="dialog"] {{border-radius:22px !important;}}
iframe {{border-radius:14px;}}

/* ── Tablero (ventanas) con el mismo lenguaje ── */
.tb-tile, .db-card, .db-top, .tb-res, .tb-map {{border:0 !important; border-radius:{m['radio']} !important;
    box-shadow:0 1px 2px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.05) !important; color:{m['texto']} !important;}}
.tb-tile::before {{top:18px; bottom:18px; width:3px;}}
.tb-t, .db-h {{color:{m['secundario']} !important; letter-spacing:.04em !important; font-weight:600 !important;}}
.tb-big {{font-weight:700 !important; letter-spacing:-.02em;}}
.tb-sub {{color:{m['secundario']} !important;}}
.db-logo {{font-weight:700 !important; letter-spacing:-.03em !important; color:{m['texto']} !important;}}
.db-pill.soft {{background:#E8F1FC !important; color:{m['acento']} !important;}}
.db-sec, .fs-paso {{color:{m['secundario']} !important; letter-spacing:.06em !important; font-weight:600 !important;}}
.tb-int, .db-read {{background:#F5F8FD !important; border-left-color:{m['acento']} !important;}}
.fs-muted {{color:{m['secundario']} !important;}}
.fs-lock {{border:0 !important; background:{m['tarjeta']} !important; border-radius:{m['radio']} !important;
    box-shadow:0 1px 2px rgba(0,0,0,.04), 0 6px 24px rgba(0,0,0,.05); padding:20px 22px !important;}}
</style>"""
