from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# ========= CONFIGURACIÓN =========

# Tu usuario y contraseña de Computrabajo
COMPUTRABAJO_EMAIL = "TU_CORREO_AQUI"
COMPUTRABAJO_PASSWORD = "TU_PASSWORD_AQUI"

# IMPORTANTE:
# 1) Entrar a Computrabajo manualmente.
# 2) Se hace una búsqueda con filtros (puesto, tipo de trabajo, etc.) y se filtra por:
#    - Salta Capital
#    - Joaquín V. González
# 3) se copia las URLs completas de esas búsquedas y se las pega aquí:
SEARCH_URLS = [
    "URL_BUSQUEDA_SALTA_CAPITAL",
    "URL_BUSQUEDA_JOAQUIN_V_GONZALEZ",
]

# Número máximo de postulaciones por ejecución del script
MAX_APPLICATIONS_TOTAL = 15

# URL de login (ajustar al país donde usas Computrabajo, por ejemplo .com.ar, .com, etc.)
LOGIN_URL = "https://ar.computrabajo.com/candidates/logon"  # se revisa en el navegador


# ========= FUNCIONES =========

def create_driver():
    options = webdriver.ChromeOptions()
    # Si queres que el navegador no se vea, descomentar:
    # options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    driver.maximize_window()
    return driver


def login_computrabajo(driver):
    driver.get(LOGIN_URL)
    wait = WebDriverWait(driver, 20)

    # ---- AJUSTAR SELECTORES SI ES NECESARIO ----
    # Abrir la página de login en el navegador, click derecho en el campo -> "Inspeccionar"
    # y confirmar que los selectores que se usan abajo coincidan con los de la página.

    # Campo de email
    email_input = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "input[type='email'], input[name='email']")
        )
    )
    email_input.clear()
    email_input.send_keys(COMPUTRABAJO_EMAIL)

    # Campo de contraseña
    password_input = driver.find_element(
        By.CSS_SELECTOR, "input[type='password'], input[name='password']"
    )
    password_input.clear()
    password_input.send_keys(COMPUTRABAJO_PASSWORD)

    # Botón "Iniciar sesión" / "Acceder"
    login_btn = driver.find_element(
        By.CSS_SELECTOR, "button[type='submit'], input[type='submit'], button.btn"
    )
    login_btn.click()

    # Esperar a que cargue la página posterior al login
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    time.sleep(3)


def collect_job_links_from_search(driver):
    """
    En la página de resultados de búsqueda:
    - Recolecta los enlaces de las ofertas para visitarlos uno por uno.
    """
    wait = WebDriverWait(driver, 20)
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    time.sleep(4)

    links = set()

    # ---- AJUSTAR SELECTOR DE TARJETAS DE OFERTAS ----
    # Mirar los resultados en Computrabajo, click derecho en una oferta -> "Inspeccionar".
    # Cambia 'article' por una clase más específica si la ves (ej: 'article.box_offer').
    cards = driver.find_elements(By.CSS_SELECTOR, "article")

    for card in cards:
        try:
            # Enlace principal de la oferta
            a = card.find_element(By.CSS_SELECTOR, "a")
            href = a.get_attribute("href")
            if href and "ofertas-de-trabajo" in href:
                links.add(href)
        except Exception:
            continue

    print(f"Encontrados {len(links)} enlaces de ofertas en esta búsqueda.")
    return list(links)


def apply_to_job(driver, url):
    """
    Abre el detalle de una oferta y hace clic en 'Postularme' si está disponible.
    """
    wait = WebDriverWait(driver, 20)
    driver.get(url)
    time.sleep(4)

    try:
        # Buscar botón/enlace que contenga el texto "Postularme"
        apply_btn = wait.until(
            EC.element_to_be_clickable((
                By.XPATH,
                "//*[contains(translate(., 'POSTULARMEPOSTULAR', 'postularmepostular'), 'postular')]"
            ))
        )

        # Evitar ofertas ya postuladas si el texto del botón es distinto
        text = apply_btn.text.strip().lower()
        if "postular" not in text:
            print("Parece que ya estabas postulado o el botón no es el correcto. Se salta esta oferta.")
            return False

        apply_btn.click()
        time.sleep(3)

        # Si sale un modal de confirmación rápida, intentar darle a "Enviar/Finalizar"
        try:
            confirm_btn = driver.find_element(
                By.XPATH,
                "//button[contains(., 'Enviar') or contains(., 'Confirmar') or contains(., 'Finalizar')]"
            )
            confirm_btn.click()
            time.sleep(2)
        except Exception:
            # Puede que no haya modal, o que la postulación ya esté hecha sólo con el click.
            pass

        print(f"Postulado en: {url}")
        return True

    except Exception as e:
        print(f"No se pudo postular en {url}: {e}")
        return False


def apply_in_search_urls(driver):
    restantes = MAX_APPLICATIONS_TOTAL

    for search_url in SEARCH_URLS:
        if restantes <= 0:
            break

        print(f"\n=== Búsqueda: {search_url} ===")
        driver.get(search_url)

        job_links = collect_job_links_from_search(driver)

        for job_url in job_links:
            if restantes <= 0:
                break
            ok = apply_to_job(driver, job_url)
            if ok:
                restantes -= 1
                print(f"Quedan {restantes} postulaciones en esta sesión.")
            # Pausa entre postulaciones para no saturar la web
            time.sleep(5)


def main():
    driver = create_driver()
    try:
        login_computrabajo(driver)
        apply_in_search_urls(driver)
    finally:
        print("Fin. Cerrando navegador.")
        driver.quit()


if __name__ == "__main__":
    main()