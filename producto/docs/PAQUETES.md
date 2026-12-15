# Paquetes de 4site (desde el 9 de diciembre de 2026)

Sustituyen al plan único de $299. La regla de qué se ve en cada paquete vive en
`foursite/planes.py`; la app, la tabla de precios y el aviso de los candados la leen de ahí.

## Resumen

| | **Gratis** | **Básico** | **Completo** ★ | **Pro** |
|---|---|---|---|---|
| Precio (MXN, pago único) | $0 | **$149** | **$299** | **$999** |
| Locales | Vista previa de 1 | 1 | 3 del mismo giro | 8, cualquier giro |
| Para quién | ¿Vale la pena investigar este local? | Ya tengo un local en mente | Estoy eligiendo entre varios | Varias sucursales, inversión, toda la ciudad |
| Veredicto e Índice 4site | ✓ | ✓ | ✓ | ✓ |
| Competencia con nombre, calificación y reseñas | 3 más cercanos | Toda | Toda | Toda |
| Ventajas y riesgos | 1 y 1 | Todos | Todos | Todos |
| Explicación de cada ventana | Diagnóstico, competencia y fuentes | ✓ | ✓ | ✓ |
| Quién vive cerca (edades, hogares, NSE) | Solo el número de personas | ✓ | ✓ | ✓ |
| Lo que atrae gente (detalle) | Solo el número | ✓ | ✓ | ✓ |
| Negocios INEGI y empleadores grandes | Solo el número | ✓ | ✓ | ✓ |
| Calculadora de renta | — | ✓ | ✓ | ✓ |
| Lista de visita y preguntas al dueño | — | ✓ | ✓ | ✓ |
| ¿Qué negocio pongo aquí? | — | Los 15 | Los 15 | Los 15 |
| ¿Dónde abrir o reubicarme? | — | — | — | **✓ Las 8 zonas, hasta 5 km** |
| PDF con mapas (ubicación y zona con la competencia numerada) | — | ✓ | ✓ | ✓ |
| Mapas descargables en imagen (PNG) | — | ✓ | ✓ | ✓ |
| Comparación lado a lado | — | — | ✓ | ✓ |
| Presentación PowerPoint | — | — | ✓ | ✓ |

**Ningún paquete incluye** pronóstico de ventas, conteo de gente que pasa, ni datos de renta o permisos
(la app lo dice y da el método para comprobarlo en la visita).

## Por qué así

- **Gratis enseña, no resuelve.** Antes la versión gratis daba casi todo (diagnóstico completo, población,
  calculadora, negocios de INEGI); no había motivo para pagar. Ahora muestra el veredicto y el **número** de
  cada ventana, y al dar clic en una ventana cerrada dice exactamente qué hay detrás. La curiosidad vende.
- **Básico ($149) baja la barrera.** Es poco dinero para quien ya tiene un local en mente y quiere decidir hoy.
- **Completo ($299) es la compra natural.** Cuesta el doble que el Básico y da el triple de locales, más
  la comparación y el PowerPoint. La tabla lo marca como "Recomendado".
- **Pro ($999) es el ancla** y el único que abre **¿Dónde abrir o reubicarme?** (decisión del 09/12/2026: buscar zona es lo de más valor). Los demás paquetes no lo tienen: al elegir ese modo ven qué incluye el Pro y el botón para comprarlo.
  Quedó en $999: el tope que pediste, abajo de $1,000, y reutiliza la liga de Stripe que ya existe.
- Los precios son una hipótesis: revisa en Stripe, después de 30 días, cuántas ventas tiene cada paquete.
  Si casi nadie compra el Básico pero sí el Completo, la escalera está funcionando.

## Por qué estos precios para este mercado

El cliente es un emprendedor o dueño de negocio pequeño en México que está por firmar una renta
(normalmente $8,000–$30,000 al mes, con depósito y meses de adelanto). Para esa persona:
- **$149** es una compra de impulso (menos que una comida para dos) y menos del 2% de un mes de renta.
  Se eligió sobre $99 porque con $99 el salto al Completo sería del triple y casi todos comprarían el Básico.
- **$299** es "el doble por el triple de locales": quien está decidiendo entre varios locales lo ve claro.
  Sigue debajo de $300, un umbral de precio que se percibe como "barato" en México.
- **$999** se queda bajo $1,000 y apunta a otro cliente (varias sucursales, inversionista, franquicia),
  para quien buscar zona hasta 5 km vale mucho más. También hace que $299 se vea razonable.
- Se descartaron $99 / $499 / $999 (las ligas viejas): $499 por 3 locales frena al cliente pequeño.
- Viable hoy: solo hay que crear 2 ligas nuevas; la de $999 ya existe.

## Cómo se integra con lo que ya existía

- **Códigos vendidos antes** siguen funcionando y se traducen así:
  `4SITE-99-…` → Básico (1 local) · `4SITE-299-…` y `4SITE-349-…` → Completo (3) ·
  `4SITE-499-…` → Completo (2) · `4SITE-999-…` → Pro (8).
  En el Google Sheet: `basic` → Básico, `pro`/`reporte` → Completo, `premium`/`premium2`/`zona_elite` → Pro.
- **Códigos nuevos** que debe generar el webhook publicado (el que escribe en el Google Sheet):
  `4SITE-149-…` (Básico, 1), `4SITE-299-…` (Completo, 3), `4SITE-999-…` (Pro, 8).
  En el Sheet, columna `tier`: `basico`, `completo` o `pro`.
- **Pago con regreso automático:** la app pregunta a Stripe cuánto se pagó y activa el paquete que
  corresponde ($149 → Básico, $299 → Completo, $999 → Pro).
- **Inmobiliarias** (planes mensuales de $990 y $2,490, `docs/OFERTA_INMOBILIARIAS.md`) no cambian:
  con su enlace `?socio=` ven todo, como un Pro con su logo.
- **Códigos de prueba** (solo en modo demostración, nunca en la app publicada): `BASICO-TEST`, `COMPLETO-TEST`
  (o `REPORTE-TEST`), `PRO-TEST`. Para probar en línea crea uno propio en el Secret `CODIGOS_ACTIVOS` (`docs/SEGURIDAD.md`).

## Lo que tienes que hacer en Stripe (20 minutos)

1. **Pro $999: ya tienes esa liga.** Solo revisa que su redirección sea la del paso 2 y que el producto diga "4site Pro".
   Crea 2 ligas nuevas (pago único, MXN): **Básico $149** y **Completo $299**.
2. En cada uno, *Después del pago → Redirigir a tu sitio*:
   `https://4site-app-mx.streamlit.app/?pago=ok&session_id={CHECKOUT_SESSION_ID}`
3. Pega las ligas en Streamlit Cloud → Settings → Secrets:
   ```toml
   STRIPE_LINK_BASICO = "https://buy.stripe.com/..."
   STRIPE_LINK_COMPLETO = "https://buy.stripe.com/..."
   STRIPE_LINK_PRO = "https://buy.stripe.com/..."
   STRIPE_RESTRICTED_KEY = "rk_live_..."   # para activar el paquete al volver (ver LANZAR_299.md, paso 1b)
   # Opcional, solo si cambias precios (deben coincidir con Stripe):
   PRECIO_BASICO = "149"
   PRECIO_COMPLETO = "299"
   PRECIO_PRO = "999"
   ```
4. Ajusta el webhook publicado para que genere los prefijos nuevos (ver arriba).
5. Archiva en Stripe las ligas viejas de $99 y $499 cuando ya tengas las nuevas. Si alguien paga con ellas antes, la app le activa Básico ($99) o Completo ($499).
6. Prueba primero en **modo de prueba** de Stripe con la tarjeta `4242 4242 4242 4242`.

Mientras no pongas las ligas, los botones de compra abren tu correo (o WhatsApp si configuras
`WHATSAPP_CONTACTO`) con el nombre del paquete en el asunto.

## Dónde se cambia cada cosa

| Quiero cambiar | Archivo o lugar |
|---|---|
| Precio | Secrets (`PRECIO_*`) **y** la liga de Stripe; el número por defecto está en `foursite/planes.py` |
| Qué incluye cada paquete (textos de la tabla) | `foursite/planes.py` → `incluye` / `no_incluye` |
| Qué se abre o se cierra | `foursite/planes.py` → `funciones`, `competidores`, `riesgos`, `giros`, `zonas` |
| Qué ventanas quedan cerradas en la versión gratis | `app.py` → `CERRADAS` |
| Landing | `landing/index.html`, sección "Paquetes" |

## Mapas del reporte

El PDF y el PowerPoint llevan un mapa de calles real (OpenStreetMap, gratis, con atribución): uno de ubicación
en la ciudad y otro de la zona con el radio de estudio, la competencia numerada como en la tabla (color según
su calificación) y los lugares que atraen gente. También se descargan aparte en PNG ("Descargar mapas").
Código: `foursite/mapas.py`. Si no hay conexión, el mapa sale sobre un fondo neutro y el reporte no falla.
OpenStreetMap pide uso moderado; si algún día se generan cientos de reportes al día, conviene un proveedor
de mapas de pago (por ejemplo MapTiler o Mapbox), que se cambia en `URL` de `mapas.py`.

## Servicio aparte: Estudio a la medida (se cotiza)

Ningún paquete incluye pronóstico de ventas: la app no mide cuánta gente pasa ni cuánto compraría.
Eso se ofrece como **estudio a la medida**, cotizado caso por caso:
- **Datos de campo:** conteo de personas frente al local en 2–3 horarios, encuesta corta a vecinos y
  negocios, precios y horas fuertes de la competencia.
- **Pronóstico de ventas:** escenarios (bajo, medio, alto) con el flujo contado, la tasa de conversión del
  giro, el ticket y la renta; deja claro qué es supuesto.
- **Presentación** para socios, banco o inversionistas.

Sugerencia de precio para empezar: desde $3,500 MXN por ubicación con 1 visita de campo (ajústalo a tu costo
real de horas y traslado). En la app aparece como texto con enlace "Pide una cotización" y en la tabla del Pro
como "no incluye … (servicio aparte, se cotiza)".
