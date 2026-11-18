# Assumptions log

Every parameter used to simulate data is listed here with where it came from.
Two labels are used:

- **Sourced**: taken from or checked against a cited source (listed at the bottom).
- **Assumption**: chosen by us for this project. It is *not* a research finding or an
  industry benchmark, and it should not be quoted as one.

All data in this project is simulated. No real company spend or sales data is used.

---

## How the simulated world works (all categories)

| Item | Value | Label | Rationale |
|---|---|---|---|
| Time span | 156 weeks (3 years), weekly | Sourced [M1] | Meridian asks for at least 2 years of weekly data for market-level models, and 3 years for national-only models. 3 years satisfies both. |
| Markets | 10 fictional markets | Assumption | Meridian's docs call market-level data best practice [M1] but give no minimum count. 10 is a plausible footprint for a regional brand. |
| Carryover (adstock) form | Geometric decay, weights normalized to sum to 1 | Sourced [M2], [M3] | Same formula Meridian uses by default, so the model's structure matches the data's. |
| Carryover window | 8 weeks | Sourced [M3] | Meridian's default `max_lag`. |
| Saturation form | Hill curve, applied after adstock | Sourced [M2], [M3] | Meridian's default order (`hill_before_adstock = False`). |
| Hill slope | 1.0 for every channel | Sourced [M4] | Meridian's default prior fixes the slope at 1. A slope of 1 gives diminishing returns from the first dollar (no S-curve). |
| Media scaling | Impressions per person, divided by the channel's median weekly impressions per person | Sourced [M5] | Meridian's own scaling, so our true saturation points (`true_ec`) are in the same units as the model's estimates. |
| Same equations as the model | Yes | Assumption | **This is the best case for the model.** Its assumptions are exactly true here. Real data never works that way, so accuracy here is an upper bound on what to expect in practice. |
| Weeks before the data starts | Treated as zero spend | Assumption | Simplicity; matches how a model sees the data when no earlier history is supplied. Causes a small dip in the first few weeks. |
| Market-to-market spend differences | Each market gets its own spend level and its own week-to-week timing | Assumption | Needed so the model can separate media effects from national trends. Real brands do vary spend by market, but the amounts here are invented. |
| Week-to-week spend wobble | Random drift that carries over, with persistence 0.6 | Assumption | Real budgets drift rather than jumping at random each week. 0.6 means about 60% of one week's deviation carries into the next. Sizes per channel are in the channel section. |
| Start date | Monday, January 2, 2023 | Assumption | The dates are fictional. They only set where seasonal peaks and promotions fall. |
| Random seed | 20261117 | n/a | Makes the dataset reproducible: rerunning the script gives identical data. |

## Financial services: Quillmont Bank (regional bank)

**Brand name check (2026-11-17):** "Quillmont" returned zero results in the FDIC BankFind
institution database [F1] (a control search for "First" returned 6,306) and no web results.
It is invented and is not meant to resemble any real bank.

**Outcome:** new checking accounts per week, by market.

### Markets and baseline demand

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Total population | 6,000,000 across 10 markets | Assumption | A plausible footprint for a regional bank. |
| Market size spread | lognormal, sd 0.6 | Assumption | Gives a mix of large and small markets (largest about 12x the smallest in this run). |
| Baseline accounts | 25 per 100,000 people per week | Assumption | Sets the scale (about 1,500 accounts a week with no media). Not based on industry data. |
| Market baseline differences | lognormal, sd 0.15 | Assumption | Some markets naturally open more accounts per person than others. |
| Underlying growth | +3% a year | Assumption | A mild upward trend for the model to account for. |
| Seasonal bump: New Year and tax season | +12% at week 6, width 5 weeks | Assumption | Plausible timing for people switching banks. Not sourced. |
| Seasonal bump: back to school | +6% at week 34, width 3 weeks | Assumption | Plausible timing for student accounts. Not sourced. |
| Random noise | sd = 8% of expected accounts | Assumption | Jin et al. [J1] note that real MMM data often suffers from high noise. Our noise is probably *lower* than real data, which again favors the model. |

### Non-media factors (controls)

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Sign-up bonus promotion | Weeks 10–15 and 37–42 each year, all markets | Assumption | Matches the draft brief (banks use sign-up bonuses). Timing is invented. |
| Sign-up bonus effect | +15% to baseline accounts | Assumption | Invented size. |
| Bank raises search and social spend during the bonus | x1.3 | Assumption | Realistic behavior that makes the model's job harder: media and promotion move together, so the model has to separate them. |
| Competitor promotion | 2 four-week windows a year, at random times in each market | Assumption | A non-media factor that varies by market. |
| Competitor effect | -8% to baseline accounts | Assumption | Invented size. |

### Channels

The channel mix follows the project brief's draft for financial services (heavy search and
direct-response digital, plus some brand TV). **The mix and budgets are assumptions, not a
sourced "typical bank" media plan.**

| Channel | Annual spend | Cost per 1,000 impressions | Spend pattern | Label |
|---|---|---|---|---|
| Paid search | $2.0M | $40 | Follows seasonal demand and promotions | Assumption |
| Paid social | $1.2M | $9 | Always on, rises during promotions | Assumption |
| Programmatic display | $0.6M | $4 | Always on | Assumption |
| Online video | $0.8M | $20 | Flights: about 8 weeks on, 5 off (each ±1 week), staggered by market | Assumption |
| TV | $1.4M | $25 | Flights: about 6 weeks on, 4 off (each ±1 week), staggered by market | Assumption |

Costs per 1,000 impressions get ±5% random week-to-week variation (assumption).

**How much spend varies (all assumptions).** Both numbers are standard deviations on a log
scale, so 0.30 means a typical market sits about 30% above or below average.

| Channel | Market-to-market spread | Week-to-week noise | Rationale |
|---|---|---|---|
| Paid search | 0.30 | 0.15 | Search follows demand, so it is steadier from week to week. |
| Paid social | 0.30 | 0.25 | Always-on budgets that get adjusted often. |
| Programmatic display | 0.30 | 0.25 | Same as social. |
| Online video | 0.30 | 0.20 | Flights already create most of the variation. |
| TV | 0.35 | 0.20 | Set a little higher, assuming local TV buys differ more by market (not sourced). Flights create most of the weekly variation. |

Without this variation the model could not separate the channels from each other or from
seasonality. Real data may have more or less of it.

### True channel effects (the answers the model is scored against)

| Channel | Weekly carryover (decay) | Decay label | Saturation point (`true_ec`) | True average cost per account |
|---|---|---|---|---|
| Paid search | 0.10 | Within sourced range [R1] | 0.4 | $150 |
| Paid social | 0.20 | Within sourced range [R1] | 1.0 | $300 |
| Programmatic display | 0.15 | Within sourced range [R1] | 1.2 | $500 |
| Online video | 0.30 | Within sourced range [R1] | 1.0 | $400 |
| TV | 0.60 | Within sourced range [R1] | 2.5 | $350 |

- **Decay:** Meta's Robyn documentation [R1] gives rules of thumb for weekly geometric adstock:
  TV 0.3–0.8, OOH/print/radio 0.1–0.4, digital 0.0–0.3. It calls these "anecdotal."
  Our values sit inside those ranges. The exact values within each range are assumptions.
- **Saturation point (`true_ec`): assumption, chosen deliberately.** Search is set to saturate
  early and TV late. That makes search look cheapest on average while TV is cheaper at the
  margin, a real-world pattern worth showing in a budget tool. It is a teaching choice, not
  a finding about banks. Meridian's default prior for this parameter centers on 0.8 [M4], so
  TV's 2.5 also tests whether the prior pulls the estimate the wrong way.
- **True average cost per account: assumption.** Not based on industry acquisition-cost data.
  The simulator works backward from these to set each channel's effect size.

### Resulting numbers (from the simulation, not inputs)

These follow from the assumptions above. They are not benchmarks. Marginal cost is measured
by raising one channel's spend 1% in every week and market, then dividing the extra spend
by the extra accounts.

| Channel | Average cost per account | Marginal cost per account (next dollar) |
|---|---|---|
| Paid search | $150 | $510 |
| Paid social | $300 | $685 |
| Programmatic display | $500 | $928 |
| Online video | $400 | $790 |
| TV | $350 | $457 |

Media drives about 21% of all new accounts over the 3 years. Full values are in
`data/financial_services/ground_truth.json`.

---

## Limits to keep in mind

- Marketing mix modeling finds correlations in historical data. It does not run experiments,
  so it can be fooled by things that move together (for example, spend rising during promotions).
- Results depend on the model's priors and structural assumptions. Here those assumptions are
  exactly right by construction. With real data they would not be.
- Real data has measurement error, missing channels, and outside events. This simulation has
  only what we put in.

---

## Sources

- **[M1]** Google Meridian, "Collect and organize your data."
  https://developers.google.com/meridian/docs/user-guide/collect-data (accessed 2026-11-17)
- **[M2]** Google Meridian, "Model specification."
  https://developers.google.com/meridian/docs/basics/model-spec (accessed 2026-11-17)
- **[M3]** Google Meridian API reference, `ModelSpec` (defaults: `max_lag=8`, geometric decay,
  `hill_before_adstock=False`).
  https://developers.google.com/meridian/reference/api/meridian/model/spec/ModelSpec (accessed 2026-11-17)
- **[M4]** Google Meridian, "Default prior distributions" (slope fixed at 1; `ec` prior
  TruncatedNormal(0.8, 0.8, 0.1, 10)).
  https://developers.google.com/meridian/docs/advanced-modeling/default-prior-distributions (accessed 2026-11-17)
- **[M5]** Google Meridian source code, `meridian/model/transformers.py` (media and KPI scaling).
  https://github.com/google/meridian/blob/main/meridian/model/transformers.py (accessed 2026-11-17)
- **[R1]** Meta Robyn documentation, "Features" (adstock rules of thumb).
  https://facebookexperimental.github.io/Robyn/docs/features/ (accessed 2026-11-17)
- **[J1]** Jin, Y., Wang, Y., Sun, Y., Chan, D., & Koehler, J. (2017). *Bayesian Methods for
  Media Mix Modeling with Carryover and Shape Effects.* Google Inc.
  https://research.google/pubs/bayesian-methods-for-media-mix-modeling-with-carryover-and-shape-effects/
- **[F1]** FDIC BankFind Suite institution search API. https://api.fdic.gov/banks/institutions (queried 2026-11-17)
