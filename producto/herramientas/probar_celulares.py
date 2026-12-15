"""Recorrido completo en motores de iPhone (WebKit/Safari) y Android (Chromium). 

Necesita: pip install playwright && playwright install webkit chromium. Deja las capturas en la carpeta actual.
Uso: probar_celulares.py http://localhost:8511/ <etiqueta> [codigo]"""
import json, sys
from playwright.sync_api import sync_playwright

URL, TAG = sys.argv[1], sys.argv[2]
CODIGO = sys.argv[3] if len(sys.argv) > 3 else "COMPLETO-TEST"
EQUIPOS = [("webkit", "iPhone SE (3rd gen)"), ("webkit", "iPhone 15 Pro"), ("webkit", "iPhone 17 Pro Max"),
           ("chromium", "Galaxy S24"), ("chromium", "Pixel 9"), ("chromium", "Galaxy Tab S9")]
DIR = "Av. Miguel Hidalgo Pte 300, Centro, Toluca, Estado de Mexico"

MEDIR = """() => {
  const W = document.documentElement.clientWidth, out = [];
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.opacity !== '0' };
  const main = document.querySelector('[data-testid=stMain]') || document.documentElement;
  const fuera = [...document.querySelectorAll('button,a,p,h1,h2,h3,input,.db-card,.pq,.tb-tile,iframe,img')].filter(vis)
    .filter(e => { const r = e.getBoundingClientRect(); return r.right > W + 2 || r.left < -2 })
    .map(e => e.tagName + ':' + (e.innerText || e.placeholder || e.title || '').slice(0, 30));
  const chicos = [...document.querySelectorAll('button,a,input,[role=radio],label[data-baseweb=radio]')].filter(vis)
    .filter(e => { const r = e.getBoundingClientRect(); return r.height < 32 && (e.innerText||'').trim() })
    .map(e => e.tagName + ':' + Math.round(e.getBoundingClientRect().height) + ':' + e.innerText.trim().slice(0, 24));
  const zoom = [...document.querySelectorAll('input:not([type=radio]):not([type=checkbox]),textarea')].filter(vis)
    .filter(e => parseFloat(getComputedStyle(e).fontSize) < 16).map(e => getComputedStyle(e).fontSize + ' ' + (e.placeholder || e.getAttribute('aria-label') || ''));
  return { ancho: W, scrollH: main.scrollWidth - main.clientWidth, fuera: fuera.slice(0, 6), chicos: [...new Set(chicos)].slice(0, 8),
    zoom: [...new Set(zoom)], error: !!document.querySelector('[data-testid=stException]') };
}"""

with sync_playwright() as p:
    for motor, eq in EQUIPOS:
        nav = getattr(p, motor).launch()
        cfg = dict(p.devices[eq]); cfg.pop("default_browser_type", None)
        ctx = nav.new_context(**cfg, locale="es-MX", accept_downloads=True)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda x: errs.append(str(x)[:140]))
        nom = eq.replace(" ", "_").replace("(", "").replace(")", "")
        paso = "inicio"; res = {}
        try:
            pg.goto(URL, timeout=60000); pg.get_by_text("¿Qué necesitas?").wait_for(timeout=60000); pg.wait_for_timeout(1500)
            res["inicio"] = pg.evaluate(MEDIR); pg.screenshot(path=f"{TAG}_{nom}_1.png")
            paso = "precios"; pg.get_by_text("Paquetes y precios").first.tap(); pg.wait_for_timeout(1200)
            res["precios"] = pg.evaluate(MEDIR)
            paso = "codigo"; pg.goto(URL + "?modo=validar"); pg.get_by_text("Activa tu paquete").first.wait_for(timeout=60000)
            pg.get_by_text("Activa tu paquete").first.tap(); pg.wait_for_timeout(900)
            i = pg.get_by_role("textbox", name="Código"); i.fill(CODIGO); i.press("Tab"); pg.wait_for_timeout(900)
            pg.get_by_role("button", name="Activar").tap(); pg.get_by_text("activo · te quedan").first.wait_for(timeout=20000)
            paso = "giro"; pg.get_by_role("combobox").first.tap(); pg.wait_for_timeout(700)
            pg.get_by_role("option", name="Cafetería").first.tap(); pg.wait_for_timeout(1500)
            paso = "direccion"; d = pg.get_by_role("textbox", name="Dirección"); d.fill(DIR)
            pg.get_by_role("button", name="Buscar dirección").tap()
            b = pg.get_by_role("button", name="Analizar el punto"); b.wait_for(timeout=30000); pg.wait_for_timeout(2500)
            res["mapa"] = pg.evaluate(MEDIR); pg.screenshot(path=f"{TAG}_{nom}_2.png")
            paso = "analizar"; b.tap(); pg.get_by_text("Tu reporte").first.wait_for(timeout=90000); pg.wait_for_timeout(5000)
            res["arriba"] = pg.evaluate("document.querySelector('[data-testid=stMain]').scrollTop") < 5
            res["tablero"] = pg.evaluate(MEDIR); pg.screenshot(path=f"{TAG}_{nom}_3.png")
            m = next((f for f in pg.frames if f.query_selector("#map")), None)
            res["mapa_ok"] = bool(m) and m.evaluate("document.querySelectorAll('.leaflet-marker-icon').length")
            paso = "ventana"; pg.get_by_role("button", name="Ver qué significa").first.tap()
            pg.get_by_role("dialog").wait_for(timeout=15000); pg.wait_for_timeout(1200)
            res["ventana"] = pg.evaluate(MEDIR); pg.screenshot(path=f"{TAG}_{nom}_4.png")
            pg.get_by_role("button", name="Close").first.tap(); pg.wait_for_timeout(1200)
            paso = "pdf"
            with pg.expect_download(timeout=40000) as dl:
                pg.get_by_role("button", name="Descargar PDF").tap()
            f = dl.value.path(); res["pdf"] = open(f, "rb").read(5).decode() + f" {__import__('os').path.getsize(f)//1024} KB"
            paso = "fin"
        except Exception as ex:
            res["FALLO"] = f"{paso}: {str(ex)[:300]}"; pg.screenshot(path=f"{TAG}_{nom}_FALLO.png")
        print("\n###", motor, eq, "→", paso, "| errores js:", errs[:3])
        for k, v in res.items():
            print("  ", k, json.dumps(v, ensure_ascii=False))
        nav.close()
