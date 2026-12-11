# scripts/gas/fetch_prices.py
"""
Fetch prices for Natural Gas (Henry Hub).
Priority:
 - EIA (if EIA_API_KEY set)
 - AlphaVantage (if ALPHA_VANTAGE_API_KEY set) [may require custom mapping]
 - NASDAQ Data Link (if NASDAQ_DATA_LINK_API_KEY set) - placeholder
 - No synthetic fallback: fail explicitly when no provider returns valid data
"""

import os
import math
import time
import requests
from datetime import datetime, timezone
from typing import Dict

EIA_KEY = os.environ.get("EIA_API_KEY", "").strip()
ALPHA_KEY = os.environ.get("ALPHA_VANTAGE_API_KEY", "").strip()
NASDAQ_KEY = os.environ.get("NASDAQ_DATA_LINK_API_KEY", "").strip()
FRED_KEY = os.environ.get("FRED_API_KEY", "").strip()

def parse_eia_v2_response(data: Dict, now=None) -> Dict[str, float]:
    """Parse and validate the latest Henry Hub daily spot observation from EIA API v2."""
    response = data.get("response", {}) if isinstance(data, dict) else {}
    rows = response.get("data", []) if isinstance(response, dict) else []
    if not rows:
        raise RuntimeError("EIA returned no usable Henry Hub observations")

    # Sort explicitly: do not assume the provider's default row order.
    rows = sorted(rows, key=lambda row: str(row.get("period", "")), reverse=True)
    latest = rows[0]
    period = str(latest.get("period", ""))
    value_raw = latest.get("value")
    if not period or value_raw in (None, ""):
        raise RuntimeError("EIA observation is missing period or value")

    observed = datetime.strptime(period, "%Y-%m-%d").date()
    today = (now or datetime.now(timezone.utc)).date()
    age_days = (today - observed).days
    if age_days < 0 or age_days > 7:
        raise RuntimeError(f"EIA Henry Hub observation is stale: {observed} ({age_days} days old)")

    value = float(value_raw)
    if not math.isfinite(value) or value <= 0:
        raise RuntimeError("EIA returned a non-positive or non-finite Henry Hub price")

    return {
        "henry_hub_spot": round(value, 3),
        "front_month": round(value, 3),
        "unit": "USD/MMBtu",
        "observed_at": observed.isoformat(),
    }


def fetch_from_eia() -> Dict[str, float]:
    """Fetch daily Henry Hub spot price using the current EIA API v2 route."""
    if not EIA_KEY:
        raise RuntimeError("EIA_API_KEY not set")

    configured_series = os.getenv("EIA_SERIES_ID", "RNGWHHD").strip()
    # Accept the former v1 identifier for compatibility, but query the v2 facet.
    if configured_series == "NG.RNGWHHD.D":
        configured_series = "RNGWHHD"
    if configured_series != "RNGWHHD":
        raise RuntimeError(
            f"Unsupported EIA_SERIES_ID={configured_series!r}; expected Henry Hub series RNGWHHD"
        )

    url = "https://api.eia.gov/v2/natural-gas/pri/fut/data/"
    params = {
        "api_key": EIA_KEY,
        "frequency": "daily",
        "data[0]": "value",
        "facets[series][]": "RNGWHHD",
        "sort[0][column]": "period",
        "sort[0][direction]": "desc",
        "length": 5,
    }
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return parse_eia_v2_response(response.json())

def fetch_from_alpha() -> Dict[str, float]:
    """
    AlphaVantage placeholder - free tier might not provide commodities.
    Keep as optional fallback if you have a data mapping.
    """
    if not ALPHA_KEY:
        raise RuntimeError("ALPHA_VANTAGE_API_KEY not set")
    # Example: there is no guaranteed 'WTI' style function for NG; this is illustrative.
    # You should replace 'NG_COMMODITY_SYMBOL' with a valid symbol from your provider.
    symbol = os.getenv("ALPHA_NG_SYMBOL", "NG=F")
    url = "https://www.alphavantage.co/query"
    params = {"function": "TIME_SERIES_DAILY_ADJUSTED", "symbol": symbol, "apikey": ALPHA_KEY, "outputsize": "compact"}
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    j = r.json()
    ts = j.get("Time Series (Daily)", {})
    if not ts:
        raise RuntimeError("AlphaVantage returned no time series for symbol")
    observed_key = next(iter(ts))
    latest = ts[observed_key]
    observed = datetime.strptime(observed_key, "%Y-%m-%d").date()
    age_days = (datetime.now(timezone.utc).date() - observed).days
    if age_days < 0 or age_days > 7:
        raise RuntimeError(f"Alpha Vantage Henry Hub observation is stale: {observed} ({age_days} days old)")
    close = float(latest.get("4. close", 0.0))
    if close <= 0:
        raise RuntimeError("Alpha Vantage returned a non-positive Henry Hub price")
    return {"henry_hub_spot": round(close, 3), "front_month": round(close, 3), "unit": "USD/MMBtu", "observed_at": observed.isoformat()}

def fetch_from_nasdaq() -> Dict[str, float]:
    """
    Placeholder for Nasdaq Data Link (formerly Quandl / Nasdaq Data Link).
    Implement dataset path if you have access.
    """
    if not NASDAQ_KEY:
        raise RuntimeError("NASDAQ_DATA_LINK_API_KEY not set")
    # Implement according to your dataset; here we raise to force fallback
    raise RuntimeError("NASDAQ dataset not configured in fetch_from_nasdaq")

def fetch_prices() -> Dict[str, float]:
    """
    Return validated provider data or fail explicitly; synthetic prices are forbidden.
    """
    # Try EIA
    try:
        if EIA_KEY:
            return fetch_from_eia()
    except Exception as e:
        print("EIA fetch failed:", e)

    # Try Alpha
    try:
        if ALPHA_KEY:
            return fetch_from_alpha()
    except Exception as e:
        print("Alpha fetch failed:", e)

    # Try Nasdaq Data Link
    try:
        if NASDAQ_KEY:
            return fetch_from_nasdaq()
    except Exception as e:
        print("Nasdaq fetch failed:", e)

    # Try FRED for related series (optional)
    try:
        if FRED_KEY:
            # Example: you can fetch natural gas series from FRED if you have mapping
            # Placeholder: not implemented; user can extend.
            pass
    except Exception as e:
        print("FRED fetch failed:", e)

    raise RuntimeError("Natural Gas price unavailable: no provider returned valid real data; report blocked to prevent synthetic or stale prices.")

