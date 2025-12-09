# agent/base_agent.py

from __future__ import annotations

from typing import Any, Dict, List, Optional

from openai import OpenAI

from agent.tool.config_loader import load_conf


class BaseAgent:
    """
    Classe de base pour tous les agents du projet.

    - Charge config/conf.yml
    - Initialise le client OpenAI
    - Expose _call_llm() pour envoyer des messages au modèle
    """

    def __init__(self) -> None:
        self._conf: Dict[str, Any] = load_conf()

        api_key = (
            self._conf.get("openai", {}).get("api_key")
            or None
        )
        if not api_key:
            raise ValueError(
                "Aucune clé API OpenAI trouvée dans config/conf.yml "
                "sous openai.api_key."
            )

        # Nouveau client v1
        self.client = OpenAI(api_key=api_key)

    def _call_llm(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.2,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Appelle le modèle OpenAI (SDK v1) et retourne le texte de la réponse.

        - messages : liste de dicts {role: "system"|"user"|"assistant", content: "..."}
        - model : nom du modèle (décidé par l'agent spécialisé)
        - temperature : créativité
        - response_format : ex: {"type": "json_object"} pour forcer du JSON
        """
        params: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if response_format is not None:
            params["response_format"] = response_format

        completion = self.client.chat.completions.create(**params)
        return completion.choices[0].message.content or ""
