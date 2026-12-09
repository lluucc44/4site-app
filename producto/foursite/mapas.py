"""Mapas estáticos para el reporte (PDF y PowerPoint).

Dibuja sobre un mapa de calles de OpenStreetMap (gratis, con atribución). Pide pocos mosaicos por reporte
y los guarda en memoria. Si no hay internet, el mapa sale igual sobre un fondo neutro (nunca rompe el reporte).
"""
from __future__ import annotations

import math
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

TILE = 256
URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
AGENTE = "4site-reportes/1.0 (+https://4site-app-mx.streamlit.app)"
ATRIBUCION = "© OpenStreetMap contributors"
ESCALA = 2   # 1 punto = 2 px (las imágenes salen a ~200 dpi en el PDF)

COL = {"local": "#1D1D1F", "radio": (0, 113, 227), "atractor": "#7C5CDB", "bien": "#1F9D57",
       "regular": "#D98A1F", "mal": "#D64545", "sin": "#9A9AA2", "texto": "#1D1D1F", "gris": "#6E6E73"}


def _fuente(t: int, negrita: bool = False):
    for nombre in (("DejaVuSans-Bold.ttf", "arialbd.ttf") if negrita else ("DejaVuSans.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(nombre, t)
        except OSError:
            pass
    return ImageFont.load_default(size=t)


def _px(lat: float, lng: float, z: int) -> tuple[float, float]:
    n = TILE * 2 ** z
    s = math.sin(math.radians(lat))
    return (lng + 180) / 360 * n, (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n


def _m_por_px(lat: float, z: int) -> float:
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** z


@lru_cache(maxsize=512)
def _mosaico(z: int, x: int, y: int) -> bytes | None:
    try:
        import requests
        r = requests.get(URL.format(z=z, x=x, y=y), headers={"User-Agent": AGENTE}, timeout=5)
        return r.content if r.ok and r.headers.get("content-type", "").startswith("image") else None
    except Exception:
        return None


class _Lienzo:
    """Mapa base de ancho×alto px centrado en (lat, lng) con la escala pedida (px por metro)."""

    def __init__(self, lat: float, lng: float, px_por_m: float, ancho: int, alto: int, red: bool):
        self.lat, self.lng, self.W, self.H = lat, lng, ancho, alto
        # zoom cuyo tamaño natural queda más cerca de la escala pedida (se reescala entre 0.7 y 1.4)
        z = max(10, min(19, round(math.log2(px_por_m * 156543.03392 * math.cos(math.radians(lat))))))
        self.z = z
        self.f = px_por_m * _m_por_px(lat, z)          # factor de reescala de los mosaicos
        self.mpp = 1 / px_por_m
        self.cx, self.cy = _px(lat, lng, z)
        w, h = math.ceil(ancho / self.f), math.ceil(alto / self.f)
        x0, y0 = self.cx - w / 2, self.cy - h / 2
        base = Image.new("RGB", (w, h), "#F2F2F0")
        self.con_calles = red
        if red:
            for tx in range(int(x0 // TILE), int((x0 + w) // TILE) + 1):
                for ty in range(int(y0 // TILE), int((y0 + h) // TILE) + 1):
                    datos = _mosaico(z, tx % 2 ** z, ty)
                    if not datos:
                        self.con_calles = False
                        break
                    base.paste(Image.open(BytesIO(datos)).convert("RGB"), (int(tx * TILE - x0), int(ty * TILE - y0)))
                if not self.con_calles:
                    break
        if self.con_calles:
            base = ImageEnhance.Color(base).enhance(0.35)
            base = Image.blend(ImageEnhance.Brightness(base).enhance(1.04), Image.new("RGB", base.size, "white"), 0.22)
            self.img = base.resize((ancho, alto), Image.LANCZOS).convert("RGBA")
        else:
            self.img = Image.new("RGBA", (ancho, alto), "#F2F2F0")
            g = ImageDraw.Draw(self.img)
            paso = max(20, int(100 / self.mpp))      # cuadrícula cada 100 m
            for k in range(0, max(ancho, alto), paso):
                g.line([(k, 0), (k, alto)], fill="#E4E4E1")
                g.line([(0, k), (ancho, k)], fill="#E4E4E1")
        self.capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.capa)

    def xy(self, lat: float, lng: float) -> tuple[float, float]:
        x, y = _px(lat, lng, self.z)
        return self.W / 2 + (x - self.cx) * self.f, self.H / 2 + (y - self.cy) * self.f

    def png(self) -> bytes:
        out = BytesIO()
        Image.alpha_composite(self.img, self.capa).convert("RGB").save(out, "PNG", optimize=True)
        return out.getvalue()


def _escala_redonda(m: float) -> int:
    for v in (50, 100, 200, 250, 500, 1000, 2000, 5000):
        if v >= m:
            return v
    return 5000


def _barra_escala(d: ImageDraw.ImageDraw, w: int, h: int, mpp: float):
    objetivo = _escala_redonda(mpp * w * 0.11)
    largo = objetivo / mpp
    x1, y = w - 30 * ESCALA, h - 34 * ESCALA
    x0 = x1 - largo
    d.rounded_rectangle([x0 - 10 * ESCALA, y - 22 * ESCALA, x1 + 10 * ESCALA, y + 10 * ESCALA], 6 * ESCALA,
                        fill=(255, 255, 255, 225))
    d.line([(x0, y), (x1, y)], fill=COL["texto"], width=3 * ESCALA)
    for x in (x0, x1):
        d.line([(x, y - 5 * ESCALA), (x, y + 4 * ESCALA)], fill=COL["texto"], width=2 * ESCALA)
    txt = f"{objetivo // 1000} km" if objetivo >= 1000 else f"{objetivo} m"
    f = _fuente(12 * ESCALA, True)
    tw = d.textlength(txt, font=f)
    d.text(((x0 + x1 - tw) / 2, y - 20 * ESCALA), txt, fill=COL["texto"], font=f)


def _norte(d: ImageDraw.ImageDraw, w: int):
    cx, cy, r = w - 34 * ESCALA, 36 * ESCALA, 18 * ESCALA
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 230), outline=(200, 200, 205), width=ESCALA)
    d.polygon([(cx, cy - 12 * ESCALA), (cx - 6 * ESCALA, cy + 6 * ESCALA), (cx, cy + 2 * ESCALA)], fill=COL["texto"])
    d.polygon([(cx, cy - 12 * ESCALA), (cx + 6 * ESCALA, cy + 6 * ESCALA), (cx, cy + 2 * ESCALA)], fill=COL["gris"])
    f = _fuente(9 * ESCALA, True)
    d.text((cx - d.textlength("N", font=f) / 2, cy + 5 * ESCALA), "N", fill=COL["texto"], font=f)


def _pin(d: ImageDraw.ImageDraw, x: float, y: float):
    r = 13 * ESCALA
    d.ellipse([x - r - 4 * ESCALA, y - r - 4 * ESCALA, x + r + 4 * ESCALA, y + r + 4 * ESCALA], fill=(255, 255, 255, 255))
    d.ellipse([x - r, y - r, x + r, y + r], fill=COL["local"])
    d.ellipse([x - 4 * ESCALA, y - 4 * ESCALA, x + 4 * ESCALA, y + 4 * ESCALA], fill="white")


def _atribucion(d: ImageDraw.ImageDraw, h: int, con_calles: bool):
    txt = ATRIBUCION if con_calles else "Sin mapa de calles (sin conexión). Posiciones a escala."
    f = _fuente(9 * ESCALA)
    tw = d.textlength(txt, font=f)
    d.rectangle([0, h - 16 * ESCALA, tw + 12 * ESCALA, h], fill=(255, 255, 255, 210))
    d.text((6 * ESCALA, h - 14 * ESCALA), txt, fill=COL["gris"], font=f)


def color_competidor(c) -> str:
    if not c.resenas:
        return COL["sin"]
    if (c.calificacion or 0) >= 4.3:
        return COL["bien"]
    if (c.calificacion or 0) >= 3.8:
        return COL["regular"]
    return COL["mal"]


def _mapa_entorno(lec, ancho: int = 1400, alto: int = 875, red: bool = True) -> bytes:
    """Mapa de detalle: radio de estudio, competencia numerada (como en la tabla) y lugares que atraen gente."""
    lat0, lng0 = lec.ubicacion.lat, lec.ubicacion.lng
    radio = getattr(lec, "radio", 500) or 500
    L = _Lienzo(lat0, lng0, alto / (2 * radio * 1.12), ancho, alto, red)
    d, W, H, mpp, xy = L.d, L.W, L.H, L.mpp, L.xy

    # zona de estudio y anillo intermedio
    r = radio / mpp
    d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=COL["radio"] + (22,), outline=COL["radio"] + (230,),
              width=3 * ESCALA)
    r2 = r / 2
    for a in range(0, 360, 8):  # anillo punteado a la mitad del radio
        a0, a1 = math.radians(a), math.radians(a + 4)
        d.line([(W / 2 + r2 * math.cos(a0), H / 2 + r2 * math.sin(a0)),
                (W / 2 + r2 * math.cos(a1), H / 2 + r2 * math.sin(a1))], fill=COL["radio"] + (170,), width=2 * ESCALA)
    f_r = _fuente(11 * ESCALA, True)
    for rr, txt in ((r, f"{radio} m"), (r2, f"{radio // 2} m")):
        tx, ty = W / 2 + rr * 0.707, H / 2 - rr * 0.707
        tw = d.textlength(txt, font=f_r)
        d.rounded_rectangle([tx - 4 * ESCALA, ty - 9 * ESCALA, tx + tw + 4 * ESCALA, ty + 9 * ESCALA], 4 * ESCALA,
                            fill=(255, 255, 255, 235))
        d.text((tx, ty - 7 * ESCALA), txt, fill=COL["radio"] + (255,), font=f_r)

    def dentro(x, y, m=10 * ESCALA):
        return m < x < W - m and m < y < H - m

    for a in lec.atractores:
        x, y = xy(a.lat, a.lng)
        if dentro(x, y):
            s = 5 * ESCALA
            d.rounded_rectangle([x - s, y - s, x + s, y + s], 2 * ESCALA, fill=COL["atractor"], outline="white",
                                width=ESCALA)
    f_n = _fuente(10 * ESCALA, True)
    comp = list(enumerate(lec.competidores[:20], 1))
    for i, c in reversed(comp):  # los más cercanos quedan encima
        x, y = xy(c.lat, c.lng)
        if not dentro(x, y):
            continue
        rc = 10 * ESCALA
        d.ellipse([x - rc - 2 * ESCALA, y - rc - 2 * ESCALA, x + rc + 2 * ESCALA, y + rc + 2 * ESCALA], fill="white")
        d.ellipse([x - rc, y - rc, x + rc, y + rc], fill=color_competidor(c))
        t = str(i)
        bb = d.textbbox((0, 0), t, font=f_n)
        d.text((x - (bb[2] - bb[0]) / 2 - bb[0], y - (bb[3] - bb[1]) / 2 - bb[1]), t, fill="white", font=f_n)
    _pin(d, W / 2, H / 2)

    # leyenda
    filas = [("pin", "Tu local"), (COL["bien"], "Competidor bien calificado (4.3 o más)"),
             (COL["regular"], "Calificación regular (3.8 a 4.2)"), (COL["mal"], "Mal calificado (menos de 3.8)"),
             (COL["sin"], "Sin reseñas en Google"), ("atr", "Escuela, transporte, plaza, oficinas…"),
             ("radio", f"Zona de estudio ({radio} m)")]
    f_l = _fuente(9 * ESCALA)
    FILA = 15 * ESCALA
    lw = max(d.textlength(t, font=f_l) for _, t in filas) + 36 * ESCALA
    lh = len(filas) * FILA + 12 * ESCALA
    lx, ly = 12 * ESCALA, H - lh - 24 * ESCALA
    d.rounded_rectangle([lx, ly, lx + lw, ly + lh], 8 * ESCALA, fill=(255, 255, 255, 238), outline=(220, 220, 225),
                        width=ESCALA)
    for k, (c, t) in enumerate(filas):
        yy = ly + 6 * ESCALA + k * FILA + 7 * ESCALA
        xx = lx + 14 * ESCALA
        if c == "pin":
            d.ellipse([xx - 6 * ESCALA, yy - 6 * ESCALA, xx + 6 * ESCALA, yy + 6 * ESCALA], fill=COL["local"])
            d.ellipse([xx - 2 * ESCALA, yy - 2 * ESCALA, xx + 2 * ESCALA, yy + 2 * ESCALA], fill="white")
        elif c == "atr":
            d.rounded_rectangle([xx - 5 * ESCALA, yy - 5 * ESCALA, xx + 5 * ESCALA, yy + 5 * ESCALA], 2 * ESCALA,
                                fill=COL["atractor"])
        elif c == "radio":
            d.ellipse([xx - 6 * ESCALA, yy - 6 * ESCALA, xx + 6 * ESCALA, yy + 6 * ESCALA], fill=(226, 238, 252, 255),
                      outline=COL["radio"] + (255,), width=2 * ESCALA)
        else:
            d.ellipse([xx - 5 * ESCALA, yy - 5 * ESCALA, xx + 5 * ESCALA, yy + 5 * ESCALA], fill=c)
        d.text((xx + 13 * ESCALA, yy - 6 * ESCALA), t, fill=COL["texto"], font=f_l)
    _norte(d, W)
    _barra_escala(d, W, H, mpp)
    _atribucion(d, H, L.con_calles)
    return L.png()


def _mapa_ubicacion(lec, ancho: int = 1400, alto: int = 500, red: bool = True, metros: int = 1800) -> bytes:
    """Mapa de contexto: dónde queda el local dentro de la ciudad."""
    lat0, lng0 = lec.ubicacion.lat, lec.ubicacion.lng
    radio = getattr(lec, "radio", 500) or 500
    L = _Lienzo(lat0, lng0, alto / (2 * metros), ancho, alto, red)
    d, W, H = L.d, L.W, L.H
    r = radio / L.mpp
    d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=COL["radio"] + (40,), outline=COL["radio"] + (230,),
              width=3 * ESCALA)
    _pin(d, W / 2, H / 2)
    _norte(d, W)
    _barra_escala(d, W, H, L.mpp)
    _atribucion(d, H, L.con_calles)
    return L.png()


# ── caché: el reporte se vuelve a armar en cada clic de la app; el mapa se dibuja una sola vez ──
_CACHE: dict = {}


def _clave(lec, tipo, *extra):
    return (tipo, round(lec.ubicacion.lat, 6), round(lec.ubicacion.lng, 6), getattr(lec, "radio", 500),
            tuple((round(c.lat, 6), round(c.lng, 6), c.calificacion, c.resenas) for c in lec.competidores[:20]),
            tuple((round(a.lat, 6), round(a.lng, 6)) for a in lec.atractores), extra)


def _guardado(clave, hacer):
    if clave not in _CACHE:
        if len(_CACHE) > 60:
            _CACHE.clear()
        _CACHE[clave] = hacer()
    return _CACHE[clave]


def mapa_entorno(lec, ancho: int = 1400, alto: int = 875, red: bool = True) -> bytes:
    """Mapa de detalle: radio de estudio, competencia numerada (como en la tabla) y lugares que atraen gente."""
    return _guardado(_clave(lec, "entorno", ancho, alto, red), lambda: _mapa_entorno(lec, ancho, alto, red))


def mapa_ubicacion(lec, ancho: int = 1400, alto: int = 500, red: bool = True) -> bytes:
    """Mapa de contexto: dónde queda el local dentro de la ciudad."""
    return _guardado(_clave(lec, "ubicacion", ancho, alto, red), lambda: _mapa_ubicacion(lec, ancho, alto, red))


def zip_mapas(lecturas: list) -> bytes:
    """Los mapas de cada local en alta resolución (PNG), en un .zip para descargar."""
    import re
    import zipfile
    out = BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for i, lec in enumerate(lecturas, 1):
            calle = re.sub(r"[^A-Za-z0-9]+", "_", (lec.ubicacion.direccion or "").split(",")[0]).strip("_")[:40]
            pref = f"local_{i}_{calle}" if calle else f"local_{i}"
            z.writestr(f"{pref}_zona_{getattr(lec, 'radio', 500)}m.png", mapa_entorno(lec))
            z.writestr(f"{pref}_ubicacion.png", mapa_ubicacion(lec))
        z.writestr("LEEME.txt", "Mapas de 4site. Los numeros de los competidores son los de la tabla del reporte. "
                                "Mapa base: (c) OpenStreetMap contributors (openstreetmap.org/copyright).")
    return out.getvalue()
