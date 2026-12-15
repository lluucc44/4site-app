# Seguridad: lo que se configura fuera del código

## Streamlit → Settings → Secrets
| Nombre | Para qué |
|---|---|
| `CODIGOS_ACTIVOS` | Códigos vendidos o de cortesía: `"CODIGO:basico, OTRO:pro"`. Para probar tú, inventa uno largo y difícil de adivinar |
| `LIMITE_GRATIS_VISITA` | Análisis gratis por visita cada 24 h (si no lo pones: 3) |
| `LIMITE_GRATIS_DIA` | Análisis gratis de toda la app cada 24 h (si no lo pones: 150) |

Los códigos `*-TEST` solo funcionan en modo demostración. Nunca pongas `FOURSITE_DEMO = "1"` en la app publicada.

## Stripe → la clave restringida
- Checkout Sessions: **Lectura**. Confirma el pago.
- PaymentIntents: **Escritura**. Descuenta ubicaciones y guarda cada análisis para poder reabrirlo.
- Charges: **Lectura**. Detecta reembolsos y disputas; sin él, un pago reembolsado sigue activo.

## Google Cloud → la clave de Maps
- Restricción de API: solo **Geocoding API** y **Places API (New)**.
- Cuotas por día en esas dos API y una alerta de presupuesto. Es el único tope que no se reinicia con la app.

## Google Sheets
Ninguna hoja con códigos o correos debe quedar en "Cualquiera con el enlace".

## Antes de publicar
1. `python -m pytest -q tests`
2. `python herramientas/probar_celulares.py http://localhost:8511/ prueba` (con la demo encendida)
3. `pip-audit -r requirements.txt`
