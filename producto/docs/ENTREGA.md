# 4site: entrega de la versión comercial (24/11/2026)

Hay una app nueva en `producto/`. La app anterior (`app_4site_v2.py`) **no se modificó**. Además, hay un respaldo del código original en `_respaldo_20261124/`. Nada se publicó, no se activaron cobros y no se contrató ningún servicio.

---

## 1. Diagnóstico: por qué casi no convierten los anuncios

Esto se basa en revisar el código, los anuncios de Instagram y el flujo de pago. **Faltan entrevistas y datos de campaña para confirmarlo**: son hipótesis con evidencia técnica, no hallazgos de usuarios.

| # | Problema | Evidencia | Impacto probable |
|---|---|---|---|
| 1 | **Meta no recibía conversiones reales.** | El Pixel se inserta con `st.markdown`, y Streamlit no ejecuta `<script>` ahí, así que nunca carga. Los eventos del servidor llevan `test_event_code="TEST87947"`, por lo que Meta los cuenta como prueba. No existe evento de compra. | Las campañas optimizadas a conversión "volaban a ciegas". Esto por sí solo puede explicar resultados pobres. |
| 2 | **El token de Conversions API está expuesto.** | `app_4site_v2.py` líneas 8353, 8378 y 8400: el token va dentro del HTML de los botones de compra. | Riesgo de seguridad. **Rótalo en Meta Business hoy.** |
| 3 | **Del anuncio a la app hay mucha fricción.** | No hay landing: el enlace de la bio lleva a Streamlit, que puede estar "dormido". Lo primero que aparece es un selector de idioma y una casilla de código. Luego vienen 6–8 preguntas técnicas: plaza, radio, flujo y estacionamiento. | La gente que llega desde un anuncio abandona antes de ver valor. |
| 4 | **La oferta confunde.** | Hay 5 niveles (Gratis, $99, $499, $999, Zona Elite $1,500). El anuncio dice PRO $299, la app $499 y el correo $299. | Decidir cuesta trabajo y las cifras distintas restan confianza. |
| 5 | **Se promete más de lo que se puede sostener.** | "Población a 500 m" = densidad promedio del municipio × área. "Tráfico por hora" = curva fija según tipo de zona. El pronóstico y el ROI salen de coeficientes supuestos. El anuncio dice "Flujo peatonal: Alto" sin medirlo. El ejemplo de la portada dice "análisis real" y no lo es. | Quien sabe del tema desconfía. Quien no sabe puede tomar malas decisiones con números que parecen exactos. |
| 6 | **Detalles técnicos del cobro.** | El código se gasta al escribirlo, no al generar el reporte (si el análisis falla, se pierde). El conteo de usos vive en un archivo que Streamlit Cloud borra al reiniciar. El webhook de esta carpeta no escribe en el Google Sheet (me dijiste que el que está publicado sí funciona, así que es una versión distinta). | Clientes molestos y soporte manual. |

**Lo que sí funciona y conservé:** la búsqueda de competidores en Google Places (con sus filtros por giro), la detección de lugares cercanos, la idea del tipo de calle, la tabla municipal como contexto, el sistema de códigos con Google Sheet y los enlaces de Stripe. También la identidad de 4site (logo y lema).

**Dato comercial relevante:** tu venta documentada más grande es un estudio a la medida ($40,000 MXN, centro de hemodiálisis). Eso indica que sí pagan por criterio experto y entregables claros. Lo mantuve como oferta secundaria ("Estudio a la medida").

---

## 2. Público y propuesta de valor

**Segmento elegido:** personas que van a **rentar un local** para un negocio de barrio o de zona (comida, café, estética, farmacia, consultorio, gimnasio, abarrotes…) y que ya tienen **1 a 3 locales en la mira**. Pueden abrir su primer negocio o una segunda sucursal.

**Por qué este segmento y no otros:**
- Tiene una decisión concreta, con fecha y dinero en juego: firmar un contrato y pagar depósito. Ahí duele equivocarse y se busca ayuda.
- Lo que 4site puede ver bien (competencia cercana, atractores, tipo de calle) es justo lo relevante para un local de barrio.
- Comparar 2–3 locales es el comportamiento natural y le da sentido a un paquete de varias ubicaciones.
- Descarté por ahora a "quien todavía no sabe qué negocio poner" (el modo *Descubrir negocio*): es más difuso, compra menos y exige pronósticos que no se pueden sostener.

**Propuesta:** *"¿Vas a rentar un local? Revísalo antes de firmar."*
- **Decisión que apoya:** ¿rento este local o sigo buscando? ¿Cuál de mis opciones tiene mejores señales?
- **Problema que resuelve:** evitar firmar un contrato de 1–3 años sin haber visto la competencia cercana ni preparado la visita.
- **Qué recibe:** lectura del local, competencia con calificaciones, atractores, riesgos, calculadora de "cuántos clientes necesito para pagar la renta", lista para la visita, preguntas para el dueño, comparación y PDF.
- **Por qué pagaría (hipótesis):** $299 es menos del 2% de una renta típica de $15,000–$20,000. Le ahorra visitas y le da qué preguntar.
- **Qué debe seguir verificando:** flujo real de gente, renta y condiciones, permisos y uso de suelo, estado del local. Todo esto está escrito en el producto.

---

## 3. Qué cambió y por qué

### App nueva (`producto/app.py`)
| Antes | Ahora | Motivo |
|---|---|---|
| Selector de idioma, casilla de código, 3 modos, plaza, radio, flujo y estacionamiento | **2 preguntas:** giro y dirección, más confirmar en el mapa | Pedir solo lo que cambia el resultado |
| 21 giros con nombres técnicos | 15 giros en lenguaje cotidiano, cada uno con su explicación ("negocio de paso/destino") | Que la persona se reconozca |
| Score 0–100 sin explicación clara | **Índice 4site** con 3 componentes visibles (competencia 40, atractores 35, calle 25) y de dónde sale cada punto | Que se entienda y no se confunda con probabilidad de éxito |
| Pronóstico de ventas, ROI, tráfico por hora, "clientes/día estimados" | **Eliminados.** En su lugar: calculadora con los números del cliente (renta, gastos, margen, gasto por cliente) | No había sustento. La calculadora es aritmética honesta y útil |
| NSE y población "a 500 m" | Contexto municipal marcado como **estimado y promedio del municipio**; no entra al índice | Distinguir observado, estimado e interpretado |
| Análisis con Claude (IA) | Lectura con reglas fijas y transparentes | Más barato, sin respuestas inventadas, el mismo resultado siempre |
| Panel de 1,680 px de ancho | Una sola columna, legible en celular | La mayoría llega desde Instagram en el teléfono |
| Errores silenciosos | Mensajes claros: dirección no encontrada, solo se ubicó la ciudad, fuera de México, Google falla, cobertura limitada | Confianza |
| Código se gasta al escribirlo | Se descuenta solo cuando el reporte de una ubicación sale bien | Justo con el cliente |
| Pixel que no carga y eventos de prueba | Eventos del servidor sin token expuesto, código de prueba opcional y evento **Purchase** al volver de Stripe (`?pago=ok`) | Que Meta aprenda de compras reales |

Durante las pruebas apareció un problema que corregí: Google clasifica como "cafetería" fichas personales sin reseñas. Ahora se muestran marcadas, pero **no cuentan en el índice**.

### Reporte PDF (`foursite/reporte_pdf.py`)
Incluye portada con explicación de tipos de dato, comparación de locales, lectura, ventajas y riesgos, mapa esquemático a escala (sin costo de API), tabla de competidores y de atractores, cómo se calculó el índice, calculadora, lista para la visita, preguntas para el dueño, fuentes, fechas y límites.

### Landing (`producto/landing/index.html`)
Página estática para la bio de Instagram y los anuncios: carga rápido, ahí sí funciona el Pixel y lleva a la app. Incluye un ejemplo real, para quién es y para quién no, cómo funciona, qué es gratis y qué es de pago, lo que 4site no hace y preguntas frecuentes.

---

## 4. Oferta y precios sugeridos

| Producto | Precio | Estado |
|---|---|---|
| Revisión gratis | $0 · 1 ubicación en pantalla | Implementado |
| **Reporte completo** | **$299 MXN · hasta 3 locales del mismo giro** | **Elegido para el lanzamiento; precio aún no validado con ventas.** Hay que crear el enlace de Stripe |
| Estudio a la medida | Por cotización (referencia: $40,000 en hemodiálisis) | Se mantiene; solo hay un enlace de contacto |

**Supuestos del precio** (verifica las tarifas vigentes en tus consolas):
- Costo de datos por ubicación: 1 geocodificación + 2 búsquedas de lugares ≈ USD 0.08 (≈ $1.5 MXN), antes de los créditos o niveles gratuitos de Google. Un reporte de 3 locales con algunas pruebas gratis cuesta menos de $10 MXN.
- Comisión de Stripe en México ≈ 3.6% + $3 MXN + IVA. Sobre $299 son unos $16 MXN.
- Soporte: en un producto de autoservicio, una duda por correo (~15 min) cabe en $299, pero no en $99.
- Recompra: quien compara locales suele volver con otro giro o una segunda sucursal; el estudio a la medida es el siguiente escalón.
- **No hay evidencia de disposición de pago a $299.** Las ventas pasadas fueron a $99/$499/$999 y no sé cuántas hubo de cada una. El plan de 30 días lo pone a prueba.

**Para lanzar sin tocar Stripe (opción inmediata):** configura `STRIPE_LINK_REPORTE` con tu enlace actual de $99, `PRECIO_REPORTE="$99 MXN"`, `PRECIO_REPORTE_VALOR=99` y `UBICACIONES_REPORTE=1`. Los códigos actuales siguen funcionando: cualquier plan pagado desbloquea el reporte completo.

**Opción recomendada:** en Stripe, crea un *Payment Link* de $299 MXN:
1. Que después del pago redirija a `https://<tu-app>/?pago=ok`.
2. En tu webhook publicado, que ese precio genere códigos `4SITE-299-XXXXX` (la app les da 3 ubicaciones) con tier `reporte` en el Sheet.
3. Ajusta precio y número de locales en la landing (están escritos a mano ahí).

---

## 5. Ejemplo completo del resultado

- **PDF de muestra:** `producto/assets/reporte_muestra_4site.pdf`. Son datos reales de Google Maps del 24/11/2026 para dos locales de ejemplo en Toluca (cafetería) y está marcado como "REPORTE DE MUESTRA".
- Resumen: el local 1 (Av. Miguel Hidalgo 300, Centro) obtiene **65, con reservas**. A favor: universidades y 11 oficinas a menos de 500 m, y está sobre avenida. En contra: 15 cafeterías con reseñas a menos de 300 m. El local 2 (C. Jesús Carranza 200) obtiene **55, con reservas**: tiene mucha competencia y está en calle local.

---

## 6. Pruebas realizadas

**Automáticas (sin conexión): 14 pruebas, todas pasan** (`tests/test_lectura.py`). Cubren: competencia según tipo de negocio, competidor consolidado, cobertura limitada, atractores fallidos, calculadora, tipo de calle, coordenadas y enlaces de Maps, ubicaciones fuera de México, direcciones demasiado generales, códigos y PDF de 1 y 2 locales.

**Manuales en navegador, con datos reales (10 consultas a Google de las 15 autorizadas):**
| Caso | Resultado |
|---|---|
| Cafetería, Centro de Toluca (computadora) | ✅ Lectura completa; se encontró y corrigió el falso positivo de fichas sin reseñas |
| La misma, en celular (375 px) | ✅ Una columna, legible, mapa y tabla bien |
| Buscar sin elegir giro | ✅ Pide elegir el giro primero |
| Dirección inventada | ❌→✅ Google devolvía "México" y se podía analizar; corregido: ahora se bloquea y pide la calle |
| Farmacia en Pinotepa Nacional, Oax. (poca cobertura) | ❌→✅ "0 competidores" sumaba el máximo; corregido: alerta de cobertura limitada y puntos neutros |
| Código inválido | ✅ Mensaje claro |
| Código de prueba `REPORTE-TEST` + 2 locales | ✅ Reporte completo, contador de usos, comparación y PDF; el giro queda fijo |
| Modo demostración sin clave de Google | ✅ Funciona con datos grabados |
| Landing en celular | ✅ |

**Revisión como persona sin conocimientos técnicos (evaluación interna, no sustituye pruebas con clientes):** el recorrido se entiende sin explicación. Dudas que podrían quedar: qué significa "margen" en la calculadora (tiene ayuda y valor de referencia) y la palabra "atractores" (en pantalla dice "lugares que atraen gente").

---

## 7. Pendientes y riesgos conocidos

1. **Rotar el token de Meta** expuesto en la app actual. Urgente.
2. **Crear el enlace de Stripe de $299** y ajustar el webhook publicado (ver sección 4). Hasta entonces, usa la opción inmediata de $99.
3. **El conteo de usos** sigue en un archivo local que se borra si Streamlit Cloud reinicia (igual que antes). Para algo robusto, marca usos en el Sheet vía Apps Script (`APPS_SCRIPT_URL`). Ya existe la llamada en la app anterior; no la porté para no escribir en tu Sheet sin probarlo.
4. **Clasificación de Google:** algunos negocios aparecen en un giro por cómo los etiqueta Google (por ejemplo, un restaurante que vende café). El reporte lo advierte.
5. **Tope de 20 resultados por búsqueda:** en zonas muy densas puede haber más competencia; se avisa.
6. **Datos grabados (`tests/fixtures`):** las condiciones de Google Maps limitan guardar contenido de Places por mucho tiempo. Úsalos para pruebas y demos; bórralos o regraba cada mes.
7. **Tabla municipal:** 162 municipios capturados a mano con origen en INEGI 2020. No la verifiqué contra la fuente. Se muestra solo como referencia y no entra al índice.
8. **Streamlit "dormido":** el plan gratuito de Streamlit Cloud apaga la app sin visitas. La landing amortigua el golpe (la gente ve valor antes de entrar). La FAQ lo menciona.

---

## 8. Cómo usarlo y mantenerlo

**Probar en tu computadora**
```powershell
cd E:\4site\producto
..\.venv_dev\Scripts\python.exe -m streamlit run app.py
```
Lee `GOOGLE_API_KEY` de `E:\4site\.env`. Para mostrarla sin gastar consultas, usa el modo demostración:
```powershell
$env:FOURSITE_DEMO='1'; ..\.venv_dev\Scripts\python.exe -m streamlit run app.py
```

**Publicar (cuando lo apruebes; no lo hice yo)**
1. Sube la carpeta `producto/` a tu repositorio de GitHub (sin `.env` ni `codigos_usos.json`).
2. En Streamlit Cloud, crea una app nueva con archivo principal `producto/app.py`. Usará `producto/requirements.txt`.
3. En *Secrets* pon: `GOOGLE_API_KEY`, `META_PIXEL_ID`, `META_CAPI_TOKEN` (el nuevo), `STRIPE_LINK_REPORTE`, `PRECIO_REPORTE`, `PRECIO_REPORTE_VALOR`, `UBICACIONES_REPORTE`. Opcionales: `WHATSAPP_CONTACTO`, `CORREO_CONTACTO`, `SHEET_ID`. **No** pongas `META_TEST_CODE` en producción.
4. Prueba con `REPORTE-TEST`. Cuando funcione, cambia el enlace de la bio a la landing.
5. Publica la landing gratis en Netlify Drop, GitHub Pages o Carrd: sube `landing/index.html` y `landing/reporte_muestra_4site.pdf`.

**Cambios frecuentes**
- Precio, enlace de pago, número de locales y contacto: en los *Secrets*, sin tocar código (y en la landing a mano).
- Agregar o ajustar un giro: `foursite/giros.py`. Cada giro trae sus tipos de Google, palabras clave, qué lo favorece y qué revisar en la visita.
- Ajustar el índice: `foursite/analisis.py`, en las funciones `_puntos_competencia`, `_puntos_atractores` y `_PUNTOS_CALLE`. Cambia `VERSION_METODO` cuando lo hagas.
- Regenerar el PDF de muestra: `python herramientas/generar_muestra.py`.
- Antes de publicar cualquier cambio: `python -m pytest tests`.

---

## 9. Decisiones que solo tú puedes tomar

1. ~~¿$299 por 3 locales o $99 por 1?~~ **Decidido (24/11/2026): $299 MXN por hasta 3 locales.** Pasos para activarlo: `docs/LANZAR_299.md`.
2. **¿Ofreces garantía de devolución?** Por ejemplo: "si el reporte no te sirvió, te devolvemos tu dinero en 7 días". Suele subir la conversión en productos nuevos, pero implica reembolsos manuales. No lo puse en la app.
3. **¿Tienes WhatsApp de negocio?** En México convierte mejor que el correo. Basta con poner `WHATSAPP_CONTACTO` en los *Secrets*.
4. **¿Retiramos de la venta los modos "Descubrir negocio" y "Zona Elite"?** En la app nueva no existen; la app anterior sigue intacta por si quieres usarla en estudios a la medida.
