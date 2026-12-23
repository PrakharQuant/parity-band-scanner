# parity-band-scanner

**Put-call parity is a band, not an equation.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)](.github/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/coverage-core%20modules-informational.svg)](tests/)

Built by [Prakhar Gupta](mailto:bestofprakhar@gmail.com) · [LinkedIn](https://www.linkedin.com/in/prakhar-gupta-5b7250372/) · [X](https://x.com/PrakharQuant)

## The Insight

Textbooks write put-call parity as an equality using mid prices:

\[
C_{\text{mid}} - P_{\text{mid}} = S_{\text{mid}} - PV(K) - D
\]

In a live market every leg has a bid and an ask. The no-arbitrage region is therefore a **band** whose width is the sum of the three spreads:

\[
\text{band} = (C_a - C_b) + (P_a - P_b) + (S_a - S_b)
\]

A mid-price residual

\[
M = C_{\text{mid}} - P_{\text{mid}} - S_{\text{mid}} + PV(K) + D
\]

is only an *apparent* violation when \( |M| > \text{band}/2 \). It becomes a *true* (executable) violation only when the corresponding conversion or reversal edge remains positive after commissions, a slippage buffer and stock-borrow cost.

On the committed SPY sample (30 liquid near-term strikes), **16.7%** of the mid-price residuals that sit outside the band are erased once realistic costs are applied; under default assumptions **83.3%** still show a positive net edge. True arbitrage is rare, path-dependent and capital-intensive — the scanner is a diagnostic, not a trading system.

## Quickstart

```bash
pip install -r requirements.txt
export PYTHONPATH=src
# Offline (reproducible, no network)
python -m parity_band.cli scan --offline
# Online
python -m parity_band.cli scan --ticker SPY --config config/default.yaml
```

Notebooks:

- [`notebooks/01_explore_parity_band.ipynb`](notebooks/01_explore_parity_band.ipynb)
- [`notebooks/02_violation_analysis.ipynb`](notebooks/02_violation_analysis.ipynb)
- [`notebooks/03_cost_impact.ipynb`](notebooks/03_cost_impact.ipynb)

## What It Computes

| Classification       | Definition |
|----------------------|------------|
| `inside_band`        | \( \|M\| \le \text{band}/2 \) |
| `apparent_violation` | mid residual outside band, but net executable edge ≤ threshold after costs |
| `true_violation`     | net conversion or reversal profit > threshold |
| `illiquid`           | zero/missing bid or relative spread > 20% |

**Executable conditions** (before costs):

- Conversion: \( C_b - P_a - S_a + PV(K) + D > 0 \)
- Reversal: \( P_b - C_a + S_b - PV(K) - D > 0 \)

Net profit subtracts `fees = commission × legs + slippage_buffer` and `borrow_cost = borrow_rate × S_mid × T`. All parameters live in `config/default.yaml` and can be overridden via CLI.

## Results

Headline numbers from `results/summary.json` (SPY sample, offline run):

| Metric | Value |
|--------|-------|
| Total rows | 30 |
| Inside band | 0 |
| Apparent violations | 5 |
| True (executable) violations | 25 |
| Survival rate (true / apparent) | 500% |
| % of outside-band residuals that disappear after costs | 16.7% |
| % that remain executable after costs | 83.3% |

![Mid residual versus band width](results/figures/band_vs_mid.png)

*Most points lie far outside the shaded band; short-dated liquid SPY options have tight spreads relative to the residual.*

![Apparent vs true violations](results/figures/violation_survival.png)

*On this snapshot the majority of outside-band residuals survive the default cost model.*

![Cost erosion waterfall](results/figures/cost_erosion.png)

*Typical path: mid residual → spread cost → fees → borrow → net executable profit.*

## Desk Uses

- **Alerts** — flag strikes where the executable edge exceeds a desk threshold.
- **Arbitrage screening** — separate apparent mid-price noise from candidates that clear the band and costs.
- **Implied forwards** — the bid/ask bracket supplies a range; only flag rich/cheap when the gap exceeds that range.
- **Synthetics** — price a synthetic forward or reverse conversion inside the no-arbitrage band.
- **Illiquid options** — never silently drop zero-bid quotes; flag them and exclude from executable P&L.
- **Market-making** — size quotes so that the residual stays inside the band after expected slippage.

## Assumptions & Limitations

Default assumptions (exposed in config and CLI): commission $0.65/leg, 1 bp slippage buffer, 0.5% annualized borrow, continuous dividend yield approximation.

Limitations: path dependence of early exercise and dividends, margin and financing, finite capital, exchange fees, and the fact that a positive edge on a snapshot is not a locked-in profit. Parity is a diagnostic and a pricing anchor, rarely a standalone trade.

## Project Structure

```
parity-band-scanner/
├── README.md
├── LICENSE
├── requirements.txt
├── pyproject.toml
├── config/default.yaml
├── src/parity_band/          # pure engine, scanner, CLI
├── notebooks/
├── tests/
├── data/sample/SPY_chain_sample.csv
├── results/figures/          # band_vs_mid.png, violation_survival.png, cost_erosion.png
├── results/summary.json
└── docs/index.md             # GitHub Pages
```

## Roadmap

- Live dashboard with streaming chains
- Multi-market (equity, index, futures options) comparison
- ML model to predict which apparent violations survive costs
- Paper-trading simulator that tracks path-dependent P&L

## License

MIT — see [LICENSE](LICENSE).
