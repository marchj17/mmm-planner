"""Simulate a geo holdout experiment (lift test) for a channel.

Run from the project folder, with the virtual environment active:

    python src/lift_test.py --category healthcare

For each test in the category's `lift_tests` config, the channel is paused in a
few markets for some weeks, and the drop in the outcome is measured against the
other markets ("difference-in-differences"). The result, an ROI with a standard
error, can then calibrate the model's prior for that channel (see
`fit_model.py --calibrate`).

The experiment happens in the same simulated world as the category's data: the
same markets, true effects and noise level. The modeling dataset itself is left
unchanged, as if the test ran alongside it without leaving a mark (a
simplification; in reality the paused weeks would also show up in the data).

Writes data/<category>/lift_tests.json and figures/<category>/lift_test_<channel>.png.
"""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from simulate import (GRID, INK, INK_2, SERIES_1, SERIES_2, SURFACE, load_category,
                      media_response, simulate, style_axis)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def did_roi(observed, test, control, pre, measure, spend_withheld):
    """Difference-in-differences ROI from one set of observations.

    The control markets' change from the pre-period to the measurement window
    gives the test markets' expected level without the pause. The shortfall
    below that is the outcome the paused spend had been producing.
    """
    ratio = observed[control][:, measure].sum() / observed[control][:, pre].sum()
    counterfactual = observed[test][:, pre].sum() * ratio
    lost = counterfactual - observed[test][:, measure].sum()
    return lost / spend_withheld, lost


def run_test(cfg, sim, spec):
    rng = np.random.default_rng(spec["random_seed"])
    ch = spec["channel"]
    c = sim["channels"][ch]
    n_geos, n_weeks = sim["expected"].shape
    start, n_test = spec["test_start_week"], spec["test_weeks"]
    pre = np.arange(start - spec["pre_weeks"], start)
    measure = np.arange(start, start + n_test + spec["cooldown_weeks"])
    if pre[0] < 0 or measure[-1] >= n_weeks:
        raise SystemExit(f"Lift test for {ch} doesn't fit inside the {n_weeks} weeks of data.")

    test = np.sort(rng.choice(n_geos, size=spec["n_test_markets"], replace=False))
    control = np.setdiff1d(np.arange(n_geos), test)

    # The true world with the channel paused in the test markets.
    paused = c["impressions"].copy()
    paused[test, start:start + n_test] = 0
    response = media_response(paused, sim["population"], c["median_per_person"],
                              c["cfg"]["true_decay"], c["cfg"]["true_ec"],
                              cfg["hill_slope_default"], cfg["max_lag"])
    contribution = sim["population"][:, None] * c["effect"] * response
    expected = sim["expected"] - c["contribution"] + contribution

    spend_withheld = float(c["spend"][test, start:start + n_test].sum())
    true_lost = float((sim["expected"] - expected)[test][:, measure].sum())

    # Each replicate is the same experiment with fresh noise, like rerunning it.
    noise_cv = cfg["baseline"]["noise_cv"]
    estimates = []
    for _ in range(spec["replicates"]):
        observed = np.maximum(np.round(expected + rng.normal(0.0, noise_cv * expected)), 0)
        estimates.append(did_roi(observed, test, control, pre, measure, spend_withheld)[0])
        if len(estimates) == 1:
            first_observed = observed  # "the experiment that was actually run"
    estimates = np.array(estimates)

    dates = sim["dates"]
    result = {
        "channel": ch,
        "label": c["cfg"]["label"],
        "design": (f"Geo holdout: {ch} paused in {len(test)} of {n_geos} markets for "
                   f"{n_test} weeks, measured for {n_test + spec['cooldown_weeks']} weeks "
                   f"against a {spec['pre_weeks']}-week reference period"),
        "test_markets": [sim["geo_names"][g] for g in test],
        "test_start": dates[start].strftime("%Y-%m-%d"),
        "test_end": (dates[start + n_test - 1] + pd.Timedelta(days=6)).strftime("%Y-%m-%d"),
        "spend_withheld": round(spend_withheld, 2),
        "measured_incremental_outcome": round(did_roi(first_observed, test, control, pre,
                                                      measure, spend_withheld)[1], 1),
        "measured_roi": float(estimates[0]),
        "standard_error": float(estimates.std(ddof=1)),
        "true_roi_in_test": true_lost / spend_withheld,
        "estimator_average_over_replicates": float(estimates.mean()),
        "replicates": spec["replicates"],
        "notes": f"ROI = extra outcomes per dollar (here, {cfg['outcome_unit']}s per $). "
                 "measured_roi and standard_error are what the experiment reports; "
                 "true_roi_in_test is known only because the data is simulated.",
    }
    return result, first_observed, test, control, pre, measure


def chart_test(cfg, sim, result, observed, test, control, pre, measure, out_path):
    """Test vs. control markets, each indexed to its own reference-period average."""
    weeks = np.arange(pre[0] - 4, measure[-1] + 5)
    weeks = weeks[(weeks >= 0) & (weeks < observed.shape[1])]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    fig.patch.set_facecolor(SURFACE)
    style_axis(ax)
    dates = sim["dates"][weeks]
    for group, color, name in [(control, INK_2, "Control markets"),
                               (test, SERIES_2, f"Test markets ({result['label'].lower()} paused)")]:
        series = observed[group][:, weeks].sum(axis=0)
        reference = observed[group][:, pre].sum(axis=0).mean()
        ax.plot(dates, series / reference * 100, color=color, linewidth=2, label=name)
    start, end = sim["dates"][measure[0]], sim["dates"][measure[0] + len(measure) - 3]
    ax.axvspan(start, end + pd.Timedelta(days=7), color=GRID, alpha=0.7, linewidth=0)
    ax.axhline(100, color=GRID, linewidth=1)
    ax.set_ylabel("Index (reference period = 100)", fontsize=8, color=INK_2)
    ax.legend(loc="lower left", fontsize=8, frameon=False, labelcolor=INK_2)
    ax.set_title(f"{cfg['brand']}: {result['label'].lower()} holdout test "
                 f"(gray = weeks paused). Measured ROI {result['measured_roi']:.4f} "
                 f"± {result['standard_error']:.4f} per $", loc="left", fontsize=10,
                 color=INK)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--category", default="healthcare")
    parser.add_argument("--config", default=PROJECT_ROOT / "config" / "categories.yaml")
    args = parser.parse_args()

    cfg = load_category(args.config, args.category)
    if not cfg.get("lift_tests"):
        raise SystemExit(f"No lift_tests in the config for {args.category}.")
    sim = simulate(cfg)  # same seed, so the same world as data/<category>/

    results = []
    for spec in cfg["lift_tests"]:
        result, observed, test, control, pre, measure = run_test(cfg, sim, spec)
        results.append(result)
        chart_test(cfg, sim, result, observed, test, control, pre, measure,
                   PROJECT_ROOT / "figures" / args.category / f"lift_test_{spec['channel']}.png")
        unit = cfg["outcome_unit"]
        print(f"{result['label']} holdout, {result['test_start']} to {result['test_end']}, "
              f"markets {', '.join(result['test_markets'])}")
        print(f"  spend withheld ${result['spend_withheld']:,.0f}; "
              f"{unit}s lost (measured) {result['measured_incremental_outcome']:,.0f}")
        print(f"  measured ROI {result['measured_roi']:.4f} ± {result['standard_error']:.4f} "
              f"{unit}s per $  (= ${1 / result['measured_roi']:,.0f} per {unit})")
        print(f"  true ROI during the test {result['true_roi_in_test']:.4f} "
              f"(= ${1 / result['true_roi_in_test']:,.0f} per {unit}); "
              f"estimator average over {result['replicates']} reruns "
              f"{result['estimator_average_over_replicates']:.4f}")

    out = PROJECT_ROOT / "data" / args.category / "lift_tests.json"
    out.write_text(json.dumps({"category": args.category, "tests": results}, indent=2) + "\n")
    print(f"Wrote {out.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
