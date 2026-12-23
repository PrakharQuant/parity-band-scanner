"""Cost model tests, including a case where fees flip a true edge to a loss."""

import numpy as np

from parity_band.cost_model import CostModel


def test_fees_flip_true_violation_to_loss():
    """Gross edge positive but net negative after commissions and borrow."""
    cm = CostModel(commission_per_leg=1.0, slippage_bps=0.0, borrow_rate=0.01)
    # edge = 1.5, legs=2, spot=100, T=0.1
    # fees = 2.0, borrow = 0.01*100*0.1 = 0.1 → net = 1.5 - 2.0 - 0.1 = -0.6
    net = cm.net_profit(edge=1.5, legs=2, spot=100.0, T=0.1)
    assert net < 0
    assert abs(net - (-0.6)) < 1e-6


def test_zero_costs():
    cm = CostModel(commission_per_leg=0.0, slippage_bps=0.0, borrow_rate=0.0)
    net = cm.net_profit(edge=2.0, legs=2, spot=100.0, T=0.1)
    assert abs(net - 2.0) < 1e-6
