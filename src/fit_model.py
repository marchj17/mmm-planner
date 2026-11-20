"""Fit Google's Meridian model to one category's simulated data.

This runs in the GitHub codespace, not on the Mac: current Meridian needs
TensorFlow 2.21, which has no Intel Mac build (see requirements-fit.txt).

Run from the project folder, with the codespace's virtual environment active:

    python src/fit_model.py --category financial_services --quick
    python src/fit_model.py --category financial_services
    python src/fit_model.py --category financial_services --diagnostics-only

--quick           Runs every step with a very short sampling run (a few minutes),
                  so problems show up before the long run. Its numbers are NOT
                  usable estimates. Output: models/<category>/quick_test/
(no option)       The full fit (about 2 hours on a 2-core codespace).
                  Output: models/<category>/
--diagnostics-only  Reloads the saved full fit and rewrites the diagnostics,
                  without refitting.
"""

import argparse
import json
import os
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import meridian
import pandas as pd
from meridian.analysis import analyzer, summarizer, visualizer
from meridian.analysis.review import reviewer
from meridian.data import data_frame_input_data_builder
from meridian.model import model, progress, spec
from meridian.schema.serde import meridian_serde

from simulate import load_category  # same config reader the simulator uses

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Sampling settings used in Meridian's getting-started notebook. A "chain" is
# one independent run of the sampler. "Adapt" and "burn-in" steps tune the
# sampler and are thrown away; "keep" steps become the estimates.
FULL_RUN = dict(n_chains=10, n_adapt=1000, n_burnin=500, n_keep=1000)
# A short run for testing the pipeline and timing it.
QUICK_RUN = dict(n_chains=2, n_adapt=100, n_burnin=50, n_keep=100)
PRIOR_DRAWS = 500
SEED = 20261118
MODEL_FILE = "meridian_model.binpb"
BACKUP_MODEL_FILE = "meridian_model.pkl"


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Saving and loading
# ---------------------------------------------------------------------------

def save_model(mmm, out_dir):
    """Save the fitted model. Uses Meridian's recommended format, and falls
    back to its older (deprecated) format if that fails, so a long fit is
    never lost to a saving error."""
    path = out_dir / MODEL_FILE
    try:
        meridian_serde.save_meridian(mmm, str(path))
    except Exception:  # noqa: BLE001 - fall back rather than lose the fit
        traceback.print_exc()
        print("Recommended save format failed; using the backup format instead.")
        path = out_dir / BACKUP_MODEL_FILE
        model.save_mmm(mmm, str(path))
    print(f"Model saved: {path.relative_to(PROJECT_ROOT)} "
          f"({path.stat().st_size / 1e6:.1f} MB)")
    return path


def load_model(out_dir):
    path = out_dir / MODEL_FILE
    if path.exists():
        return meridian_serde.load_meridian(str(path))
    backup = out_dir / BACKUP_MODEL_FILE
    if backup.exists():
        return model.load_mmm(str(backup))
    raise SystemExit(f"No saved model in {out_dir.relative_to(PROJECT_ROOT)}. "
                     "Run the full fit first.")


# ---------------------------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------------------------

def write_diagnostics(mmm, out_dir, info):
    """Write Meridian's diagnostics: a readable text summary, CSV tables and
    HTML charts. Each step runs on its own, so one failure doesn't stop the
    rest (and never touches the saved model)."""
    charts_dir = out_dir / "diagnostics"
    charts_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"{k}: {v}" for k, v in info.items()]
    failures = []
    an = analyzer.Analyzer(mmm)

    def attempt(label, func):
        print(f"  {label} ...", flush=True)
        try:
            func()
        except Exception as err:  # noqa: BLE001 - report and carry on
            failures.append(label)
            print(f"  FAILED: {label}: {type(err).__name__}: {err}")
            traceback.print_exc()

    def rhat():
        # R-hat compares the chains with each other. Near 1.0 means they agree.
        table = an.rhat_summary()
        table.to_csv(out_dir / "rhat_summary.csv")
        lines.extend(["", "== Convergence (R-hat; Meridian flags values above 1.2) ==",
                      table.to_string()])

    def health():
        summary = reviewer.ModelReviewer(mmm).run()
        summary.output_model_health_card(filename="health_card.html",
                                         filepath=str(charts_dir))
        lines.extend(["", "== Meridian's health checks ==", repr(summary)])

    def metrics():
        ds = an.summary_metrics()
        ds.to_dataframe().reset_index().to_csv(out_dir / "summary_metrics.csv",
                                               index=False)
        post = ds.sel(distribution="posterior") if "distribution" in ds.dims else ds
        lines.extend(["", "== Estimates (posterior; ci = credible interval) =="])
        shown = 0
        for name in ["pct_of_contribution", "roi", "mroi", "cpik"]:
            if name in post:
                lines.extend(["", name, post[name].to_pandas().round(4).to_string()])
                shown += 1
        if not shown:
            lines.append("Variables available: " + ", ".join(post.data_vars))

    attempt("R-hat summary", rhat)
    attempt("health checks", health)
    attempt("summary metrics", metrics)
    attempt("R-hat chart", lambda: visualizer.ModelDiagnostics(mmm)
            .plot_rhat_boxplot().save(str(charts_dir / "rhat_boxplot.html")))
    attempt("prior vs. posterior chart", lambda: visualizer.ModelDiagnostics(mmm)
            .plot_prior_and_posterior_distribution()
            .save(str(charts_dir / "prior_vs_posterior_roi.html")))
    attempt("model fit chart", lambda: visualizer.ModelFit(mmm)
            .plot_model_fit().save(str(charts_dir / "model_fit.html")))
    attempt("results summary report", lambda: summarizer.Summarizer(mmm)
            .output_model_results_summary("model_results_summary.html",
                                          str(charts_dir)))

    lines.extend(["", "Steps that failed: " + (", ".join(failures) or "none")])
    (out_dir / "fit_summary.txt").write_text("\n".join(lines) + "\n")
    print(f"Diagnostics written to {out_dir.relative_to(PROJECT_ROOT)}/ "
          f"({len(failures)} failed)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def steps(run):
    return run["n_chains"] * (run["n_adapt"] + run["n_burnin"] + run["n_keep"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--category", default="financial_services")
    parser.add_argument("--config", default=PROJECT_ROOT / "config" / "categories.yaml")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true",
                      help="test every step with a very short run")
    mode.add_argument("--diagnostics-only", action="store_true",
                      help="reload the saved full fit and rewrite diagnostics")
    args = parser.parse_args()

    cfg = load_category(args.config, args.category)
    out_dir = PROJECT_ROOT / "models" / args.category
    if args.quick:
        out_dir = out_dir / "quick_test"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.diagnostics_only:
        info_path = out_dir / "fit_info.json"
        info = json.loads(info_path.read_text()) if info_path.exists() else {}
        info["diagnostics rewritten"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        write_diagnostics(load_model(out_dir), out_dir, info)
        return

    run = QUICK_RUN if args.quick else FULL_RUN
    data_path = PROJECT_ROOT / "data" / args.category / "simulated_data.csv"
    df = pd.read_csv(data_path)
    controls, dropped = geo_varying_controls(df, list(cfg["controls"]))

    print(f"Category: {cfg['label']} ({cfg['brand']})")
    print(f"Mode: {'QUICK TEST (estimates not usable)' if args.quick else 'full fit'}")
    print(f"Data: {len(df):,} rows from {data_path.relative_to(PROJECT_ROOT)}")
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
    print(f"Prior sampling ({PRIOR_DRAWS} draws): {time.perf_counter() - start:.0f} seconds\n")

    steps_per_chain = run["n_adapt"] + run["n_burnin"] + run["n_keep"]
    print(f"Posterior sampling: {run['n_chains']} chains x {steps_per_chain} steps")
    start = time.perf_counter()
    mmm.sample_posterior(**run, seed=SEED, progress_callback=progress.TqdmProgressBar())
    fit_minutes = (time.perf_counter() - start) / 60
    print(f"\nSampling took {fit_minutes:.1f} minutes.")

    info = {
        "category": f"{cfg['label']} ({cfg['brand']})",
        "mode": "QUICK TEST: estimates not usable" if args.quick else "full fit",
        "fitted": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "meridian version": meridian.__version__,
        "sampling": f"{run['n_chains']} chains; adapt {run['n_adapt']}, "
                    f"burn-in {run['n_burnin']}, keep {run['n_keep']}; "
                    f"{PRIOR_DRAWS} prior draws; seed {SEED}",
        "sampling minutes": round(fit_minutes, 1),
        "cpu cores": os.cpu_count(),
        "controls used": ", ".join(controls) or "none",
        "controls left out": ", ".join(dropped) or "none",
        "priors": "Meridian defaults (total paid media contribution prior: "
                  "mean 40%, sd 20%)",
    }
    (out_dir / "fit_info.json").write_text(json.dumps(info, indent=2) + "\n")

    save_model(mmm, out_dir)  # save before anything else can go wrong
    print("\nWriting diagnostics:")
    write_diagnostics(mmm, out_dir, info)

    if args.quick:
        estimate = fit_minutes * steps(FULL_RUN) / steps(QUICK_RUN)
        print(f"\nRough estimate for the full fit: about {estimate:.0f} minutes "
              f"of sampling, plus a few minutes for diagnostics.")


if __name__ == "__main__":
    main()
