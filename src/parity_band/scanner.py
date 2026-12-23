"""Violation detection and classification."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from .cost_model import CostModel
from .parity_engine import BandResult, compute_band


@dataclass
class ScanResult:
    """Summary of a scan."""

    total_rows: int = 0
    apparent_count: int = 0
    true_count: int = 0
    survival_rate: float = 0.0
    inside_band_count: int = 0
    illiquid_count: int = 0
    classifications: pd.DataFrame = field(default_factory=pd.DataFrame)
    details: list[dict[str, Any]] = field(default_factory=list)


def _is_illiquid(row: pd.Series) -> bool:
    """Flag rows with zero or missing bids, or extreme spreads."""
    cb = row.get("call_bid", 0)
    pb = row.get("put_bid", 0)
    if not (np.isfinite(cb) and np.isfinite(pb)):
        return True
    if cb <= 0 or pb <= 0:
        return True
    # Extreme relative spread
    ca = row.get("call_ask", cb)
    pa = row.get("put_ask", pb)
    if ca > 0 and (ca - cb) / ca > 0.20:
        return True
    if pa > 0 and (pa - pb) / pa > 0.20:
        return True
    return False


def scan(
    df: pd.DataFrame,
    cost_model: CostModel,
    threshold: float = 0.0,
) -> ScanResult:
    """Scan an options chain DataFrame.

    Classifications
    ---------------
    - illiquid: zero/missing bid or extreme spread
    - inside_band: |mid_residual| <= band_width / 2
    - apparent_violation: |mid_residual| > band_width / 2 but executable edge <= threshold after costs
    - true_violation: executable conversion or reversal edge > threshold after costs

    Parameters
    ----------
    df : DataFrame
        Normalized chain with required columns.
    cost_model : CostModel
    threshold : float
        Minimum net profit to count as true violation.

    Returns
    -------
    ScanResult
    """
    if df.empty:
        return ScanResult()

    records = []
    for idx, row in df.iterrows():
        if _is_illiquid(row):
            records.append(
                {
                    "index": idx,
                    "classification": "illiquid",
                    "mid_residual": np.nan,
                    "band_width": np.nan,
                    "net_conv": np.nan,
                    "net_rev": np.nan,
                }
            )
            continue

        band: BandResult = compute_band(row)
        spot = float(row.get("spot", np.nan))
        T = band.time_to_expiry

        net_conv = cost_model.net_profit(band.conversion_edge, legs=2, spot=spot, T=T)
        net_rev = cost_model.net_profit(band.reversal_edge, legs=2, spot=spot, T=T)

        half = band.band_width / 2.0 if np.isfinite(band.band_width) else np.inf
        abs_m = abs(band.mid_residual) if np.isfinite(band.mid_residual) else 0.0

        if abs_m <= half:
            cls = "inside_band"
        else:
            # Apparent mid violation
            if (np.isfinite(net_conv) and net_conv > threshold) or (
                np.isfinite(net_rev) and net_rev > threshold
            ):
                cls = "true_violation"
            else:
                cls = "apparent_violation"

        records.append(
            {
                "index": idx,
                "classification": cls,
                "mid_residual": band.mid_residual,
                "band_width": band.band_width,
                "conversion_edge": band.conversion_edge,
                "reversal_edge": band.reversal_edge,
                "net_conv": net_conv,
                "net_rev": net_rev,
                "implied_forward_low": band.implied_forward_low,
                "implied_forward_high": band.implied_forward_high,
            }
        )

    details_df = pd.DataFrame(records)
    # Merge back original columns for convenience
    if not details_df.empty:
        details_df = details_df.merge(
            df.reset_index().rename(columns={"index": "orig_index"}),
            left_on="index",
            right_index=True,
            how="left",
            suffixes=("", "_orig"),
        )

    apparent = int((details_df["classification"] == "apparent_violation").sum())
    true = int((details_df["classification"] == "true_violation").sum())
    inside = int((details_df["classification"] == "inside_band").sum())
    illiquid = int((details_df["classification"] == "illiquid").sum())
    total = len(details_df)
    survival = (true / apparent) if apparent > 0 else 0.0

    return ScanResult(
        total_rows=total,
        apparent_count=apparent,
        true_count=true,
        survival_rate=float(survival),
        inside_band_count=inside,
        illiquid_count=illiquid,
        classifications=details_df,
        details=records,
    )
