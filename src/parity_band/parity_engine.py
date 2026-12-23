"""Core put-call parity band computations.

All functions are pure and fully type-hinted.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class BandResult:
    """Result of band and residual computation for one row."""

    mid_residual: float
    band_width: float
    conversion_edge: float
    reversal_edge: float
    implied_forward_low: float
    implied_forward_high: float
    time_to_expiry: float
    pv_k: float
    d_pv: float


def _safe_float(x: object) -> float:
    try:
        v = float(x)
        return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan


def compute_band(row: pd.Series | dict) -> BandResult:
    """Compute mid residual, band width, executable edges and implied forward bracket.

    Formulas (exactly as specified):

    Conversion edge (executable when > 0):
        Cb - Pa - Sa + PV(K) + D

    Reversal edge (executable when > 0):
        Pb - Ca + Sb - PV(K) - D

    Mid residual:
        M = C_mid - P_mid - S_mid + PV(K) + D
        where X_mid = (X_bid + X_ask) / 2

    Band width:
        band = (Ca - Cb) + (Pa - Pb) + (Sa - Sb)

    Implied forward bracket:
        low  = Sb - Cb + Pb + PV(K) + D
        high = Sa - Ca + Pa + PV(K) + D

    Parameters
    ----------
    row : mapping
        Must contain: call_bid, call_ask, put_bid, put_ask,
        spot (or stock_bid/stock_ask), strike, expiry (or T),
        risk_free_rate, dividend_yield.

    Returns
    -------
    BandResult
    """
    cb = _safe_float(row.get("call_bid", np.nan))
    ca = _safe_float(row.get("call_ask", np.nan))
    pb = _safe_float(row.get("put_bid", np.nan))
    pa = _safe_float(row.get("put_ask", np.nan))

    # Stock bid/ask: if not provided, approximate with spot +/- half-spread of 1 bp
    if "stock_bid" in row and "stock_ask" in row:
        sb = _safe_float(row["stock_bid"])
        sa = _safe_float(row["stock_ask"])
    else:
        spot = _safe_float(row.get("spot", np.nan))
        half = spot * 0.00005  # 0.5 bp half-spread typical for SPY
        sb = spot - half
        sa = spot + half

    strike = _safe_float(row.get("strike", np.nan))
    r = _safe_float(row.get("risk_free_rate", 0.045))
    q = _safe_float(row.get("dividend_yield", 0.012))

    # Time to expiry
    if "T" in row:
        T = _safe_float(row["T"])
    else:
        # Approximate from expiry string; assume days/365
        try:
            exp = pd.to_datetime(row.get("expiry"))
            now = pd.Timestamp.now(tz="UTC").normalize()
            if exp.tzinfo is None:
                exp = exp.tz_localize("UTC")
            days = max((exp - now).days, 1)
            T = days / 365.0
        except Exception:
            T = 1 / 365.0

    if not all(np.isfinite([cb, ca, pb, pa, sb, sa, strike, r, T])):
        return BandResult(
            mid_residual=np.nan,
            band_width=np.nan,
            conversion_edge=np.nan,
            reversal_edge=np.nan,
            implied_forward_low=np.nan,
            implied_forward_high=np.nan,
            time_to_expiry=T,
            pv_k=np.nan,
            d_pv=np.nan,
        )

    # Present value of strike and dividends
    # D = present value of dividends ≈ q * S * T for continuous yield (approx)
    pv_k = strike * np.exp(-r * T)
    s_mid = (sb + sa) / 2.0
    d_pv = q * s_mid * T  # continuous dividend approximation

    c_mid = (cb + ca) / 2.0
    p_mid = (pb + pa) / 2.0

    mid_residual = c_mid - p_mid - s_mid + pv_k + d_pv

    band_width = (ca - cb) + (pa - pb) + (sa - sb)

    conversion_edge = cb - pa - sa + pv_k + d_pv
    reversal_edge = pb - ca + sb - pv_k - d_pv

    implied_forward_low = sb - cb + pb + pv_k + d_pv
    implied_forward_high = sa - ca + pa + pv_k + d_pv

    return BandResult(
        mid_residual=float(mid_residual),
        band_width=float(band_width),
        conversion_edge=float(conversion_edge),
        reversal_edge=float(reversal_edge),
        implied_forward_low=float(implied_forward_low),
        implied_forward_high=float(implied_forward_high),
        time_to_expiry=float(T),
        pv_k=float(pv_k),
        d_pv=float(d_pv),
    )
