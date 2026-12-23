"""Unit tests for parity engine with hand-computed examples."""

import numpy as np
import pandas as pd
import pytest

from parity_band.parity_engine import compute_band


def test_hand_computed_conversion():
    """Hand-computed conversion edge."""
    # Spot ~100, K=100, T~0, r=0, D=0 for simplicity
    # Cb=5.1, Pa=4.9, Sa=100.1, PV=100, D=0
    # edge = 5.1 - 4.9 - 100.1 + 100 + 0 = 0.1 > 0
    row = {
        "call_bid": 5.1,
        "call_ask": 5.3,
        "put_bid": 4.7,
        "put_ask": 4.9,
        "spot": 100.0,
        "stock_bid": 99.9,
        "stock_ask": 100.1,
        "strike": 100.0,
        "risk_free_rate": 0.0,
        "dividend_yield": 0.0,
        "T": 0.0,
    }
    res = compute_band(row)
    assert abs(res.conversion_edge - 0.1) < 1e-6
    assert res.conversion_edge > 0


def test_hand_computed_reversal():
    """Hand-computed reversal edge."""
    # Pb=5.2, Ca=4.8, Sb=99.9, PV=100, D=0
    # edge = 5.2 - 4.8 + 99.9 - 100 - 0 = 0.3 > 0
    row = {
        "call_bid": 4.6,
        "call_ask": 4.8,
        "put_bid": 5.2,
        "put_ask": 5.4,
        "spot": 100.0,
        "stock_bid": 99.9,
        "stock_ask": 100.1,
        "strike": 100.0,
        "risk_free_rate": 0.0,
        "dividend_yield": 0.0,
        "T": 0.0,
    }
    res = compute_band(row)
    assert abs(res.reversal_edge - 0.3) < 1e-6
    assert res.reversal_edge > 0


def test_mid_violates_but_inside_band():
    """Mid residual outside zero but inside the band half-width."""
    row = {
        "call_bid": 5.0,
        "call_ask": 5.4,   # mid 5.2
        "put_bid": 4.8,
        "put_ask": 5.2,   # mid 5.0
        "spot": 100.0,
        "stock_bid": 99.9,
        "stock_ask": 100.1,  # mid 100.0
        "strike": 100.0,
        "risk_free_rate": 0.0,
        "dividend_yield": 0.0,
        "T": 0.0,
    }
    res = compute_band(row)
    # M = 5.2 - 5.0 - 100 + 100 = 0.2
    # band = 0.4 + 0.4 + 0.2 = 1.0, half = 0.5
    # |M| = 0.2 <= 0.5 → inside
    assert abs(res.mid_residual - 0.2) < 1e-6
    assert abs(res.band_width - 1.0) < 1e-6
    assert abs(res.mid_residual) <= res.band_width / 2 + 1e-6
