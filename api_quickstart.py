#!/usr/bin/env python3
"""Minimal read-only client for the Formitra Power Demand Forecast API.

Pure Python 3.11+ standard library.

Set FORMITRA_API_KEY in your environment before running:
    export FORMITRA_API_KEY="fmt_..."
    python3 api_quickstart.py --market gb-demand-day-ahead
    python3 api_quickstart.py --market gb-demand-2-14d --surface scenarios

For free settled-history evaluation (no card, rolling 14-day window):
    https://formitra.com/evaluate
For live pre-cutoff API access per market:
    https://formitra.com/partner
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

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


def build_url(base_url: str, market: str, surface: str) -> str:
    base = base_url.rstrip("/")
    prefix = MARKET_ROUTES[market]
    if surface == "latest":
        return f"{base}{prefix}/latest"
    if surface == "vintages":
        return f"{base}{prefix}/vintages"
    if surface == "performance":
        return f"{base}{prefix}/performance.csv"
    if surface in ("drivers", "tso-alerts", "scenarios"):
        return f"{base}/v1/{market}/{surface}/latest"
    raise ValueError(f"Unsupported surface: {surface}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Query the Formitra Power Demand Forecast API.")
    parser.add_argument("--market", default="gb-demand-day-ahead", choices=sorted(MARKET_ROUTES))
    parser.add_argument(
        "--surface",
        default="latest",
        choices=("latest", "vintages", "performance", "drivers", "tso-alerts", "scenarios"),
    )
    parser.add_argument("--base-url", default=BASE_URL)
    args = parser.parse_args()

    api_key = os.environ.get("FORMITRA_API_KEY", "").strip()
    if not api_key:
        print(
            "FORMITRA_API_KEY is not set.\n"
            "- Evaluate settled history free (no card): https://formitra.com/evaluate\n"
            "- Partner per market for live API keys:    https://formitra.com/partner\n"
            "- Public track record (no key required):   python3 verify_track_record.py",
            file=sys.stderr,
        )
        return 2

    url = build_url(args.base_url, args.market, args.surface)
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "text/csv" if args.surface == "performance" else "application/json",
            "User-Agent": "formitra-examples/1.0 (+https://github.com/TrelisResearch/formitra-examples)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30.0) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP {exc.code} from {url}:\n{detail}", file=sys.stderr)
        return 1

    if args.surface == "performance":
        print(body, end="")
    else:
        parsed = json.loads(body)
        print(json.dumps(parsed, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
