"""Compare a fitted model's estimates with the true values (Phase 3).

This runs on the Mac. It only reads plain files: the simulation's ground truth
and the files src/export_results.py wrote from the fitted model.

Run from the project folder, with the virtual environment active:

    python src/validate.py --category financial_services

It writes to models/<category>/validation/:
  comparison.csv         every estimate next to its true value
  summary.txt            the scorecard in words
  scorecard.png          how close each estimate is, as model / truth
  response_curves.png    true vs. estimated response curves

A true value inside the model's 90% interval is a fair result, but it is not
the same as the model having learned it: an interval as wide as the prior
"contains" almost anything. The summary flags those cases.
"""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from simulate import (AXIS, BLUE_RAMP, GRID, INK, INK_2, MUTED, SERIES_1, SERIES_2,
                      SURFACE, load_category, style_axis)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Titles use each category's outcome unit (e.g., "account", "appointment request").
MEASURES = {
    "avg_cost": "Average cost per {unit}",
    "marginal_cost": "Marginal cost per {unit}",
    "decay": "Carryover (weekly decay)",
    "saturation_point": "Saturation point",
}
# A parameter whose posterior interval is at least this wide relative to its
# prior interval was pinned down only loosely by the data (a project choice).
MOSTLY_PRIOR = 0.8
RATIO_LIMITS = (0.1, 10)


def measure_titles(cfg):
    return {k: v.format(unit=cfg["outcome_unit"]) for k, v in MEASURES.items()}


# ---------------------------------------------------------------------------
# Comparison table
# ---------------------------------------------------------------------------

def build_comparison(cfg, truth, metrics, params):
    post = metrics[metrics["distribution"] == "posterior"].set_index(["channel", "metric"])
    rows = []
    for ch in cfg["channels"]:
        t = truth["channels"][ch]
        label = cfg["channels"][ch]["label"]

        def add(measure, true_value, est, lo, hi, width_vs_prior=np.nan):
            rows.append({"channel": ch, "label": label, "measure": measure,
                         "truth": true_value, "estimate": est, "ci_lo": lo, "ci_hi": hi,
                         "inside_90pct": lo <= true_value <= hi,
                         "width_vs_prior": width_vs_prior})

        # Average cost per outcome = Meridian's CPIK (cost per incremental KPI).
        add("avg_cost", t["average_cost_per_incremental_outcome"],
            post.loc[(ch, "median"), "cpik"], post.loc[(ch, "ci_lo"), "cpik"],
            post.loc[(ch, "ci_hi"), "cpik"])
        # Marginal cost = 1 / marginal ROI. Inverting flips the interval's ends.
        mroi = post.loc[ch, "mroi"]
        add("marginal_cost", t["marginal_cost_per_incremental_outcome"],
            1 / mroi["median"], 1 / mroi["ci_hi"], 1 / mroi["ci_lo"])
        for measure, true_key in [("decay", "true_decay"), ("saturation_point", "true_ec")]:
            p = params[(params["channel"] == ch) & (params["parameter"] == measure)]
            p = p.set_index("distribution")
            width = ((p.loc["posterior", "ci_hi"] - p.loc["posterior", "ci_lo"])
                     / (p.loc["prior", "ci_hi"] - p.loc["prior", "ci_lo"]))
            add(measure, t[true_key], p.loc["posterior", "median"],
                p.loc["posterior", "ci_lo"], p.loc["posterior", "ci_hi"], width)

    comp = pd.DataFrame(rows)
    comp["ratio"] = comp["estimate"] / comp["truth"]
    comp["ratio_lo"] = comp["ci_lo"] / comp["truth"]
    comp["ratio_hi"] = comp["ci_hi"] / comp["truth"]
    return comp


def media_share(truth, metrics):
    post = metrics[metrics["distribution"] == "posterior"].set_index(["channel", "metric"])
    share = post.loc["All Channels", "pct_of_contribution"]
    return {"truth": truth["totals"]["media_share_of_outcome"] * 100,
            "estimate": share["median"], "ci_lo": share["ci_lo"], "ci_hi": share["ci_hi"]}


def write_summary(cfg, comp, share, fit_dir, out_path):
    lines = [f"Validation: {cfg['label']} ({cfg['brand']})",
             f"Fit: {fit_dir.relative_to(PROJECT_ROOT)}",
             "Estimates are posterior medians; intervals are 90% credible intervals.", ""]
    lines.append("True value inside the model's 90% interval:")
    for measure, title in measure_titles(cfg).items():
        d = comp[comp["measure"] == measure]
        missed = ", ".join(d.loc[~d["inside_90pct"], "label"]) or "none"
        lines.append(f"  {title}: {d['inside_90pct'].sum()} of {len(d)} (missed: {missed})")
    inside = share["ci_lo"] <= share["truth"] <= share["ci_hi"]
    lines.append(f"  Media share of {cfg['outcome_unit']}s: estimate {share['estimate']:.1f}% "
                 f"(90%: {share['ci_lo']:.1f}-{share['ci_hi']:.1f}%), true {share['truth']:.1f}%"
                 f" -> {'inside' if inside else 'outside'}")

    lines += ["", "Interval barely narrower than the prior's (at least "
              f"{MOSTLY_PRIOR:.0%} as wide), so the data pinned it down only loosely:"]
    weak = comp[comp["width_vs_prior"] >= MOSTLY_PRIOR]
    for _, r in weak.iterrows():
        lines.append(f"  {r['label']}, {measure_titles(cfg)[r['measure']].lower()}: "
                     f"{r['width_vs_prior']:.0%} of prior width")
    if weak.empty:
        lines.append("  none")

    lines += ["", f"Cheapest next dollar (marginal cost per {cfg['outcome_unit']}, lowest first):"]
    mc = comp[comp["measure"] == "marginal_cost"]
    for name, col in [("True", "truth"), ("Model", "estimate")]:
        ranked = mc.sort_values(col)
        lines.append(f"  {name:<6}" + ", ".join(
            f"{r['label']} ${r[col]:,.2f}" if r[col] < 20 else f"{r['label']} ${r[col]:,.0f}"
            for _, r in ranked.iterrows()))  # cents for small costs (restaurants, retail)

    lines += ["", "Every estimate:"]
    table = comp[["label", "measure", "truth", "estimate", "ci_lo", "ci_hi", "inside_90pct"]]
    lines.append(table.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
    text = "\n".join(lines) + "\n"
    out_path.write_text(text)
    return text


# ---------------------------------------------------------------------------
# Charts (palette and styling follow the project's chart guidelines)
# ---------------------------------------------------------------------------

def chart_scorecard(cfg, comp, out_path):
    """Model estimate / true value for every channel and measure, on one scale."""
    channels = list(cfg["channels"])
    labels = [cfg["channels"][ch]["label"] for ch in channels]
    y = np.arange(len(channels))[::-1]
    lo, hi = RATIO_LIMITS
    titles = measure_titles(cfg)
    fig, axes = plt.subplots(1, len(titles), figsize=(13, 3.9), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, (measure, title) in zip(axes, titles.items()):
        style_axis(ax)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.6)
        ax.axvline(1, color=INK, linewidth=1, zorder=1)
        d = comp[comp["measure"] == measure].set_index("channel").loc[channels]
        for yi, (_, r) in zip(y, d.iterrows()):
            color = SERIES_1 if r["inside_90pct"] else SERIES_2
            ax.plot(np.clip([r["ratio_lo"], r["ratio_hi"]], lo, hi), [yi, yi],
                    color=color, linewidth=2, solid_capstyle="round", zorder=2)
            ax.plot(np.clip(r["ratio"], lo, hi), yi, "o", color=color, markersize=7,
                    markeredgecolor=SURFACE, markeredgewidth=1.5, zorder=3)
            if r["width_vs_prior"] >= MOSTLY_PRIOR:
                ax.annotate("~ prior width", (np.clip(r["ratio_hi"], lo, hi), yi),
                            xytext=(4, 0), textcoords="offset points",
                            fontsize=7, color=MUTED, va="center")
        ax.set_xscale("log")
        ax.set_xlim(lo, hi)
        ticks = [0.1, 0.3, 1, 3, 10]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{t:g}x" for t in ticks])
        ax.minorticks_off()
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_xlabel("model / truth", fontsize=8, color=INK_2)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(labels, fontsize=9, color=INK)
    handles = [
        Line2D([], [], color=INK, linewidth=1, label="1x = exactly right"),
        Line2D([], [], color=SERIES_1, marker="o", linewidth=2,
               label="True value inside the model's 90% interval"),
        Line2D([], [], color=SERIES_2, marker="o", linewidth=2,
               label="True value outside it"),
    ]
    fig.legend(handles=handles, loc="lower left", ncol=3, frameon=False, fontsize=8,
               labelcolor=INK_2, bbox_to_anchor=(0.01, 0.0))
    fig.suptitle(f"{cfg['brand']}: how close did the model get? "
                 "(dot = model's best estimate, line = 90% interval)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(out_path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def chart_response_curves(cfg, est, true, out_path):
    channels = list(cfg["channels"])
    fig, axes = plt.subplots(1, len(channels), figsize=(3.0 * len(channels), 3.6))
    fig.patch.set_facecolor(SURFACE)
    for ax, ch in zip(axes, channels):
        style_axis(ax)
        e = est[est["channel"] == ch]
        t = true[true["channel"] == ch]
        x = e["annual_spend"] / 1e6
        ax.fill_between(x, e["annual_incremental_ci_lo"], e["annual_incremental_ci_hi"],
                        color=BLUE_RAMP[0], linewidth=0)
        ax.plot(x, e["annual_incremental_median"], color=SERIES_1, linewidth=2)
        ax.plot(t["annual_spend"] / 1e6, t["annual_incremental_outcome"],
                color=INK, linewidth=2)
        now = t[t["spend_multiplier"] == 1.0]["annual_spend"].iloc[0] / 1e6
        ax.axvline(now, color=AXIS, linewidth=1, linestyle=":")
        ax.set_title(cfg["channels"][ch]["label"], loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Annual spend ($M)", fontsize=8, color=INK_2)
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel(f"Extra {cfg['outcome_unit']}s / year", fontsize=8, color=INK_2)
    handles = [Line2D([], [], color=INK, linewidth=2, label="True curve"),
               Line2D([], [], color=SERIES_1, linewidth=2, label="Model (best estimate)"),
               Patch(color=BLUE_RAMP[0], label="Model's 90% interval"),
               Line2D([], [], color=AXIS, linewidth=1, linestyle=":", label="Current spend")]
    fig.legend(handles=handles, loc="lower left", ncol=4, frameon=False, fontsize=8,
               labelcolor=INK_2, bbox_to_anchor=(0.01, 0.0))
    fig.suptitle(f"{cfg['brand']}: true vs. estimated response curves",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(out_path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--category", default="financial_services")
    parser.add_argument("--config", default=PROJECT_ROOT / "config" / "categories.yaml")
    parser.add_argument("--fit-dir", help="folder of the fit to check "
                        "(default: models/<category>)")
    args = parser.parse_args()

    cfg = load_category(args.config, args.category)
    fit_dir = (Path(args.fit_dir).resolve() if args.fit_dir
               else PROJECT_ROOT / "models" / args.category)
    out_dir = fit_dir / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = PROJECT_ROOT / "data" / args.category

    truth = json.loads((data_dir / "ground_truth.json").read_text())
    metrics = pd.read_csv(fit_dir / "summary_metrics.csv")
    params = pd.read_csv(fit_dir / "export" / "parameters.csv")
    est_curves = pd.read_csv(fit_dir / "export" / "response_curves.csv")
    true_curves = pd.read_csv(data_dir / "true_response_curves.csv")

    comp = build_comparison(cfg, truth, metrics, params)
    comp.to_csv(out_dir / "comparison.csv", index=False)
    share = media_share(truth, metrics)
    print(write_summary(cfg, comp, share, fit_dir, out_dir / "summary.txt"))

    chart_scorecard(cfg, comp, out_dir / "scorecard.png")
    chart_response_curves(cfg, est_curves, true_curves, out_dir / "response_curves.png")
    print(f"Wrote comparison.csv, summary.txt, scorecard.png and response_curves.png "
          f"to {out_dir.relative_to(PROJECT_ROOT)}/")


if __name__ == "__main__":
    main()
