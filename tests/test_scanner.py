"""Scanner classification tests."""

import pandas as pd

from parity_band.cost_model import CostModel
from parity_band.scanner import scan


def test_classification_inside_band():
    df = pd.DataFrame([{
        "strike": 100.0,
        "expiry": "2026-12-31",
        "call_bid": 5.0,
        "call_ask": 5.4,
        "put_bid": 4.8,
        "put_ask": 5.2,
        "spot": 100.0,
        "risk_free_rate": 0.0,
        "dividend_yield": 0.0,
        "volume": 100,
        "open_interest": 1000,
    }])
    cm = CostModel(commission_per_leg=0.0, slippage_bps=0.0, borrow_rate=0.0)
    res = scan(df, cm, threshold=0.0)
    assert res.inside_band_count == 1
    assert res.apparent_count == 0
    assert res.true_count == 0


def test_illiquid_flagged():
    df = pd.DataFrame([{
        "strike": 100.0,
        "expiry": "2026-12-31",
        "call_bid": 0.0,
        "call_ask": 0.05,
        "put_bid": 5.0,
        "put_ask": 5.1,
        "spot": 100.0,
        "risk_free_rate": 0.0,
        "dividend_yield": 0.0,
        "volume": 10,
        "open_interest": 100,
    }])
    cm = CostModel()
    res = scan(df, cm)
    assert res.illiquid_count == 1
