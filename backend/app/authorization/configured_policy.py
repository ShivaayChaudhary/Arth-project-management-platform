import json
from functools import lru_cache
from os import getenv
from pathlib import Path


@lru_cache(maxsize=1)
def denied_actions() -> frozenset[str]:
    path = getenv("PBAC_POLICY_FILE")
    if not path:
        return frozenset()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    actions = data.get("denied_actions") if isinstance(data, dict) else None
    if not isinstance(actions, list) or any(not isinstance(action, str) for action in actions):
        raise ValueError("PBAC_POLICY_FILE must contain a denied_actions array of action names.")
    return frozenset(actions)
