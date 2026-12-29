"""CLI entrypoint for `formitra` (`formitra verify` and `formitra fetch`)."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.error

from .client import BASE_URL, MARKET_ROUTES, FormitraClient
from .verify import TRACK_RECORD_CSV_URL, audit_rows, fetch_csv_rows, format_table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="formitra", description="Formitra public track-record verifier and API CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify", help="Download and audit https://formitra.com/track-record.csv (no API key).")
    p_verify.add_argument("--url", default=TRACK_RECORD_CSV_URL)
    p_verify.add_argument("--csv", dest="csv_path", help="Audit a local track-record.csv file instead of fetching live")
    p_verify.add_argument("--market", help="Filter to a single marketId (e.g. gb-demand-day-ahead)")
    p_verify.add_argument("--json", action="store_true", help="Emit JSON summary")

    p_fetch = sub.add_parser("fetch", help="Fetch authenticated forecast JSON or performance CSV (requires FORMITRA_API_KEY).")
    p_fetch.add_argument("--market", default="gb-demand-day-ahead", choices=sorted(MARKET_ROUTES))
    p_fetch.add_argument(
        "--surface",
        default="latest",
        choices=("latest", "vintages", "performance", "drivers", "tso-alerts", "scenarios"),
    )
    p_fetch.add_argument("--base-url", default=BASE_URL)

    args = parser.parse_args(argv)

    if args.command == "verify":
        if args.csv_path:
            with open(args.csv_path, encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            if args.market:
                rows = [r for r in rows if r.get("marketId") == args.market]
            source = args.csv_path
        else:
            rows = fetch_csv_rows(args.url, market=args.market)
            source = args.url
        if not rows:
            print("No rows found in track record CSV.", file=sys.stderr)
            return 1
        report = audit_rows(rows, source=source)
        print(json.dumps(report, indent=2) if args.json else format_table(report))
        return 1 if report["integrityIssues"] else 0

    try:
        client = FormitraClient(base_url=args.base_url)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    try:
        data = client.fetch(args.market, args.surface)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP {exc.code}: {detail}", file=sys.stderr)
        return 1
    print(data, end="") if isinstance(data, str) else print(json.dumps(data, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
