# Activar el cobro en Stripe

> **Actualización 09/12/2026:** ahora hay 3 paquetes de pago (Básico $149, Completo $299, Pro $899). Los pasos de abajo siguen sirviendo (clave restringida, redirección, pruebas), pero crea **una liga por paquete** y usa los nombres de Secrets de `docs/PAQUETES.md`. `STRIPE_LINK_REPORTE` sigue funcionando como liga del Completo.

La app nueva ya muestra **$299 MXN · hasta 3 locales** por defecto. Lo único que falta es el cobro. Son 4 pasos y los haces tú (yo no creo cobros).

## 1. Crear el enlace de pago en Stripe (10 min)
1. Stripe → **Catálogo de productos → Agregar producto**
   - Nombre: `4site · Reporte completo (hasta 3 locales)`
   - Precio: **299.00 MXN**, pago único.
   - Copia el **ID del precio** (`price_...`): lo necesitas en el paso 2.
2. **Payment Links → Nuevo** con ese producto:
   - Pide correo del cliente (obligatorio: ahí llega el código).
   - **Después del pago → Redirigir a tu sitio:** `https://4site-app-mx.streamlit.app/?pago=ok&session_id={CHECKOUT_SESSION_ID}`
     Escribe `{CHECKOUT_SESSION_ID}` tal cual: Stripe lo cambia por el número del pago. Al volver, la app confirma el pago con Stripe y **desbloquea el reporte al instante**, sin esperar el correo. El código por correo queda como respaldo.
   - Copia la URL `https://buy.stripe.com/...`.
3. Primero haz todo en **modo de prueba** de Stripe y paga con la tarjeta de prueba `4242 4242 4242 4242`.

## 1b. Clave restringida para el desbloqueo inmediato (5 min)
1. Stripe → **Desarrolladores → Claves de API → Crear clave restringida**. Nombre: `4site app`.
2. Permisos: **Checkout Sessions: Lectura** y **PaymentIntents: Escritura**. Todo lo demás en **Ninguno**.
3. Copia la clave (`rk_live_…`; en modo de prueba `rk_test_…`) y pégala en los Secrets como `STRIPE_RESTRICTED_KEY` (paso 3).
   - **Nunca uses la clave secreta completa (`sk_…`).** La restringida solo puede leer pagos y anotar cuántas ubicaciones se usaron.
   - La app comprueba que el pago sea de al menos $299 MXN, así que un enlace viejo de $99 no desbloquea el reporte de 3 locales.
   - Las ubicaciones usadas se guardan en el propio pago dentro de Stripe (metadata del PaymentIntent), así que no se pierden si la app se reinicia.

## 2. Que tu webhook publicado reconozca el nuevo precio (respaldo por correo)
Tus códigos actuales tienen la forma `4SITE-99-…`, `4SITE-499-…` y `4SITE-999-…`, y llegan al Google Sheet. El webhook que lo hace es el que tienes publicado, **no** `WEBHOOK/webhook_stripe.py` de esta carpeta, que es una versión vieja. En ese webhook publicado:
- Agrega el nuevo `price_...` para que genere códigos **`4SITE-299-XXXXX`**.
- Que escriba en el Sheet: `codigo` = ese código, `tier` = `reporte`, `estado` = `activo`.
  (Si tu webhook solo acepta los tiers existentes, usa `premium`: la app da 3 locales a cualquier código que empiece con `4SITE-299-`.)
- En el correo al cliente cambia el texto a: *"Tu código desbloquea el reporte completo para hasta 3 locales del mismo giro. Entra a <enlace de la app> y escríbelo en '¿Ya tienes un código de compra?'"* (el correo viejo habla de "PDF" y de "$299 PRO").

## 3. Configurar la app (Streamlit Cloud → Settings → Secrets)
```toml
GOOGLE_API_KEY = "..."
STRIPE_LINK_REPORTE = "https://buy.stripe.com/..."   # el del paso 1
STRIPE_RESTRICTED_KEY = "rk_live_..."               # el del paso 1b
PRECIO_REPORTE = "$299 MXN"
PRECIO_REPORTE_VALOR = "299"
UBICACIONES_REPORTE = "3"
META_PIXEL_ID = "1436219981860379"
META_CAPI_TOKEN = "..."    # el token NUEVO (rota el que estaba expuesto)
# No pongas META_TEST_CODE en producción.
```

## 4. Prueba completa antes de anunciar
- [ ] Análisis gratis → botón "Obtener reporte completo · $299 MXN" abre Stripe.
- [ ] Pago de prueba → regresa a la app con "¡Pago confirmado! Te quedan 3 ubicación(es)" y ya se puede analizar, sin código.
- [ ] Recarga la página o ábrela en otro navegador con el mismo enlace: sigue activa con las ubicaciones que quedan.
- [ ] Llega el correo con un código `4SITE-299-…` y aparece en el Sheet como `activo`.
- [ ] El código se activa con "Te quedan 3 ubicación(es)"; al analizar 3 locales se descuenta uno por uno y el PDF trae la comparación.
- [ ] En Meta → Administrador de eventos llega **Purchase** con valor 299 (sin la etiqueta de "prueba").
- [ ] Cambia Stripe a modo real, sustituye el enlace en Secrets y haz una compra real tuya (puedes reembolsarla).

## Qué deja de venderse
En la app nueva ya no aparecen los planes $99 / $499 / $999 ni Zona Elite. **Archiva esos Payment Links en Stripe** para que nadie los use desde un anuncio viejo. Los códigos ya vendidos siguen funcionando en la app nueva y desbloquean el reporte completo.
