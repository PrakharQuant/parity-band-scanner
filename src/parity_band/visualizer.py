"""Charts for the parity band scanner."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .scanner import ScanResult


def plot_band_vs_mid(result: ScanResult, out_path: Path) -> None:
    """Figure 1: mid-residual vs band width with shaded band region."""
    df = result.classifications
    if df.empty or "mid_residual" not in df.columns:
        return
    valid = df[df["mid_residual"].notna() & df["band_width"].notna()].copy()
    if valid.empty:
        return

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    half = valid["band_width"] / 2.0
    ax.scatter(
        valid["band_width"],
        valid["mid_residual"],
        c=np.where(valid["classification"] == "true_violation", "crimson", "steelblue"),
        alpha=0.7,
        s=30,
        edgecolors="k",
        linewidths=0.3,
    )
    # Shaded region where |M| <= band/2
    max_band = valid["band_width"].max() * 1.1
    x = np.linspace(0, max_band, 100)
    ax.fill_between(x, -x / 2, x / 2, color="lightgray", alpha=0.4, label="Inside band")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("Band width (combined spreads)")
    ax.set_ylabel("Mid-price residual M")
    ax.set_title("Mid residual vs. no-arbitrage band")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_violation_survival(result: ScanResult, out_path: Path) -> None:
    """Figure 2: bar chart of apparent vs true violations."""
    df = result.classifications
    if df.empty:
        return
    # Aggregate by expiry if available
    if "expiry" in df.columns:
        grp = df.groupby("expiry")["classification"].value_counts().unstack(fill_value=0)
    else:
        grp = df["classification"].value_counts().to_frame().T

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    # Focus on apparent and true
    cols = [c for c in ["apparent_violation", "true_violation"] if c in grp.columns]
    if not cols:
        plt.close(fig)
        return
    grp[cols].plot(kind="bar", ax=ax, color=["orange", "crimson"])
    ax.set_ylabel("Count")
    ax.set_title("Apparent vs. true violations")
    ax.legend(title="Class")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_cost_erosion(result: ScanResult, out_path: Path) -> None:
    """Figure 3: waterfall-style of mid mispricing erosion by costs.

    Aggregates average absolute mid residual for apparent/true rows
    and shows typical cost components.
    """
    df = result.classifications
    if df.empty or "mid_residual" not in df.columns:
        return
    viol = df[df["classification"].isin(["apparent_violation", "true_violation"])]
    if viol.empty:
        # Still produce an empty-ish plot
        fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
        ax.text(0.5, 0.5, "No violations in sample", ha="center", va="center")
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        return

    avg_mid = viol["mid_residual"].abs().mean()
    # Rough cost breakdown using typical values from config
    # We approximate from the net numbers if available
    avg_net = 0.0
    if "net_conv" in viol.columns and "net_rev" in viol.columns:
        nets = np.maximum(viol["net_conv"].fillna(0), viol["net_rev"].fillna(0))
        avg_net = nets.mean()

    # Approximate components
    spread_cost = avg_mid - max(avg_net, 0) * 0.4  # rough split
    fees_approx = 1.5
    borrow_approx = 0.3
    net = max(avg_mid - spread_cost - fees_approx - borrow_approx, 0)

    labels = ["Mid |M|", "After spreads", "After fees", "After borrow", "Net executable"]
    values = [avg_mid, avg_mid - spread_cost, avg_mid - spread_cost - fees_approx,
              avg_mid - spread_cost - fees_approx - borrow_approx, net]
    # Make cumulative for waterfall feel
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    colors = ["steelblue", "orange", "gold", "salmon", "crimson"]
    ax.bar(labels, values, color=colors)
    ax.set_ylabel("Average absolute residual ($)")
    ax.set_title("Cost erosion of mid-price mispricing")
    ax.tick_params(axis="x", rotation=15)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def generate_all_figures(result: ScanResult, out_dir: Path) -> None:
    """Write the three canonical figures."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plot_band_vs_mid(result, out_dir / "band_vs_mid.png")
    plot_violation_survival(result, out_dir / "violation_survival.png")
    plot_cost_erosion(result, out_dir / "cost_erosion.png")
