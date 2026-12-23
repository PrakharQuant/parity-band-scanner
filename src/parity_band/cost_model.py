"""Cost model: commissions, slippage buffer, and stock borrow."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import yaml


@dataclass
class CostModel:
    """Configurable cost assumptions.

    Parameters
    ----------
    commission_per_leg : float
        Dollar commission per option leg.
    slippage_bps : float
        Slippage buffer in basis points of notional per leg.
    borrow_rate : float
        Annualized stock borrow rate (e.g. 0.005 = 0.5%).
    taxes : float
        Placeholder; currently unused.
    """

    commission_per_leg: float = 0.65
    slippage_bps: float = 1.0
    borrow_rate: float = 0.005
    taxes: float = 0.0

    @classmethod
    def from_yaml(cls, path: str) -> "CostModel":
        with open(path) as f:
            cfg = yaml.safe_load(f)
        fees = cfg.get("fees", {})
        borrow = cfg.get("borrow", {})
        return cls(
            commission_per_leg=fees.get("commission_per_leg", 0.65),
            slippage_bps=fees.get("slippage_bps", 1.0),
            borrow_rate=borrow.get("rate", 0.005),
            taxes=fees.get("taxes", 0.0),
        )

    def net_profit(
        self,
        edge: float,
        legs: int,
        spot: float,
        T: float,
    ) -> float:
        """Net executable profit after costs.

        fees = commission * legs + slippage_buffer
        slippage_buffer ≈ (slippage_bps / 10000) * spot * legs   (rough)
        borrow_cost = borrow_rate * S_mid * T

        Parameters
        ----------
        edge : float
            Gross edge from parity (conversion or reversal).
        legs : int
            Number of option legs (usually 2).
        spot : float
            Spot price used for notional.
        T : float
            Time to expiry in years.
        """
        if not np.isfinite(edge) or not np.isfinite(spot) or T <= 0:
            return np.nan
        commission = self.commission_per_leg * legs
        slippage = (self.slippage_bps / 10_000.0) * spot * legs
        fees = commission + slippage
        borrow_cost = self.borrow_rate * spot * T
        return float(edge - fees - borrow_cost)
