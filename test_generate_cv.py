import json

from src.offer.fetcher import fetch_offer
from src.profile.profile_loader import load_profile
from agent.offer_structuring_agent import OfferStructuringAgent
from agent.cv_generation_agent import CvGenerationAgent


def main():
    url = input("Colle l'URL de l'offre : ").strip()
    if not url:
        print("Aucune URL fournie.")
        return

    # 1. Récupérer l'offre
    page = fetch_offer(url, force_playwright=True)
    print(f"[DEBUG] Offre récupérée, longueur texte = {len(page.text)}")

    # 2. Structurer l'offre
    offer_agent = OfferStructuringAgent()
    offer_structured = offer_agent.structure_offer(
        offer_text=page.text,
        url=page.url,
        raw_title=page.title,
    )

    print("\n=== OFFRE STRUCTURÉE ===")
    print(json.dumps(offer_structured, indent=2, ensure_ascii=False))

    # 3. Charger ton profil
    profile_data = load_profile()

    # 4. Générer le template de CV
    cv_agent = CvGenerationAgent()
    cv_template = cv_agent.generate_cv_template(
        offer_structured=offer_structured,
        profile_data=profile_data,
    )

    print("\n=== CV TEMPLATE GÉNÉRÉ ===")
    print(json.dumps(cv_template, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
