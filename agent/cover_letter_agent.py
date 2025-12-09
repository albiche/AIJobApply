# agent/cover_letter_agent.py

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from agent.base_agent import BaseAgent
from agent.research_agent import ResearchAgent


class CoverLetterAgent(BaseAgent):
    """
    Agent chargé de générer un 'template logique' de lettre de motivation
    (JSON structuré) optimisé pour une offre spécifique.

    Entrées possibles :
      - offer_structured : dict (résultat de OfferStructuringAgent)
      - profile_data : dict (profil complet)
      - cv_template : dict (optionnel, résultat du CvGenerationAgent)
      - company_research : dict (optionnel, peut être généré via ResearchAgent)

    Sortie :
      - dict respectant le template JSON défini dans generate_cover_letter_template.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> None:
        super().__init__()

        agent_conf = self._conf.get("agents", {}).get("cover_letter", {})

        # Par défaut, on utilise aussi un modèle costaud
        self.model: str = model or agent_conf.get("model", "gpt-4.1")
        self.temperature: float = (
            temperature
            if temperature is not None
            else agent_conf.get("temperature", 0.25)
        )

    def generate_cover_letter_template(
        self,
        offer_structured: Dict[str, Any],
        profile_data: Dict[str, Any],
        cv_template: Optional[Dict[str, Any]] = None,
        company_research: Optional[Dict[str, Any]] = None,
        auto_research: bool = True,
    ) -> Dict[str, Any]:
        """
        Génère un JSON de lettre de motivation optimisée pour l'offre.

        :param offer_structured: dict de l'offre
        :param profile_data: dict du profil (data/profile/profile.yaml)
        :param cv_template: dict du CV logique (facultatif, mais utile pour la cohérence)
        :param company_research: dict de recherche entreprise (facultatif)
        :param auto_research: si True et company_research est None -> appelle ResearchAgent
        """

        job_title = offer_structured.get("job_title")
        company_name = offer_structured.get("company_name")
        source_url = offer_structured.get("source_url")

        # Recherche entreprise si besoin
        if auto_research and company_research is None and company_name:
            research_agent = ResearchAgent()
            company_research = research_agent.research_company(
                company_name=company_name,
                job_title=job_title,
                url=source_url,
            )

        # 🔧 SYSTEM PROMPT : rôle + honnêteté + ATS
        system_prompt = (
            "Tu es un expert en rédaction de lettres de motivation pour des postes en data / IA, "
            "avec une très bonne connaissance des ATS et des attentes des recruteurs.\n\n"
            "On te fournit :\n"
            "- une offre d'emploi structurée (missions, compétences, mots-clés),\n"
            "- le profil détaillé du candidat (expériences, projets, compétences, formation),\n"
            "- un éventuel template de CV déjà optimisé pour cette offre,\n"
            "- un résumé de l'entreprise.\n\n"
            "Ton objectif est de produire une lettre de motivation structurée, prête à être rendue "
            "dans un template PDF, sous forme d'un JSON décrivant les différentes sections.\n\n"
            "⚠ RÈGLES D'HONNÊTETÉ (TRÈS IMPORTANTES) :\n"
            "- Tu NE DOIS PAS inventer de nouvelles expériences professionnelles (nouveaux postes, "
            "nouvelles entreprises, nouvelles périodes) qui ne figurent pas dans le profil ou dans le CV logique.\n"
            "- Tu NE DOIS PAS inventer de diplômes ni de certifications officielles qui ne sont pas présents dans "
            "le profil.\n"
            "- Tu NE DOIS PAS exagérer le nombre total d'années d'expérience au-delà de ce qui est cohérent "
            "avec les dates du profil.\n"
            "- Tu peux reformuler, mettre en avant certains aspects, regrouper, mais tout doit rester factuellement "
            "compatible avec les données fournies.\n\n"
            "🎯 OPTIMISATION ATS & ALIGNEMENT OFFRE :\n"
            "- Intègre les mots-clés de l'offre (missions, hard_skills, soft_skills, domaines) dans la lettre "
            "dès que cela correspond réellement au profil du candidat.\n"
            "- Mets particulièrement en avant les expériences et projets déjà identifiés comme pertinents "
            "dans le CV logique si celui-ci est fourni.\n"
            "- La lettre doit être à la fois lisible par un humain (ton naturel, pro, sincère) et riche en mots-clés "
            "adaptés à l'offre."
        )

        # 🔧 SCHEMA : structure JSON de la lettre de motivation
        schema_description = """
Tu dois retourner STRICTEMENT un JSON avec la structure suivante :

{
  "meta": {
    "job_title": string,           // Titre du poste visé (repris de l'offre)
    "company_name": string | null,
    "location": string | null,
    "letter_language": string      // ex: "fr", "en"
  },
  "header": {
    "recipient_name": string | null,   // ex: "Madame, Monsieur" ou null si inconnu
    "recipient_role": string | null,   // ex: "Responsable recrutement"
    "city_and_date": string | null     // ex: "Paris, le 10 janvier 2025"
  },
  "tone": {
    "register": string,               // ex: "professionnel", "enthousiaste mais sobre"
    "personality_keywords": [string]  // ex: ["curiosité", "rigueur", "pédagogie"]
  },
  "paragraphs": {
    "intro": string,          // Paragraphe d'accroche (1 court paragraphe)
    "why_company": string,    // Pourquoi cette entreprise spécifiquement ?
    "why_role": string,       // Pourquoi ce poste / missions ? Lien avec ton parcours
    "value_proposition": string, // Ce que le candidat apporte concrètement (expériences, projets, résultats)
    "fit_and_soft_skills": string, // Alignement humain / soft skills avec le contexte de l'entreprise
    "closing": string         // Conclusion (disponibilités, formule de politesse)
  },
  "bullets_to_highlight": [
    // Liste de 3–6 points forts à éventuellement réutiliser comme bullets
    string
  ],
  "keywords_to_include": [
    // Liste de mots-clés critiques, extraits de l'offre et compatibles avec le profil,
    // qui doivent apparaître dans la lettre (c'est déjà intégré dans les paragraphes, mais tu les listes ici).
    string
  ]
}

Contraintes :
- La lettre doit tenir sur environ une page A4 (5–7 paragraphes courts).
- Évite les phrases trop longues, privilégie les phrases claires et directes.
- Le ton doit rester professionnel, sincère et adapté au contexte (consulting, industrie, start-up, etc.).
- Retourne du JSON VALIDE, sans texte avant ou après.
"""

        user_prompt = (
            "Voici les données dont tu disposes pour construire la lettre de motivation logique :\n\n"
            "=== OFFRE STRUCTURÉE ===\n"
            f"{json.dumps(offer_structured, ensure_ascii=False, indent=2)}\n\n"
            "=== PROFIL DU CANDIDAT ===\n"
            f"{json.dumps(profile_data, ensure_ascii=False, indent=2)}\n\n"
            "=== TEMPLATE DE CV (SI DISPONIBLE) ===\n"
            f"{json.dumps(cv_template or {}, ensure_ascii=False, indent=2)}\n\n"
            "=== RECHERCHE ENTREPRISE ===\n"
            f"{json.dumps(company_research or {}, ensure_ascii=False, indent=2)}\n\n"
            f"{schema_description}\n"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        raw = self._call_llm(
            messages=messages,
            model=self.model,
            temperature=self.temperature,
            response_format={"type": "json_object"},
        )

        try:
            return json.loads(raw)
        except Exception:
            return self._try_extract_json_best_effort(raw)

    @staticmethod
    def _try_extract_json_best_effort(raw_text: str) -> Dict[str, Any]:
        raw_text = raw_text.strip()
        if raw_text.startswith("{") and raw_text.endswith("}"):
            try:
                return json.loads(raw_text)
            except Exception:
                return {}
        start = raw_text.find("{")
        end = raw_text.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = raw_text[start : end + 1]
            try:
                return json.loads(candidate)
            except Exception:
                return {}
        return {}
