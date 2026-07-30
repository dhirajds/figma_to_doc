from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import requests

API_BASE = "https://api.figma.com/v1"

@dataclass(frozen=True)
class Version:
    id: str
    label: str
    description: str
    created_at: str
    user: str

class FigmaClient:
    def __init__(self, token: str, cache_dir: Path | None = None) -> None:
        self._headers = {"X-Figma-Token": token}
        self._cache_dir = cache_dir

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{API_BASE}{path}"
        print("url", url)
        for attempt in range(3):
            resp = requests.get(url, headers=self._headers, params=params, timeout=30)
            print("response", resp)
            if resp.status_code == 429:
                backoff = int(resp.headers.get("Retry-After", 2 ** attempt))
                time.sleep(backoff)
                continue
            resp.raise_for_status()
            return resp.json()
        raise RuntimeError(f"Figma API request failed after retries: {url}")

    def list_versions(self, file_key: str) -> list[Version]:
        data = self._get(f"/files/{file_key}/versions")
        versions: list[Version] = []
        for v in data.get("versions", []):
            versions.append(
                Version(
                    id=str(v["id"]),
                    label=str(v.get("label", "") or "Untitled"),
                    description=str(v.get("description", "")),
                    created_at=str(v.get("created_at", "")),
                    user=str(v.get("user", {}).get("handle", "Unknown")),
                )
            )
        return versions

    def get_file_tree(
        self, file_key: str, version_id: str | None = None, use_cache: bool = False
    ) -> dict[str, Any]:
        tag = version_id or "latest"
        print(tag)
        print("file_key", file_key)
        cache_file = Path(self._cache_dir) / f"{file_key}_{tag}.json" if self._cache_dir else None
        print(cache_file)
        if use_cache and cache_file and cache_file.exists():
            return json.loads(cache_file.read_text(encoding="utf-8"))
        

        params = {"version": version_id} if version_id else None
        print("trying to get data")
        data = self._get(f"/files/{file_key}", params=params)
        print(data)

        if cache_file:
            cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print("not yet here")
        return data