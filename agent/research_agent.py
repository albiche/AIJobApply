# agent/research_agent.py

from __future__ import annotations

from typing import Any, Dict, Optional, List

from agent.base_agent import BaseAgent


class ResearchAgent(BaseAgent):
    """
    Agent chargé de faire une 'recherche' sur l'entreprise.

    Pour l'instant, il s'appuie sur les connaissances du modèle (pas de vrai web scraping),
    mais on pourra plus tard plugger un moteur externe (SerpAPI, etc.).
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> None:
        super().__init__()

        agent_conf = self._conf.get("agents", {}).get("research", {})

        self.model: str = model or agent_conf.get("model", "gpt-4o-mini")
        self.temperature: float = (
            temperature
            if temperature is not None
            else agent_conf.get("temperature", 0.2)
        )

    def research_company(
        self,
        company_name: str,
        job_title: Optional[str] = None,
        url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retourne une vue synthétique de l'entreprise pour contextualiser le CV.
        """
        system_prompt = (
            "Tu es un assistant spécialisé en recherche d'information sur les entreprises. "
            "Ton but est de fournir un résumé exploitable pour adapter un CV à une entreprise."
        )

        user_prompt_lines: List[str] = [
            f"Entreprise : {company_name}",
        ]
        if job_title:
            user_prompt_lines.append(f"Poste ciblé : {job_title}")
        if url:
            user_prompt_lines.append(f"URL de l'offre (contexte) : {url}")

        user_prompt_lines.append(
            """
Retourne STRICTEMENT un JSON avec les clés suivantes :

{
  "company_summary": string,        // Présentation générale de l'entreprise
  "business_domains": [string],     // Domaines d'activité principaux
  "products_or_services": [string], // Produits / services phares
  "company_values": [string],       // Valeurs / culture
  "key_points_for_cv": [string]     // Points à mettre en avant dans le CV pour cette entreprise
}

Si tu n'es pas sûr d'une info, reste général au lieu d'inventer des détails.
"""
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "\n".join(user_prompt_lines)},
        ]

        raw = self._call_llm(
            messages=messages,
            model=self.model,
            temperature=self.temperature,
            response_format={"type": "json_object"},
        )

        import json

        try:
            return json.loads(raw)
        except Exception:
            return {}
