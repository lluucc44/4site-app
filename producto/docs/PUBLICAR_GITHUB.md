# Publicar la app nueva en tu repositorio (cuando la apruebes)

Repositorio: `https://github.com/lluucc44/4site-app` (público, rama `main`).
Hoy Streamlit Cloud abre `app_4site_v2.py` en la raíz, y tu landing apunta a `https://4site-app-mx.streamlit.app/`.

La carpeta lista para subir está en **`E:\4site\_para_github\`**:

| Archivo | Qué hace |
|---|---|
| `producto/` | La app nueva completa (sin `.env`, sin claves, sin `codigos_usos.json`). |
| `app_4site_v2.py` | **Lanzador** de 10 líneas que abre `producto/app.py`. Mantiene la misma dirección web, así que la landing no cambia. |
| `legacy/app_4site_v2_anterior.py` | Copia de la app que está publicada hoy (tomada del repositorio, sin claves), para volver atrás si hace falta. |

No hace falta cambiar `requirements.txt`: el que ya tienes incluye todo lo que usa la app nueva.

## Opción recomendada: probar primero en una dirección aparte
1. Sube **solo** la carpeta `producto/` al repositorio. No cambia nada de lo publicado.
2. En share.streamlit.io → **Create app** → repo `lluucc44/4site-app`, rama `main`, archivo `producto/app.py`. Te da una dirección de prueba.
3. En **Settings → Secrets** de esa app de prueba pega lo mismo que tiene la app actual (`GOOGLE_API_KEY`, `META_PIXEL_ID`, `META_CAPI_TOKEN` **nuevo**) más:
   ```toml
   STRIPE_LINK_REPORTE = "https://buy.stripe.com/..."   # cuando lo crees (ver LANZAR_299.md)
   PRECIO_REPORTE = "$299 MXN"
   PRECIO_REPORTE_VALOR = "299"
   UBICACIONES_REPORTE = "3"
   ```
4. Prueba en tu celular y en tu computadora. Si te gusta, sigue con el cambio de abajo y borra la app de prueba.

## Cambio a la dirección de siempre (la que usa tu landing)
1. Sube `app_4site_v2.py` (el lanzador) y `legacy/` desde `_para_github`, reemplazando el archivo de la raíz.
2. Streamlit Cloud se actualiza solo en 1–2 minutos. Revisa que `https://4site-app-mx.streamlit.app/` muestre la app nueva.
3. Agrega a los Secrets de esa app los valores del paso 3 de arriba.

**Volver atrás:** copia `legacy/app_4site_v2_anterior.py` encima de `app_4site_v2.py` y súbelo (o revierte el commit en GitHub).

## Ojo
- El repositorio es **público**: nunca subas `.env`, `secrets.toml` ni la copia local de `app_4site_v2.py` que está en `E:\4site`, porque esa copia tiene el token de Meta escrito en el código. El que está en GitHub no lo tiene.
- `keep_awake.py` y el workflow de GitHub siguen funcionando igual, porque la dirección no cambia.
