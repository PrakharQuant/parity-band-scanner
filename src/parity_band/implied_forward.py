"""Implied forward bracket and rich/cheap flags.

A desk only treats the synthetic as rich or cheap when the gap
exceeds the no-arbitrage range defined by the bid/ask bracket.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .parity_engine import BandResult, compute_band


def is_rich(row: pd.Series | dict, band: BandResult | None = None) -> bool:
    """True if the call is rich relative to the put (conversion opportunity outside band).

    Fires only when the conversion edge exceeds the band half-width
    after accounting for the bracket.
    """
    if band is None:
        band = compute_band(row)
    if not np.isfinite(band.conversion_edge) or not np.isfinite(band.band_width):
        return False
    # Only flag when executable edge is positive and larger than half the band
    return band.conversion_edge > band.band_width / 2.0


def is_cheap(row: pd.Series | dict, band: BandResult | None = None) -> bool:
    """True if the put is rich / call is cheap (reversal opportunity outside band)."""
    if band is None:
        band = compute_band(row)
    if not np.isfinite(band.reversal_edge) or not np.isfinite(band.band_width):
        return False
    return band.reversal_edge > band.band_width / 2.0
