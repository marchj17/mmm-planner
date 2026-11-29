"""Generate a simulated media dataset for one category preset.

Run from the project folder, with the virtual environment active:

    python src/simulate.py --category financial_services

It reads the category's settings from config/categories.yaml and writes:
  data/<category>/simulated_data.csv       one row per market per week
  data/<category>/ground_truth.json        the true channel effects
  data/<category>/true_response_curves.csv the true outcome at each spend level
  figures/<category>/*.png                 charts to sanity-check the data

The media effect uses the same equations as Google Meridian (geometric adstock,
then a Hill saturation curve, with media scaled per person and by the channel
median). That makes this a best case for the model: its assumptions are exactly
true here, which is never the case with real data.
"""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import yaml

matplotlib.use("Agg")  # draw charts to files, not to a window
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEEKS_PER_YEAR = 52


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def load_category(config_path, name):
    """Return one category's settings merged with the shared defaults."""
    with open(config_path) as f:
        config = yaml.safe_load(f)
    categories = config["categories"]
    if name not in categories:
        raise SystemExit(f"Unknown category '{name}'. Options: {', '.join(categories)}")
    category = categories[name]
    if category.get("status") != "active":
        raise SystemExit(f"Category '{name}' is still a draft in the config.")
    return {**config["defaults"], **category, "key": name}


# ---------------------------------------------------------------------------
# Meridian-style media transforms
# ---------------------------------------------------------------------------

def geometric_adstock(x, decay, max_lag):
    """Carryover: a weighted average of this week and the past `max_lag` weeks.

    Weights are decay**0, decay**1, ..., decay**max_lag, divided by their sum,
    which is Meridian's adstock formula. `x` has shape (markets, weeks).
    Weeks before the data starts count as zero.
    """
    weights = decay ** np.arange(max_lag + 1)
    n_weeks = x.shape[1]
    out = np.zeros_like(x, dtype=float)
    for lag, w in enumerate(weights):
        out[:, lag:] += w * x[:, : n_weeks - lag]
    return out / weights.sum()


def hill(x, ec, slope):
    """Saturation: rises from 0 toward 1; equals 0.5 when x == ec."""
    x = np.maximum(x, 0.0)
    return x**slope / (x**slope + ec**slope)


def media_response(impressions, population, median_per_person, decay, ec, slope, max_lag):
    """Hill(Adstock(scaled impressions)), with Meridian's media scaling."""
    scaled = impressions / population[:, None] / median_per_person
    return hill(geometric_adstock(scaled, decay, max_lag), ec, slope)


# ---------------------------------------------------------------------------
# Building blocks of the simulated world
# ---------------------------------------------------------------------------

def make_markets(cfg, rng):
    """Fictional markets with different population sizes, largest first.

    Sizes are random (lognormal with `size_spread`) unless the category gives
    fixed `shares`, one per market (e.g., to mimic one dominant market and a
    tail of small ones).
    """
    n = cfg["n_geos"]
    if "shares" in cfg["geos"]:
        shares = np.sort(np.asarray(cfg["geos"]["shares"], dtype=float))[::-1]
        if len(shares) != n:
            raise SystemExit(f"geos.shares has {len(shares)} values but n_geos is {n}.")
        raw = shares
    else:
        raw = np.sort(rng.lognormal(0.0, cfg["geos"]["size_spread"], n))[::-1]
    population = np.round(cfg["geos"]["total_population"] * raw / raw.sum()).astype(int)
    names = [f"market_{i + 1:02d}" for i in range(n)]
    return names, population


def seasonality(week_of_year, bumps, monthly_index=None):
    """1.0 plus a smooth bump around each seasonal peak (wraps around year end).

    If `monthly_index` (12 values, January first) is given, the result is also
    multiplied by it, read smoothly week by week: straight lines between the
    middles of the months, wrapping from December to January.
    """
    season = np.ones(len(week_of_year))
    for bump in bumps:
        distance = np.abs(week_of_year - bump["peak_week"])
        distance = np.minimum(distance, WEEKS_PER_YEAR - distance)
        season += bump["size"] * np.exp(-0.5 * (distance / bump["width"]) ** 2)
    if monthly_index is not None:
        index = np.asarray(monthly_index, dtype=float)
        index = index / index.mean()
        position = (week_of_year - 0.5) * 12 / WEEKS_PER_YEAR      # 0 to 12, in months
        centers = np.arange(-1, 13) + 0.5                         # month middles, wrapped
        values = np.r_[index[-1], index, index[0]]
        season = season * np.interp(position, centers, values)
    return season


def window_flags(week_of_year, windows):
    """1 in weeks that fall inside any of the yearly windows, else 0."""
    flags = np.zeros(len(week_of_year))
    for w in windows:
        inside = (week_of_year >= w["start_week"]) & (week_of_year < w["start_week"] + w["length"])
        flags[inside] = 1.0
    return flags


def market_window_flags(n_geos, n_weeks, settings, rng):
    """Short events at different times in different markets (e.g., a rival's promotion)."""
    flags = np.zeros((n_geos, n_weeks))
    n_years = int(np.ceil(n_weeks / WEEKS_PER_YEAR))
    for g in range(n_geos):
        for year in range(n_years):
            for _ in range(settings["windows_per_year"]):
                start = year * WEEKS_PER_YEAR + rng.integers(0, WEEKS_PER_YEAR - settings["length"])
                flags[g, start : start + settings["length"]] = 1.0
    return flags


def market_step_flags(n_geos, n_weeks, settings, rng):
    """A lasting change in some markets from a given week on (e.g., a rival opens a clinic)."""
    flags = np.zeros((n_geos, n_weeks))
    markets = rng.choice(n_geos, size=settings["n_markets"], replace=False)
    for g in markets:
        start = int(rng.integers(settings["earliest_week"], settings["latest_week"] + 1))
        flags[g, start:] = 1.0
    return flags


def market_wave(week_of_year, n_geos, n_weeks, settings, rng):
    """A yearly wave (e.g., respiratory illness) whose size and timing vary by year and market.

    Each season's wave is a smooth bump centered near `peak_week` of the year,
    shifted a few weeks at random each season and a little in each market,
    with a random severity per season and a random intensity per market.
    Scaled so a typical peak is about 1.0.
    """
    weeks = np.arange(n_weeks)
    n_seasons = int(np.ceil(n_weeks / WEEKS_PER_YEAR)) + 1  # one more, for a wave at the end
    first_week = int(week_of_year[0])
    severity = rng.lognormal(0.0, settings["season_severity_spread"], n_seasons)
    season_shift = rng.normal(0.0, settings["season_timing_spread_weeks"], n_seasons)
    market_shift = rng.normal(0.0, settings["market_timing_spread_weeks"], n_geos)
    market_intensity = rng.lognormal(0.0, settings["market_intensity_spread"], n_geos)
    wave = np.zeros((n_geos, n_weeks))
    for s in range(n_seasons):
        peak = s * WEEKS_PER_YEAR + settings["peak_week"] - first_week + season_shift[s]
        for g in range(n_geos):
            distance = weeks - (peak + market_shift[g])
            wave[g] += severity[s] * np.exp(-0.5 * (distance / settings["width_weeks"]) ** 2)
    return wave * market_intensity[:, None]


def market_drift(n_geos, n_weeks, settings, rng):
    """A slow up-and-down in each market (e.g., local home sales vs. normal).

    Each market follows its own smooth random path (an AR(1) series) that loses
    half of any shock in `half_life_weeks`, with standard deviation `sd`
    (0.10 = typically 10% above or below normal). Markets move independently.
    """
    rho = 0.5 ** (1 / settings["half_life_weeks"])
    path = np.zeros((n_geos, n_weeks))
    path[:, 0] = rng.normal(0.0, 1.0, n_geos)
    for t in range(1, n_weeks):
        path[:, t] = rho * path[:, t - 1] + np.sqrt(1 - rho ** 2) * rng.normal(0.0, 1.0, n_geos)
    return settings["sd"] * path


CONTROL_TYPES = ("national_windows", "market_windows", "market_step", "market_wave",
                 "market_drift")


def make_controls(cfg, week_of_year, n_geos, n_weeks, rng):
    """Every non-media factor as a (markets x weeks) array, in config order."""
    controls = {}
    for name, spec in cfg["controls"].items():
        kind = spec["type"]
        if kind == "national_windows":
            values = np.tile(window_flags(week_of_year, spec["windows"]), (n_geos, 1))
        elif kind == "market_windows":
            values = market_window_flags(n_geos, n_weeks, spec, rng)
        elif kind == "market_step":
            values = market_step_flags(n_geos, n_weeks, spec, rng)
        elif kind == "market_wave":
            values = market_wave(week_of_year, n_geos, n_weeks, spec, rng)
        elif kind == "market_drift":
            values = market_drift(n_geos, n_weeks, spec, rng)
        else:
            raise SystemExit(f"Unknown control type '{kind}' for {name}. "
                             f"Options: {', '.join(CONTROL_TYPES)}")
        controls[name] = values
    return controls


def ar1_noise(n_geos, n_weeks, sd, rng, persistence=0.6):
    """Week-to-week wobble that drifts rather than jumping (mean about 1)."""
    shocks = rng.normal(0.0, sd * np.sqrt(1 - persistence**2), (n_geos, n_weeks))
    e = np.zeros((n_geos, n_weeks))
    e[:, 0] = rng.normal(0.0, sd, n_geos)
    for t in range(1, n_weeks):
        e[:, t] = persistence * e[:, t - 1] + shocks[:, t]
    return np.exp(e - sd**2 / 2)


def make_spend(ch, population, season, driver, n_weeks, rng):
    """Weekly spend by market for one channel, scaled to its annual budget.

    Markets get different spend per person, and each market's spend moves on
    its own schedule. Without that market-to-market variation the model could
    not tell media apart from the national ups and downs.

    `driver` is the (markets x weeks) non-media factor that pushes spending up
    (the category's `spend_driver`), or zeros. A channel's `driver_spend_boost`
    of 1.3 means 30% more spend when the driver is at 1.
    """
    n_geos = len(population)
    market_intensity = rng.lognormal(0.0, ch["geo_spread"], n_geos)

    if ch["pattern"] == "always_on":
        pattern = np.ones((n_geos, n_weeks))
    elif ch["pattern"] == "demand_following":
        pattern = np.tile(season / season.mean(), (n_geos, 1))
    elif ch["pattern"] == "flighted":
        # On/off flights. Each flight runs a week longer or shorter at random,
        # so schedules don't land on the same calendar weeks every year.
        pattern = np.zeros((n_geos, n_weeks))
        cycle = ch["flight_on_weeks"] + ch["flight_off_weeks"]
        for g in range(n_geos):
            week = -int(rng.integers(0, cycle))  # random starting point per market
            on = True
            while week < n_weeks:
                base_length = ch["flight_on_weeks"] if on else ch["flight_off_weeks"]
                length = base_length + int(rng.integers(-1, 2))
                if on:
                    pattern[g, max(week, 0) : max(week + length, 0)] = 1.0
                week += length
                on = not on
    else:
        raise SystemExit(f"Unknown spend pattern: {ch['pattern']}")

    boost = 1.0 + (ch.get("driver_spend_boost", 1.0) - 1.0) * driver
    raw = (population * market_intensity)[:, None] * pattern * boost
    raw *= ar1_noise(n_geos, n_weeks, ch["weekly_noise"], rng)

    total_budget = ch["annual_spend"] * n_weeks / WEEKS_PER_YEAR
    return np.round(raw * total_budget / raw.sum(), 2)


# ---------------------------------------------------------------------------
# Main simulation
# ---------------------------------------------------------------------------

def simulate(cfg):
    rng = np.random.default_rng(cfg["random_seed"])
    n_weeks, max_lag = cfg["n_weeks"], cfg["max_lag"]
    slope = cfg["hill_slope_default"]

    dates = pd.date_range(cfg["start_date"], periods=n_weeks, freq="7D")
    week_of_year = np.minimum(dates.isocalendar().week.to_numpy(), WEEKS_PER_YEAR)
    years_elapsed = np.arange(n_weeks) / WEEKS_PER_YEAR

    geo_names, population = make_markets(cfg, rng)
    n_geos = len(population)

    # Demand that would exist with no advertising at all.
    base = cfg["baseline"]
    season = seasonality(week_of_year, base.get("seasonal_bumps", []),
                         base.get("monthly_index"))
    controls = make_controls(cfg, week_of_year, n_geos, n_weeks, rng)
    market_level = rng.lognormal(0.0, base["geo_spread"], n_geos)

    baseline = (
        (population / 100_000 * base["weekly_rate_per_100k"] * market_level)[:, None]
        * ((1 + base["trend_per_year"]) ** years_elapsed * season)[None, :]
    )
    for name, values in controls.items():
        # Each factor raises or lowers baseline demand by `effect` when it's at 1.
        baseline = baseline * (1 + cfg["controls"][name]["effect"] * values)

    driver_name = cfg.get("spend_driver")
    driver = controls[driver_name] if driver_name else np.zeros((n_geos, n_weeks))

    # Media: spend, impressions, and the true effect of each channel.
    channels = {}
    for key, ch in cfg["channels"].items():
        spend = make_spend(ch, population, season, driver, n_weeks, rng)
        cpm_wobble = rng.lognormal(0.0, 0.05, spend.shape)
        impressions = np.round(spend / (ch["cpm"] * cpm_wobble) * 1000)

        per_person = impressions / population[:, None]
        median_per_person = np.median(per_person[per_person > 0])
        response = media_response(
            impressions, population, median_per_person,
            ch["true_decay"], ch["true_ec"], slope, max_lag,
        )

        # Pick the effect size so the channel delivers its true cost per outcome.
        target = spend.sum() / ch["true_cost_per_outcome"]
        effect = target / (population[:, None] * response).sum()

        channels[key] = {
            "cfg": ch, "spend": spend, "impressions": impressions,
            "median_per_person": median_per_person, "effect": effect,
            "contribution": population[:, None] * effect * response,
        }

    expected = baseline + sum(c["contribution"] for c in channels.values())
    noise = rng.normal(0.0, base["noise_cv"] * expected)
    observed = np.maximum(np.round(expected + noise), 0)

    return {
        "dates": dates, "geo_names": geo_names, "population": population,
        "controls": controls, "baseline": baseline,
        "expected": expected, "observed": observed, "channels": channels,
    }


def incremental_at(sim, key, multiplier, cfg):
    """True incremental outcome if this channel's spend were scaled by `multiplier`."""
    c = sim["channels"][key]
    response = media_response(
        c["impressions"] * multiplier, sim["population"], c["median_per_person"],
        c["cfg"]["true_decay"], c["cfg"]["true_ec"], cfg["hill_slope_default"], cfg["max_lag"],
    )
    return float((sim["population"][:, None] * c["effect"] * response).sum())


# ---------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------

def build_table(sim, cfg):
    """One row per market per week, in the shape Meridian expects."""
    n_geos, n_weeks = sim["observed"].shape
    table = pd.DataFrame({
        "time": np.tile(sim["dates"].strftime("%Y-%m-%d"), n_geos),
        "geo": np.repeat(sim["geo_names"], n_weeks),
        "population": np.repeat(sim["population"], n_weeks),
        cfg["outcome"]: sim["observed"].ravel().astype(int),
    })
    for key, c in sim["channels"].items():
        table[f"{key}_impressions"] = c["impressions"].ravel().astype(int)
        table[f"{key}_spend"] = c["spend"].ravel()
    for name, values in sim["controls"].items():
        if cfg["controls"][name]["type"] in ("market_wave", "market_drift"):
            table[name] = np.round(values.ravel(), 4)   # a continuous index
        else:
            table[name] = values.ravel().astype(int)    # on (1) or off (0)
    return table


def build_ground_truth(sim, cfg):
    n_weeks = cfg["n_weeks"]
    years = n_weeks / WEEKS_PER_YEAR
    total_outcome = float(sim["expected"].sum())
    media_total = sum(float(c["contribution"].sum()) for c in sim["channels"].values())

    # Meridian standardizes the outcome per person; record that scale so the
    # true effect sizes can be compared with Meridian's in Phase 3.
    per_person = sim["observed"] / sim["population"][:, None]
    kpi_sd = float(per_person.std())

    channels = {}
    for key, c in sim["channels"].items():
        spend = float(c["spend"].sum())
        incremental = float(c["contribution"].sum())
        bump = incremental_at(sim, key, 1.01, cfg) - incremental
        channels[key] = {
            "label": c["cfg"]["label"],
            "true_decay": c["cfg"]["true_decay"],
            "true_ec": c["cfg"]["true_ec"],
            "true_slope": cfg["hill_slope_default"],
            "effect_per_person_at_full_saturation": c["effect"],
            "effect_in_meridian_kpi_scale": c["effect"] / kpi_sd,
            "median_weekly_impressions_per_person": float(c["median_per_person"]),
            "total_spend": round(spend, 2),
            "annual_spend": round(spend / years, 2),
            "incremental_outcome": round(incremental, 1),
            "average_cost_per_incremental_outcome": round(spend / incremental, 2),
            "marginal_cost_per_incremental_outcome": round(0.01 * spend / bump, 2),
            "share_of_total_outcome": round(incremental / total_outcome, 4),
            "share_of_media_outcome": round(incremental / media_total, 4),
        }

    return {
        "category": cfg["key"],
        "brand": cfg["brand"],
        "outcome": cfg["outcome"],
        "random_seed": cfg["random_seed"],
        "n_weeks": n_weeks,
        "n_geos": cfg["n_geos"],
        "max_lag": cfg["max_lag"],
        "notes": [
            "Simulated data. Not real company data.",
            "Incremental outcome = expected outcome with the channel minus without it, "
            "over the simulated period (carryover past the last week is not counted).",
            "Average cost = total spend / incremental outcome. Marginal cost = cost of "
            "one more incremental outcome at current spend (from a 1% spend increase).",
            "true_ec is in Meridian's units: adstocked weekly impressions per person "
            "divided by the channel's median weekly impressions per person.",
        ],
        "totals": {
            "expected_outcome": round(total_outcome, 1),
            "media_driven_outcome": round(media_total, 1),
            "media_share_of_outcome": round(media_total / total_outcome, 4),
            "kpi_per_person_sd": kpi_sd,
        },
        "channels": channels,
    }


def build_response_curves(sim, cfg):
    years = cfg["n_weeks"] / WEEKS_PER_YEAR
    rows = []
    for key, c in sim["channels"].items():
        annual_spend = c["spend"].sum() / years
        for m in np.round(np.arange(0, 2.0001, 0.05), 2):
            rows.append({
                "channel": key,
                "spend_multiplier": m,
                "annual_spend": round(annual_spend * m, 2),
                "annual_incremental_outcome": round(incremental_at(sim, key, m, cfg) / years, 1),
            })
    return pd.DataFrame(rows)


# --- Charts (palette and styling follow the project's chart guidelines) ------

SURFACE, INK, INK_2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
SERIES_1, SERIES_2 = "#2a78d6", "#eb6834"
BLUE_RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def style_axis(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def national_windows(sim, cfg):
    """(label, weekly on/off flags) for each factor that runs in every market at once."""
    return [(cfg["controls"][name].get("label", name), values[0])
            for name, values in sim["controls"].items()
            if cfg["controls"][name]["type"] == "national_windows"]


def shade_windows(ax, dates, windows):
    """Light gray bands in the weeks a national factor (e.g., a promotion) ran."""
    for _, flags in windows:
        starts = np.flatnonzero(np.diff(np.r_[0, flags]) == 1)
        ends = np.flatnonzero(np.diff(np.r_[flags, 0]) == -1)
        for s, e in zip(starts, ends):
            # Each date marks the start of a week, so extend the band to cover the last week.
            ax.axvspan(dates[s], dates[e] + pd.Timedelta(days=7), color=GRID, alpha=0.6,
                       linewidth=0)


def bands_note(windows):
    """Second title line explaining the gray bands (empty if there are none)."""
    labels = [label.lower() for label, _ in windows]
    return f"\nGray bands = {' or '.join(labels)} weeks" if labels else ""


def chart_spend(sim, cfg, out_dir):
    keys = list(sim["channels"])
    windows = national_windows(sim, cfg)
    fig, axes = plt.subplots(len(keys), 1, figsize=(10, 2.0 * len(keys)), sharex=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, key in zip(axes, keys):
        c = sim["channels"][key]
        weekly = c["spend"].sum(axis=0) / 1000
        style_axis(ax)
        shade_windows(ax, sim["dates"], windows)
        ax.plot(sim["dates"], weekly, color=SERIES_1, linewidth=1.5)
        ax.set_title(f"{c['cfg']['label']}: ${c['cfg']['annual_spend'] / 1e6:.1f}M a year",
                     loc="left", fontsize=10, color=INK)
        ax.set_ylabel("$K / week", fontsize=8, color=INK_2)
        ax.set_ylim(bottom=0)
    fig.suptitle(f"{cfg['brand']}: weekly spend by channel, all markets" + bands_note(windows),
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out_dir / "spend_by_channel.png", dpi=150, facecolor=SURFACE)
    plt.close(fig)


def chart_outcome(sim, cfg, out_dir):
    windows = national_windows(sim, cfg)
    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor(SURFACE)
    style_axis(ax)
    shade_windows(ax, sim["dates"], windows)
    observed = sim["observed"].sum(axis=0)
    baseline = sim["baseline"].sum(axis=0)
    ax.plot(sim["dates"], observed, color=SERIES_1, linewidth=1.5, label="Observed (with media)")
    ax.plot(sim["dates"], baseline, color=SERIES_2, linewidth=1.5, label="True baseline (no media)")
    ax.annotate("Observed", (sim["dates"][-1], observed[-1]), xytext=(4, 0),
                textcoords="offset points", fontsize=8, color=INK_2, va="center")
    ax.annotate("Baseline", (sim["dates"][-1], baseline[-1]), xytext=(4, 0),
                textcoords="offset points", fontsize=8, color=INK_2, va="center")
    ax.set_ylim(bottom=0)
    ax.set_ylabel(f"{cfg['outcome_label']} / week", fontsize=8, color=INK_2)
    ax.legend(loc="lower left", fontsize=8, frameon=False, labelcolor=INK_2)
    ax.set_title(f"{cfg['brand']}: {cfg['outcome_label'].lower()}, all markets"
                 + bands_note(windows), loc="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out_dir / "outcome_over_time.png", dpi=150, facecolor=SURFACE)
    plt.close(fig)


def chart_response_curves(curves, truth, cfg, out_dir):
    keys = list(truth["channels"])
    fig, axes = plt.subplots(1, len(keys), figsize=(3.0 * len(keys), 3.4))
    fig.patch.set_facecolor(SURFACE)
    for ax, key in zip(axes, keys):
        t = truth["channels"][key]
        d = curves[curves["channel"] == key]
        style_axis(ax)
        ax.plot(d["annual_spend"] / 1e6, d["annual_incremental_outcome"], color=SERIES_1, linewidth=1.5)
        now = d[d["spend_multiplier"] == 1.0].iloc[0]
        ax.plot(now["annual_spend"] / 1e6, now["annual_incremental_outcome"], "o",
                color=SERIES_1, markersize=6, markeredgecolor=SURFACE, markeredgewidth=1.5)
        ax.set_title(t["label"], loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Annual spend ($M)", fontsize=8, color=INK_2)
        ax.text(0.02, 0.97,
                f"Avg cost/{cfg['outcome_unit']}: "
                f"${t['average_cost_per_incremental_outcome']:,.2f}\n"  # cents: retail costs are under $1
                f"Marginal: ${t['marginal_cost_per_incremental_outcome']:,.2f}",
                transform=ax.transAxes, fontsize=7.5, color=INK_2, va="top")
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel(f"Incremental {cfg['outcome_unit']}s / year", fontsize=8, color=INK_2)
    fig.suptitle(f"{cfg['brand']}: TRUE response curves (dot = current spend)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out_dir / "true_response_curves.png", dpi=150, facecolor=SURFACE)
    plt.close(fig)


def chart_controls(sim, cfg, out_dir):
    """Each non-media factor over time: one thin line per market, average in blue."""
    names = list(sim["controls"])
    fig, axes = plt.subplots(len(names), 1, figsize=(10, 2.2 * len(names)), sharex=True,
                             squeeze=False)
    fig.patch.set_facecolor(SURFACE)
    for ax, name in zip(axes[:, 0], names):
        spec, values = cfg["controls"][name], sim["controls"][name]
        style_axis(ax)
        for row in values:
            ax.plot(sim["dates"], row, color=AXIS, linewidth=0.8)
        ax.plot(sim["dates"], values.mean(axis=0), color=SERIES_1, linewidth=1.5)
        effect = spec["effect"]
        what = (f"sales change {effect:g}% per 1% change" if spec["type"] == "market_drift"
                else f"{effect:+.0%} to baseline at 1.0")
        ax.set_title(f"{spec.get('label', name)} ({spec['type'].replace('_', ' ')}; {what})",
                     loc="left", fontsize=10, color=INK)
        ax.set_ylim(bottom=min(0, values.min()))  # drift factors go below zero
    fig.suptitle(f"{cfg['brand']}: non-media factors (gray = each market, blue = average)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out_dir / "non_media_factors.png", dpi=150, facecolor=SURFACE)
    plt.close(fig)


def chart_market_variation(sim, cfg, out_dir):
    """Spend per person by market and week: the variation the model learns from."""
    keys = list(sim["channels"])
    cmap = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
    fig, axes = plt.subplots(len(keys), 1, figsize=(10, 1.5 * len(keys)), sharex=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, key in zip(axes, keys):
        c = sim["channels"][key]
        per_person = c["spend"] / sim["population"][:, None]
        index = per_person / per_person.mean()
        ax.imshow(index, aspect="auto", cmap=cmap, vmin=0, vmax=np.percentile(index, 98),
                  interpolation="nearest")
        ax.set_yticks([0, len(sim["geo_names"]) - 1], ["mkt 1", f"mkt {len(sim['geo_names'])}"])
        ax.tick_params(colors=MUTED, labelsize=7)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(c["cfg"]["label"], loc="left", fontsize=9, color=INK)
    tick_weeks = np.arange(0, cfg["n_weeks"], 26)
    axes[-1].set_xticks(tick_weeks, [sim["dates"][w].strftime("%b %Y") for w in tick_weeks])
    fig.suptitle(f"{cfg['brand']}: spend per person by market and week (darker = more)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out_dir / "spend_by_market.png", dpi=150, facecolor=SURFACE)
    plt.close(fig)


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--category", default="financial_services")
    parser.add_argument("--config", default=PROJECT_ROOT / "config" / "categories.yaml")
    parser.add_argument("--out-root", default=PROJECT_ROOT,
                        help="folder that will hold data/ and figures/ (default: project folder)")
    args = parser.parse_args()

    cfg = load_category(args.config, args.category)
    data_dir = Path(args.out_root) / "data" / args.category
    fig_dir = Path(args.out_root) / "figures" / args.category
    data_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    sim = simulate(cfg)
    table = build_table(sim, cfg)
    truth = build_ground_truth(sim, cfg)
    curves = build_response_curves(sim, cfg)

    table.to_csv(data_dir / "simulated_data.csv", index=False)
    with open(data_dir / "ground_truth.json", "w") as f:
        json.dump(truth, f, indent=2)
    curves.to_csv(data_dir / "true_response_curves.csv", index=False)

    chart_spend(sim, cfg, fig_dir)
    chart_outcome(sim, cfg, fig_dir)
    chart_response_curves(curves, truth, cfg, fig_dir)
    chart_market_variation(sim, cfg, fig_dir)
    chart_controls(sim, cfg, fig_dir)

    # A short summary so you can check the run at a glance.
    totals = truth["totals"]
    print(f"{cfg['brand']} ({cfg['label']}): {cfg['n_geos']} markets x {cfg['n_weeks']} weeks "
          f"= {len(table):,} rows")
    print(f"Media-driven share of {cfg['outcome_label'].lower()}: "
          f"{totals['media_share_of_outcome']:.1%}")
    print(f"{'Channel':<22}{'Annual spend':>14}{'Avg cost':>11}{'Marginal cost':>15}")
    for t in truth["channels"].values():
        print(f"{t['label']:<22}{t['annual_spend']:>14,.0f}"
              f"{t['average_cost_per_incremental_outcome']:>11,.2f}"   # cents: some costs are ~$2
              f"{t['marginal_cost_per_incremental_outcome']:>15,.2f}")
    print(f"Wrote data to {data_dir} and charts to {fig_dir}")


if __name__ == "__main__":
    main()
