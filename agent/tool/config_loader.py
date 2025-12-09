# agent/tool/config_loader.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml


def load_conf() -> Dict[str, Any]:
    """
    Charge le fichier config/conf.yml, en partant de ce fichier.

    Structure attendue :
    openai:
      api_key: "..."
    agents:
      offer_structuring:
        model: "..."
        temperature: 0.1
    """
    # agent/tool/config_loader.py -> parents[2] = racine du projet
    project_root = Path(__file__).resolve().parents[2]
    conf_path = project_root / "config" / "conf.yml"

    if not conf_path.exists():
        raise FileNotFoundError(
            f"Fichier de configuration introuvable : {conf_path}. "
            f"Crée un fichier config/conf.yml."
        )

    with conf_path.open("r", encoding="utf-8") as f:
        conf = yaml.safe_load(f) or {}

    return conf
