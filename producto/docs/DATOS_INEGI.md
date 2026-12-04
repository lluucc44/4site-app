# Datos de INEGI y CONAPO en 4site

## Qué muestra la app
"¿Quién vive alrededor?" suma las **manzanas urbanas del Censo 2020** cuyo centro está a menos de 500 m del local:

| Dato | Fuente | Etiqueta |
|---|---|---|
| Personas, hogares, viviendas habitadas, densidad | INEGI, Censo 2020 por manzana | Observado |
| Edades (0–14, 15–24, 25–64, 65+), % mujeres | INEGI, Censo 2020 por manzana | Observado |
| % viviendas con internet, auto, computadora; % con seguridad social; escolaridad promedio | INEGI, Censo 2020 por manzana | Observado |
| Promedio del municipio (línea de comparación) | INEGI, Censo 2020, total municipal | Observado |
| Estimado 2026 | Censo 2020 × crecimiento 2020→2026 del **estado** (CONAPO, proyecciones 2023) | Estimado |

**En el reporte completo, no en la vista gratis:** edades y señales de poder de compra. La vista gratis muestra personas, estimado 2026, hogares y densidad.

## Lo que la app NO afirma
- **No da un "NSE" por radio.** El NSE oficial es de AMAI, no de INEGI. En su lugar mostramos las variables del censo con las que se calcula (internet, auto, computadora, escolaridad), comparadas con el municipio.
- **No da ingreso por hogar a 500 m.** INEGI no lo publica por manzana. El ingreso municipal de la tabla anterior solo aparece si no hay datos por manzana.
- **No hay proyección por colonia.** CONAPO proyecta por estado. Para un estimado 2026 usamos el crecimiento del estado.
- **No usa los demográficos en el Índice 4site** (todavía). Primero hay que validar con clientes qué tanto pesan.

## Límites
- Solo hay datos de **manzanas urbanas** (localidades de 2,500+ habitantes y cabeceras municipales). En zonas rurales, industriales o de construcción reciente (posterior a 2020) la app dice que no hay manzanas, en lugar de inventar un promedio.
- INEGI **reserva** algunas variables en manzanas con muy pocas viviendas. Esas manzanas cuentan para el total de personas, pero no para los porcentajes.
- Se usa el **centro** de cada manzana: una manzana partida por el círculo cuenta completa o no cuenta.

## Regenerar los datos
1. Descarga, de inegi.org.mx:
   - Censo 2020 → Datos abiertos → "Principales resultados por AGEB y manzana urbana": `ageb_mza_urbana_NN_cpv2020_csv.zip`.
   - Marco Geoestadístico 2020 (upc 889463807469): `NN_estado.zip`.
2. Ponlos en `<crudo>/censo/` y `<crudo>/mg/`.
3. Ejecuta:
   ```powershell
   ..\.venv_dev\Scripts\python.exe -m pip install pyshp openpyxl
   ..\.venv_dev\Scripts\python.exe herramientas\procesar_inegi.py E:\4site\_inegi_crudo
   ```
   Genera `datos_inegi/manzanas_NN.parquet` e `indice.json`.
4. CONAPO (`ConDem50a19_ProyPob20a70.zip`, archivo `0_Pob_Mitad_1950_2070.xlsx`) → `datos_inegi/conapo_2020_2026.json`, con la población de 2020 y 2026 por estado.

La app publicada solo necesita la carpeta `datos_inegi/`. `pyshp` y `openpyxl` se usan nada más para regenerar los datos.
