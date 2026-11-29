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
(no option)       The full fit (about 30 minutes on a 2-core codespace).
                  Output: models/<category>/
--diagnostics-only  Reloads the saved full fit and rewrites the diagnostics,
                  without refitting.
--target-accept X Makes the sampler take smaller, more careful steps (Meridian's
                  default is 0.85; higher means smaller steps). Used to check
                  whether divergences are distorting the results. Output goes
                  to models/<category>/target_accept_X/ so earlier fits are kept.
                  Combine with --diagnostics-only to reload that fit.
--aks             Uses Meridian's Automatic Knot Selection: instead of a separate
                  baseline for every week, the baseline bends only at a smaller
                  set of weeks chosen from the data. Google's docs recommend
                  starting with this. Every control is included, because a
                  national one (like the sign-up bonus) is no longer absorbed by
                  weekly effects. Output goes to models/<category>/aks/.
--calibrate       Uses the category's lift test results (data/<category>/
                  lift_tests.json, from src/lift_test.py) as the ROI prior for
                  the tested channels, adjusted the way Meridian's calibration
                  tool does. Every other channel keeps exactly the prior
                  Meridian uses by default. Output folder gets "_calibrated"
                  (e.g., models/<category>/aks_calibrated/).
--raw-lift-test   With --calibrate: skip Meridian's adjustments and use the
                  test's raw standard error. Output folder gets "_raw".
--long            Samples twice as long (2,000 tuning steps, 1,000 burn-in and
                  2,000 kept draws per chain), to check whether a fit that
                  didn't converge just needed more steps. Output folder gets
                  "_long".
"""

import argparse
import json
import os
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import arviz as az
import meridian
from meridian import constants
from meridian.model import prior_distribution
import numpy as np
import pandas as pd
from immutabledict import immutabledict  # installed with Meridian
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
# Twice the tuning and twice the kept draws, for a model whose chains mix slowly.
LONG_RUN = dict(n_chains=10, n_adapt=2000, n_burnin=1000, n_keep=2000)
PRIOR_DRAWS = 500
SEED = 20261118
MODEL_FILE = "meridian_model.binpb"
BACKUP_MODEL_FILE = "meridian_model.pkl"
MERIDIAN_DEFAULT_TARGET_ACCEPT = 0.85  # set by the sampler Meridian uses
# The model's sampled parameters, as listed in Meridian's R-hat summary.
CORE_PARAMS = ["alpha_m", "beta_gm", "beta_m", "ec_m", "eta_m", "gamma_c", "gamma_gc",
               "knot_values", "mu_t", "roi_m", "sigma", "tau_g", "xi_c"]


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


def describe_knots(mmm, df):
    """Where the model's baseline is allowed to bend ("knots")."""
    try:
        locations = [int(i) for i in np.asarray(mmm.knot_info.knot_locations)]
    except Exception as err:  # noqa: BLE001 - informational only, never stop a fit
        return f"could not read ({type(err).__name__}: {err})"
    weeks = sorted(df["time"].unique())
    if len(locations) == len(weeks):
        return f"{len(locations)} (one per week)"
    return f"{len(locations)}, at weeks starting " + ", ".join(weeks[i] for i in locations)


# Settings Meridian's CalibrationBuilder uses for its adjustments (docs [M13]).
CALIBRATION_HALF_LIFE_WEEKS = 52
CALIBRATION_ALPHA, CALIBRATION_MAX_LAG = 0.5, 8


def meridian_adjusted(test, df):
    """Adjust an experiment's result the way Meridian's CalibrationBuilder does.

    Meridian widens the standard error when the experiment differs from the
    modeled channel in spend rate, recency or duration, and scales the mean for
    duration (from "Set custom ROI priors using past experiments"):
      sd_adj   = sd * sqrt(1 + tau_spend + tau_recency + tau_duration)
      mean_adj = mean / p
    """
    ch = test["channel"]
    start, end = pd.Timestamp(test["test_start"]), pd.Timestamp(test["test_end"])
    test_days = (end - start).days + 1
    weeks = pd.to_datetime(pd.Series(df["time"].unique()))
    model_days = len(weeks) * 7

    # Spend rate: the experiment's average daily spend vs. the channel's over
    # the whole modeled period.
    exp_daily = test["spend_withheld"] / test_days
    channel_daily = df[f"{ch}_spend"].sum() / model_days
    r = min(exp_daily, channel_daily) / max(exp_daily, channel_daily)
    tau_spend = (1 - r) / r

    # Recency: weeks from the experiment's end to the last modeled date.
    last_modeled = weeks.max() + pd.Timedelta(days=6)
    w = max((last_modeled - end).days / 7, 0.0)
    lam = 0.5 ** (w / CALIBRATION_HALF_LIFE_WEEKS)
    tau_recency = (1 - lam) / lam

    # Duration: share of carryover weights that fall inside the experiment.
    d, lag = round(test_days / 7), CALIBRATION_MAX_LAG
    weights = CALIBRATION_ALPHA ** np.arange(lag + 1)
    if d <= lag + 1:
        p = weights[:d].sum() / weights.sum()
    else:
        p = (weights.sum() + (CALIBRATION_ALPHA ** np.arange(lag + 1, d)).sum()) / weights.sum()
    p = max(p, 1e-6)
    tau_duration = max((1 - p) / p, 0.0)

    mean = test["measured_roi"] / p
    sd = test["standard_error"] * np.sqrt(1 + tau_spend + tau_recency + tau_duration)
    note = (f"Meridian adjustments: spend ratio {r:.2f} (tau {tau_spend:.2f}), "
            f"{w:.1f} weeks before data end (tau {tau_recency:.3f}), duration p {p:.3f}; "
            f"raw {test['measured_roi']:.4f} ± {test['standard_error']:.4f}")
    return mean, sd, note


def calibrated_roi_prior(cfg, df, lift_tests, adjust=True):
    """ROI priors: lift test results for tested channels, Meridian's default for the rest.

    When the outcome isn't revenue, Meridian's default gives every channel the
    same ROI prior, sized so media drives P_MEAN (40%) of the outcome with
    sd P_SD (20%). This rebuilds that exact prior with Meridian's own formula
    (`_get_total_media_contribution_prior` in prior_distribution.py, v2.2.0),
    then swaps in a lift test's result where one exists, adjusted the way
    Meridian's CalibrationBuilder does unless `adjust` is False.
    Returns the prior and a readable description of it.
    """
    channels = list(cfg["channels"])
    kpi = float(df[cfg["outcome"]].sum())
    spend = np.array([df[f"{ch}_spend"].sum() for ch in channels], dtype=float)
    default_mean = constants.P_MEAN * kpi / spend.sum()
    default_sd = constants.P_SD * kpi / np.sqrt(np.sum(spend ** 2))
    means, sds = [default_mean] * len(channels), [default_sd] * len(channels)
    sources = ["default"] * len(channels)
    for test in lift_tests:
        i = channels.index(test["channel"])
        source = f"lift test {test['test_start']} to {test['test_end']}"
        if adjust:
            means[i], sds[i], note = meridian_adjusted(test, df)
            source += f"; {note}"
        else:
            means[i], sds[i] = test["measured_roi"], test["standard_error"]
            source += "; raw result, no adjustments"
        sources[i] = source
    prior = prior_distribution.PriorDistribution(
        roi_m=prior_distribution.lognormal_dist_from_mean_std(means, sds))
    unit = cfg["outcome_unit"]
    lines = [f"{ch}: ROI prior mean {m:.4f} sd {s:.4f} {unit}s per $ "
             f"(about ${1 / m:,.0f} per {unit}; {src})"
             for ch, m, s, src in zip(channels, means, sds, sources)]
    return prior, lines


def build_input_data(cfg, df, controls):
    """Turn the simulated CSV into Meridian's input format."""
    channels = list(cfg["channels"])
    builder = data_frame_input_data_builder.DataFrameInputDataBuilder(
        # Most categories count things (accounts, quotes); retail's outcome is sales dollars.
        kpi_type=cfg.get("kpi_type", "non_revenue"),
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
    an = analyzer.Analyzer(model_context=mmm.model_context,
                           inference_data=mmm.inference_data)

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

    def sampler_health():
        # Divergences: steps where the sampler's simulation broke down. Meridian
        # stores one true/false flag per kept draw per chain.
        idata = mmm.inference_data
        diverging = idata.sample_stats["diverging"]
        n_div, n_draws = int(diverging.values.sum()), int(diverging.size)
        # Effective sample size: how many independent draws the correlated
        # draws are worth. Vehtari et al. (2021) recommend more than 400.
        params = [p for p in CORE_PARAMS if p in idata.posterior]
        bulk = az.ess(idata, var_names=params, method="bulk")
        tail = az.ess(idata, var_names=params, method="tail")
        table = pd.DataFrame({
            "min_bulk_ess": {p: float(bulk[p].min()) for p in params},
            "min_tail_ess": {p: float(tail[p].min()) for p in params},
        }).round(0)
        table.to_csv(out_dir / "ess_summary.csv")
        lines.extend([
            "", "== Sampler health ==",
            f"Divergences in kept draws: {n_div:,} of {n_draws:,} ({n_div / n_draws:.2%})",
            "", "Effective sample size, lowest value in each parameter group "
                "(recommended: above 400)", table.to_string()])

    def health():
        summary = reviewer.ModelReviewer(model_context=mmm.model_context,
                                         inference_data=mmm.inference_data).run()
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
    attempt("divergences and effective sample size", sampler_health)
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
    parser.add_argument("--target-accept", type=float,
                        help=f"sampler target acceptance (default "
                             f"{MERIDIAN_DEFAULT_TARGET_ACCEPT}); higher = smaller steps")
    parser.add_argument("--aks", action="store_true",
                        help="use Meridian's Automatic Knot Selection for the baseline")
    parser.add_argument("--calibrate", action="store_true",
                        help="use lift test results as ROI priors for tested channels")
    parser.add_argument("--raw-lift-test", action="store_true",
                        help="with --calibrate: use the test's raw standard error, without "
                             "Meridian's adjustments (output folder gets '_raw')")
    parser.add_argument("--long", action="store_true",
                        help="sample twice as long (for slow-mixing models)")
    args = parser.parse_args()
    if args.raw_lift_test and not args.calibrate:
        raise SystemExit("--raw-lift-test only makes sense with --calibrate.")
    if args.long and args.quick:
        raise SystemExit("--long and --quick can't be used together.")

    cfg = load_category(args.config, args.category)
    out_dir = PROJECT_ROOT / "models" / args.category
    if args.quick:
        out_dir = out_dir / "quick_test"
    else:
        parts = ((["aks"] if args.aks else [])
                 + (["calibrated"] if args.calibrate else [])
                 + (["raw"] if args.raw_lift_test else [])
                 + (["long"] if args.long else [])
                 + ([f"target_accept_{args.target_accept:g}"]
                    if args.target_accept is not None else []))
        if parts:
            out_dir = out_dir / "_".join(parts)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.diagnostics_only:
        info_path = out_dir / "fit_info.json"
        info = json.loads(info_path.read_text()) if info_path.exists() else {}
        info["diagnostics rewritten"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        write_diagnostics(load_model(out_dir), out_dir, info)
        return

    run = QUICK_RUN if args.quick else LONG_RUN if args.long else FULL_RUN
    data_path = PROJECT_ROOT / "data" / args.category / "simulated_data.csv"
    df = pd.read_csv(data_path)
    if args.aks:
        # With fewer knots, a national control is no longer absorbed by weekly
        # effects, and the sign-up bonus affects both spending and accounts.
        controls, dropped = list(cfg["controls"]), []
    else:
        controls, dropped = geo_varying_controls(df, list(cfg["controls"]))
    baseline = ("automatic knot selection" if args.aks
                else "one baseline per week (Meridian's default for geo models)")

    print(f"Category: {cfg['label']} ({cfg['brand']})")
    print(f"Mode: {'QUICK TEST (estimates not usable)' if args.quick else 'full fit'}")
    print(f"Baseline: {baseline}")
    print(f"Data: {len(df):,} rows from {data_path.relative_to(PROJECT_ROOT)}")
    print(f"Controls used: {', '.join(controls) or 'none'}")
    if dropped:
        print(f"Controls left out (same in every market, absorbed by the weekly "
              f"baseline): {', '.join(dropped)}")
    print(f"CPU cores on this machine: {os.cpu_count()}")

    input_data = build_input_data(cfg, df, controls)
    # Default settings unless --calibrate. When the outcome isn't revenue,
    # Meridian's default prior expects paid media to drive about 40% of the
    # outcome (standard deviation 20%). For revenue, each channel's ROI prior is
    # LogNormal(0.2, 0.9) (prior_distribution.py, v2.2.0).
    spec_kwargs = {"enable_aks": args.aks}
    if cfg.get("kpi_type") == "revenue":
        priors_note = ("Meridian defaults (revenue outcome: ROI prior LogNormal(0.2, 0.9) "
                       "on every channel, median $1.22 of sales per $1)")
    else:
        priors_note = "Meridian defaults (total paid media contribution prior: mean 40%, sd 20%)"
    if args.calibrate and cfg.get("kpi_type") == "revenue":
        # calibrated_roi_prior rebuilds the count-outcome default for untested channels.
        raise SystemExit("--calibrate isn't set up for revenue outcomes yet.")
    if args.calibrate:
        tests_path = PROJECT_ROOT / "data" / args.category / "lift_tests.json"
        if not tests_path.exists():
            raise SystemExit(f"No {tests_path.relative_to(PROJECT_ROOT)}. "
                             f"Run src/lift_test.py --category {args.category} first.")
        tests = json.loads(tests_path.read_text())["tests"]
        spec_kwargs["prior"], prior_lines = calibrated_roi_prior(
            cfg, df, tests, adjust=not args.raw_lift_test)
        priors_note = "Calibrated ROI priors: " + "; ".join(prior_lines)
        print("ROI priors (calibrated):\n  " + "\n  ".join(prior_lines))
    mmm = model.Meridian(input_data=input_data, model_spec=spec.ModelSpec(**spec_kwargs))
    print(f"Meridian sees {mmm.n_geos} markets, {mmm.n_times} weeks, "
          f"{mmm.n_media_channels} media channels.")
    knots = describe_knots(mmm, df)
    print(f"Baseline knots: {knots}\n")

    start = time.perf_counter()
    mmm.sample_prior(PRIOR_DRAWS, seed=SEED)
    print(f"Prior sampling ({PRIOR_DRAWS} draws): {time.perf_counter() - start:.0f} seconds\n")

    steps_per_chain = run["n_adapt"] + run["n_burnin"] + run["n_keep"]
    target_accept = args.target_accept or MERIDIAN_DEFAULT_TARGET_ACCEPT
    print(f"Posterior sampling: {run['n_chains']} chains x {steps_per_chain} steps, "
          f"target acceptance {target_accept}")
    extra = {}
    if args.target_accept is not None:
        # Only this one setting changes; the sampler keeps its other defaults.
        # Meridian's sampler is compiled ahead of time, and settings fixed at
        # compile time must be hashable, so a plain dict won't work here.
        extra["dual_averaging_kwargs"] = immutabledict(
            {"target_accept_prob": args.target_accept})
    start = time.perf_counter()
    mmm.sample_posterior(**run, seed=SEED, progress_callback=progress.TqdmProgressBar(),
                         **extra)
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
        "sampler target acceptance": target_accept,
        "sampling minutes": round(fit_minutes, 1),
        "cpu cores": os.cpu_count(),
        "baseline": baseline,
        "baseline knots": knots,
        "controls used": ", ".join(controls) or "none",
        "controls left out": ", ".join(dropped) or "none",
        "priors": priors_note,
    }
    (out_dir / "fit_info.json").write_text(json.dumps(info, indent=2) + "\n")

    save_model(mmm, out_dir)  # save before anything else can go wrong
    print("\nWriting diagnostics:")
    write_diagnostics(mmm, out_dir, info)

    if args.quick:
        # Chains run together as one batch, so time grows mainly with steps per
        # chain. Measured on Fit 1: the full run took about 13x the quick run.
        per_chain = (steps(FULL_RUN) / FULL_RUN["n_chains"]) / (
            steps(QUICK_RUN) / QUICK_RUN["n_chains"])
        print(f"\nRough estimate for the full fit: {fit_minutes * per_chain:.0f}-"
              f"{fit_minutes * per_chain * 1.5:.0f} minutes of sampling, plus a few "
              f"minutes for diagnostics.")


if __name__ == "__main__":
    main()
