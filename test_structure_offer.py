# test_structure_offer.py

import json

from src.offer.fetcher import fetch_offer
from agent.offer_structuring_agent import OfferStructuringAgent


def main():
    url = input("Colle l'URL de l'offre : ").strip()
    if not url:
        print("Aucune URL fournie.")
        return

    # 1. Récupérer la page
    page = fetch_offer(url, force_playwright=True)

    print(f"\n[DEBUG] Texte brut récupéré, longueur = {len(page.text)}\n")

    # 2. Structurer l'offre
    agent = OfferStructuringAgent()
    structured = agent.structure_offer(
        offer_text=page.text,
        url=page.url,
        raw_title=page.title,
    )

    # 3. Afficher le JSON
    print("\n--- OFFRE STRUCTURÉE ---\n")
    print(json.dumps(structured, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
