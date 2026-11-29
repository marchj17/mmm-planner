"""Cross-category summary for the case study (Phase 6).

Reads each category's validation results and writes
  figures/case_study/accuracy_all_categories.png   every channel, average and marginal cost
and prints a Markdown table of headline results.

Run on the Mac after validate.py has run for every category:
  python src/summarize.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from simulate import GRID, INK, INK_2, SERIES_1, SERIES_2, SURFACE, load_category, style_axis
from validate import RATIO_LIMITS

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG = PROJECT_ROOT / "config" / "categories.yaml"
# Fits validated for categories without a planner model (see docs/assumptions.md).
NOT_IN_PLANNER = {"retail": "aks_long_target_accept_0.95"}
CATEGORIES = ["financial_services", "healthcare", "automotive", "car_insurance",
              "quick_service_restaurants", "retail"]
PANELS = {"avg_cost": "Average cost per outcome", "marginal_cost": "Marginal cost (next dollar)"}


def load_results():
    """(category config, fit name, comparison table) for each category, in order."""
    results = []
    for key in CATEGORIES:
        cfg = load_category(CONFIG, key)
        fit = cfg.get("planner_model") or NOT_IN_PLANNER[key]
        comp = pd.read_csv(PROJECT_ROOT / "models" / key / fit / "validation" / "comparison.csv")
        results.append((cfg, fit, comp))
    return results


def chart(results, out_path):
    """One row per channel, grouped by category; model / truth on a log scale."""
    rows = []  # (label, is_header, category comparison rows or None)
    for cfg, _, comp in results:
        note = "" if cfg.get("planner_model") else " (not in the planner)"
        rows.append((f"{cfg['label']}: {cfg['brand']}{note}", True, None))
        for ch in cfg["channels"]:
            rows.append((cfg["channels"][ch]["label"], False, comp[comp["channel"] == ch]))
    y = np.arange(len(rows))[::-1]
    lo, hi = RATIO_LIMITS
    fig, axes = plt.subplots(1, len(PANELS), figsize=(11, 0.3 * len(rows) + 1.6), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, (measure, title) in zip(axes, PANELS.items()):
        style_axis(ax)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.6)
        ax.axvline(1, color=INK, linewidth=1, zorder=1)
        for yi, (_, is_header, comp) in zip(y, rows):
            if is_header:
                ax.axhline(yi + 0.5, color=GRID, linewidth=0.8)
                continue
            r = comp[comp["measure"] == measure].iloc[0]
            color = SERIES_1 if r["inside_90pct"] else SERIES_2
            ax.plot(np.clip([r["ratio_lo"], r["ratio_hi"]], lo, hi), [yi, yi],
                    color=color, linewidth=2, solid_capstyle="round", zorder=2)
            ax.plot(np.clip(r["ratio"], lo, hi), yi, "o", color=color, markersize=6,
                    markeredgecolor=SURFACE, markeredgewidth=1.2, zorder=3)
        ax.set_xscale("log")
        ax.set_xlim(lo, hi)
        ticks = [0.1, 0.3, 1, 3, 10]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{t:g}x" for t in ticks])
        ax.minorticks_off()
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_xlabel("model / truth", fontsize=8, color=INK_2)
    axes[0].set_ylim(-0.7, len(rows) - 0.3)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([label for label, _, _ in rows], fontsize=8.5, color=INK)
    for tick, (_, is_header, _) in zip(axes[0].get_yticklabels(), rows):
        tick.set_fontweight("bold" if is_header else "normal")
    handles = [
        Line2D([], [], color=INK, linewidth=1, label="1x = exactly right"),
        Line2D([], [], color=SERIES_1, marker="o", linewidth=2,
               label="True value inside the model's 90% interval"),
        Line2D([], [], color=SERIES_2, marker="o", linewidth=2, label="True value outside it"),
    ]
    fig.legend(handles=handles, loc="lower left", ncol=3, frameon=False, fontsize=8,
               labelcolor=INK_2, bbox_to_anchor=(0.01, 0.0))
    fig.suptitle("How close did the models get? Six categories, 27 channels "
                 "(dot = best estimate, line = 90% interval)\n"
                 "Right of 1x: the model thinks the channel costs more per outcome than it does, "
                 "so it gives the channel too little credit",
                 x=0.01, ha="left", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def table(results):
    """Markdown table of headline results, one row per category."""
    lines = ["| Category | Fit | Truths inside 90% intervals | Cheapest next dollar: true / model |",
             "|---|---|---|---|"]
    for cfg, fit, comp in results:
        inside = f"{int(comp['inside_90pct'].sum())} of {len(comp)}"
        mc = comp[comp["measure"] == "marginal_cost"]
        true_best = mc.loc[mc["truth"].idxmin(), "label"]
        model_best = mc.loc[mc["estimate"].idxmin(), "label"]
        lines.append(f"| {cfg['label']} | `{fit}` | {inside} | {true_best} / {model_best} |")
    return "\n".join(lines)


def main():
    results = load_results()
    out = PROJECT_ROOT / "figures" / "case_study" / "accuracy_all_categories.png"
    chart(results, out)
    print(table(results))
    print(f"\nWrote {out.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
