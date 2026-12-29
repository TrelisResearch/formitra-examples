"""Read-only HTTP client for the Formitra Power Demand Forecast API."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from .verify import USER_AGENT

BASE_URL = "https://formitra.com"

MARKET_ROUTES = {
    "gb-demand-day-ahead": "/v1/gb/demand",
    "gb-demand-2-14d": "/v1/gb/demand-2-14d",
    "gb-residual-load-day-ahead": "/v1/gb/residual-load",
    "fr-demand-day-ahead": "/v1/fr/demand",
    "fr-residual-load-day-ahead": "/v1/fr/residual-load",
    "de-demand-day-ahead": "/v1/de/demand",
    "ie-demand-day-ahead": "/v1/ie/demand",
    "be-demand-day-ahead": "/v1/be/demand",
}


class FormitraClient:
    """Minimal zero-dependency client using a personal `fmt_` Bearer API key."""

    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL, timeout: float = 30.0) -> None:
        resolved = (api_key if api_key is not None else os.environ.get("FORMITRA_API_KEY", "")).strip()
        if not resolved:
            raise ValueError(
                "Missing Formitra API key. Set FORMITRA_API_KEY or pass api_key=... "
                "(evaluate free at https://formitra.com/evaluate or partner at https://formitra.com/partner)."
            )
        self.api_key = resolved
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def build_url(self, market: str, surface: str = "latest") -> str:
        if market not in MARKET_ROUTES:
            raise ValueError(f"Unsupported market '{market}'. Choose from: {', '.join(sorted(MARKET_ROUTES))}")
        prefix = MARKET_ROUTES[market]
        if surface in ("latest", "vintages"):
            return f"{self.base_url}{prefix}/{surface}"
        if surface == "performance":
            return f"{self.base_url}{prefix}/performance.csv"
        if surface in ("drivers", "tso-alerts", "scenarios"):
            return f"{self.base_url}/v1/{market}/{surface}/latest"
        raise ValueError(f"Unsupported surface '{surface}'")

    def fetch(self, market: str, surface: str = "latest") -> Any:
        url = self.build_url(market, surface)
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "text/csv" if surface == "performance" else "application/json",
                "User-Agent": USER_AGENT,
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = resp.read().decode("utf-8")
        return body if surface == "performance" else json.loads(body)
