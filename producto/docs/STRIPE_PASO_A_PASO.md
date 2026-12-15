# Stripe: paso a paso para que funcionen los pagos de 4site

Tiempo: unos 20 minutos. Todo se hace en https://dashboard.stripe.com (modo **real**, el interruptor
"Modo de prueba" apagado) y en https://share.streamlit.io.

Qué vas a dejar listo:

| Paquete | Precio | Liga de Stripe |
|---|---|---|
| Básico | $149 MXN | **nueva** |
| Completo | $299 MXN | **nueva** |
| Pro | $999 MXN | la que ya tienes (solo se ajusta) |

La dirección de regreso es la misma para las tres (cópiala tal cual, con las llaves):

```
https://4site-app-mx.streamlit.app/?pago=ok&session_id={CHECKOUT_SESSION_ID}
```

---

## 1. Crear la liga del Básico ($149)

1. En Stripe: menú **Catálogo de productos** → **+ Añadir producto**.
2. Nombre: `4site Básico`. Descripción: `Análisis completo de 1 local, con PDF y mapas`.
3. Precio: **Único** (no recurrente), `149`, moneda **MXN**. Guarda.
4. Menú **Enlaces de pago** (Payment Links) → **+ Nuevo**.
5. Elige el producto `4site Básico`, cantidad 1. **No** actives "Permitir que los clientes ajusten la cantidad".
6. Pestaña **Después del pago** → elige **No mostrar la página de confirmación** →
   **Redirigir a tu sitio web** → pega la dirección de regreso de arriba.
7. Pulsa **Crear enlace** y **copia la liga** (empieza con `https://buy.stripe.com/...`).

## 2. Crear la liga del Completo ($299)

Igual que el paso 1, con nombre `4site Completo`, descripción
`Hasta 3 locales del mismo giro, comparación, PDF, PowerPoint y mapas`, precio `299` MXN.
Copia la liga.

## 3. Ajustar la liga del Pro ($999) que ya existe

1. **Enlaces de pago** → abre la de **$999**.
2. Revisa que el producto diga algo como `4site Pro` (si no, cámbiale el nombre en **Catálogo de productos**).
3. **Editar** → pestaña **Después del pago** → **Redirigir a tu sitio web** → pega la dirección de regreso.
4. Guarda y copia la liga.

## 4. Crear la clave restringida (para que la app confirme el pago sola)

1. Menú **Desarrolladores** → **Claves de API** → **+ Crear clave restringida**.
2. Nombre: `4site app`.
3. Permisos (todo lo demás en **Ninguno**):
   - **Checkout Sessions** → **Lectura**
   - **PaymentIntents** → **Escritura**
   - **Charges** → **Lectura** (para desactivar paquetes reembolsados)
4. **Crear clave** y copia la clave (`rk_live_...`). Stripe la muestra completa una sola vez.

> No uses la clave secreta (`sk_live_...`): la restringida solo puede ver pagos y anotar cuántos locales se usaron.

## 5. Pegar todo en Streamlit

1. Entra a https://share.streamlit.io → en tu app **4site-app-mx** pulsa **⋮** → **Settings** → **Secrets**.
2. Agrega estas líneas al final (con tus ligas y tu clave, entre comillas):

```toml
STRIPE_LINK_BASICO = "https://buy.stripe.com/..."
STRIPE_LINK_COMPLETO = "https://buy.stripe.com/..."
STRIPE_LINK_PRO = "https://buy.stripe.com/..."
STRIPE_RESTRICTED_KEY = "rk_live_..."
```

3. Si ya existe una línea `STRIPE_LINK_REPORTE`, puedes borrarla (la nueva del Completo la sustituye).
4. **Save**. La app se reinicia sola en menos de un minuto.

## 6. Probar con una compra real

1. Abre la app → baja a **Paquetes y precios** → **Comprar Básico · $149**. Debe abrir Stripe con $149.
2. Paga con tu tarjeta.
3. Al terminar, Stripe te regresa a la app y debe decir **"¡Pago confirmado! Paquete Básico activo"**.
4. Analiza un local y descarga el PDF y los mapas.
5. Reembolsa la prueba: Stripe → **Pagos** → abre el pago → **Reembolsar**. (Stripe no devuelve su comisión,
   unos pocos pesos.)

Si al volver dice "el desbloqueo automático no está configurado", falta o está mal la clave del paso 4.
Si el botón abre tu correo en lugar de Stripe, falta la liga en Secrets o tiene un error de escritura.

## 7. Apagar las ligas viejas

**Enlaces de pago** → en las ligas de **$99** y **$499** → **⋯** → **Desactivar**.
(Si alguien paga con ellas antes, la app le activa Básico o Completo, pero así evitas confusiones.)

## 8. (Opcional) Códigos por correo

Además del desbloqueo inmediato, tu servicio de correo/webhook (el que escribe en el Google Sheet y manda
el código) debe generar códigos con estos prefijos según el monto pagado:

| Pagó | Código | Columna `tier` del Sheet |
|---|---|---|
| $149 | `4SITE-149-XXXXX` | `basico` |
| $299 | `4SITE-299-XXXXX` | `completo` |
| $999 | `4SITE-999-XXXXX` | `pro` |

Ese servicio no está en este repositorio; ajústalo donde lo tengas publicado (por ejemplo Google Apps Script).
