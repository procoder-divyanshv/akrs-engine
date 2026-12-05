import hashlib
import json
import os
from pathlib import Path
from typing import Any

CACHE_DIR = Path("data/cache")


def is_cache_enabled() -> bool:
    return os.getenv("USE_CACHE", "true").lower() == "true"


def _cache_path(namespace: str, key: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{namespace}:{key}".encode("utf-8")).hexdigest()[:16]
    return CACHE_DIR / f"{namespace}_{digest}.json"


def get_cached(namespace: str, key: str) -> Any | None:
    if not is_cache_enabled():
        return None
    path = _cache_path(namespace, key)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def set_cached(namespace: str, key: str, data: Any) -> None:
    if not is_cache_enabled():
        return
    path = _cache_path(namespace, key)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")