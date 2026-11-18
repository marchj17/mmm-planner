"""Fit Google's Meridian model to one category's simulated data.

This runs in the GitHub codespace, not on the Mac: current Meridian needs
TensorFlow 2.21, which has no Intel Mac build (see requirements-fit.txt).

Run from the project folder, with the codespace's virtual environment active:

    python src/fit_model.py --category financial_services --quick

This first version is a timing test. It loads the data into Meridian, runs a
short sampling run and estimates how long a full fit would take on this
machine. The short run is far too short to give usable estimates, so it saves
nothing. The full fit, diagnostics and exported results come next.
"""

import argparse
import os
import time
from pathlib import Path

import pandas as pd

from meridian.data import data_frame_input_data_builder
from meridian.model import model, progress, spec

from simulate import load_category  # same config reader the simulator uses

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Sampling settings used in Meridian's getting-started notebook. A "chain" is
# one independent run of the sampler. "Adapt" and "burn-in" steps tune the
# sampler and are thrown away; "keep" steps become the estimates.
FULL_RUN = dict(n_chains=10, n_adapt=1000, n_burnin=500, n_keep=1000)
# A short run for timing only.
QUICK_RUN = dict(n_chains=2, n_adapt=100, n_burnin=50, n_keep=100)
PRIOR_DRAWS = 500
SEED = 20261118


def geo_varying_controls(df, control_cols):
    """Split controls into those that differ between markets and those that don't.

    For market-level data, Meridian's default gives every week its own baseline
    effect, shared by all markets. A control that is identical in every market
    (like a national promotion) is fully absorbed by those weekly effects, so
    the model can't estimate it separately. Including it would only make the
    model harder to fit. Controls that vary by market are kept.
    """
    keep, dropped = [], []
    for col in control_cols:
        same_everywhere = (df.groupby("time")[col].nunique() == 1).all()
        (dropped if same_everywhere else keep).append(col)
    return keep, dropped


def build_input_data(cfg, df, controls):
    """Turn the simulated CSV into Meridian's input format."""
    channels = list(cfg["channels"])
    builder = data_frame_input_data_builder.DataFrameInputDataBuilder(
        # The outcome is a count of accounts, not revenue.
        kpi_type="non_revenue",
        default_kpi_column=cfg["outcome"],
    )
    builder = (
        builder.with_kpi(df)
        .with_population(df)
        .with_controls(df, control_cols=controls)
        .with_media(
            df,
            media_cols=[f"{ch}_impressions" for ch in channels],
            media_spend_cols=[f"{ch}_spend" for ch in channels],
            media_channels=channels,
        )
    )
    return builder.build()


def steps(run):
    return run["n_chains"] * (run["n_adapt"] + run["n_burnin"] + run["n_keep"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--category", default="financial_services")
    parser.add_argument("--config", default=PROJECT_ROOT / "config" / "categories.yaml")
    parser.add_argument("--quick", action="store_true",
                        help="short timing run (the only mode so far)")
    args = parser.parse_args()
    if not args.quick:
        raise SystemExit("Only the --quick timing run exists so far.")

    cfg = load_category(args.config, args.category)
    data_path = PROJECT_ROOT / "data" / args.category / "simulated_data.csv"
    df = pd.read_csv(data_path)

    controls, dropped = geo_varying_controls(df, list(cfg["controls"]))
    print(f"Category: {cfg['label']} ({cfg['brand']})")
    print(f"Data: {len(df):,} rows from {data_path.relative_to(PROJECT_ROOT)}")
    print(f"Channels: {', '.join(cfg['channels'])}")
    print(f"Controls used: {', '.join(controls) or 'none'}")
    if dropped:
        print(f"Controls left out (same in every market, absorbed by the weekly "
              f"baseline): {', '.join(dropped)}")
    print(f"CPU cores on this machine: {os.cpu_count()}")

    input_data = build_input_data(cfg, df, controls)
    # Default settings throughout. Because the outcome isn't revenue, Meridian's
    # default prior expects paid media to drive about 40% of the outcome
    # (standard deviation 20%). The true share in this data is about 21%.
    mmm = model.Meridian(input_data=input_data, model_spec=spec.ModelSpec())
    print(f"Meridian sees {mmm.n_geos} markets, {mmm.n_times} weeks, "
          f"{mmm.n_media_channels} media channels.\n")

    start = time.perf_counter()
    mmm.sample_prior(PRIOR_DRAWS, seed=SEED)
    prior_seconds = time.perf_counter() - start
    print(f"Prior sampling ({PRIOR_DRAWS} draws): {prior_seconds:.0f} seconds\n")

    print("Short sampling run (timing only):")
    start = time.perf_counter()
    mmm.sample_posterior(**QUICK_RUN, seed=SEED,
                         progress_callback=progress.TqdmProgressBar())
    quick_seconds = time.perf_counter() - start

    # Rough linear scale-up by total sampler steps. Setup and compile time
    # inflate it; harder-to-explore stretches of the full run could deflate it.
    estimate_minutes = quick_seconds * steps(FULL_RUN) / steps(QUICK_RUN) / 60
    print(f"\nShort run: {quick_seconds / 60:.1f} minutes for "
          f"{QUICK_RUN['n_chains']} chains x "
          f"{QUICK_RUN['n_adapt'] + QUICK_RUN['n_burnin'] + QUICK_RUN['n_keep']} steps")
    print(f"Rough estimate for a full fit ({FULL_RUN['n_chains']} chains x "
          f"{FULL_RUN['n_adapt'] + FULL_RUN['n_burnin'] + FULL_RUN['n_keep']} steps): "
          f"about {estimate_minutes:.0f} minutes")
    print("Nothing was saved. This run was only for timing.")


if __name__ == "__main__":
    main()
