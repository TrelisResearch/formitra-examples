"""Zero-dependency verifier and read-only API client for Formitra (https://formitra.com)."""

from .client import BASE_URL, MARKET_ROUTES, FormitraClient
from .verify import TRACK_RECORD_CSV_URL, audit_rows, fetch_csv_rows

__version__ = "0.1.0"
__all__ = [
    "BASE_URL",
    "MARKET_ROUTES",
    "TRACK_RECORD_CSV_URL",
    "FormitraClient",
    "audit_rows",
    "fetch_csv_rows",
    "__version__",
]
