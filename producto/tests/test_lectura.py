"""Pruebas sin conexión: lógica de lectura, calculadora, coordenadas, códigos y PDF."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from foursite.accesos import Accesos  # noqa: E402
from foursite.analisis import analizar, calculadora, contexto_municipal  # noqa: E402
from foursite.datos import ErrorDatos, FuenteGoogle, Lugar, Ubicacion, extraer_coordenadas, tipo_de_calle  # noqa: E402
from foursite.giros import GIROS  # noqa: E402
from foursite.reporte_pdf import generar_pdf  # noqa: E402

UB = Ubicacion(19.2826, -99.6557, "Av. Benito Juárez 100, Centro, Toluca, Méx.", "exacta",
               calle="Avenida Benito Juárez", colonia="Centro", municipio="Toluca", estado="México")


def lugar(n, d, rating=4.2, res=50, cat="", dlat=0.001):
    return Lugar(id=n, nombre=n, tipos=["cafe"], lat=UB.lat + dlat * d / 100, lng=UB.lng, distancia_m=d,
                 calificacion=rating, resenas=res, categoria=cat)


ATR_OK = [lugar(f"a{i}", 100 + i * 30, cat="escuela") for i in range(8)]


def test_sin_competencia_paso_suma_maximo_y_avisa():
    lec = analizar("comida_rapida", UB, [], False, ATR_OK)
    assert lec.componentes[0].puntos == 40
    assert any("300 m" in v for v in lec.ventajas)


def test_cobertura_baja_no_premia_ausencia():
    lec = analizar("comida_rapida", UB, [], False, [lugar("Parque", 200, cat="parque")])
    assert lec.componentes[0].puntos <= 24
    assert any("Cobertura limitada" in a for a in lec.avisos)
    assert not any("No encontramos otro negocio" in v for v in lec.ventajas)


def test_destino_sin_competencia_es_riesgo_no_ventaja():
    lec = analizar("consultorio", UB, [], False, ATR_OK)
    assert lec.componentes[0].puntos == 22
    assert any("demanda" in r for r in lec.riesgos)


def test_competidor_consolidado_cerca_resta_y_aparece_en_riesgos():
    comp = [lugar("Café Fuerte", 90, 4.7, 1200)]
    lec = analizar("cafeteria", UB, comp, False, [])
    assert any("Café Fuerte" in r for r in lec.riesgos)
    assert any("Café Fuerte" in r for r in lec.revisar)


def test_indice_en_rango_y_niveles():
    for giro in GIROS:
        lec = analizar(giro, UB, [lugar(f"c{i}", 50 * i) for i in range(1, 12)], True,
                       [lugar("Escuela", 120, cat="escuela"), lugar("Metro", 200, cat="transporte")])
        assert 0 <= lec.indice <= 100
        assert lec.nivel in ("favorable", "reservas", "desfavorable")
        assert lec.ventajas and lec.riesgos and len(lec.revisar) >= 5


def test_atractores_fallidos_se_avisan():
    lec = analizar("farmacia", UB, [], False, None)
    assert lec.componentes[1].puntos == 0
    assert lec.avisos


def test_calculadora():
    r = calculadora(renta=15000, otros_fijos=20000, margen_pct=50, ticket=100, dias_mes=25)
    assert r["ventas_mes"] == 70000
    assert r["clientes_dia"] == 28.0


def test_tipo_calle():
    assert tipo_de_calle("Avenida Hidalgo") == "avenida"
    assert tipo_de_calle("Calzada de Tlalpan") == "principal"
    assert tipo_de_calle("Privada Las Rosas") == "local"
    assert tipo_de_calle("") == "desconocida"


def test_coordenadas():
    assert extraer_coordenadas("19.4326, -99.1332") == (19.4326, -99.1332)
    assert extraer_coordenadas("https://www.google.com/maps/place/X/@20.6736,-103.344,17z") == (20.6736, -103.344)
    assert extraer_coordenadas("Av. Juárez 120 Toluca") is None
    with pytest.raises(ErrorDatos):
        extraer_coordenadas("40.7128, -74.0060")  # Nueva York


def test_contexto_municipal():
    cm = contexto_municipal(UB)
    assert cm and "Toluca" in cm["alcance"]
    assert contexto_municipal(Ubicacion(0, 0, "", "exacta", municipio="Inexistente", estado="")) is None


def test_geocode_demasiado_general_se_marca():
    data = {"status": "OK", "results": [{"formatted_address": "México", "types": ["country", "political"],
                                         "geometry": {"location": {"lat": 23.6, "lng": -102.5},
                                                      "location_type": "APPROXIMATE"},
                                         "address_components": [{"long_name": "México", "short_name": "MX",
                                                                 "types": ["country", "political"]}]}]}
    assert FuenteGoogle._parsear_geocode(data)[0].precision == "general"


def test_offline_sin_fixture_falla_claro(tmp_path):
    f = FuenteGoogle("", str(tmp_path), offline=True)
    with pytest.raises(ErrorDatos) as e:
        f.geocodificar("cualquier cosa")
    assert e.value.tipo == "offline"


def test_codigos_prueba_y_consumo(tmp_path):
    a = Accesos("", archivo_usos=str(tmp_path / "u.json"), demo=True)
    assert a.validar("REPORTE-TEST")["ok"]
    assert not a.validar("NO-EXISTE")["ok"]
    assert a._usos_maximos("4SITE-299-ABCD", "reporte") == 3


def test_pdf_una_y_varias_ubicaciones():
    comp = [lugar("Café ☕ & Té", 90, 4.7, 1200), lugar("Otro", 250)]
    atr = [lugar("Escuela Primaria", 120, cat="escuela")]
    l1 = analizar("cafeteria", UB, comp, False, atr)
    l2 = analizar("cafeteria", UB, [], False, [])
    calc = calculadora(15000, 20000, 60, 85)
    pdf1 = generar_pdf([l1], {0: {**calc, "renta": 15000, "otros": 20000, "margen": 60, "ticket": 85, "dias": 26}})
    pdf2 = generar_pdf([l1, l2], es_muestra=True)
    assert pdf1[:4] == b"%PDF" and len(pdf1) > 5000
    assert pdf2[:4] == b"%PDF" and len(pdf2) > len(pdf1)


def test_dashboard_se_arma_sin_errores_y_escapa_html():
    from foursite import dashboard as db
    comp = [lugar("Café <b>X</b>", 80, 4.7, 900), lugar("Sin reseñas", 40, None, 0), lugar("Otro", 250, 3.5, 30)]
    for atr in (ATR_OK, None):
        lec = analizar("cafeteria", UB, comp, False, atr)
        piezas = [db.encabezado(lec, "Vista gratis"), db.tarjeta_indice(lec), db.tarjeta_numeros(lec),
                  db.tarjeta_veredicto(lec), db.tarjeta_competencia(lec, 3), db.grafica_distancias(lec),
                  db.grafica_atractores(lec), db.grafica_fuerza(lec, 3), db.lectura_mapa(lec),
                  db.mapa_html(lec, 3), db.tabla_comparacion([lec, lec])]
        assert all("<b>X</b>" not in p for p in piezas[:-2])
        assert all("\n    " not in p for p in piezas if not p.startswith("<!doctype"))
    # los que tienen reseñas van primero en lista, mapa y gráfica
    assert [c.nombre for c in db.ordenados(lec)][-1] == "Sin reseñas"
    calc = calculadora(15000, 20000, 65, 85)
    assert "$" in db.tarjeta_calculo(calc, 15000, 20000, 65)


def test_demografia_inegi_en_tablero_y_pdf():
    from foursite import dashboard as db, inegi
    if not inegi.disponible():
        pytest.skip("datos INEGI no instalados")
    lec = analizar("cafeteria", UB, [lugar("C", 100)], False, ATR_OK)
    for lat, lng in ((19.2433, -103.7250), (18.7, -104.6)):  # Colima centro y mar
        lec.demografia = inegi.consultar(lat, lng, 500)
        if lec.demografia is None:  # fuera de los estados instalados
            assert db.tarjeta_demografia(lec, True) == ""
            continue
        for completo in (True, False):
            h = db.tarjeta_demografia(lec, completo)
            assert "Censo 2020" in h or "INEGI" in h
        assert generar_pdf([lec], {})[:4] == b"%PDF"
    lec.demografia = inegi.consultar(19.2433, -103.7250, 500)
    assert lec.demografia.poblacion_2020 > 500 and lec.demografia.manzanas > 10
    assert abs(sum(v or 0 for v in lec.demografia.edades.values()) - 100) < 2


def test_nse_amai_aproximado():
    from foursite import inegi
    alto = {"TVIVPARHAB": 100, "TOTHOG": 100, "GRAPROES": 16, "VPH_INTER": 100, "VPH_AUTOM": 100, "VPH_EXCSA": 100,
            "VPH_1DOR": 0, "VPH_2YMASD": 100, "POCUPADA": 200}
    bajo = {"TVIVPARHAB": 100, "TOTHOG": 100, "GRAPROES": 4, "VPH_INTER": 5, "VPH_AUTOM": 5, "VPH_EXCSA": 80,
            "VPH_1DOR": 90, "VPH_2YMASD": 10, "POCUPADA": 90}
    pa, pb = inegi.puntos_amai_manzana(alto), inegi.puntos_amai_manzana(bajo)
    assert pa > pb
    assert inegi.nivel_amai(pa) in ("C+", "A/B") and inegi.nivel_amai(pb) in ("D", "E", "D+")
    assert inegi.puntos_amai_manzana({"TVIVPARHAB": 0}) is None


class _Resp:
    def __init__(self, data, code=200):
        self._d, self.status_code = data, code

    def json(self):
        return self._d

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def test_stripe_desbloqueo_inmediato(monkeypatch):
    from foursite import accesos as A
    estado = {"usados": "0", "monto": 29900, "pagado": "paid"}
    posts = []

    def fake_get(url, **kw):
        if url.endswith("cs_no"):
            return _Resp({}, 404)
        return _Resp({"payment_status": estado["pagado"], "currency": "mxn", "amount_total": estado["monto"],
                      "payment_intent": {"id": "pi_1", "metadata": {A.PagosStripe.CAMPO_USOS: estado["usados"]}}})

    def fake_post(url, data=None, **kw):
        posts.append((url, data))
        estado["usados"] = data[f"metadata[{A.PagosStripe.CAMPO_USOS}]"]
        return _Resp({})
    monkeypatch.setattr(A.requests, "get", fake_get)
    monkeypatch.setattr(A.requests, "post", fake_post)
    p = A.PagosStripe("rk_test_x", 29900, ubicaciones=3)
    r = p.verificar("cs_ok")
    assert r["ok"] and r["restantes"] == 3 and A.PagosStripe.es_codigo(r["codigo"])
    for _ in range(3):
        assert p.consumir(r["codigo"])
    assert posts[-1][0].endswith("/payment_intents/pi_1")
    assert not p.verificar("cs_ok")["ok"]                      # ya usó las 3 ubicaciones
    estado.update(usados="0", monto=9900)
    assert "no corresponde" in p.verificar("cs_ok")["mensaje"]  # enlace viejo de $99
    estado.update(monto=29900, pagado="unpaid")
    assert not p.verificar("cs_ok")["ok"]
    assert not p.verificar("cs_no")["ok"] and not p.verificar("abc")["ok"]
    assert "correo" in A.PagosStripe("", 29900).verificar("cs_x")["mensaje"]


def test_socio_marca_y_ficha_en_pdf(tmp_path, monkeypatch):
    from foursite import socios
    sj = '{"inmo-x": {"nombre": "Inmo X", "codigo": "X-1", "cupo_mensual": 2, "logo": "assets/socio_demo.png"}}'
    ss = socios.cargar(sj)
    s = ss["inmo-x"]
    monkeypatch.setattr(socios, "ARCHIVO_USOS", str(tmp_path / "u.json"))
    assert socios.restantes(s) == 2
    socios.registrar_uso(s)
    assert socios.restantes(s) == 1
    assert socios.cargar("no es json") == {}
    lec = analizar("cafeteria", UB, [lugar("C", 100)], False, ATR_OK)
    pdf = generar_pdf([lec], {}, marca={"nombre": s.nombre, "logo_ruta": s.logo_ruta, "contacto": "a@b.mx"},
                      fichas={0: {"cliente": "Ana", "asesor": "Luis", "renta": 18000, "m2": 60, "notas": "2 cajones"}})
    assert pdf[:4] == b"%PDF" and len(pdf) > 5000


def test_tablero_ventanas_y_pagina():
    from foursite import tablero
    comp = [lugar("Café <b>X</b>", 80, 4.7, 900), lugar("Otro", 250, 3.5, 30)]
    lec = analizar("cafeteria", UB, comp, False, ATR_OK)
    for completo in (True, False):
        vs = tablero.ventanas(lec, completo, 3 if not completo else 99)
        claves = [v["clave"] for v in vs]
        assert claves[:4] == ["diagnostico", "competencia", "atractores", "poblacion"]
        assert {"renta", "visita", "fuentes"} <= set(claves)
        assert all(v["cuerpo"] and v["grande"] for v in vs)
        assert all("<b>X</b>" not in v["cuerpo"] for v in vs)
    h = tablero.pagina(lec, True, 99, "<svg></svg>")
    assert h.count("data-abre=") >= 8 and "c-renta" not in h.split("<template")[0]
    assert "id='c-renta'" in h   # la calculadora va dentro de su ventana


def test_denue_oportunidad_y_zonas():
    from foursite import denue, inegi
    if not (denue.disponible() and inegi.disponible()):
        pytest.skip("datos DENUE/INEGI no instalados")
    lat, lng = 19.2904884, -99.6570429   # Centro de Toluca
    r = denue.oportunidad_giros(lat, lng, 500)
    assert len(r["giros"]) == len(denue.GIRO_SCIAN) and r["poblacion"] > 1000
    rat = [f["ratio"] for f in r["giros"] if f["ratio"] is not None]
    assert rat == sorted(rat, reverse=True)
    for f in r["giros"]:   # lo que se muestra cuadra con el nivel
        if f["n"] and f["hab_por_negocio_mun"] and f["ratio"]:
            assert abs(f["hab_por_negocio"] / f["hab_por_negocio_mun"] - f["ratio"]) < .05
    z = denue.zonas("cafeteria", lat, lng, 3000)
    assert 0 < len(z["zonas"]) <= 8
    for i, a in enumerate(z["zonas"]):
        for b in z["zonas"][i + 1:]:
            assert denue._dist(a["lat"], a["lng"], [b["lat"]], [b["lng"]])[0] >= 999
    n = denue.negocios_zona(lat, lng, 500, "cafeteria")
    assert n["giro_n"] > 0 and n["total"] >= n["giro_n"]
    assert denue.cerca(40.7, -74.0, 500) is None   # fuera de México: sin datos, sin inventar


def test_presentacion_pptx():
    from io import BytesIO
    from pptx import Presentation
    from foursite.analisis import calculadora
    from foursite.presentacion import generar_pptx
    comp = [lugar("Café **X**", 80, 4.7, 900), lugar("Otro", 250, 3.5, 30)]
    lec = analizar("cafeteria", UB, comp, False, ATR_OK)
    calc = {**calculadora(15000, 20000, 60, 70, 26), "renta": 15000, "otros": 20000, "margen": 60, "ticket": 70, "dias": 26}
    datos = generar_pptx([lec, lec], {0: calc})
    prs = Presentation(BytesIO(datos))
    textos = " ".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
    assert len(prs.slides) >= 10 and "Comparación" in textos and "**" not in textos
    assert "Clientes al día" in textos and "4site" in textos


def test_paquetes_reglas_y_equivalencias():
    from foursite import planes as P
    from foursite.accesos import Accesos
    assert [P.PLANES[k].precio for k in P.ORDEN_VENTA] == [0, 149, 299, 999]
    assert P.normalizar("basic") == "basico" and P.normalizar("reporte") == "completo"
    assert P.normalizar("premium") == "pro" and P.normalizar(None) == "gratis"
    assert not P.PLANES["gratis"].tiene(P.PDF) and P.PLANES["basico"].tiene(P.PDF)
    assert not P.PLANES["basico"].tiene(P.PPTX) and P.PLANES["completo"].tiene(P.PPTX)
    assert P.PLANES["pro"].tiene(P.GIRO_LIBRE) and not P.PLANES["completo"].tiene(P.GIRO_LIBRE)
    assert P.por_monto(14900) == "basico" and P.por_monto(29900) == "completo" and P.por_monto(99900) == "pro"
    assert P.por_monto(9800) is None
    a = Accesos(demo=True)
    assert a._paquete("4SITE-149-AB", "x") == "basico" and a._usos_maximos("4SITE-999-AB", "x") == 8
    assert a._paquete("4SITE-99-AB", "basic") == "basico" and a._paquete("4SITE-999-AB", "premium") == "pro"
    r = a.validar("PRO-TEST")
    assert r["ok"] and r["plan"] == "pro"
    h = P.tabla_html("basico", ligas={"completo": "https://buy.stripe.com/x"})
    assert "Tu paquete" in h and "Recomendado" in h and "https://buy.stripe.com/x" in h
    assert "Básico" in P.candado_html("poblacion")


def test_stripe_paquete_por_monto(monkeypatch):
    from foursite import accesos as A
    monto = {"v": 14900}
    monkeypatch.setattr(A.requests, "get", lambda url, **kw: _Resp(
        {"payment_status": "paid", "currency": "mxn", "amount_total": monto["v"],
         "payment_intent": {"id": "pi_1", "metadata": {}}}))
    p = A.PagosStripe("rk_test_x", 14900, precios={"basico": 149, "completo": 299, "pro": 999})
    r = p.verificar("cs_1")
    assert r["plan"] == "basico" and r["restantes"] == 1
    monto["v"] = 99900
    r = p.verificar("cs_1")
    assert r["plan"] == "pro" and r["restantes"] == 8


def test_zonas_solo_en_pro():
    from foursite import planes as P
    assert [P.PLANES[k].zonas for k in P.ORDEN_VENTA] == [0, 0, 0, None]
    assert [P.PLANES[k].tiene(P.ZONAS) for k in P.ORDEN_VENTA] == [False, False, False, True]
    assert P.PLANES["pro"].tiene(P.ZONAS_5KM) and not P.PLANES["completo"].tiene(P.ZONAS_5KM)


def test_ligas_viejas_de_stripe():
    from foursite import planes as P
    assert [P.por_monto(c) for c in (9900, 14900, 29900, 49900, 89900, 99900)] == \
        ["basico", "basico", "completo", "completo", "completo", "pro"]


def test_giros_desde_basico():
    from foursite import planes as P
    assert [P.PLANES[k].tiene(P.GIROS) for k in P.ORDEN_VENTA] == [False, True, True, True]


def test_mapas_sin_conexion():
    from io import BytesIO
    from PIL import Image
    from foursite import mapas
    comp = [lugar("Café X", 80, 4.7, 900), lugar("Otro", 250, 3.5, 30)]
    lec = analizar("cafeteria", UB, comp, False, ATR_OK)
    for png, tam in ((mapas._mapa_entorno(lec, red=False), (1400, 875)),
                     (mapas._mapa_ubicacion(lec, red=False), (1400, 500))):
        assert Image.open(BytesIO(png)).size == tam
    assert mapas.color_competidor(comp[0]) == mapas.COL["bien"] and mapas.color_competidor(comp[1]) == mapas.COL["mal"]


def test_esquina_o_media_cuadra():
    from foursite import esquina as E
    # Cuadrícula: "Av A" de oeste a este; "Calle B" y "Calle C" la cruzan a 100 m de distancia.
    lat0, lng0 = 19.3, -99.1
    m = 1 / (111_320 * 0.9438)          # grados de longitud por metro a esa latitud
    n = lambda i, la, lo: {"type": "node", "id": i, "lat": la, "lon": lo}
    datos = {"elements": [
        n(1, lat0, lng0 - 100 * m), n(2, lat0, lng0), n(3, lat0, lng0 + 100 * m), n(4, lat0, lng0 + 200 * m),
        n(5, lat0 + 0.001, lng0), n(6, lat0 - 0.001, lng0), n(7, lat0 + 0.001, lng0 + 100 * m), n(8, lat0 - 0.001, lng0 + 100 * m),
        {"type": "way", "id": 10, "nodes": [1, 2, 3, 4], "tags": {"highway": "secondary", "name": "Av A"}},
        {"type": "way", "id": 11, "nodes": [5, 2, 6], "tags": {"highway": "residential", "name": "Calle B"}},
        {"type": "way", "id": 12, "nodes": [7, 3, 8], "tags": {"highway": "residential", "name": "Calle C"}},
        {"type": "way", "id": 13, "nodes": [5, 7], "tags": {"highway": "footway"}},   # no cuenta
    ]}
    banqueta = 0.00015                    # unos 17 m al norte del eje de la avenida (la fachada)
    esq = E.clasificar(lat0 + banqueta, lng0 + 8 * m, datos)
    medio = E.clasificar(lat0 + banqueta, lng0 + 50 * m, datos)
    assert esq.tipo == "esquina" and set(esq.calles_cruce) == {"Av A", "Calle B"}
    assert medio.tipo == "media_cuadra" and 45 <= medio.distancia_m <= 55 and medio.calle_frente == "Av A"
    comp = [lugar("Café X", 80, 4.7, 900)]
    a = analizar("cafeteria", UB, comp, False, ATR_OK, posicion=esq)
    b = analizar("cafeteria", UB, comp, False, ATR_OK, posicion=medio)
    assert a.indice > b.indice and "esquina" in a.que_significa and "media cuadra" in b.que_significa
    assert any("media cuadra" in r for r in b.riesgos) and any("esquina" in v for v in a.ventajas)


def test_stripe_activar_por_correo(monkeypatch):
    from foursite import accesos as A
    vistos = {}

    def falso_get(url, **kw):
        vistos.update(kw.get("params") or {})
        return _Resp({"data": [
            {"id": "cs_viejo", "created": 100, "payment_status": "paid", "currency": "mxn", "amount_total": 14900,
             "customer_details": {"name": "José Pérez López"},
             "payment_intent": {"id": "pi_a", "metadata": {"4site_ubicaciones_usadas": "1"}}},   # ya usado
            {"id": "cs_nuevo", "created": 200, "payment_status": "paid", "currency": "mxn", "amount_total": 29900,
             "customer_details": {"name": "José Pérez López"},
             "payment_intent": {"id": "pi_b", "metadata": {}}},
        ]})
    monkeypatch.setattr(A.requests, "get", falso_get)
    p = A.PagosStripe("rk_test_x", 9900, precios={"basico": 149, "completo": 299, "pro": 999})
    r = p.buscar_por_correo("  Cliente@Correo.mx ", "jose perez")
    assert r["ok"] and r["codigo"] == "STRIPE:cs_nuevo" and r["plan"] == "completo" and r["restantes"] == 3
    assert vistos["customer_details[email]"] == "cliente@correo.mx" and vistos["status"] == "complete"
    assert not p.buscar_por_correo("sin-arroba", "jose perez")["ok"]
    for nombre in ("", "perez", "maria perez"):        # conocer el correo no basta para usar el paquete de otro
        assert not p.buscar_por_correo("cliente@correo.mx", nombre)["ok"]
    assert not A.PagosStripe("", 9900).buscar_por_correo("a@b.mx", "jose perez")["ok"]


# ── Seguridad ────────────────────────────────────────────────────────────────
def test_codigos_de_prueba_cerrados_en_produccion(tmp_path):
    from foursite.accesos import CODIGOS_PRUEBA, leer_codigos
    a = Accesos("", archivo_usos=str(tmp_path / "u.json"), codigos=leer_codigos("4site-299-abc:reporte,\nMIO-1:pro"))
    assert not any(a.validar(c)["ok"] for c in CODIGOS_PRUEBA)
    assert a.validar("4SITE-299-ABC")["restantes"] == 3 and a.validar("mio-1")["plan"] == "pro"
    assert [a.consumir("4SITE-299-ABC") for _ in range(4)] == [True, True, True, False]   # no se pasa del tope


def test_nada_secreto_en_el_codigo():
    import pathlib
    import re
    raiz = pathlib.Path(__file__).resolve().parents[1]
    txt = "\n".join(p.read_text(encoding="utf-8") for p in [raiz / "app.py", *(raiz / "foursite").glob("*.py")])
    assert 'cfg("SHEET_ID", "")' in txt and "docs.google.com/spreadsheets/d/{SHEET_ID}" in txt
    assert not re.search(r"AIza[0-9A-Za-z_-]{30}|[rs]k_live_[0-9A-Za-z]{8}|sk-ant-", txt)


def test_stripe_reembolso_doble_uso_y_guardados(monkeypatch):
    import json
    from foursite import accesos as A
    md, cargo, escribe = {}, {"refunded": False, "code": 200}, {"code": 200}

    def fake_get(url, **kw):
        if "/charges/" in url:
            return _Resp({"refunded": cargo["refunded"]}, cargo["code"])
        return _Resp({"payment_status": "paid", "currency": "mxn", "amount_total": 14900,
                      "payment_intent": {"id": "pi_1", "latest_charge": "ch_1", "metadata": dict(md)}})

    def fake_post(url, data=None, **kw):
        if escribe["code"] == 200:
            md.update({k[9:-1]: v for k, v in data.items()})
        return _Resp({}, escribe["code"])
    monkeypatch.setattr(A.requests, "get", fake_get)
    monkeypatch.setattr(A.requests, "post", fake_post)
    p = A.PagosStripe("rk", 9900)
    cod = p.verificar("cs_a")["codigo"]
    reg = json.dumps({"giro": "cafeteria", "lat": 19.29, "lng": -99.65, "radio": 500, "dir": "Av. Ñ 1"}, ensure_ascii=False)
    assert p.consumir(cod, reg) and not p.consumir(cod, reg)     # segunda pestaña: ya no hay
    r = p.verificar("cs_a")
    assert not r["ok"] and r["guardados"][0]["dir"] == "Av. Ñ 1"   # pero su análisis se puede reabrir
    cargo["code"] = 403
    assert p.verificar("cs_a")["guardados"]                        # sin permiso de Charges no truena
    cargo.update(code=200, refunded=True)
    r = p.verificar("cs_a")
    assert "reembolsado" in r["mensaje"] and not r.get("guardados")
    md.clear(); cargo["refunded"] = False; escribe["code"] = 403   # la clave no puede escribir: no regala usos
    q = A.PagosStripe("rk", 9900)
    assert q.consumir("STRIPE:cs_b") and not q.verificar("cs_b")["ok"]
    for malo in ("cs_x/../../charges", "cs_a?x=1", "cs_", "cs_a#"):
        assert "no es válido" in p.verificar(malo)["mensaje"]


def test_limites():
    from foursite.limites import Limites
    t = {"v": 0}
    l = Limites(reloj=lambda: t["v"])
    assert [l.permitir("a", 2, 60) for _ in range(3)] == [True, True, False]
    assert l.permitir("b", 2, 60)
    t["v"] = 61
    assert l.permitir("a", 2, 60)


def test_mapa_no_filtra_nombres_ni_ejecuta_codigo():
    from foursite import dashboard as db
    comp = [lugar("</script><script>alert(1)</script><!--", 50, 4.5, 400), lugar("Café Secreto", 90, 4.7, 1200)]
    lec = analizar("cafeteria", UB, comp, False, ATR_OK)
    h = db.mapa_html(lec, 1)
    datos = h[h.index("const D="):h.index("const esc")]
    assert "<" not in datos and "Café Secreto" not in h
    assert "Café Secreto" in db.mapa_html(lec, 2) and h.count('integrity="sha384-') == 2


def test_socio_respeta_cupo(tmp_path, monkeypatch):
    from foursite import socios
    monkeypatch.setattr(socios, "ARCHIVO_USOS", str(tmp_path / "u.json"))
    s = socios.Socio("x", "X", "C-1", cupo_mensual=1)
    assert socios.registrar_uso(s) and not socios.registrar_uso(s)


def test_esquina_sin_cruces_no_inventa_distancia():
    from foursite import esquina
    assert "999" not in esquina.Posicion("media_cuadra", 999, [], "Av A").texto


# ── La app completa (modo demostración, sin red) ─────────────────────────────
def _app(monkeypatch, **estado):
    import pathlib
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("FOURSITE_DEMO", "1")
    at = AppTest.from_file(str(pathlib.Path(__file__).resolve().parents[1] / "app.py"), default_timeout=90)
    for k, v in estado.items():
        at.session_state[k] = v
    return at.run()


GUARDADO = {"giro": "cafeteria", "lat": 19.2904884, "lng": -99.6570429, "radio": 500, "calle": "Avenida Miguel Hidalgo",
            "dir": "Av. Miguel Hidalgo 300, Centro, Toluca", "mun": "Toluca", "edo": "Estado de México"}


def test_app_reabre_analisis_pagado_sin_descontar(monkeypatch):
    at = _app(monkeypatch, codigo="STRIPE:cs_demo_1", plan="basico", restantes=0, guardados=[GUARDADO])
    assert not at.exception
    at.button(key="guardado_0").click().run()
    assert not at.exception and at.session_state["lectura"] is not None
    assert len(at.session_state["locales_pagados"]) == 1 and at.session_state["restantes"] == 0


def test_app_paquete_agotado_en_otro_dispositivo(monkeypatch):
    from foursite import accesos as A
    monkeypatch.setattr(A.PagosStripe, "consumir", lambda self, c, r="": False)
    at = _app(monkeypatch, codigo="STRIPE:cs_demo_2", plan="completo", restantes=3, modo="validar", giro="cafeteria")
    at.text_input[-1].set_value("Av. Miguel Hidalgo Pte 300, Centro, Toluca, Estado de Mexico")
    next(b for b in at.button if b.label == "Buscar dirección").click().run()
    next(b for b in at.button if b.label.startswith("Analizar el punto")).click().run()
    assert not at.exception and at.session_state["restantes"] == 0 and not at.session_state["locales_pagados"]
    assert any("otra pestaña" in w.value for w in at.warning)


def test_pase_temporal_solo_en_sus_fechas(tmp_path, monkeypatch):
    import hashlib
    from foursite import accesos as A
    monkeypatch.setattr(A, "PASES_TEMPORALES", {hashlib.sha256(b"PASE-X").hexdigest(): ("2026-12-16", "2026-12-18", 2)})
    a = Accesos("", archivo_usos=str(tmp_path / "u.json"))
    for dia, ok in (("2026-12-15", False), ("2026-12-16", True), ("2026-12-18", True), ("2026-12-19", False), ("2027-12-17", False)):
        monkeypatch.setattr(A, "_hoy", lambda d=dia: d)
        assert a.validar(" pase-x ")["ok"] is ok
    monkeypatch.setattr(A, "_hoy", lambda: "2026-12-17")
    assert [a.consumir("PASE-X") for _ in range(3)] == [True, True, False]
    assert all(v[0] <= v[1] for v in A.PASES_TEMPORALES.values())


def test_app_pase_cambia_de_paquete(monkeypatch):
    import hashlib
    from foursite import accesos as A
    monkeypatch.setattr(A, "PASES_TEMPORALES", {hashlib.sha256(b"PASE-X").hexdigest(): ("2026-12-16", "2026-12-18", 40)})
    at = _app(monkeypatch, codigo="PASE-X", plan="pro", restantes=40, modo="zonas")
    assert not at.exception and not any("Exclusivo del paquete Pro ·" in m.value for m in at.markdown)
    at.radio(key="pase_paquete").set_value("completo").run()
    assert not at.exception and at.session_state["plan"] == "completo"
    assert any("Exclusivo del paquete Pro ·" in m.value for m in at.markdown)
