from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen


DEFAULT_BASE_URL = "https://www.enrichanything.com"


@dataclass
class EnrichAnythingError(Exception):
    message: str
    status: int | None = None
    body: Any = None

    def __str__(self) -> str:
        return self.message


class EnrichAnythingClient:
    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 20.0) -> None:
        self.base_url = str(base_url).rstrip("/")
        self.timeout = timeout

    def get_market(self, slug: str) -> dict[str, Any]:
        return self._request("/api/public-market", slug)

    def get_report(self, slug: str) -> dict[str, Any]:
        return self._request("/api/public-report", slug)

    def _request(self, path: str, slug: str) -> dict[str, Any]:
        normalized_slug = _normalize_slug(slug)
        query = urlencode({"slug": normalized_slug})
        url = urljoin(f"{self.base_url}/", path.lstrip("/"))
        request = Request(
            f"{url}?{query}",
            headers={
                "Accept": "application/json",
                "User-Agent": "enrichanything-public-api/0.1.0",
            },
            method="GET",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = response.read().decode("utf-8")
                return json.loads(payload)
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise EnrichAnythingError(
                f"EnrichAnything request failed with status {exc.code}.",
                status=exc.code,
                body=_safe_json(body),
            ) from exc
        except URLError as exc:
            raise EnrichAnythingError(f"EnrichAnything request failed: {exc.reason}") from exc


def get_public_market(slug: str, *, base_url: str = DEFAULT_BASE_URL) -> dict[str, Any]:
    return EnrichAnythingClient(base_url=base_url).get_market(slug)


def get_public_report(slug: str, *, base_url: str = DEFAULT_BASE_URL) -> dict[str, Any]:
    return EnrichAnythingClient(base_url=base_url).get_report(slug)


def _normalize_slug(slug: str) -> str:
    if not isinstance(slug, str) or not slug.strip():
        raise TypeError("Expected slug to be a non-empty string.")

    return slug.strip()


def _safe_json(value: str) -> Any:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value
