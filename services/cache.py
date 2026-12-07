import json
import time
from pathlib import Path

from config import CACHE_DIR, CACHE_TTL_SECONDS


class JsonCache:
    def __init__(self, cache_dir=CACHE_DIR, ttl_seconds=CACHE_TTL_SECONDS):
        self.cache_dir = Path(cache_dir)
        self.ttl_seconds = ttl_seconds
        self.cache_dir.mkdir(exist_ok=True)

    def _path(self, key):
        safe_key = key.replace("/", "_").replace("?", "_").replace("&", "_").replace("=", "-")
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key):
        path = self._path(key)
        if not path.exists():
            return None
        age = time.time() - path.stat().st_mtime
        if age > self.ttl_seconds:
            return None
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)

    def set(self, key, value):
        path = self._path(key)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2)

    def delete(self, key):
        path = self._path(key)
        if path.exists():
            path.unlink()
