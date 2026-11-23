"""Export a fitted Meridian model's estimates to plain files.

This runs in the GitHub codespace, because it needs Meridian to read the saved
model. Everything it writes is a plain CSV that the Mac can read without
Meridian: src/validate.py compares the files with the true values, and the
scenario planner (Phase 4) will use them too.

Run from the project folder, with the codespace's virtual environment active:

    python src/export_results.py --category financial_services

Reads models/<category>/meridian_model.binpb and writes models/<category>/export/:
  parameters.csv               carryover (decay) and saturation point (ec) for each
                               channel, before and after seeing the data (prior and
                               posterior): mean, median and 90% interval
  response_curves.csv          extra accounts per year at each spend level, with a
                               90% interval, on the same spend grid as the true curves
  response_curve_draws.csv.gz  500 of the model's draws of those same curves. Each
                               draw is one internally consistent version of all five
                               channels, which the planner needs to put uncertainty
                               ranges on totals when budget moves between channels.
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
from meridian.analysis import analyzer
from meridian.schema.serde import meridian_serde

from simulate import load_category  # same config reader the simulator uses

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEEKS_PER_YEAR = 52
# The same spend grid as data/<category>/true_response_curves.csv: 0% to 200% of
# actual spend, in 5% steps.
MULTIPLIERS = np.round(np.arange(0, 2.0001, 0.05), 2)
N_SAVED_DRAWS = 500
CI_LOW, CI_HIGH = 0.05, 0.95  # a 90% interval, Meridian's default
PARAMETERS = {"alpha_m": "decay", "ec_m": "saturation_point"}


def summarize(values):
    """Mean, median and 90% interval of a 1-D array of draws."""
    return {
        "mean": float(np.mean(values)),
        "median": float(np.median(values)),
        "ci_lo": float(np.quantile(values, CI_LOW)),
        "ci_hi": float(np.quantile(values, CI_HIGH)),
    }


def export_parameters(idata):
    """Carryover and saturation estimates per channel, prior and posterior."""
    rows = []
    for distribution in ("prior", "posterior"):
        group = getattr(idata, distribution)
        for var, name in PARAMETERS.items():
            da = group[var]
            # Arviz stores draws as (chain, draw, channel).
            channel_dim = [d for d in da.dims if d not in ("chain", "draw")][0]
            channels = [str(c) for c in da.coords[channel_dim].values]
            draws = np.asarray(da.values).reshape(-1, len(channels))
            for i, channel in enumerate(channels):
                rows.append({"channel": channel, "parameter": name,
                             "distribution": distribution, **summarize(draws[:, i])})
    return pd.DataFrame(rows)


def export_response_curves(mmm, channels, total_spend, years):
    """Response curves from the model's draws: one call per spend level."""
    an = analyzer.Analyzer(model_context=mmm.model_context,
                           inference_data=mmm.inference_data)
    curves = {}
    for m in MULTIPLIERS:
        if m == 0:
            continue  # no spend, no extra accounts; filled in below
        start = time.perf_counter()
        # Extra accounts with every channel's impressions scaled by m, in every
        # week and market, compared with zero spend. Shape: (chains, draws, channels).
        result = an.incremental_outcome(scaling_factor0=0.0, scaling_factor1=float(m),
                                        include_non_paid_channels=False, use_kpi=True)
        draws = np.asarray(result)
        if draws.shape[-1] != len(channels):
            raise SystemExit(f"Expected {len(channels)} channels, got shape {draws.shape}.")
        curves[m] = draws.reshape(-1, len(channels)) / years  # per year
        print(f"  spend x{m:.2f}: {time.perf_counter() - start:.0f} s", flush=True)
    n_samples = next(iter(curves.values())).shape[0]
    curves[0.0] = np.zeros((n_samples, len(channels)))

    summary_rows, draw_rows = [], []
    keep = np.linspace(0, n_samples - 1, N_SAVED_DRAWS).astype(int)
    for m in MULTIPLIERS:
        for i, channel in enumerate(channels):
            summary_rows.append({
                "channel": channel,
                "spend_multiplier": m,
                "annual_spend": round(total_spend[channel] / years * m, 2),
                **{f"annual_incremental_{k}": round(v, 2)
                   for k, v in summarize(curves[m][:, i]).items()},
            })
        block = pd.DataFrame(curves[m][keep], columns=channels).round(3)
        block.insert(0, "spend_multiplier", m)
        block.insert(0, "draw", np.arange(N_SAVED_DRAWS))
        draw_rows.append(block)
    return pd.DataFrame(summary_rows), pd.concat(draw_rows, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--category", default="financial_services")
    parser.add_argument("--config", default=PROJECT_ROOT / "config" / "categories.yaml")
    parser.add_argument("--fit-dir", help="folder with the saved model "
                        "(default: models/<category>)")
    args = parser.parse_args()

    cfg = load_category(args.config, args.category)
    fit_dir = Path(args.fit_dir) if args.fit_dir else PROJECT_ROOT / "models" / args.category
    out_dir = fit_dir / "export"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(PROJECT_ROOT / "data" / args.category / "simulated_data.csv")
    channels = list(cfg["channels"])  # the order the model was built with
    years = df["time"].nunique() / WEEKS_PER_YEAR
    total_spend = {ch: df[f"{ch}_spend"].sum() for ch in channels}

    print(f"Loading {fit_dir / 'meridian_model.binpb'} ...", flush=True)
    mmm = meridian_serde.load_meridian(str(fit_dir / "meridian_model.binpb"))

    params = export_parameters(mmm.inference_data)
    params.to_csv(out_dir / "parameters.csv", index=False)
    print("Wrote parameters.csv")

    print(f"Response curves ({len(MULTIPLIERS) - 1} spend levels):", flush=True)
    summary, draws = export_response_curves(mmm, channels, total_spend, years)
    summary.to_csv(out_dir / "response_curves.csv", index=False)
    draws.to_csv(out_dir / "response_curve_draws.csv.gz", index=False, compression="gzip")
    print("Wrote response_curves.csv and response_curve_draws.csv.gz")

    # Consistency check: at actual spend (x1.0) the curves should match the
    # incremental accounts in Meridian's own summary, which also confirms the
    # channels are in the right order.
    metrics = pd.read_csv(fit_dir / "summary_metrics.csv")
    meridian_total = (metrics[(metrics.distribution == "posterior") & (metrics.metric == "mean")]
                      .set_index("channel")["incremental_outcome"])
    at_one = summary[summary.spend_multiplier == 1.0].set_index("channel")
    print(f"\nCheck at actual spend (extra {cfg['outcome_unit']}s over all "
          f"{years:g} years):")
    print(f"{'channel':<22}{'curves':>10}{'Meridian summary':>18}")
    for ch in channels:
        print(f"{ch:<22}{at_one.loc[ch, 'annual_incremental_mean'] * years:>10,.0f}"
              f"{meridian_total[ch]:>18,.0f}")


if __name__ == "__main__":
    main()
