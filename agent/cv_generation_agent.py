# agent/cv_generation_agent.py

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from agent.base_agent import BaseAgent
from agent.research_agent import ResearchAgent


class CvGenerationAgent(BaseAgent):
    """
    Agent chargé de générer un 'CV logique' (JSON) optimisé pour une offre.

    Entrées principales :
      - offer_structured : dict (résultat de OfferStructuringAgent)
      - profile_data : dict (profil complet : expériences, projets, compétences)
      - company_research : dict (optionnel, peut être généré via ResearchAgent)

    Sortie :
      - dict respectant le template JSON de CV défini ci-dessous.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> None:
        super().__init__()

        agent_conf = self._conf.get("agents", {}).get("cv_generation", {})

        # ⚡ Par défaut on privilégie un modèle très performant (tu peux aussi mettre "gpt-4o")
        self.model: str = model or agent_conf.get("model", "gpt-4.1")
        self.temperature: float = (
            temperature
            if temperature is not None
            else agent_conf.get("temperature", 0.2)
        )

    def generate_cv_template(
        self,
        offer_structured: Dict[str, Any],
        profile_data: Dict[str, Any],
        company_research: Optional[Dict[str, Any]] = None,
        auto_research: bool = True,
    ) -> Dict[str, Any]:
        """
        Génère un JSON de CV optimisé pour l'offre.

        :param offer_structured: dict de l'offre (OfferStructuringAgent)
        :param profile_data: dict du profil (data/profile/profile.yaml chargé)
        :param company_research: dict facultatif (si déjà calculé)
        :param auto_research: si True et company_research est None → appelle ResearchAgent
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

        # 🔧 SYSTEM PROMPT : rôle + règles d’honnêteté + ATS
        system_prompt = (
            "Tu es un expert en rédaction de CV pour des postes en data / IA, avec une "
            "très bonne connaissance des ATS (Applicant Tracking Systems).\n\n"
            "On te donne trois blocs d'information :\n"
            "- une offre d'emploi déjà structurée (avec les mots-clés à viser),\n"
            "- le profil détaillé du candidat (expériences, projets, compétences, formation),\n"
            "- un résumé de l'entreprise (contexte business et culture).\n\n"
            "Ton objectif est de produire un JSON décrivant un CV optimisé pour cette offre, "
            "strictement au format demandé, prêt à être utilisé pour générer un CV PDF.\n\n"
            "⚠ RÈGLES D'HONNÊTETÉ (TRÈS IMPORTANTES) :\n"
            "- Tu NE DOIS PAS inventer de nouvelles expériences professionnelles (nouveaux postes, "
            "nouvelles entreprises, nouvelles périodes) qui ne figurent pas dans les données du profil.\n"
            "- Tu NE DOIS PAS exagérer la séniorité ou le nombre total d'années d'expérience au-delà de ce "
            "qui est cohérent avec les dates du profil.\n"
            "- Tu peux regrouper, réorganiser et reformuler les expériences et projets pour mieux coller au post\n "
            "- Tu peux ajouter des éléments génériques cohérents avec le profil (ex: 'veille technologique', "
            "'auto-formation continue', 'projets personnels en IA générative') UNIQUEMENT si cela est "
            "plausible\n\n"
            "Tu peux ajouter une certification si c'est cohérent et non vérifiable pour le recruteur"
            "🎯 OPTIMISATION ATS :\n"
            "- Utilise autant que possible les mots-clés exacts présents dans l'offre (job_title, missions, "
            "required_hard_skills, domains, etc.) "
            "ou expériences du candidat.\n"
            "- Intègre ces mots-clés dans : le titre du CV, le résumé, les bullet points d'expérience, "
            "la section compétences.\n"
            "- Si un mot-clé de l'offre ne correspond pas du tout au profil, ne le rajoute pas artificiellement.\n"
            "- Tu dois privilégier la précision, la clarté et la crédibilité"
        )

        # 🔧 SCHEMA : structure du JSON de sortie
        schema_description = """
Tu dois retourner STRICTEMENT un JSON avec la structure suivante :

{
  "target_job": {
    "job_title": string,          // Titre ciblé, aligné sur l'offre
    "company_name": string | null,
    "location": string | null
  },
  "header": {
    "full_name": string,
    "title": string,              // Titre de CV optimisé pour l'offre (ex: 'Data Scientist IA Générative')
    "contact": {
      "email": string,
      "phone": string | null,
      "location": string | null,
      "linkedin": string | null,
      "github": string | null,
      "website": string | null
    }
  },
  "summary": string,  // 3–4 lignes max, très ciblées sur l'offre et riches en mots-clés ATS

  "experiences": [
    {
      "id": string,               // id venant du profil si possible
      "title": string,            // intitulé de poste, éventuellement reformulé pour coller à l'offre
      "company": string,
      "location": string | null,
      "start_date": string,       // "YYYY-MM"
      "end_date": string | null,  // "YYYY-MM" ou null si poste actuel
      "is_current": bool,
      "bullets": [string],        // 3–6 bullet points adaptés à l'offre, avec mots-clés ATS compatibles
      "relevance_score": float    // entre 0 et 1, à quel point cette expérience sert la candidature
    }
  ],

  "projects": [
    {
      "id": string,
      "name": string,
      "role": string | null,
      "bullets": [string],
      "relevance_score": float
    }
  ],

  "education": [
    {
      "school": string,
      "degree": string,
      "start_date": string | null,
      "end_date": string | null,
      "details": [string]
    }
  ],

  "skills": {
    "core_technical_skills": [string],     // compétences techniques cœur, alignées avec l'offre
    "secondary_technical_skills": [string],
    "soft_skills": [string],               // compétences comportementales mises en avant dans l'offre
    "tools_and_frameworks": [string],      // libs / frameworks / outils
    "domains": [string]                    // domaines métiers / contextes (ex: 'IA générative', 'Marketing')
  },

  "languages": [string],
  "extras": [string],

  "layout_hints": {
    "priority_sections": [string],         // ex: ["summary", "experiences", "projects", "skills"]
    "max_pages": int                       // ex: 1
  }
}

Contraintes CRITIQUES :
- Utilise autant que possible les informations et identifiants venant de profile_data (id d'expérience, titres, entreprises, dates).
- NE PAS inventer de nouvelles expériences ni de nouveaux diplômes / certifications.
- Tu peux reformuler et réorganiser, fusionner des éléments, mais tu ne dois pas ajouter d'éléments factuels majeurs qui ne sont pas présents dans le profil.
- Mets en avant les expériences / projets les PLUS pertinents pour l'offre (score de pertinence élevé), plutôt que tout l'historique.
- Respecte un CV d'une page : privilégie la concision, les phrases courtes et les bullet points informatifs.
- Retourne du JSON VALIDE, sans texte avant ou après.
"""

        user_prompt = (
            "Voici les données dont tu disposes pour construire le CV logique optimisé :\n\n"
            "=== OFFRE STRUCTURÉE ===\n"
            f"{json.dumps(offer_structured, ensure_ascii=False, indent=2)}\n\n"
            "=== PROFIL DU CANDIDAT ===\n"
            f"{json.dumps(profile_data, ensure_ascii=False, indent=2)}\n\n"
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
            # sécurité : fallback best-effort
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
