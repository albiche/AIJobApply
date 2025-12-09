from src.offer.fetcher import fetch_offer, OfferFetchError


def main():
    url = input("Colle l'URL de l'offre : ").strip()
    if not url:
        print("Aucune URL fournie.")
        return

    try:
        page = fetch_offer(url, force_playwright=True)
    except OfferFetchError as e:
        print(f"❌ Erreur : {e}")
        return

    print("\n✅ Offre récupérée avec succès !\n")
    print(f"Titre de la page : {page.title}")
    print(f"Code HTTP       : {page.status_code}")
    print(f"Source          : {page.source}")
    print(f"Longueur texte  : {len(page.text)} caractères\n")

    print("Aperçu du contenu (les 800 premiers caractères) :\n")
    print(page.text)


if __name__ == "__main__":
    main()
