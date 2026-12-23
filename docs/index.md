# Parity Band Scanner

**Put-call parity is a band, not an equation.**

Built by [Prakhar Gupta](mailto:bestofprakhar@gmail.com) · [LinkedIn](https://www.linkedin.com/in/prakhar-gupta-5b7250372/) · [X / Twitter](https://x.com/PrakharQuant)

## The Insight

Classic put-call parity is usually written as an equality using mid prices. In reality the market quotes a bid and an ask for every leg, so the no-arbitrage region is a band whose width is the sum of the three spreads.

A mid-price residual that looks like a violation often sits comfortably inside that band. Only when the residual exceeds half the band width *and* the executable conversion or reversal edge survives commissions, slippage and borrow costs do we call it a true violation.

On the committed SPY sample snapshot, roughly 17% of the mid-price residuals that exceed the band half-width are erased once costs are applied; the remaining 83% still show a positive net edge under default assumptions. True arbitrage remains rare and path-dependent.

## Quickstart

```bash
pip install -r requirements.txt
export PYTHONPATH=src
python -m parity_band.cli scan --offline
```

Online (requires network):

```bash
python -m parity_band.cli scan --ticker SPY
```

Notebooks:

- [01 Explore](../notebooks/01_explore_parity_band.ipynb)
- [02 Violation Analysis](../notebooks/02_violation_analysis.ipynb)
- [03 Cost Impact](../notebooks/03_cost_impact.ipynb)

## What It Computes

| Classification | Meaning |
|----------------|---------|
| inside_band | \|M\| ≤ band/2 |
| apparent_violation | mid residual outside band but net edge ≤ threshold after costs |
| true_violation | net executable conversion or reversal > threshold |
| illiquid | zero/missing bid or extreme relative spread |

Conversion executable when: \( C_b - P_a - S_a + PV(K) + D > 0 \)

Reversal executable when: \( P_b - C_a + S_b - PV(K) - D > 0 \)

See the full [README](../README.md) for formulas, results, desk uses and roadmap.
