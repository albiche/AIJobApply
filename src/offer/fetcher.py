from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36"
)


@dataclass
class OfferPage:
    """
    Représente une page d'offre d'emploi récupérée depuis une URL.
    """
    url: str
    status_code: int
    title: str
    text: str
    html: str
    source: str  # "requests" ou "playwright"


class OfferFetchError(Exception):
    """Erreur levée quand la récupération de l'offre échoue."""
    pass


def _clean_text(text: str) -> str:
    """
    Nettoie un gros bloc de texte :
    - strip ligne par ligne
    - supprime les lignes vides multiples
    """
    lines = [line.strip() for line in text.splitlines()]
    cleaned_lines = []
    previous_empty = False

    for line in lines:
        if line == "":
            if not previous_empty:
                cleaned_lines.append(line)
            previous_empty = True
        else:
            cleaned_lines.append(line)
            previous_empty = False

    return "\n".join(cleaned_lines).strip()


def _parse_html_to_offer(url: str, html: str, status_code: int, source: str) -> OfferPage:
    """
    Transforme du HTML brut en OfferPage.

    ⚠️ Philosophie :
    - on veut récupérer *tout* le contenu textuel possible,
      y compris ce qui est dans les <script> (JSON avec description, etc.).
    - On enlève uniquement ce qui est quasi sûr d'être non textuel (ex: <style>).
    """
    soup = BeautifulSoup(html, "html.parser")

    # Titre
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    # On enlève uniquement les styles (CSS pur)
    for tag in soup.find_all("style"):
        tag.decompose()

    # On NE TOUCHE PAS aux <script>, <noscript>, etc.
    # car certaines plateformes mettent la description dans du JSON.

    # On récupère tout le texte disponible dans le DOM
    raw_text = soup.get_text(separator="\n")

    text = _clean_text(raw_text)

    return OfferPage(
        url=url,
        status_code=status_code,
        title=title,
        text=text,
        html=html,
        source=source,
    )


def _fetch_with_requests(url: str, timeout: int = 10) -> OfferPage:
    headers = {"User-Agent": USER_AGENT}

    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
    except requests.RequestException as e:
        raise OfferFetchError(f"Erreur réseau en récupérant l'URL : {e}") from e

    status_code = resp.status_code
    if not (200 <= status_code < 300):
        raise OfferFetchError(f"Réponse HTTP {status_code} pour l'URL {url}")

    html = resp.text
    return _parse_html_to_offer(url, html, status_code=status_code, source="requests")


def _fetch_with_playwright(url: str, timeout: int = 15) -> OfferPage:
    """
    Utilise Playwright (navigateur headless) pour récupérer le HTML après exécution JS.
    Nécessite:
      - pip install playwright
      - playwright install chromium
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise OfferFetchError(
            "Playwright n'est pas installé. "
            "Installe-le avec 'pip install playwright' puis 'playwright install chromium'."
        ) from e

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent=USER_AGENT)
        try:
            page.goto(url, timeout=timeout * 1000, wait_until="networkidle")
            page.wait_for_timeout(3000)  # laisse le JS finir
            html = page.content()
        finally:
            browser.close()

    # On suppose OK (Playwright ne donne pas directement le status HTTP)
    return _parse_html_to_offer(url, html, status_code=200, source="playwright")


def fetch_offer(
    url: str,
    timeout_requests: int = 10,
    timeout_playwright: int = 15,
    min_text_length_for_ok: int = 500,
    force_playwright: bool = False,
) -> OfferPage:
    """
    Récupère le contenu d'une offre à partir de son URL.

    Stratégie simple et générique :
    1. Si force_playwright=True → Playwright direct
    2. Sinon :
       - on tente requests
       - si le texte est trop court → fallback Playwright
    """
    # 1. Mode Playwright direct si demandé
    if force_playwright:
        return _fetch_with_playwright(url, timeout=timeout_playwright)

    # 2. Tentative via requests
    page = _fetch_with_requests(url, timeout=timeout_requests)

    # 3. Fallback Playwright si on n'a presque rien
    if len(page.text) < min_text_length_for_ok:
        try:
            page_pw = _fetch_with_playwright(url, timeout=timeout_playwright)
            if len(page_pw.text) > len(page.text):
                return page_pw
        except OfferFetchError:
            # Si Playwright échoue, on garde le résultat requests
            pass

    return page
