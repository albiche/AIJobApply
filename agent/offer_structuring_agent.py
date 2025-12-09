# agent/offer_structuring_agent.py

from __future__ import annotations

import json
from typing import Any, Dict, Optional, List

from agent.base_agent import BaseAgent


class OfferStructuringAgent(BaseAgent):
    """
    Agent spécialisé pour structurer une offre d'emploi.

    - Récupère ses paramètres (modèle, température) dans config/conf.yml
      sous agents.offer_structuring
    - Prend un texte brut d'offre et renvoie un dict structuré
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> None:
        super().__init__()

        agent_conf = self._conf.get("agents", {}).get("offer_structuring", {})

        # Le modèle et la temperature sont spécifiques à cet agent
        self.model: str = model or agent_conf.get("model", "gpt-4o-mini")
        self.temperature: float = (
            temperature
            if temperature is not None
            else agent_conf.get("temperature", 0.1)
        )

    def structure_offer(
        self,
        offer_text: str,
        url: Optional[str] = None,
        raw_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Prend le texte brut d'une offre et retourne un dictionnaire structuré.

        :param offer_text: texte complet/brut de l'offre
        :param url: URL de l'offre (optionnel, pour contexte)
        :param raw_title: titre brut de la page (optionnel)
        """
        system_prompt = (
            "Tu es un assistant spécialisé en extraction et structuration "
            "d'offres d'emploi à partir de texte brut. "
            "Ton objectif est de produire une structure JSON concise et exploitable, "
            "en ne gardant que l'essentiel pour analyser un poste et y postuler."
        )

        schema_description = """
Tu dois retourner STRICTEMENT un objet JSON avec exactement les clés suivantes :

{
  "job_title": string,               // Titre du poste (reformulé proprement si besoin)
  "company_name": string | null,
  "location": string | null,
  "contract_type": string | null,    // ex: CDI, CDD, Stage, Alternance, Freelance
  "remote_policy": string | null,    // ex: "Télétravail partiel", "100% remote", "Sur site"

  "short_summary": string,           // Résumé 2–3 phrases de l'offre

  "missions": [string],              // Liste des missions principales
  "required_hard_skills": [string],  // Compétences techniques indispensables
  "required_soft_skills": [string],  // Compétences comportementales clés
  "nice_to_have": [string],          // Compétences / points appréciés mais non obligatoires

  "profile_description": string,     // Description synthétique du profil recherché (5–8 lignes max)
  "salary_info": string | null,      // Info de rémunération si présente
  "experience_level": string | null, // ex: Junior, Intermédiaire, Senior, Tous niveaux

  "languages": [string],             // Langues mentionnées, ex: "Anglais B2"
  "benefits": [string],              // Avantages

  "source_url": string | null,
  "raw_title": string | null
}

Contraintes :
- Retourne du JSON VALIDE, sans texte autour, sans commentaires.
- Si une info n'est pas présente, mets null (pour les strings) ou [] (pour les listes).
"""

        context_lines: List[str] = []
        if url:
            context_lines.append(f"URL de l'offre : {url}")
        if raw_title:
            context_lines.append(f"Titre brut de la page : {raw_title}")
        context_header = "\n".join(context_lines)

        user_prompt = f"""
Voici le texte brut d'une offre d'emploi. Utilise-le pour remplir le JSON demandé.

{context_header}

--- TEXTE DE L'OFFRE ---
{offer_text}
--- FIN TEXTE DE L'OFFRE ---

{schema_description}

Rappelle-toi : ta réponse doit être STRICTEMENT un JSON valide, sans texte avant ou après.
"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        raw_response = self._call_llm(
            messages=messages,
            model=self.model,
            temperature=self.temperature,
            # si tu utilises un modèle récent, tu peux activer ça :
            # response_format={"type": "json_object"},
        )

        # Parsing JSON avec fallback best-effort
        try:
            structured = json.loads(raw_response)
        except json.JSONDecodeError:
            structured = self._try_extract_json_best_effort(raw_response)

        return structured

    @staticmethod
    def _try_extract_json_best_effort(raw_text: str) -> Dict[str, Any]:
        """
        Best effort pour extraire un JSON s'il y a du texte autour.
        """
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
