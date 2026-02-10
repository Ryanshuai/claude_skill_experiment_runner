#!/usr/bin/env python3
"""Ablation bar chart: show how a single variable affects a specific metric.

Filters runs from summary.yaml to find those where only the specified
variable changes, then plots a bar chart.

Usage:
    python ablation_bar_chart.py experiment_name/summary.yaml --variable learning_rate --metric accuracy
    python ablation_bar_chart.py experiment_name/summary.yaml --variable method --metric f1_score --group_by scene
    python ablation_bar_chart.py experiment_name/summary.yaml --variable batch_size --metric loss --output chart.png
"""

import argparse
import sys
from pathlib import Path

import yaml

try:
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("Error: matplotlib not installed. Run: pip install matplotlib")
    sys.exit(1)


def load_summary(summary_path: str) -> dict:
    with open(summary_path, "r") as f:
        return yaml.safe_load(f)


def filter_ablation_runs(summary: dict, variable: str) -> list[dict]:
    """Find completed runs and extract the variable and metrics."""
    rows = []
    for run in summary.get("runs", []):
        if run.get("status") != "completed":
            continue

        diff = run.get("diff_from_base", {})
        metrics = run.get("metrics", {})

        if variable not in diff:
            continue

        row = {
            "name": run["name"],
            "variable_value": diff[variable],
            **{k: v for k, v in diff.items() if k != variable},
            **metrics,
        }
        rows.append(row)

    return rows


def plot_simple(rows: list[dict], variable: str, metric: str, output: str | None):
    """Simple bar chart: variable values on x-axis, metric on y-axis."""
    values = [r["variable_value"] for r in rows]
    metrics = [r[metric] for r in rows]

    # Sort by variable value
    pairs = sorted(zip(values, metrics), key=lambda x: str(x[0]))
    values, metrics = zip(*pairs)

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(values))
    bars = ax.bar(x, metrics, color="#4C72B0", width=0.6)

    # Add value labels on bars
    for bar, val in zip(bars, metrics):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{val:.4f}", ha="center", va="bottom", fontsize=9)

    ax.set_xlabel(variable, fontsize=12)
    ax.set_ylabel(metric, fontsize=12)
    ax.set_title(f"Ablation: {variable} → {metric}", fontsize=14)
    ax.set_xticks(x)
    ax.set_xticklabels([str(v) for v in values], rotation=45, ha="right")
    plt.tight_layout()

    if output:
        plt.savefig(output, dpi=150)
        print(f"Chart saved → {output}")
    else:
        plt.show()


def plot_grouped(rows: list[dict], variable: str, metric: str, group_by: str, output: str | None):
    """Grouped bar chart: one group per group_by value, bars per variable value."""
    # Organize data
    groups = {}
    var_values = set()
    for r in rows:
        group = r.get(group_by, "unknown")
        var_val = r["variable_value"]
        var_values.add(var_val)
        if group not in groups:
            groups[group] = {}
        groups[group][var_val] = r[metric]

    var_values = sorted(var_values, key=str)
    group_names = sorted(groups.keys(), key=str)

    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(group_names))
    width = 0.8 / len(var_values)
    colors = plt.cm.Set2(np.linspace(0, 1, len(var_values)))

    for i, var_val in enumerate(var_values):
        offsets = x + (i - len(var_values) / 2 + 0.5) * width
        values = [groups[g].get(var_val, 0) for g in group_names]
        bars = ax.bar(offsets, values, width, label=f"{variable}={var_val}", color=colors[i])

        for bar, val in zip(bars, values):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                        f"{val:.4f}", ha="center", va="bottom", fontsize=7)

    ax.set_xlabel(group_by, fontsize=12)
    ax.set_ylabel(metric, fontsize=12)
    ax.set_title(f"Ablation: {variable} → {metric} (grouped by {group_by})", fontsize=14)
    ax.set_xticks(x)
    ax.set_xticklabels([str(g) for g in group_names], rotation=45, ha="right")
    ax.legend()
    plt.tight_layout()

    if output:
        plt.savefig(output, dpi=150)
        print(f"Chart saved → {output}")
    else:
        plt.show()


def main():
    parser = argparse.ArgumentParser(description="Ablation bar chart")
    parser.add_argument("summary", help="Path to summary.yaml")
    parser.add_argument("--variable", required=True, help="The ablation variable (config key)")
    parser.add_argument("--metric", required=True, help="The metric to plot (from result)")
    parser.add_argument("--group_by", default=None, help="Group bars by another config key (e.g., scene)")
    parser.add_argument("--output", default=None, help="Save chart to file instead of showing")
    args = parser.parse_args()

    summary_path = Path(args.summary)
    if not summary_path.exists():
        print(f"Error: {summary_path} not found")
        sys.exit(1)

    summary = load_summary(str(summary_path))
    rows = filter_ablation_runs(summary, args.variable)

    if not rows:
        print(f"Error: no completed runs found with variable '{args.variable}' in diff_from_base")
        sys.exit(1)

    if args.metric not in rows[0]:
        available = [k for k in rows[0].keys() if k not in ("name", "variable_value")]
        print(f"Error: metric '{args.metric}' not found. Available: {available}")
        sys.exit(1)

    print(f"Found {len(rows)} runs with variable '{args.variable}'")

    if args.group_by:
        plot_grouped(rows, args.variable, args.metric, args.group_by, args.output)
    else:
        plot_simple(rows, args.variable, args.metric, args.output)


if __name__ == "__main__":
    main()
