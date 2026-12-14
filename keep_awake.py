"""Visita la app como un navegador real para que Streamlit Cloud no la duerma.

Streamlit duerme las apps gratuitas tras ~12 h sin visitas. Un "ping" HTTP no basta: hace falta abrir la
app en un navegador (con su conexión en vivo). Si la encuentra dormida, aprieta el botón para despertarla
y espera a que cargue. Si al final la app no responde, termina con error para que GitHub te avise por correo.
"""
import re
import sys
import time

from playwright.sync_api import sync_playwright

APP_URL = "https://4site-app-mx.streamlit.app/"
# Texto que solo aparece cuando la app ya cargó (portada de 4site)
SENAL_APP = re.compile(r"Qué necesitas|Don't guess|4site", re.I)
BOTON_DESPERTAR = re.compile(r"get this app back up|wake (it|the app)|despertar", re.I)


def app_lista(page) -> bool:
    """La app de Streamlit vive dentro de un iframe; revisa la página y sus frames."""
    for fr in page.frames:
        try:
            if fr.get_by_text(SENAL_APP).count() > 0 and fr.locator("[data-testid='stApp']").count() > 0:
                return True
        except Exception:
            pass
    return False


def boton_despertar(page):
    for fr in page.frames:
        try:
            b = fr.get_by_role("button", name=BOTON_DESPERTAR)
            if b.count() > 0:
                return b.first
            t = fr.get_by_text(BOTON_DESPERTAR)
            if t.count() > 0:
                return t.first
        except Exception:
            pass
    return None


def visitar(p) -> bool:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    print(f"Visitando {APP_URL}")
    page.goto(APP_URL, wait_until="domcontentloaded", timeout=90_000)
    despertada = False
    for _ in range(36):  # hasta ~3 minutos
        if app_lista(page):
            print("La app está despierta y cargada." + (" (se despertó en esta visita)" if despertada else ""))
            time.sleep(20)  # quedarse un poco: cuenta como visita real
            browser.close()
            return True
        b = boton_despertar(page)
        if b is not None and not despertada:
            print("La app estaba dormida. Despertándola…")
            b.click()
            despertada = True
        time.sleep(5)
    page.screenshot(path="estado_app.png", full_page=True)
    browser.close()
    return False


def main():
    with sync_playwright() as p:
        for intento in (1, 2):
            if visitar(p):
                return
            print(f"Intento {intento}: la app no terminó de cargar.")
            time.sleep(30)
    print("ERROR: no se pudo confirmar que la app esté despierta. Revisa estado_app.png en el resumen del job.")
    sys.exit(1)


if __name__ == "__main__":
    main()
