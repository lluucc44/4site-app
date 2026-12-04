# 4site · Don't guess. Foresee.

App de Streamlit para quien va a abrir o mover un negocio en México. Tiene 3 modos:

1. **Validar mi idea**: giro + local → tablero en ventanas con diagnóstico, competencia, lo que atrae gente, quién vive cerca, negocios de la zona, calculadora de renta y qué revisar en la visita.
2. **¿Qué negocio pongo aquí?**: local → 15 giros ordenados por oportunidad (INEGI: Censo 2020 y DENUE).
3. **¿Dónde abrir o reubicarme?**: giro + ciudad → zonas con más personas por negocio de ese giro.

Cada cifra dice si es observada, estimada o interpretación. No hay datos inventados.

- Guía para seguir trabajando desde otro equipo: [`docs/CONTINUAR_EN_OTRO_EQUIPO.md`](docs/CONTINUAR_EN_OTRO_EQUIPO.md)
- Datos INEGI: [`docs/DATOS_INEGI.md`](docs/DATOS_INEGI.md) · Lanzar el cobro de $299: [`docs/LANZAR_299.md`](docs/LANZAR_299.md) · Inmobiliarias: [`docs/OFERTA_INMOBILIARIAS.md`](docs/OFERTA_INMOBILIARIAS.md)

```powershell
.\.venv\Scripts\python.exe -m pytest tests
```
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
