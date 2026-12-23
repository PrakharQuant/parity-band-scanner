"""Data fetching: yfinance primary, CSV fallback for offline reproducibility."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf


REQUIRED_COLUMNS = [
    "strike",
    "expiry",
    "call_bid",
    "call_ask",
    "put_bid",
    "put_ask",
    "spot",
    "risk_free_rate",
    "dividend_yield",
    "volume",
    "open_interest",
]


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure required columns exist; flag illiquid rows (do not drop)."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = df.copy()
    # Flag illiquid
    df["illiquid_flag"] = (
        (df["call_bid"].fillna(0) <= 0)
        | (df["put_bid"].fillna(0) <= 0)
        | df["call_bid"].isna()
        | df["put_bid"].isna()
    )
    # Sort for determinism
    df = df.sort_values(["expiry", "strike"]).reset_index(drop=True)
    return df


def fetch_chain_offline(sample_dir: str | Path | None = None) -> pd.DataFrame:
    """Load the committed sample CSV."""
    if sample_dir is None:
        # Relative to this file's package
        here = Path(__file__).resolve().parent.parent.parent
        sample_dir = here / "data" / "sample"
    path = Path(sample_dir) / "SPY_chain_sample.csv"
    if not path.exists():
        raise FileNotFoundError(f"Sample CSV not found: {path}")
    df = pd.read_csv(path)
    return _normalize(df)


def fetch_chain(
    ticker: str = "SPY",
    expiry: str | None = None,
    offline: bool = False,
    sample_dir: str | Path | None = None,
) -> pd.DataFrame:
    """Fetch an options chain.

    Parameters
    ----------
    ticker : str
    expiry : str, optional
        Specific expiry YYYY-MM-DD; if None, nearest.
    offline : bool
        If True, load sample CSV only.
    sample_dir : path, optional

    Returns
    -------
    DataFrame with normalized columns.
    """
    if offline or os.environ.get("PARITY_OFFLINE") == "1":
        return fetch_chain_offline(sample_dir)

    try:
        yf_ticker = yf.Ticker(ticker)
        expiries = yf_ticker.options
        if not expiries:
            raise RuntimeError(f"No options for {ticker}")
        exp = expiry if expiry and expiry in expiries else expiries[0]
        chain = yf_ticker.option_chain(exp)
        spot = float(yf_ticker.info.get("regularMarketPrice", np.nan))
        if not np.isfinite(spot):
            spot = float(yf_ticker.fast_info.last_price)

        calls = chain.calls[["strike", "bid", "ask", "volume", "openInterest"]].copy()
        puts = chain.puts[["strike", "bid", "ask", "volume", "openInterest"]].copy()
        calls.columns = ["strike", "call_bid", "call_ask", "call_vol", "call_oi"]
        puts.columns = ["strike", "put_bid", "put_ask", "put_vol", "put_oi"]
        merged = pd.merge(calls, puts, on="strike", how="inner")
        merged["expiry"] = exp
        merged["spot"] = spot
        merged["risk_free_rate"] = 0.045  # configurable later
        merged["dividend_yield"] = 0.012
        merged["volume"] = (
            merged["call_vol"].fillna(0) + merged["put_vol"].fillna(0)
        ) / 2.0
        merged["open_interest"] = (
            merged["call_oi"].fillna(0) + merged["put_oi"].fillna(0)
        ) / 2.0
        # Keep only columns we need + extras
        keep = REQUIRED_COLUMNS
        df = merged[keep].copy()
        return _normalize(df)
    except Exception as e:
        # Fail loudly, but allow fallback suggestion
        raise RuntimeError(
            f"yfinance fetch failed for {ticker}: {e}. "
            "Use --offline to load the sample snapshot."
        ) from e
