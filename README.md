# Formitra Examples

Reproducible, zero-dependency Python verification scripts and API examples for [Formitra](https://formitra.com), a European electricity demand and residual load forecasting service for short-term power trading desks, BESS optimizers, and flexibility dispatch teams.

Every Formitra customer forecast is published before gate closure, sealed with a SHA-256 hash, and scored publicly on identical matched half-hours against official TSO benchmarks (NESO, RTE, SMARD/Bundesnetzagentur, SEMO, Elia).

## Public links and machine-readable metadata

- **Public track record:** https://formitra.com/track-record
- **Public track record CSV (all live markets, no auth):** https://formitra.com/track-record.csv
- **Methodology (cutoffs, alignment, scoring):** https://formitra.com/methodology
- **API reference:** https://formitra.com/docs
- **OpenAPI schema:** https://formitra.com/openapi.json
- **APIs.json discovery catalog:** https://formitra.com/apis.json
- **LLM documentation index:** https://formitra.com/llms.txt
- **Free settled-history evaluation (work email, rolling 14-day window, no card):** https://formitra.com/evaluate
- **Direct per-market partnerships (live pre-cutoff API, Console, CSV digest):** https://formitra.com/partner (`support@formitra.com`)
- **PyPI package (`pip install formitra`):** https://pypi.org/project/formitra/
- **Service status:** https://status.formitra.com

## Live European markets covered

| Market ID | Product | TSO Benchmark | Benchmark Timing |
| :--- | :--- | :--- | :--- |
| `gb-demand-day-ahead` | GB day-ahead national demand | NESO morning NDF / 2-14d | Same-time pre-cutoff |
| `gb-demand-2-14d` | GB 2-14 day national demand (51-member scenarios) | NESO 2-14 day | Same-time pre-cutoff |
| `gb-residual-load-day-ahead` | GB day-ahead residual load (demand minus wind) | NESO ND minus WINDFOR | Same-time pre-cutoff |
| `fr-demand-day-ahead` | France day-ahead national demand | RTE J-1 | Same-time pre-cutoff |
| `fr-residual-load-day-ahead` | France day-ahead residual load | RTE J-1 minus Wind/Solar | Post-cutoff TSO exception |
| `de-demand-day-ahead` | Germany day-ahead national demand | SMARD 411 (~09:01 UTC) | Post-cutoff TSO exception (harder than same-time; never an input) |
| `ie-demand-day-ahead` | Ireland (SEM) day-ahead system demand | SEMO BM-010 | Same-time pre-cutoff |
| `be-demand-day-ahead` | Belgium day-ahead national demand | Elia DA Load | Same-time pre-cutoff |

## 1. Independently verify the public track record (no API key)

Requires Python 3.11+ (standard library only). Run directly or install as the `formitra` CLI/library:

```bash
# Install from PyPI (zero dependencies)
pip install formitra
formitra verify

# Or run directly from this repo without installing
python3 verify_track_record.py
```

Filter to a single market or emit machine-readable JSON:

```bash
formitra verify --market gb-demand-day-ahead
formitra verify --json
```

`verify_track_record.py` downloads `https://formitra.com/track-record.csv` and verifies on every row:

1. Valid 64-character SHA-256 `forecastSHA256` digests.
2. `witnessedPublishedAtUtc <= scheduledIssueUtc` for every row marked `onTime=true`.
3. `benchmarkReceivedAtUtc <= inputCutoffUtc` for every `same-time pre-cutoff` row (while clearly labeling post-cutoff TSO exceptions).
4. Exact arithmetic consistency (`deltaMaeMW == formitraMaeMW - benchmarkMaeMW`).
5. Per-market MAE, delta vs TSO, win rate, on-time rate, and 80%/90% interval coverage.

## 2. Query live forecasts via API (partner API key)

Live pre-cutoff forecasts, 80%/90% intervals, daily drivers, TSO model-change alerts, and 51-member 2-14d coherent block scenarios use a personal `fmt_` Bearer token:

```bash
export FORMITRA_API_KEY="fmt_your_key_here"

# Latest GB day-ahead demand forecast (JSON)
python3 api_quickstart.py --market gb-demand-day-ahead --surface latest

# Latest GB 2-14 day 51-member scenarios (JSON)
python3 api_quickstart.py --market gb-demand-2-14d --surface scenarios

# Settled performance CSV for France day-ahead demand
python3 api_quickstart.py --market fr-demand-day-ahead --surface performance

# Daily drivers or TSO model-change alerts
python3 api_quickstart.py --market gb-demand-day-ahead --surface drivers
python3 api_quickstart.py --market gb-demand-day-ahead --surface tso-alerts
```

## License

MIT. See [LICENSE](LICENSE). Forecast outputs themselves are governed by [Formitra Terms & Conditions](https://formitra.com/terms).
