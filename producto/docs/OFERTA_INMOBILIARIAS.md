# 4site para inmobiliarias y asesores de locales comerciales

## A quién se le vende
Inmobiliarias y asesores independientes que **rentan o venden locales comerciales**. También sirve a dueños con varios locales, plazas comerciales y franquicias.

**Su problema:** el prospecto pregunta "¿aquí me va a ir bien?" y el asesor responde con opiniones. Los locales se quedan meses vacíos porque el cliente duda.

**Lo que le resuelve 4site:** en 1 minuto el asesor entrega un reporte con **su logo** que responde con datos:
- quién es la competencia;
- quién vive alrededor (INEGI);
- qué atrae gente a la zona;
- cuánto tiene que vender el negocio para pagar la renta;
- qué revisar antes de firmar.

Le da un argumento profesional para cerrar más rápido y lo distingue de otros asesores.

## Planes (precios por validar con los primeros 5 clientes)
| Plan | Precio mensual (MXN + IVA) | Incluye |
|---|---|---|
| **Asesor** | $990 | 10 reportes al mes, PDF con tu logo, ficha del local (renta, m², notas) |
| **Inmobiliaria** | $2,490 | 40 reportes al mes, logo y contacto, hasta 5 asesores, comparación de hasta 3 locales por cliente |
| **A la medida** | Cotización | Más volumen, zonas completas, presentaciones para plazas o franquicias |

- **Prueba gratis:** 5 reportes durante 14 días, sin tarjeta.
- **Pago:** mensual con Stripe (suscripción) o transferencia. Sin plazo forzoso.
- **Por qué esos precios:**
  - Un mes de renta de un local comercial en ciudad media cuesta $12,000–30,000 MXN.
  - Si el reporte ayuda a rentar un local un mes antes, el plan se paga 5 a 10 veces.
  - Es un supuesto: hay que confirmarlo preguntando a los primeros clientes cuánto vale para ellos.

## Qué ya está hecho en la app
- Enlace propio por socio: `https://4site-app-mx.streamlit.app/?socio=<clave>`. La app muestra su logo y su nombre.
- Código de acceso por socio y cupo mensual de reportes.
- Cualquier giro: el asesor arma reportes para distintos clientes ("Empezar reporte nuevo").
- PDF con su logo, "Preparado por … para …", su contacto al pie y la ficha del local.
- Muestra para enseñar: `assets/reporte_muestra_socio.pdf` (inmobiliaria ficticia).

## Dar de alta un socio (5 minutos)
1. Pide su logo en PNG horizontal, de preferencia con fondo transparente. Guárdalo en `assets/socio_<clave>.png` y súbelo a GitHub. Si prefieres, usa una URL `https://…` del logo.
2. En Streamlit Cloud → Settings → Secrets agrega o actualiza:
   ```toml
   SOCIOS_JSON = '''
   {"inmobiliaria-perez": {"nombre": "Inmobiliaria Pérez", "codigo": "PEREZ-7K2Q", "color": "#0E7C66",
     "logo": "assets/socio_inmobiliaria-perez.png", "contacto": "ventas@perez.mx", "cupo_mensual": 40,
     "plan": "Inmobiliaria"}}
   '''
   ```
3. Mándale su enlace (`?socio=inmobiliaria-perez`) y su código.
4. Para dar de baja a un socio, bórralo de `SOCIOS_JSON`.

**Pendiente antes de cobrar en serio:**
- El conteo de reportes del mes se guarda en un archivo que Streamlit Cloud borra al reiniciar. Para los primeros socios, cuéntalos con lo que ellos te reportan o con los PDF generados.
- Si se pasa de 5 socios, conviene guardar el conteo en el Google Sheet (cambio pequeño).

## Guion para la primera llamada o WhatsApp (10 minutos)
**Mensaje inicial:**
> Hola [nombre], vi que manejas locales comerciales en [zona]. Hice una herramienta que en 1 minuto le da a tu prospecto un reporte con tu logo: competencia alrededor, cuánta gente vive cerca (INEGI), qué atrae clientes y cuánto tendría que vender para pagar la renta. ¿Te mando un ejemplo de un local tuyo, sin costo?

**Si dice que sí:**
1. Pide la dirección de **un local que tenga vacío** y para qué giro lo ofrece.
2. Genera el reporte con su logo (crea su socio de prueba) y mándale el PDF.
3. Pregunta, en este orden:
   - ¿Le enseñarías esto a tu prospecto? ¿Qué le quitarías o agregarías?
   - ¿Cuántos locales comerciales mueves al mes?
   - Si esto te ayudara a cerrar uno solo un mes antes, ¿cuánto pagarías al mes?
4. Ofrece la prueba gratis de 14 días con 5 reportes.

**Objeciones comunes:**
| Te dice | Respuesta honesta |
|---|---|
| "Mis clientes no leen reportes" | La primera página resume todo en un número y una recomendación; el resto es para el que quiere detalle. |
| "Eso lo saco de Google Maps" | Sí, y de INEGI. Lo que ahorras es 2 horas de armarlo y la presentación con tu marca. |
| "¿Y si el reporte sale mal para mi local?" | Úsalo para recomendarle a tu cliente el giro que sí le conviene a ese local; el reporte no se manda solo, tú decides. |
| "Está caro" | Empieza con el plan Asesor ($990) o paga por reporte ($299). |

**Ojo:** el reporte es honesto. Si el local es malo para ese giro, lo va a decir. Véndelo como herramienta para **acertar con el cliente correcto**, no como garantía de que cualquier local es bueno.

## Meta de validación (30 días)
- 20 inmobiliarias o asesores contactados.
- 10 reciben un reporte de muestra de un local suyo.
- 5 empiezan la prueba gratis.
- **2 pagan** el primer mes. Si se logra, la línea de inmobiliarias vale más que los anuncios a emprendedores y conviene dedicarle más tiempo.
