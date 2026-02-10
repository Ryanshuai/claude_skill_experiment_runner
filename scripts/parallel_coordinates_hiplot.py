#!/usr/bin/env python3
"""Interactive parallel coordinates plot using HiPlot.

Reads summary.yaml and launches a HiPlot visualization with all runs,
showing config diffs and metrics as axes.

Usage:
    python parallel_coordinates_hiplot.py experiment_name/summary.yaml
    python parallel_coordinates_hiplot.py experiment_name/summary.yaml --port 8080
"""

import argparse
import sys
from pathlib import Path

import yaml

try:
    import hiplot as hip
except ImportError:
    print("Error: hiplot not installed. Run: pip install hiplot")
    sys.exit(1)


def load_summary(summary_path: str) -> dict:
    with open(summary_path, "r") as f:
        return yaml.safe_load(f)


def flatten_runs(summary: dict) -> list[dict]:
    """Flatten each run's diff_from_base + metrics into a single dict."""
    rows = []
    for run in summary.get("runs", []):
        if run.get("status") != "completed":
            continue

        row = {"name": run["name"]}

        # Add config diffs as columns
        diff = run.get("diff_from_base", {})
        for k, v in diff.items():
            row[f"config:{k}"] = v

        # Add metrics as columns
        metrics = run.get("metrics", {})
        for k, v in metrics.items():
            row[f"metric:{k}"] = v

        # Add runtime
        if "runtime_seconds" in run:
            row["runtime_seconds"] = run["runtime_seconds"]

        rows.append(row)

    return rows


def main():
    parser = argparse.ArgumentParser(description="Parallel coordinates plot with HiPlot")
    parser.add_argument("summary", help="Path to summary.yaml")
    parser.add_argument("--port", type=int, default=5005, help="Port for HiPlot server (default: 5005)")
    args = parser.parse_args()

    summary_path = Path(args.summary)
    if not summary_path.exists():
        print(f"Error: {summary_path} not found")
        sys.exit(1)

    summary = load_summary(str(summary_path))
    rows = flatten_runs(summary)

    if not rows:
        print("Error: no completed runs found in summary")
        sys.exit(1)

    print(f"Loaded {len(rows)} completed runs from {summary_path}")
    print(f"Columns: {list(rows[0].keys())}")

    exp = hip.Experiment.from_iterable(rows)
    exp.display_st(port=args.port)


if __name__ == "__main__":
    main()
