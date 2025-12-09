from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml


def load_profile(path: str | None = None) -> Dict[str, Any]:
    """
    Charge le profil candidat depuis un YAML.

    Structure recommandée de data/profile/profile.yaml :
    {
      "identity": {...},
      "experiences": [...],
      "projects": [...],
      "education": [...],
      "skills": {...},
      "languages": [...],
      "extras": [...]
    }
    """
    if path is None:
        project_root = Path(__file__).resolve().parents[2]
        path = project_root / "data" / "profile" / "profile.yaml"
    else:
        path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Profil introuvable : {path}")

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return data
