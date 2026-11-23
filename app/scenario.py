"""The calculations behind the scenario planner.

There is no Streamlit code in this file, so the math can be tested on its own.
Everything comes from plain files:
  models/<category>/<planner_model>/export/response_curve_draws.csv.gz
      500 of the model's draws of each channel's response curve
  data/<category>/true_response_curves.csv
      the true curves, known only because the data is simulated

How a plan is scored: each channel's budget becomes a multiple of its current
spend (0 to 2x). For every model draw, each channel's curve is read at that
multiple, and the five channels are added up. Because each draw is one
consistent version of all five channels, the spread across draws is an honest
range for the total, including when money moves between channels.

Assumption: a channel's budget is scaled up or down with the same timing
pattern (flights, markets, seasons) it had in the historical data.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "categories.yaml"
# A 90% range, the same as the model's own reports: 5th to 95th percentile.
RANGE_LOW, RANGE_HIGH = 5, 95


@dataclass
class Category:
    key: str
    label: str
    brand: str
    outcome_label: str
    outcome_unit: str         # one outcome in words, e.g. "account"
    channels: list            # channel keys, in config order
    channel_labels: dict      # key -> display name
    current_spend: dict       # key -> current annual spend ($)
    grid: np.ndarray          # spend multipliers the curves are known at (0 to 2)
    draws: dict               # key -> array (n_draws, n_grid): extra outcomes per year
    true_curves: dict         # key -> array (n_grid,): true extra outcomes per year
    model_dir: Path
    fit_info: dict            # settings and date of the model fit
    lift_tests: list          # experiments that calibrated this fit (empty if none)

    @property
    def max_multiplier(self):
        return float(self.grid[-1])


def read_config(path=CONFIG_PATH):
    with open(path) as f:
        return yaml.safe_load(f)


def available_categories(path=CONFIG_PATH):
    """Categories the planner can show: active, with a chosen model that's exported."""
    config = read_config(path)
    found = {}
    for key, c in config["categories"].items():
        model = c.get("planner_model")
        if c.get("status") != "active" or not model:
            continue
        export = PROJECT_ROOT / "models" / key / model / "export"
        if (export / "response_curve_draws.csv.gz").exists():
            found[key] = c["label"]
    return found


def load_category(key, path=CONFIG_PATH):
    c = read_config(path)["categories"][key]
    model_dir = PROJECT_ROOT / "models" / key / c["planner_model"]
    export = model_dir / "export"
    channels = list(c["channels"])

    draws_long = pd.read_csv(export / "response_curve_draws.csv.gz")
    grid = np.sort(draws_long["spend_multiplier"].unique())
    draws = {}
    for ch in channels:
        wide = draws_long.pivot(index="draw", columns="spend_multiplier", values=ch)
        draws[ch] = wide[grid].to_numpy()

    summary = pd.read_csv(export / "response_curves.csv")
    at_one = summary[np.isclose(summary["spend_multiplier"], 1.0)].set_index("channel")
    # Rounded to the nearest $1,000 so it matches the sliders exactly. The
    # exported values carry cents of rounding error (e.g., $1,199,999.96).
    current_spend = {ch: float(round(at_one.loc[ch, "annual_spend"], -3)) for ch in channels}

    truth = pd.read_csv(PROJECT_ROOT / "data" / key / "true_response_curves.csv")
    true_curves = {}
    for ch in channels:
        t = truth[truth["channel"] == ch].set_index("spend_multiplier")
        true_curves[ch] = np.array([t.loc[m, "annual_incremental_outcome"]
                                    for m in _match(grid, t.index)])

    return Category(
        key=key, label=c["label"], brand=c["brand"], outcome_label=c["outcome_label"],
        outcome_unit=c["outcome_unit"],
        channels=channels,
        channel_labels={ch: c["channels"][ch]["label"] for ch in channels},
        current_spend=current_spend, grid=grid, draws=draws, true_curves=true_curves,
        model_dir=model_dir,
        fit_info=(fit_info := json.loads((model_dir / "fit_info.json").read_text())),
        lift_tests=_lift_tests(key, fit_info),
    )


def _lift_tests(key, fit_info):
    """The lift tests behind a calibrated fit, read from data/<category>/lift_tests.json."""
    path = PROJECT_ROOT / "data" / key / "lift_tests.json"
    if not fit_info.get("priors", "").startswith("Calibrated") or not path.exists():
        return []
    return json.loads(path.read_text())["tests"]


def _match(grid, index):
    """Map each grid multiplier to the identical value in another file's index."""
    values = np.asarray(index, dtype=float)
    out = []
    for m in grid:
        hits = values[np.isclose(values, m)]
        if len(hits) != 1:
            raise ValueError(f"True curves have no single value at multiplier {m}.")
        out.append(hits[0])
    return out


def read_curve(grid, curves, multiplier):
    """Read curve(s) at a spend multiplier by straight-line interpolation.

    `curves` is (n_grid,) or (n_draws, n_grid). Outside the grid the model has
    no information, so that raises an error instead of guessing.
    """
    if not grid[0] <= multiplier <= grid[-1] + 1e-9:
        raise ValueError(f"Spend multiplier {multiplier:.2f} is outside "
                         f"{grid[0]:g}-{grid[-1]:g}x, where the model has no curve.")
    i = min(int(np.searchsorted(grid, multiplier, side="right")) - 1, len(grid) - 2)
    w = (multiplier - grid[i]) / (grid[i + 1] - grid[i])
    return curves[..., i] * (1 - w) + curves[..., i + 1] * w


def summarize(values):
    """Median and 90% range of an array of draws."""
    lo, mid, hi = np.percentile(values, [RANGE_LOW, 50, RANGE_HIGH])
    return {"median": float(mid), "low": float(lo), "high": float(hi)}


@dataclass
class Result:
    budgets: dict                # key -> plan's annual spend ($)
    channel_new: dict            # key -> draws of extra outcomes/yr under the plan
    channel_current: dict        # key -> draws under the current plan
    total_new: np.ndarray
    total_current: np.ndarray
    change: np.ndarray
    true_channel_new: dict
    true_channel_current: dict

    @property
    def total_budget(self):
        return sum(self.budgets.values())

    @property
    def true_total_new(self):
        return sum(self.true_channel_new.values())

    @property
    def true_total_current(self):
        return sum(self.true_channel_current.values())

    @property
    def true_change(self):
        return self.true_total_new - self.true_total_current

    def chance_better(self):
        """Share of model draws in which the plan beats the current one."""
        return float(np.mean(self.change > 0))


def evaluate(cat, budgets):
    """Score a plan: `budgets` maps each channel to its annual spend in dollars."""
    channel_new, channel_current, true_new, true_current = {}, {}, {}, {}
    for ch in cat.channels:
        m = budgets[ch] / cat.current_spend[ch]
        channel_new[ch] = read_curve(cat.grid, cat.draws[ch], m)
        channel_current[ch] = read_curve(cat.grid, cat.draws[ch], 1.0)
        true_new[ch] = float(read_curve(cat.grid, cat.true_curves[ch], m))
        true_current[ch] = float(read_curve(cat.grid, cat.true_curves[ch], 1.0))
    total_new = sum(channel_new.values())
    total_current = sum(channel_current.values())
    return Result(dict(budgets), channel_new, channel_current, total_new, total_current,
                  total_new - total_current, true_new, true_current)


def marginal_cost(cat, ch, spend):
    """What one more extra outcome (e.g., an account) costs at this spend level (the next dollar).

    It's 1 / the curve's slope, measured across one grid step on each side of
    the spend level (one side at the ends). Returns the model's median and 90%
    range, and the true value.
    """
    current = cat.current_spend[ch]
    m = spend / current
    step = float(cat.grid[1] - cat.grid[0])
    lo, hi = max(m - step, float(cat.grid[0])), min(m + step, cat.max_multiplier)
    dollars = (hi - lo) * current
    slope = (read_curve(cat.grid, cat.draws[ch], hi)
             - read_curve(cat.grid, cat.draws[ch], lo)) / dollars
    true_slope = (read_curve(cat.grid, cat.true_curves[ch], hi)
                  - read_curve(cat.grid, cat.true_curves[ch], lo)) / dollars
    return summarize(1 / np.maximum(slope, 1e-12)), float(1 / max(true_slope, 1e-12))


def curve_bands(cat, ch):
    """Median and 90% band of one channel's curve across the model's draws."""
    lo, mid, hi = np.percentile(cat.draws[ch], [RANGE_LOW, 50, RANGE_HIGH], axis=0)
    return pd.DataFrame({
        "multiplier": cat.grid,
        "spend": cat.grid * cat.current_spend[ch],
        "median": mid, "low": lo, "high": hi,
        "truth": cat.true_curves[ch],
    })
