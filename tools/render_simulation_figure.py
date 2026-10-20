#!/usr/bin/env python3
"""Render the complex simulation's declared observation and treatment calendars.

Install tools/requirements-figures.txt in a separate environment. This optional
publication tool reads the simulation module without running its experiment.
"""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
COLORS = {
    "unobserved": "#E1E6EB",
    "untreated": "#2E7EA6",
    "anticipation": "#E4B43E",
    "treated": "#8064A7",
}


def load_simulation() -> Any:
    """Use the simulation's authoritative cohorts and calendar constants."""
    path = ROOT / "simulation" / "run_simulation.py"
    spec = importlib.util.spec_from_file_location("lean_did_simulation_calendar", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import simulation calendar from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exposure_code(cohort: dict[str, Any], year: int, anticipation: int) -> int:
    if year not in cohort["observed"]:
        return 0
    adoption = cohort["adoption"]
    if adoption is None:
        return 1
    if year >= adoption:
        return 3
    if year + anticipation >= adoption:
        return 2
    return 1


def cohort_label(cohort: dict[str, Any], first_year: int) -> str:
    adoption = cohort["adoption"]
    if adoption is not None:
        return f"Adopts {adoption}"
    observed = cohort["observed"]
    if observed and min(observed) > first_year:
        return "Never treated · late entry"
    return "Never treated"


def render(output: Path) -> tuple[Path, Path]:
    simulation = load_simulation()
    cohorts = simulation.make_cohorts()
    years = tuple(simulation.YEARS)
    anticipation = simulation.ANTICIPATION
    units_per_cohort = simulation.UNITS_PER_COHORT
    strata = sorted({cohort["stratum"] for cohort in cohorts})
    if not cohorts or not years or not strata:
        raise ValueError("The simulation must supply nonempty cohorts and years")

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titleweight": "semibold",
        "axes.labelcolor": "#263847",
        "text.color": "#263847",
        "xtick.color": "#526372",
        "ytick.color": "#263847",
        "svg.fonttype": "none",
        "svg.hashsalt": "lean-did-complex-staggered-calendar-v1",
    })
    fig, axes = plt.subplots(
        nrows=len(strata), ncols=1, figsize=(12, 8), dpi=120,
        sharex=True, squeeze=False,
        gridspec_kw={"height_ratios": [sum(c["stratum"] == s for c in cohorts) for s in strata]},
    )
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=0.235, right=0.965, bottom=0.17, top=0.80, hspace=0.39)
    fig.text(0.055, 0.944, "Complex staggered DiD, with known potential outcomes",
             fontsize=18, fontweight="bold", ha="left", va="top")
    unit_count = len(cohorts) * units_per_cohort
    subtitle = (f"{unit_count:,} units  ·  {len(cohorts)} cohorts  ·  {len(strata)} strata"
                f"  ·  {units_per_cohort} units per cohort")
    fig.text(0.055, 0.902, subtitle, fontsize=12, ha="left", va="top", color="#526372")
    fig.text(0.055, 0.870,
             f"{anticipation}-period anticipation window  ·  Annual calendar, {years[0]}–{years[-1]}",
             fontsize=11, ha="left", va="top", color="#526372")

    cmap = ListedColormap([COLORS[k] for k in ("unobserved", "untreated", "anticipation", "treated")])
    for i, stratum in enumerate(strata):
        ax = axes[i, 0]
        group = [cohort for cohort in cohorts if cohort["stratum"] == stratum]
        states = np.array([[exposure_code(c, year, anticipation) for year in years] for c in group])
        ax.imshow(states, cmap=cmap, vmin=-0.5, vmax=3.5,
                  interpolation="nearest", aspect="auto", origin="upper")
        ax.set_title(f"Stratum {stratum}", loc="left", fontsize=12, pad=9)
        ax.set_yticks(range(len(group)), [cohort_label(c, years[0]) for c in group])
        ax.tick_params(axis="y", length=0, pad=10, labelsize=10.5)
        ax.set_xticks(np.arange(-0.5, len(years), 1), minor=True)
        ax.set_yticks(np.arange(-0.5, len(group), 1), minor=True)
        ax.grid(which="minor", color="white", linewidth=1.1)
        ax.tick_params(which="minor", bottom=False, left=False)
        tick_indices = list(range(0, len(years), 2))
        if tick_indices[-1] != len(years) - 1:
            tick_indices.append(len(years) - 1)
        ax.set_xticks(tick_indices, [str(years[j]) for j in tick_indices])
        ax.tick_params(axis="x", length=0, pad=8, labelsize=10)
        for spine in ax.spines.values():
            spine.set_visible(False)

    axes[-1, 0].set_xlabel("Calendar year", labelpad=10, fontsize=11)
    legend = [
        Patch(facecolor=COLORS["untreated"], label="Observed untreated"),
        Patch(facecolor=COLORS["anticipation"], label="Anticipation window"),
        Patch(facecolor=COLORS["treated"], label="Post-adoption treatment"),
        Patch(facecolor=COLORS["unobserved"], label="Unobserved"),
    ]
    fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, 0.060),
               ncol=4, frameon=False, fontsize=10, handlelength=1.5,
               columnspacing=1.7, handletextpad=0.6)
    fig.text(0.5, 0.033,
             "Declared calendar only. Gray cells indicate unavailable observations, regardless of treatment status.",
             ha="center", va="center", fontsize=9, color="#647480")

    output.mkdir(parents=True, exist_ok=True)
    png = output / "staggered-design.png"
    svg = output / "staggered-design.svg"
    fig.savefig(png, dpi=120, metadata={"Software": "Lean-DiD optional figure tool"})
    fig.savefig(svg, metadata={"Date": None, "Creator": "Lean-DiD optional figure tool"})
    plt.close(fig)
    return png, svg


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="Directory for staggered-design.png and staggered-design.svg")
    args = parser.parse_args()
    for path in render(args.output_dir.resolve()):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
