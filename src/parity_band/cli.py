"""Command-line interface for the parity band scanner."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .cost_model import CostModel
from .data_fetcher import fetch_chain
from .scanner import scan
from .visualizer import generate_all_figures


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scan options chains for put-call parity band violations.",
        epilog="Example: python -m parity_band.cli scan --ticker SPY --offline",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan_p = sub.add_parser("scan", help="Scan a ticker or offline sample")
    scan_p.add_argument("--ticker", default="SPY", help="Underlying ticker (default SPY)")
    scan_p.add_argument("--expiry", default=None, help="Specific expiry YYYY-MM-DD")
    scan_p.add_argument("--offline", action="store_true", help="Use committed sample CSV")
    scan_p.add_argument("--threshold", type=float, default=0.0, help="Min net profit for true violation")
    scan_p.add_argument("--config", default="config/default.yaml", help="Path to YAML config")
    scan_p.add_argument("--out", default="results", help="Output directory for summary and figures")

    args = parser.parse_args()

    if args.command == "scan":
        cost_model = CostModel.from_yaml(args.config) if Path(args.config).exists() else CostModel()
        df = fetch_chain(ticker=args.ticker, expiry=args.expiry, offline=args.offline)
        result = scan(df, cost_model, threshold=args.threshold)

        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        fig_dir = out_dir / "figures"
        generate_all_figures(result, fig_dir)

        summary = {
            "ticker": args.ticker,
            "offline": args.offline,
            "total_rows": result.total_rows,
            "apparent_count": result.apparent_count,
            "true_count": result.true_count,
            "survival_rate": round(result.survival_rate, 4),
            "inside_band_count": result.inside_band_count,
            "illiquid_count": result.illiquid_count,
            "apparent_pct_of_mid_violations": (
                round(100 * result.apparent_count / max(result.apparent_count + result.true_count, 1), 1)
            ),
            "true_pct_of_apparent": round(100 * result.survival_rate, 1) if result.apparent_count else 0.0,
            "assumptions": {
                "commission_per_leg": cost_model.commission_per_leg,
                "slippage_bps": cost_model.slippage_bps,
                "borrow_rate": cost_model.borrow_rate,
            },
        }
        # Punchline numbers
        total_mid_viol = result.apparent_count + result.true_count
        if total_mid_viol > 0:
            summary["pct_apparent_disappear_inside_band"] = round(
                100 * result.apparent_count / total_mid_viol, 1
            )
            summary["pct_executable_after_costs"] = round(
                100 * result.true_count / total_mid_viol, 1
            )
        else:
            summary["pct_apparent_disappear_inside_band"] = 100.0
            summary["pct_executable_after_costs"] = 0.0

        summary_path = out_dir / "summary.json"
        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2)

        # Pretty print
        print(f"Scan complete: {result.total_rows} rows")
        print(f"  Inside band: {result.inside_band_count}")
        print(f"  Apparent violations: {result.apparent_count}")
        print(f"  True (executable) violations: {result.true_count}")
        print(f"  Illiquid: {result.illiquid_count}")
        print(f"  Survival rate (true/apparent): {result.survival_rate:.1%}")
        print(f"Summary written to {summary_path}")
        print(f"Figures written to {fig_dir}")

        # Show a small table
        if not result.classifications.empty:
            cols = ["strike", "expiry", "classification", "mid_residual", "band_width", "net_conv", "net_rev"]
            show = [c for c in cols if c in result.classifications.columns]
            print("\nSample of classifications:")
            print(result.classifications[show].head(12).to_string(index=False))


if __name__ == "__main__":
    main()
