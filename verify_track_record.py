#!/usr/bin/env python3
"""Independently verify Formitra's public pre-cutoff track record CSV.

Pure Python 3.11+ standard library. No API key required.

Usage:
    python3 verify_track_record.py
    python3 verify_track_record.py --market gb-demand-day-ahead
    python3 verify_track_record.py --json
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime
from typing import Any

TRACK_RECORD_CSV_URL = "https://formitra.com/track-record.csv"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _parse_iso(ts: str) -> datetime | None:
    raw = (ts or "").strip()
    if not raw:
        return None
    return datetime.fromisoformat(raw.replace("Z", "+00:00"))


def _parse_float(value: str) -> float | None:
    raw = (value or "").strip()
    if not raw:
        return None
    return float(raw)


def fetch_csv_rows(url: str, market: str | None = None, timeout: float = 30.0) -> list[dict[str, str]]:
    target = url
    if market:
        sep = "&" if "?" in url else "?"
        target = f"{url}{sep}{urllib.parse.urlencode({'market': market})}"
    req = urllib.request.Request(
        target,
        headers={"User-Agent": "formitra-examples/1.0 (+https://github.com/TrelisResearch/formitra-examples)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(body)))


def audit_rows(rows: list[dict[str, str]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["marketId"]].append(row)

    issues: list[str] = []
    markets: list[dict[str, Any]] = []

    for market_id, mrows in grouped.items():
        mrows_sorted = sorted(mrows, key=lambda r: r.get("issueDate", ""))
        label = mrows_sorted[-1].get("marketLabel", market_id)
        timing_set = sorted({r.get("benchmarkTiming", "").strip() for r in mrows_sorted if r.get("benchmarkTiming")})
        bench_set = sorted({r.get("benchmarkName", "").strip() for r in mrows_sorted if r.get("benchmarkName")})

        n_days = len(mrows_sorted)
        on_time_count = 0
        wins = 0
        fmt_maes: list[float] = []
        bench_maes: list[float] = []
        deltas: list[float] = []
        cov80s: list[float] = []
        cov90s: list[float] = []

        for r in mrows_sorted:
            issue_date = r.get("issueDate", "?")
            sha = (r.get("forecastSHA256") or "").strip()
            if sha and not SHA256_RE.match(sha):
                issues.append(f"{market_id} {issue_date}: invalid forecastSHA256 '{sha}'")

            sched = _parse_iso(r.get("scheduledIssueUtc", ""))
            cutoff = _parse_iso(r.get("inputCutoffUtc", ""))
            pub = _parse_iso(r.get("witnessedPublishedAtUtc", ""))
            bench_rx = _parse_iso(r.get("benchmarkReceivedAtUtc", ""))
            on_time = (r.get("onTime") or "").strip().lower() == "true"
            timing = (r.get("benchmarkTiming") or "").strip().lower()

            if on_time:
                on_time_count += 1
                if sched and pub and pub > sched:
                    issues.append(
                        f"{market_id} {issue_date}: marked onTime=true but witnessedPublishedAtUtc ({pub.isoformat()}) > scheduledIssueUtc ({sched.isoformat()})"
                    )

            if timing == "same-time pre-cutoff" and cutoff and bench_rx and bench_rx > cutoff:
                issues.append(
                    f"{market_id} {issue_date}: same-time pre-cutoff benchmark received at {bench_rx.isoformat()} after inputCutoffUtc {cutoff.isoformat()}"
                )

            f_mae = _parse_float(r.get("formitraMaeMW", ""))
            b_mae = _parse_float(r.get("benchmarkMaeMW", ""))
            d_mae = _parse_float(r.get("deltaMaeMW", ""))
            if f_mae is not None and b_mae is not None and d_mae is not None:
                expected_delta = f_mae - b_mae
                if abs(expected_delta - d_mae) > 0.05:
                    issues.append(
                        f"{market_id} {issue_date}: deltaMaeMW {d_mae:.2f} != formitraMaeMW - benchmarkMaeMW ({expected_delta:.2f})"
                    )
                fmt_maes.append(f_mae)
                bench_maes.append(b_mae)
                deltas.append(d_mae)
                if d_mae < 0:
                    wins += 1

            c80 = _parse_float(r.get("coverage80", ""))
            c90 = _parse_float(r.get("coverage90", ""))
            if c80 is not None:
                cov80s.append(c80)
            if c90 is not None:
                cov90s.append(c90)

        scored = len(deltas)
        avg_fmt = sum(fmt_maes) / scored if scored else None
        avg_bench = sum(bench_maes) / scored if scored else None
        avg_delta = sum(deltas) / scored if scored else None
        pct_change = (100.0 * avg_delta / avg_bench) if (avg_delta is not None and avg_bench) else None

        markets.append(
            {
                "marketId": market_id,
                "marketLabel": label,
                "firstIssueDate": mrows_sorted[0].get("issueDate"),
                "latestIssueDate": mrows_sorted[-1].get("issueDate"),
                "days": n_days,
                "scoredDays": scored,
                "onTimePct": round(100.0 * on_time_count / n_days, 1) if n_days else None,
                "wins": wins,
                "winRatePct": round(100.0 * wins / scored, 1) if scored else None,
                "meanFormitraMaeMW": round(avg_fmt, 1) if avg_fmt is not None else None,
                "meanBenchmarkMaeMW": round(avg_bench, 1) if avg_bench is not None else None,
                "meanDeltaMaeMW": round(avg_delta, 1) if avg_delta is not None else None,
                "meanDeltaMaePct": round(pct_change, 1) if pct_change is not None else None,
                "meanCoverage80Pct": round(100.0 * sum(cov80s) / len(cov80s), 1) if cov80s else None,
                "meanCoverage90Pct": round(100.0 * sum(cov90s) / len(cov90s), 1) if cov90s else None,
                "benchmarks": bench_set,
                "benchmarkTiming": timing_set,
            }
        )

    return {
        "source": TRACK_RECORD_CSV_URL,
        "totalRows": len(rows),
        "marketCount": len(markets),
        "integrityIssues": issues,
        "markets": markets,
    }


def _fmt_num(val: float | None, suffix: str = "", signed: bool = False) -> str:
    if val is None:
        return "-"
    if signed:
        return f"{val:+.1f}{suffix}"
    return f"{val:.1f}{suffix}"


def print_table(report: dict[str, Any]) -> None:
    print(f"Source: {report['source']}")
    print(f"Rows audited: {report['totalRows']} across {report['marketCount']} live markets\n")

    header = (
        f"{'Market':<28} {'Days':>4} {'OnTime':>7} {'Formitra':>9} "
        f"{'TSO':>9} {'Delta MW':>9} {'Delta %':>8} {'Wins':>7} {'Cov90':>6}  {'Benchmark timing'}"
    )
    print(header)
    print("-" * len(header))
    for m in report["markets"]:
        wins_str = f"{m['wins']}/{m['scoredDays']}" if m["scoredDays"] else "-"
        timing = "; ".join(m["benchmarkTiming"])
        print(
            f"{m['marketId']:<28} "
            f"{m['days']:>4} "
            f"{_fmt_num(m['onTimePct'], '%'):>7} "
            f"{_fmt_num(m['meanFormitraMaeMW']):>9} "
            f"{_fmt_num(m['meanBenchmarkMaeMW']):>9} "
            f"{_fmt_num(m['meanDeltaMaeMW'], signed=True):>9} "
            f"{_fmt_num(m['meanDeltaMaePct'], '%', signed=True):>8} "
            f"{wins_str:>7} "
            f"{_fmt_num(m['meanCoverage90Pct'], '%'):>6}  "
            f"{timing}"
        )

    issues = report["integrityIssues"]
    print()
    if issues:
        print(f"INTEGRITY ISSUES FOUND ({len(issues)}):")
        for item in issues:
            print(f"  - {item}")
    else:
        print("Integrity checks PASSED: 0 SHA-256, on-time, arithmetic, or pre-cutoff violations.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Formitra's public pre-cutoff track record CSV.")
    parser.add_argument("--url", default=TRACK_RECORD_CSV_URL, help="Track record CSV URL")
    parser.add_argument("--csv", dest="csv_path", help="Read a local track-record.csv file instead of fetching live")
    parser.add_argument("--market", help="Filter to a single marketId (e.g. gb-demand-day-ahead)")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary instead of a text table")
    args = parser.parse_args()

    if args.csv_path:
        with open(args.csv_path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        if args.market:
            rows = [r for r in rows if r.get("marketId") == args.market]
    else:
        rows = fetch_csv_rows(args.url, market=args.market)

    if not rows:
        print("No rows found in track record CSV.", file=sys.stderr)
        return 1

    report = audit_rows(rows)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_table(report)

    return 1 if report["integrityIssues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
