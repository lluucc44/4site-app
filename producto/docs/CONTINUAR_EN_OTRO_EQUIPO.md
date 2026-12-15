# Cómo seguir trabajando en 4site desde otro equipo

Todo lo necesario para editar, probar y publicar 4site vive en GitHub:
**https://github.com/lluucc44/4site-app** (rama `main`). Streamlit Cloud publica esa rama en
**https://4site-app-mx.streamlit.app/**: cada vez que subes un cambio a `main`, la app se actualiza sola en 1–2 minutos.

## 1. Qué hay en el repositorio

| Carpeta / archivo | Qué es |
|---|---|
| `app_4site_v2.py` | **Lanzador.** Streamlit Cloud abre este archivo. Arranca `producto/app.py`. Tiene un interruptor para volver a la versión anterior. |
| `producto/app.py` | La app: los 3 modos (validar, qué negocio poner, dónde abrir), el tablero en ventanas, cobro y socios. |
| `producto/foursite/` | La lógica, un archivo por tema (ver tabla de abajo). |
| `producto/datos_inegi/` | Censo 2020 por manzana de los 32 estados + crecimiento CONAPO (41 MB, ya procesado). |
| `producto/datos_denue/` | DENUE de INEGI 11/2026: 2.78 millones de negocios de los 15 giros + empleadores de 251+ personas (23 MB, ya procesado). |
| `producto/herramientas/` | Scripts para regenerar los datos y los archivos de ejemplo. |
| `producto/tests/` | Pruebas automáticas y respuestas grabadas de Google para el modo demostración. |
| `producto/landing/` | Páginas estáticas (venta, inmobiliarias), PDF de muestra y el recorrido de ejemplo `tablero_demo.html`. |
| `producto/docs/` | Esta guía, datos INEGI, lanzamiento de $299, oferta a inmobiliarias. |
| `legacy/` | La app anterior completa, por si hay que volver atrás. |
| `keep_awake.py` y `.github/workflows/` | Visitan la app cada 6 horas para que Streamlit no la duerma. |

**Módulos de `producto/foursite/`:**

| Archivo | Para qué sirve |
|---|---|
| `giros.py` | Los 15 giros: qué los favorece, margen y ticket de referencia, qué revisar en la visita. |
| `datos.py` | Google Geocoding y Places. Graba y reproduce respuestas para el modo demostración. |
| `analisis.py` | Índice 4site, ventajas, riesgos, preguntas al dueño y calculadora. |
| `inegi.py` | Quién vive alrededor (Censo 2020 por manzana), proyección 2026 y NSE estimado (regla AMAI). |
| `denue.py` | Competencia según INEGI, "¿qué negocio pongo aquí?" y "¿dónde abrir?". |
| `tablero.py` | Tablero en ventanas: resumen de cada ventana, su interpretación, la calculadora y el mapa de zonas. |
| `dashboard.py` | Tarjetas, gráficas y mapa del resultado (las usa `tablero.py`). |
| `planes.py` | **Paquetes** (Gratis, Básico $149, Completo $299, Pro $999): qué abre cada uno y la tabla de precios. Ver `docs/PAQUETES.md`. |
| `marca.py` | **Identidad visual en un solo lugar**: nombre, lema, logo, colores, tipografía y estilos de la app (incluye ocultar los botones de Streamlit). Cuando llegue el manual de marca, se cambia aquí. |
| `reporte_pdf.py` | PDF del cliente y de los socios (con su logo). |
| `presentacion.py` | Presentación PowerPoint descargable (mismos datos que el PDF; toma colores de `marca.py`). |
| `accesos.py` | Códigos de compra, cobro inmediato con Stripe y eventos de Meta. |
| `socios.py` | Versión con marca para inmobiliarias (`?socio=clave`). |

## 2. Preparar el otro equipo (una sola vez)

1. Instala **Git** (git-scm.com), **Python 3.11 o 3.12** (python.org; marca "Add to PATH") y, si quieres, **VS Code** y **Claude Code**.
2. Descarga el repositorio y prepara Python. En PowerShell:

```powershell
git clone https://github.com/lluucc44/4site-app.git
```
```powershell
cd 4site-app\producto
```
```powershell
python -m venv .venv
```
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest
```

3. Crea el archivo `producto\.env` con tus claves. **Nunca lo subas a GitHub**: ya está en `.gitignore`.

```
GOOGLE_API_KEY=tu_clave_de_google_maps
FOURSITE_DEMO=0
```

Para probar sin gastar consultas de Google, usa `FOURSITE_DEMO=1`. Así funciona con las 3 direcciones de ejemplo grabadas; los modos 2 y 3 funcionan en cualquier lugar porque solo usan datos de INEGI.

## 3. Probar en tu equipo

```powershell
.\.venv\Scripts\python.exe -m pytest tests
```
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Se abre en http://localhost:8501. Código de prueba en modo demostración: `REPORTE-TEST`. Socio de prueba: `?socio=inmobiliaria-demo` con el código `SOCIO-DEMO-2026`.

## 4. Publicar un cambio

```powershell
git add -A
```
```powershell
git commit -m "Describe aquí el cambio"
```
```powershell
git push
```

La primera vez, Git abre una ventana para iniciar sesión en GitHub. En 1–2 minutos verás el cambio en https://4site-app-mx.streamlit.app/.
Si algo falla, abre share.streamlit.io → tu app → **Manage app**: ahí ves el error.

**Volver a la app anterior:** en `app_4site_v2.py` cambia `VERSION = "nueva"` por `VERSION = "anterior"` y súbelo. Para regresar, haz el cambio contrario.

## 5. Claves y configuración (Streamlit Cloud → Settings → Secrets)

| Nombre | Para qué | ¿Obligatorio? |
|---|---|---|
| `GOOGLE_API_KEY` | Direcciones y negocios de Google Maps | Sí |
| `META_PIXEL_ID`, `META_CAPI_TOKEN` | Medir anuncios de Meta | Opcional |
| `STRIPE_LINK_BASICO`, `STRIPE_LINK_COMPLETO`, `STRIPE_LINK_PRO` | Botones de compra de cada paquete ($149, $299, $999) | Para cobrar |
| `STRIPE_RESTRICTED_KEY` | Desbloqueo inmediato después de pagar | Para cobrar |
| `PRECIO_BASICO`, `PRECIO_COMPLETO`, `PRECIO_PRO` | Precio de cada paquete (debe coincidir con Stripe) | Ya tienen valor (149, 299, 999) |
| `CORREO_CONTACTO`, `WHATSAPP_CONTACTO` | Botones de contacto | Recomendado |
| `SOCIOS_JSON` | Inmobiliarias con su logo y cupo | Cuando tengas socios |
| `CODIGOS_ACTIVOS` | Códigos de compra vendidos a mano: `"CODIGO:basico, OTRO:pro"` (ver `docs/SEGURIDAD.md`) | Si tienes códigos activos |

Sin las ligas de Stripe, la app **no cobra**: los botones de compra abren tu correo o WhatsApp. Qué incluye cada paquete y cómo configurarlo: `docs/PAQUETES.md`.

## 6. Cuentas que vas a usar

- **GitHub** (lluucc44): el código.
- **Streamlit Cloud** (share.streamlit.io): la app publicada y sus claves.
- **Google Cloud**: la clave de Maps y su consumo.
- **Stripe**: Payment Link y clave restringida.
- **Meta Business**: píxel y token de conversiones.

## 7. Regenerar los datos de INEGI (solo si sale una edición nueva)

No hace falta para trabajar: los datos procesados ya están en el repositorio. Si INEGI publica un DENUE nuevo:

1. Descarga de inegi.org.mx → Descarga masiva → DENUE, los CSV por sector de todo el país: 46 (4 archivos), 72 (2), 81 (2), 31-33, 52, 54, 61, 62 y 71.
2. Ejecuta:

```powershell
.\.venv\Scripts\python.exe herramientas\procesar_denue.py C:\ruta\de\las\descargas
```

El Censo se regenera con `herramientas\procesar_inegi.py` (ver `docs/DATOS_INEGI.md`). Para el recorrido de ejemplo usa `herramientas\exportar_tablero.py`.

## 8. Pendientes que dependen de ti

- [ ] **Cambiar la clave de Google Maps y la de Anthropic**: estuvieron visibles en el repositorio público (`.streamlit/secrets.toml`). El 05/12/2026 se borraron del historial de GitHub (ramas `main` y `prueba---dashboard`), pero cualquiera pudo copiarlas antes: hay que crear claves nuevas, ponerlas en *Secrets* y borrar las viejas. Respaldo del repositorio previo a la limpieza: `E:\4site\_respaldo_repo_antes_limpieza_20261205.bundle` (contiene las claves viejas: no lo subas a ningún lado).
- [ ] La insignia roja y el avatar de abajo a la derecha los pone Streamlit Community Cloud (gratis) fuera de la app; no se pueden quitar desde el código. Para quitarlos hay que alojar la app en un servicio de pago (p. ej. Render o Railway, unos US$7 al mes) o con dominio propio. `?embed=true` los cambia por una barra "Built with Streamlit", que es peor.
- [ ] Cambiar el token de Meta (CAPI) que estaba escrito en una copia local de la app anterior.
- [ ] Crear en Stripe las 3 ligas de pago ($149, $299, $999) y la clave restringida (`docs/PAQUETES.md`), y ajustar el webhook para los códigos `4SITE-149-`, `4SITE-299-`, `4SITE-999-`.
- [ ] Poner tu número de WhatsApp en `landing/inmobiliarias.html` (hoy dice 52XXXXXXXXXX).
- [ ] Revisar la tabla de puntos AMAI en `foursite/inegi.py` contra el documento vigente de AMAI.
- [ ] Opcional: isocronas con calles reales (cuenta gratuita de OpenRouteService). Hoy son círculos aproximados y así lo dice la app.
