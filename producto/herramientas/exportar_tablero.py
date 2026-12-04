"""Exporta el recorrido de 4site a un HTML autónomo para revisarlo en cualquier equipo.

Usa datos grabados (tests/fixtures) y los datos INEGI instalados (Censo 2020 y DENUE): no hace
consultas a Google.
Uso:  python herramientas/exportar_tablero.py   →  landing/tablero_demo.html y landing/tablero_liga.html
"""
import html
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from foursite import dashboard as db, denue, inegi, tablero  # noqa: E402
from foursite.analisis import analizar, vista_radio  # noqa: E402
from foursite.datos import FuenteGoogle  # noqa: E402
from foursite.giros import GIROS, MODO_EXPLICACION  # noqa: E402

GIRO = "cafeteria"
DIRECCIONES = ["Av. Miguel Hidalgo Pte 300, Centro, Toluca, Estado de Mexico",
               "Calle Jesus Carranza 200, Moderna de la Cruz, Toluca, Estado de Mexico"]
RADIOS = (300, 500)          # los grabados en los datos de ejemplo


def lectura(f, direccion, uid):
    ub = f.geocodificar(direccion)[0]
    comp = f.competidores(ub.lat, ub.lng, GIRO, 600)
    atr = f.atractores(ub.lat, ub.lng, 500)
    lec = analizar(GIRO, ub, [c for c in comp.lugares if c.distancia_m <= 600], comp.tope_alcanzado,
                   [a for a in atr.lugares if a.distancia_m <= 500], atr.tope_alcanzado)
    lec.competidores_todos, lec.atractores_todos, lec.uid = comp.lugares, atr.lugares, uid
    lec.fecha = "24/11/2026"   # fecha en que se grabaron los datos de Google
    return lec


def vista(lec, r):
    v = vista_radio(lec, r)
    v.demografia = inegi.consultar(lec.ubicacion.lat, lec.ubicacion.lng, r)
    return v


def _esquema(W, H, ext, lat0, lng0):
    import math
    esc = (H / 2 - 16) / ext
    cx, cy = W / 2, H / 2

    def xy(lat, lng):
        dx = (lng - lng0) * 111320 * math.cos(math.radians(lat0))
        dy = (lat - lat0) * 110540
        return cx + dx * esc, cy - dy * esc
    return esc, cx, cy, xy


def mapa_svg(v, r) -> str:
    """Mapa esquemático (sin servicios externos): para páginas donde no se pueden cargar mosaicos de mapa."""
    W, H = 640, 470
    esc, cx, cy, xy = _esquema(W, H, r * 1.25, v.ubicacion.lat, v.ubicacion.lng)
    s = [f"<rect width='{W}' height='{H}' rx='14' fill='#EEF2F6'/>"]
    for rad, col, dash, txt in ((r, "#13243B", "2 6", f"{r} m"), (400, "#1F9D57", "3 5", "5 min a pie"),
                                (300, "#2A6FDB", "6 5", "300 m"), (150, "#E0524A", "4 4", "150 m")):
        if rad <= r:
            s.append(f"<circle cx='{cx}' cy='{cy}' r='{rad * esc:.0f}' fill='{'#E0524A' if rad == 150 else '#2A6FDB'}' "
                     f"fill-opacity='{.07 if rad == 150 else .03}' stroke='{col}' stroke-width='1.5' stroke-dasharray='{dash}'/>")
            s.append(f"<text x='{cx + rad * esc * .72 + 4:.0f}' y='{cy - rad * esc * .72:.0f}' font-size='11' fill='{col}' "
                     f"font-weight='700'>{txt}</text>")
    for a in v.atractores:
        x, y = xy(a.lat, a.lng)
        s.append(f"<circle cx='{x:.0f}' cy='{y:.0f}' r='4.5' fill='#7C5CD6' stroke='#fff' stroke-width='1.2'><title>"
                 f"{html.escape(a.nombre)} · {a.distancia_m} m</title></circle>")
    for i, c in enumerate(db.ordenados(v)):
        x, y = xy(c.lat, c.lng)
        col = db.color_calif(c.calificacion)
        s.append(f"<g><title>{html.escape(c.nombre)} · {c.distancia_m} m</title><circle cx='{x:.0f}' cy='{y:.0f}' r='9' "
                 f"fill='{col}' stroke='#fff' stroke-width='2'/><text x='{x:.0f}' y='{y + 3.5:.0f}' font-size='9' "
                 f"font-weight='800' fill='#fff' text-anchor='middle'>{i + 1}</text></g>")
    s.append(f"<circle cx='{cx}' cy='{cy}' r='11' fill='#13243B' stroke='#fff' stroke-width='3'/>"
             f"<text x='{cx}' y='{cy + 4}' font-size='11' fill='#fff' text-anchor='middle'>★</text>")
    ley = [("#13243B", "Tu local"), ("#1F9D57", "Competidor 4.3★ o más"), ("#D98A1F", "3.8 a 4.2★"),
           ("#E0524A", "Menos de 3.8★"), ("#9AA5B1", "Sin calificación"), ("#7C5CD6", "Escuela, transporte, plaza…")]
    s.append(f"<rect x='10' y='{H - 18 * len(ley) - 16}' width='190' height='{18 * len(ley) + 8}' rx='8' fill='#fff' fill-opacity='.95'/>")
    for k, (col, txt) in enumerate(ley):
        y = H - 18 * len(ley) + 18 * k - 2
        s.append(f"<circle cx='22' cy='{y - 4}' r='5' fill='{col}'/><text x='33' y='{y}' font-size='11' fill='#13243B'>{txt}</text>")
    s.append(f"<text x='{W - 12}' y='{H - 12}' font-size='10' fill='#5C6B7A' text-anchor='end'>Norte arriba · esquema a escala, sin calles</text>")
    return (f"<svg viewBox='0 0 {W} {H}' width='100%' preserveAspectRatio='xMidYMid meet' style='display:block' "
            f"font-family='system-ui,sans-serif' role='img' aria-label='Mapa esquemático'>{''.join(s)}</svg>")


def zonas_svg(lat, lng, res) -> str:
    W, H = 640, 420
    esc, cx, cy, xy = _esquema(W, H, res["radio_busqueda"] * 1.08, lat, lng)
    s = [f"<rect width='{W}' height='{H}' rx='14' fill='#EEF2F6'/>",
         f"<circle cx='{cx}' cy='{cy}' r='{res['radio_busqueda'] * esc:.0f}' fill='none' stroke='#2A6FDB' "
         f"stroke-dasharray='6 6' stroke-width='1.5'/>"]
    for a, b in res["competidores"]:
        x, y = xy(a, b)
        s.append(f"<circle cx='{x:.0f}' cy='{y:.0f}' r='2.2' fill='#7C8794' opacity='.7'/>")
    for i, z in enumerate(res["zonas"]):
        x, y = xy(z["lat"], z["lng"])
        s.append(f"<circle cx='{x:.0f}' cy='{y:.0f}' r='{res['captacion'] * esc:.0f}' fill='{z['color']}' fill-opacity='.12' "
                 f"stroke='{z['color']}'/><circle cx='{x:.0f}' cy='{y:.0f}' r='11' fill='{z['color']}' stroke='#fff' "
                 f"stroke-width='2'/><text x='{x:.0f}' y='{y + 4:.0f}' font-size='11' font-weight='800' fill='#fff' "
                 f"text-anchor='middle'>{i + 1}</text>")
    s.append(f"<circle cx='{cx}' cy='{cy}' r='6' fill='#13243B' stroke='#fff' stroke-width='2'/>")
    s.append(f"<text x='{W - 12}' y='{H - 12}' font-size='10' fill='#5C6B7A' text-anchor='end'>Esquema sin calles · puntos "
             f"grises = competidores en INEGI · en la app es un mapa de calles</text>")
    return (f"<svg viewBox='0 0 {W} {H}' width='100%' style='display:block;border:1px solid #E3E8EF;border-radius:14px' "
            f"font-family='system-ui,sans-serif' role='img' aria-label='Zonas con oportunidad'>{''.join(s)}</svg>")


def panel(lec, r, artifact=False):
    v = vista(lec, r)
    vis = len(v.competidores)
    mapa = (mapa_svg(v, r) if artifact else
            f"<iframe class='mapa' srcdoc=\"{html.escape(db.mapa_html(v, vis), quote=True)}\" title='Mapa'></iframe>")
    neg = denue.negocios_zona(v.ubicacion.lat, v.ubicacion.lng, r, v.giro_key) if denue.disponible() else None
    nh, nr = tablero.negocios_ventana(neg, v)
    return (f"<div class='panel' data-radio='{r}' {'hidden' if r != 500 else ''}>{db.encabezado(v, 'Reporte completo')}"
            f"{tablero.pagina(v, True, vis, mapa, nh, nr)}</div>")


def giros_html(res) -> str:
    filas = ""
    for i, f in enumerate(res["giros"]):
        aqui = f"{f['hab_por_negocio']:,}" if f["hab_por_negocio"] else "sin competidores"
        mun = f"{f['hab_por_negocio_mun']:,}" if f["hab_por_negocio_mun"] else "—"
        filas += (f"<div class='fila'><div><b>{i + 1}. {html.escape(f['nombre'])}</b><br><span style='color:{f['color']};"
                  f"font-weight:800;font-size:.85rem'>● Oportunidad {f['nivel'].lower()}</span></div>"
                  f"<div class='muted'>{f['n']} competidor(es) a {res['radio']} m<br>Personas por negocio: <b>{aqui}</b> · "
                  f"municipio {mun}</div><button class='btn sec mini' data-validar='{f['giro']}'>Validar aquí</button></div>")
    ic = res.get("intensidad_comercial")
    aviso = (f"<div class='aviso'><b>Zona comercial o de paso.</b> Aquí hay {ic:.0f} veces más negocios por habitante que "
             "en el promedio del municipio: la gente viene de fuera a comprar o a trabajar. Por eso casi todos los giros "
             "salen \"competidos\" contra los vecinos. Usa el orden de la lista y valida el que te interese.</div>"
             if ic and ic >= 2 else "")
    return (f"<div class='fs-paso'>Resultado</div><h2>Qué negocio conviene en este punto</h2>"
            f"<p class='muted'>A {res['radio']} m viven unas <b>{res['poblacion']:,} personas</b> (Censo 2020). Para cada "
            f"giro comparamos cuántas personas hay por cada negocio aquí contra el promedio de <b>{html.escape(res['municipio'])}"
            f"</b>. Más personas por negocio = menos competido.</p>{aviso}{filas}"
            "<p class='muted'><b>Cómo se calcula:</b> gente que vive a la redonda (INEGI, Censo 2020) ÷ negocios del giro "
            "registrados en el DENUE de INEGI (11/2026), contra el mismo número en todo el municipio. No mide gente de paso. "
            "Sirve para elegir qué giros revisar a fondo.</p>")


def zonas_html(lat, lng, res, artifact) -> str:
    mapa = (zonas_svg(lat, lng, res) if artifact else
            f"<iframe class='mapa' style='height:430px' srcdoc=\"{html.escape(tablero.mapa_zonas_html(lat, lng, res), quote=True)}\" "
            f"title='Mapa de zonas'></iframe>")
    filas = ""
    for i, z in enumerate(res["zonas"]):
        hpn = f"{z['hab_por_negocio']:,} personas por negocio" if z["hab_por_negocio"] else "sin competidores registrados"
        filas += (f"<div class='fila'><div><b>Zona {i + 1}</b><br><span style='color:{z['color']};font-weight:800;"
                  f"font-size:.85rem'>● Oportunidad {z['nivel'].lower()}</span> <span class='muted'>· a "
                  f"{z['dist_centro'] / 1000:.1f} km</span></div><div class='muted'>{z['poblacion']:,} vecinos · "
                  f"{z['competidores']} competidor(es)<br>{hpn}{' · NSE ' + z['nse'] if z['nse'] else ''}</div>"
                  f"<button class='btn sec mini' data-zona='{i}'>Analizar esta zona</button></div>")
    return (f"<div class='fs-paso'>Resultado</div><h2>Zonas con más oportunidad para {res['giro_nombre'].lower()}</h2>"
            f"<p class='muted'>Revisamos {res['evaluadas']} puntos con al menos 2,000 vecinos a {res['captacion']} m. En "
            f"<b>{html.escape(res['municipio'])}</b> hay en promedio <b>{res['hab_por_negocio_mun']:,} personas por cada "
            f"negocio</b> de tu giro.</p>{mapa}<div style='height:10px'></div>{filas}"
            "<p class='muted'><b>Cómo se calcula:</b> dividimos el área en puntos cada 350 m y contamos la gente que vive a "
            "500 m (INEGI, Censo 2020) y los negocios del giro en el DENUE (INEGI, 11/2026). Ordenamos por personas por "
            "negocio contra el promedio del municipio. El NSE es estimado con la regla AMAI. No mide gente de paso ni "
            "rentas: es para saber dónde buscar local.</p>")


def main(artifact=False):
    f = FuenteGoogle("", os.path.join(BASE, "tests", "fixtures"), offline=True)
    lecs = [lectura(f, d, f"l{i}") for i, d in enumerate(DIRECCIONES)]
    paneles = "".join(panel(lecs[0], r, artifact) for r in RADIOS)
    comparacion = db.tabla_comparacion([vista(l, 500) for l in lecs])
    botones = "".join(f"<button data-r='{r}' class='{'on' if r == 500 else ''}'>{r} m</button>" for r in RADIOS)
    ub = lecs[0].ubicacion
    res_giros = denue.oportunidad_giros(ub.lat, ub.lng, 500)
    res_zonas = denue.zonas(GIRO, ub.lat, ub.lng, 3000)
    giros = "".join(f"<option value='{k}' {'selected' if k == GIRO else ''}>{html.escape(v['nombre'])}</option>"
                    for k, v in GIROS.items())
    radios_previos = "".join(
        f"<label class='rp'><input type='radio' name='rp' value='{r}' {'checked' if r == 500 else ''}> {txt}</label>"
        for r, txt in ((300, "300 m · unas 4 cuadras"), (500, "500 m · unos 6 min a pie"),
                       (800, "800 m · unos 10 min a pie"), (1000, "1 km · unos 12 min a pie o 3 en auto")))
    if artifact:
        mapa_previo = ("<svg id='mapsvg' viewBox='0 0 640 380' width='100%' style='display:block;border:1px solid #E3E8EF;"
                       "border-radius:14px;cursor:crosshair;background:#EEF2F6' font-family='system-ui,sans-serif' "
                       "role='img' aria-label='Mapa esquemático para marcar el local'></svg>")
        libs = ""
    else:
        mapa_previo = "<div id='mapdiv' style='height:380px;border-radius:14px;border:1px solid #E3E8EF'></div>"
        libs = ("<link rel='stylesheet' href='https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css'>"
                "<script src='https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js'></script>")
    inicio = ("<title>Tablero 4site Toluca</title>" if artifact else
              "<!doctype html><html lang='es-MX'><head><meta charset='utf-8'>"
              "<meta name='viewport' content='width=device-width,initial-scale=1'><title>4site · Recorrido de ejemplo</title>")
    css = """
body{margin:0;background:#F3F5F9;color-scheme:light;font-family:system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#13243B}
.wrap{max-width:1380px;margin:0 auto;padding:16px}
.paso-wrap{max-width:780px;margin:0 auto;padding:18px;background:#fff;border-radius:16px;border:1px solid #E3E8EF}
.paso-wrap h1{font-size:1.75rem;line-height:1.2;margin:.6rem 0}
.paso-wrap h2{font-size:1.15rem;margin:.2rem 0 .5rem}
.fs-paso{font-size:.74rem;font-weight:800;letter-spacing:.08em;color:#8A6420;text-transform:uppercase;margin-top:1.2rem}
.muted{color:#5C6B7A;font-size:.86rem;line-height:1.5}
select,input[type=text]{width:100%;box-sizing:border-box;padding:11px 12px;border-radius:9px;border:1px solid #D5DCE6;background:#F7F9FC;font:inherit;color:#13243B}
.btn{display:block;width:100%;padding:12px;border-radius:9px;border:0;background:#13243B;color:#fff;font:700 1rem system-ui,sans-serif;cursor:pointer;margin-top:10px}
.btn:focus-visible,.radios button:focus-visible,.modo:focus-visible{outline:3px solid #2A6FDB;outline-offset:2px}
.btn.sec{background:#fff;color:#13243B;border:1px solid #C9D3E0;width:auto;display:inline-block;padding:9px 16px;margin:0 0 12px}
.btn.mini{margin:0;font-size:.85rem;white-space:nowrap}
.modos{display:grid;gap:10px;margin-top:10px}
.modo{display:grid;grid-template-columns:1fr auto;gap:10px;align-items:center;text-align:left;border:1px solid #E3E8EF;border-radius:12px;padding:14px;background:#fff;cursor:pointer;font:inherit;color:#13243B}
.modo:hover{border-color:#2A6FDB}.modo.on{border-color:#13243B;box-shadow:0 0 0 2px #13243B inset}
.modo span.e{background:#13243B;color:#fff;border-radius:8px;padding:8px 14px;font-weight:700;font-size:.85rem}
.fila{display:grid;grid-template-columns:1.2fr 1.4fr auto;gap:10px;align-items:center;border:1px solid #E3E8EF;border-radius:12px;padding:12px;margin-bottom:8px}
.rp{display:inline-flex;gap:6px;align-items:center;margin:4px 14px 8px 0;font-size:.9rem}
.aviso{background:#FFF8EC;border:1px solid #F0D9A8;border-radius:12px;padding:10px 14px;font-size:.86rem;margin-bottom:12px;line-height:1.5}
.radios{display:flex;gap:6px;align-items:center;margin:0 0 12px;font-size:.85rem;color:#5C6B7A;flex-wrap:wrap}
.radios button{border:1px solid #C9D3E0;background:#fff;border-radius:99px;padding:6px 14px;font-weight:700;cursor:pointer;color:#13243B}
.radios button.on{background:#13243B;color:#fff;border-color:#13243B}
.mapa{width:100%;height:470px;border:0;border-radius:14px;display:block}
.pin{width:24px;height:24px;border-radius:50%;background:#13243B;border:3px solid #fff;box-shadow:0 0 0 3px #2A6FDB;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center}
@media (max-width:640px){.fila{grid-template-columns:1fr}.wrap{padding:10px}}
"""
    js = """
const $=id=>document.getElementById(id);
let P={...UB}; let R=500; let MODO='validar';
const dist=(a,b)=>{const r=Math.PI/180,x=(b.lng-a.lng)*r*Math.cos((a.lat+b.lat)/2*r),y=(b.lat-a.lat)*r;return 6371000*Math.hypot(x,y);};
let dibujar=()=>{};
const TXT={validar:['Analizar el punto marcado gratis','¿Qué negocio quieres abrir?','¿Dónde está el local?'],
  recomendar:['Ver qué negocio conviene aquí (gratis)','','¿Dónde está el local?'],
  zonas:['Buscar las mejores zonas (gratis)','¿Qué negocio quieres abrir o mover?','¿En qué ciudad, colonia o calle buscas?']};
function ponerModo(m){MODO=m;document.querySelectorAll('.modo').forEach(b=>b.classList.toggle('on',b.dataset.modo===m));
  $('pasos').hidden=false;$('paso-giro').hidden=(m==='recomendar');$('t-giro').textContent=TXT[m][1];$('t-dir').textContent=TXT[m][2];
  $('analizar').textContent=TXT[m][0];$('radios-previo').hidden=(m==='zonas');$('nota-zonas').hidden=(m!=='zonas');
  $('n-dir').textContent=m==='recomendar'?'Paso 1 de 1':'Paso 2 de 2';$('res-giros').hidden=true;$('res-zonas').hidden=true;
  R=(m==='zonas')?3000:(+document.querySelector('input[name=rp]:checked').value);dibujar();}
document.querySelectorAll('.modo').forEach(b=>b.onclick=()=>ponerModo(b.dataset.modo));
function iniciarMapa(){
  if(ARTIFACT){
    const W=640,H=380,cx=W/2,cy=H/2,k=Math.cos(UB.lat*Math.PI/180),svg=$('mapsvg');
    let esc=1;
    const aXY=p=>[cx+(p.lng-UB.lng)*111320*k*esc, cy-(p.lat-UB.lat)*110540*esc];
    dibujar=()=>{
      const ext=MODO==='zonas'?3600:1200; esc=(H/2-10)/ext; const paso=(MODO==='zonas'?500:100)*esc;
      const [x,y]=aXY(P); let g="<rect width='"+W+"' height='"+H+"' fill='#EEF2F6'/>";
      for(let i=-30;i<=30;i++){
        g+="<line x1='"+(cx+i*paso)+"' y1='0' x2='"+(cx+i*paso)+"' y2='"+H+"' stroke='#DDE3EA'/>";
        g+="<line x1='0' y1='"+(cy+i*paso)+"' x2='"+W+"' y2='"+(cy+i*paso)+"' stroke='#DDE3EA'/>";
      }
      const o=aXY(UB);
      g+="<circle cx='"+o[0]+"' cy='"+o[1]+"' r='5' fill='#9AA5B1'/><text x='"+(o[0]+8)+"' y='"+(o[1]-8)+"' font-size='11' fill='#5C6B7A'>dirección escrita</text>";
      g+="<circle cx='"+x+"' cy='"+y+"' r='"+(R*esc)+"' fill='#2A6FDB' fill-opacity='.07' stroke='#2A6FDB' stroke-width='1.5' stroke-dasharray='6 6'/>";
      g+="<circle cx='"+x+"' cy='"+y+"' r='11' fill='#13243B' stroke='#fff' stroke-width='3'/><text x='"+x+"' y='"+(y+4)+"' font-size='11' fill='#fff' text-anchor='middle'>★</text>";
      g+="<text x='"+(W-10)+"' y='"+(H-10)+"' font-size='10' fill='#5C6B7A' text-anchor='end'>Esquema sin calles · cuadros de "+(MODO==='zonas'?'500':'100')+" m · en la app es un mapa de calles</text>";
      svg.innerHTML=g;
    };
    svg.addEventListener('click',e=>{const b=svg.getBoundingClientRect(),sx=(e.clientX-b.left)*W/b.width,sy=(e.clientY-b.top)*H/b.height;
      P={lat:UB.lat+(cy-sy)/esc/110540,lng:UB.lng+(sx-cx)/esc/(111320*k)};dibujar();actualizar();});
  } else {
    const m=L.map('mapdiv').setView([UB.lat,UB.lng],16);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Tiles © Esri — Esri, HERE, Garmin, © OpenStreetMap'}).addTo(m);
    const pin=L.marker([UB.lat,UB.lng],{icon:L.divIcon({className:'',html:'<div class="pin">★</div>',iconSize:[24,24],iconAnchor:[12,12]})}).addTo(m);
    const circ=L.circle([UB.lat,UB.lng],{radius:R,color:'#2A6FDB',weight:1.5,dashArray:'6 6',fillOpacity:.06}).addTo(m);
    dibujar=()=>{pin.setLatLng([P.lat,P.lng]);circ.setLatLng([P.lat,P.lng]);circ.setRadius(R);m.fitBounds(circ.getBounds(),{padding:[20,20]});};
    m.on('click',e=>{P={lat:e.latlng.lat,lng:e.latlng.lng};dibujar();actualizar();});
    setTimeout(()=>{m.invalidateSize();dibujar();},200);
  }
  dibujar();
}
function actualizar(){
  const d=dist(UB,P);
  $('punto').textContent=d<3?'📍 Punto de la dirección encontrada.':'📍 Punto marcado: '+P.lat.toFixed(5)+', '+P.lng.toFixed(5)+' · a '+Math.round(d)+' m de la dirección escrita';
}
$('buscar').onclick=()=>{const primera=$('encontrado').hidden;$('encontrado').hidden=false;if(primera)iniciarMapa();};
document.querySelectorAll('input[name=rp]').forEach(i=>i.onchange=()=>{R=+i.value;dibujar();});
function verRadio(r){document.querySelectorAll('.radios button').forEach(x=>x.classList.toggle('on',+x.dataset.r===r));
  document.querySelectorAll('.panel').forEach(p=>p.hidden=+p.dataset.radio!==r);}
function abrirTablero(avisos){
  verRadio(R>500||MODO==='zonas'?500:R);
  const v=$('aviso-res'); if(v)v.remove();
  if(avisos.length){const n=document.createElement('div');n.className='aviso';n.id='aviso-res';n.textContent=avisos.join(' ');$('resultado').prepend(n);}
  $('paso').hidden=true;$('resultado').hidden=false;window.scrollTo(0,0);
}
function avisoPunto(){return dist(UB,P)>15?['En este ejemplo solo hay datos del punto original de la dirección: te mostramos ese análisis. En la app real se analiza el punto que marques.']:[];}
$('analizar').onclick=()=>{
  if(MODO==='recomendar'){$('res-giros').hidden=false;if(dist(UB,P)>15)alert('En este ejemplo el resultado es del punto original de la dirección. En la app se calcula para el punto que marques.');$('res-giros').scrollIntoView({behavior:'smooth'});return;}
  if(MODO==='zonas'){$('res-zonas').hidden=false;$('res-zonas').scrollIntoView({behavior:'smooth'});return;}
  const avisos=avisoPunto(); if(R>500)avisos.unshift('En este ejemplo solo hay datos grabados para 300 y 500 m: te mostramos 500 m.');
  abrirTablero(avisos);
};
document.querySelectorAll('[data-validar]').forEach(b=>b.onclick=()=>{
  const g=b.dataset.validar; abrirTablero(g==='cafeteria'?avisoPunto():['En este ejemplo solo está grabado el análisis de cafetería: te lo mostramos. En la app se analiza el giro que elijas.']);});
document.querySelectorAll('[data-zona]').forEach(b=>b.onclick=()=>abrirTablero(['En este ejemplo solo está grabado el análisis del punto original: te lo mostramos. En la app se abre el tablero en el centro de la zona '+(+b.dataset.zona+1)+'.']));
$('volver').onclick=()=>{$('resultado').hidden=true;$('paso').hidden=false;window.scrollTo(0,0);};
document.querySelectorAll('.radios button').forEach(b=>b.onclick=()=>verRadio(+b.dataset.r));
"""
    nota_mapa = ("Los mapas son esquemas a escala; en la app son mapas de calles interactivos." if artifact
                 else "Necesita internet para cargar los mapas.")
    modos = "".join(f"<button class='modo' data-modo='{k}'><div><b>{t}</b><br><span class='muted'>{d}</span></div>"
                    f"<span class='e'>Empezar</span></button>" for k, t, d in (
                        ("validar", "✅ Validar mi idea", "Ya tengo el giro y el local. ¿Funcionaría ahí?"),
                        ("recomendar", "💡 ¿Qué negocio pongo aquí?", "Tengo el local, no el giro. Comparamos 15 giros en ese punto."),
                        ("zonas", "🗺️ ¿Dónde abrir o reubicarme?", "Tengo el giro y busco zona, o voy a cerrar y quiero moverme.")))
    pagina = f"""{inicio}{libs}
{db.CSS}{tablero.CSS}
<style>{css}</style>{'' if artifact else '</head><body>'}<div class='wrap'>
<div class='aviso'><b>Recorrido de ejemplo de 4site.</b> Así se ve la app: eliges qué necesitas, el giro y la dirección, marcas
el punto en el mapa y analizas. Los resultados son datos reales de Toluca (Google Maps, 24/11/2026; INEGI: Censo 2020 y
DENUE 11/2026). {nota_mapa}</div>

<div id='paso' class='paso-wrap'>
  <div style='display:flex;justify-content:space-between;align-items:center'><div class='db-logo'><b>4</b>SITE</div>
    <i style='color:#8A6420'>Don't guess. Foresee.</i></div>
  <h1>¿Vas a abrir o mover un negocio? Revisa la zona antes de firmar.</h1>
  <p class='muted'>Valida un local, descubre qué negocio conviene en un punto o encuentra las zonas con más oportunidad para
    tu giro. La primera consulta es gratis.</p>
  <div class='fs-paso'>¿Qué necesitas?</div><div class='modos'>{modos}</div>
  <div id='pasos' hidden>
  <div id='paso-giro'><div class='fs-paso'>Paso 1 de 2</div><h2 id='t-giro'>¿Qué negocio quieres abrir?</h2>
  <select id='giro' aria-label='Giro'>{giros}</select>
  <p class='muted'>{html.escape(MODO_EXPLICACION[GIROS[GIRO]['modo']])}</p></div>
  <div class='fs-paso' id='n-dir'>Paso 2 de 2</div><h2 id='t-dir'>¿Dónde está el local?</h2>
  <input id='dir' type='text' value='{html.escape(DIRECCIONES[0])}' aria-label='Dirección'>
  <p class='muted'>También puedes pegar un enlace de Google Maps o coordenadas.</p>
  <button class='btn' id='buscar'>Buscar dirección</button>
  <div id='encontrado' hidden>
    <p style='margin:14px 0 4px'><b>Encontramos:</b> {html.escape(ub.direccion)}</p>
    <p class='muted' style='margin:0 0 8px'><b>Da clic en el mapa</b> para mover el punto. Analizamos el punto marcado, no
      solo la dirección escrita.</p>
    <div id='radios-previo'><div class='muted' style='margin-bottom:4px'>Área de estudio</div><div>{radios_previos}</div></div>
    <p class='muted' id='nota-zonas' hidden>Buscamos zonas a 3 km a la redonda (en la app eliges 2, 3 o 5 km).</p>
    {mapa_previo}
    <p class='muted' id='punto' style='margin:8px 0 0'>📍 Punto de la dirección encontrada.</p>
    <button class='btn' id='analizar'>Analizar el punto marcado gratis</button>
  </div>
  <div id='res-giros' hidden>{giros_html(res_giros)}</div>
  <div id='res-zonas' hidden>{zonas_html(ub.lat, ub.lng, res_zonas, artifact)}</div>
  </div>
</div>

<div id='resultado' hidden>
<button class='btn sec' id='volver'>← Revisar otra ubicación</button>
<div class='radios'>Área de estudio: {botones} <span>(en la app también hay 800 m y 1 km) · Da clic en cualquier
  ventana para leer qué significa.</span></div>
{paneles}
<div class='db-sec'>Comparación de locales (así se ve cuando el cliente analiza 2 o 3)</div>{comparacion}
<p class='db-note'>4site · Don't guess. Foresee. · Reporte de apoyo; no sustituye la verificación en persona.</p>
</div>
</div>
<script>const UB={{lat:{ub.lat},lng:{ub.lng}}}; const ARTIFACT={'true' if artifact else 'false'};{js}</script>{'' if artifact else '</body></html>'}"""
    salida = os.path.join(BASE, "landing", "tablero_liga.html" if artifact else "tablero_demo.html")
    with open(salida, "w", encoding="utf-8") as fh:
        fh.write(pagina)
    print("Escrito:", salida, f"{len(pagina) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
    main(artifact=True)
