# Media Budget Scenario Planner: case study

## The question

Marketing leaders ask some version of this all the time: *if we move money from one channel to
another, what happens?* Marketing mix modeling (MMM) is a common tool for answering it. A
model is fit to a few years of weekly spend and sales, and it estimates how much each channel
contributed, how long its effect lasts and where it stops paying off.

The trouble is checking the answer. With real data, nobody knows the true effect of TV or
search, so nobody can say how close the model got. Teams judge a model by whether it converged
and whether its numbers look reasonable.

## The approach: build a world where the answer is known

This project generates its own data. For each industry, a simulator creates three years of
weekly data for a fictional brand in 10 markets, with channel effects set in advance. Then
Google's open-source Bayesian MMM, [Meridian](https://github.com/google/meridian) (version
2.2.0), is fit to that data with its default priors (except where an experiment calibrates a
channel, described below), and every estimate is scored against the truth.

The simulator uses the same equations Meridian assumes: geometric carryover ("adstock"),
then a Hill saturation curve, with media scaled the way Meridian scales it. That makes this a
best case. The model's structure is exactly right, so its errors come from the data and its
starting assumptions (priors), not from the wrong shape. Real data will do worse.

Every number that isn't invented has a source, and every invented one is labeled as an
assumption, in [`docs/assumptions.md`](assumptions.md). The data is entirely simulated. No
real company's spend or sales were used.

Three parts:

1. **Simulator** (`src/simulate.py`, settings in `config/categories.yaml`): baseline demand,
   sourced seasonality, one or two non-media factors, carryover, saturation and noise.
2. **Model** (`src/fit_model.py`, `src/export_results.py`): Meridian fits, run in a GitHub
   Codespace (12 to 42 minutes each), with estimates exported to plain files.
3. **Validation and planner** (`src/validate.py`, `app/planner.py`): scorecards against the
   truth, and a Streamlit scenario planner for a marketing VP.

## Six fictional brands

| Category | Brand | Outcome | Channels | What makes it different |
|---|---|---|---|---|
| Financial services | Quillmont Bank | New checking accounts | Search, social, display, online video, TV | Sign-up bonus promotions |
| Healthcare | Halderin Health | Appointment requests | TV, out-of-home, search, social | Illness season drives demand and search spend together |
| Automotive | Ostrawick Auto Group | Vehicles sold | Search, social, TV, radio | Dealer sales events, manufacturer incentives |
| Car insurance | Brindlecrest Insurance | Online quotes started | TV, search, social, online video | Competitor rate increases, own discount promotions |
| Quick-service restaurants | Dunmarrow Burgers | Transactions | TV, radio, social, online video, out-of-home | Limited-time offers, competitor value deals |
| Retail (omnichannel) | Larkhollow Home | Sales dollars | TV, search, social, display, online video | Holiday sales events, local home sales |

All brand names are invented and were checked against web searches (and, for the bank, the
FDIC's institution database). **The car insurance markets are a simulated state's markets:**
10 fictional TV markets sized like one state's mix (one dominant market, a tail of small
ones), because auto insurers price state by state. They are not a real state. The other
categories use ordinary simulated markets.

Each category's channel mix, seasonality and factors come from public sources where one
exists, for example Census and BEA monthly sales for seasonality, CDC flu-season timing, and
BIA's local advertising rankings and NADA's dealer advertising data for channel mix. A seventh category, higher education, was planned
and not built.

## Results

![Model estimate divided by the truth, for every channel in all six categories](../figures/case_study/accuracy_all_categories.png)

*Each row is one channel. A dot at 1x means the model got it exactly right; the line is its
90% credible interval (the model's uncertainty range). Blue means the truth is inside that
range. Right of 1x means the model thinks the channel costs more per outcome than it really
does, so it gives the channel too little credit. Per-category scorecards, which also cover
carryover and saturation, are in `models/<category>/<fit>/validation/scorecard.png`.*

| Category | True values inside the 90% intervals | Media's share of the outcome: model / truth | Cheapest next dollar: truth / model | In the planner |
|---|---|---|---|---|
| Financial services | 16 of 20 | 20.2% / 21.1% | TV / search | Yes |
| Healthcare | 15 of 16 (search calibrated with a lift test) | 18.3% / 22.7% | Search / social | Yes |
| Automotive | 16 of 16 | 19.6% / 22.7% | TV / TV | Yes |
| Car insurance | 13 of 16 | 20.7% / 23.9% | TV / TV | Yes |
| Quick-service restaurants | 18 of 20 | 14.0% / 13.4% | TV / radio | Yes |
| Retail | 20 of 20, but only TV is learned | 5.6% / 8.4% | TV / TV | No |

### What the models got right

- **Total media effect.** In all six categories the true share of the outcome driven by media
  falls inside the model's interval. The estimate is a little low in five of six.
- **Average cost per outcome**, for most channels. Across all 27 channels the typical error
  (the median channel's) is about 27%, and 98 of 108 true values across all measures fall
  inside the 90% intervals.
- **TV is the best-measured channel.** Its average-cost interval is the narrowest in five of
  six categories, because flighted TV (weeks on, weeks off, varying by market) gives the model
  clear variation to learn from. Narrow isn't always right: car insurance and restaurants each
  miss part of TV's effect.
- **Automotive** is the cleanest result: every true value inside its interval, and the right
  answer to "where should the next dollar go?" (TV at $2,151 per vehicle vs. a true $2,164).

### What they missed

**1. Where channels saturate comes mostly from the prior, not the data.** Saturation (each
extra dollar buying less than the one before) is set by a "saturation point" in the model.
Across categories, the estimates land between 0.6 and 1.9 whatever the truth is (0.4 to 2.5),
close to where Meridian's default prior centers them (0.8). Paid search was set to saturate
early in every category that has it, and the model overestimates its saturation point every
time. So it gives search too little total credit. Search's average cost comes out 1.1 to 2.7
times the truth in all five of those categories.

**2. The next dollar is harder than the average dollar.** Budget decisions should use marginal
cost (what the next dollar buys), not average cost. The models are less accurate at the margin:
typical error is about 33%, vs. 27% for the average. Three of six models pick the wrong
cheapest channel for the next dollar (financial services picks search over TV; healthcare
picks social over search; restaurants pick radio, a channel with only 3% of the budget and a
very wide interval, over TV).

**3. Spending that moves with demand fools the model.** In healthcare, search spend rises when
illness spreads, and so does demand. The uncalibrated model credited part of search's effect to
illness and the baseline: it put search's average cost at $249 per appointment request against
a true $80 and ranked it the *worst* place for the next dollar, when it was the best. This is
the classic MMM trap, and it was built into the data on purpose.

**4. "Every truth inside the interval" can mean the model learned nothing.** Retail passed the
usual checks: it converged cleanly, scored 100 on Meridian's health check and had all 20 true
values inside its intervals. But only TV was learned. Media drives just 8.4% of retail's sales,
and the four digital channels about 0.5 to 3% each, against 8% weekly noise. Their estimates sit near
the prior's center, with intervals 12 to 25 times wide (high end divided by low end). The model
says the next dollar on search, social or video returns 46 to 66 cents; the truth is $0.90 to
$1.30. (Retail is also the only category measured in dollars, where Meridian's default prior
works differently; see `docs/assumptions.md`.) A planner built on it would make cutting digital look nearly free, so retail is left out
of the planner.

## Experiments: calibrating with a lift test

A real team that doubted a channel's estimate would run an experiment, such as a geo holdout:
pause the channel in some markets and compare them with the rest. Meridian can take the result
as the channel's prior ("calibration"). The project simulates that experiment
(`src/lift_test.py`): search paused in 3 of 10 markets for 8 weeks, read with
difference-in-differences, with a standard error from 2,000 reruns. The result is adjusted the
way Meridian's own calibration tool does before it becomes the prior.

It was tried twice, on the two categories where search was furthest off. Each time the
decision rule was written down before the fit was run.

| | Healthcare | Car insurance |
|---|---|---|
| Test result vs. truth during the test | $80 per request vs. $75: close | $124 per quote vs. $78: about one standard error low, by chance |
| Search average cost: uncalibrated → calibrated (truth) | $249 → $173 ($80) | $172 → $207 ($90) |
| Effect | Better, but still outside the interval | Slightly worse |

In healthcare, the calibrated model also needed a longer run to converge. The experiment and
the observational data pulled in different directions, and the sampler took longer to settle.
In car insurance, a test that happened to come in low pulled search further from the truth, and
a real team would have had no way to know. The planner uses the uncalibrated car insurance model
because it is closer to the truth on every measure where the two differ. That departs from the
rule set in advance, and the departure is recorded in `docs/assumptions.md`. Choosing by
closeness to the truth is only possible because the data is simulated.

The lesson: one experiment is one noisy measurement. It helps most when the model is badly off
and the test lands close, and it can hurt when the test is unlucky. Real programs repeat tests
and calibrate with several.

## The scenario planner

![Planner headline: moving $500K from paid social to TV for the automotive brand](images/planner_headline.png)

The planner (`streamlit run app/planner.py`) is built for a marketing VP. Pick a category,
drag each channel's budget, and it shows:

- extra outcomes from media under the new plan, with a likely range;
- the change against today's plan and the chance the new plan beats it;
- the change by channel (below), and each channel's response curve, showing where it flattens
  and what the next outcome costs at the chosen budget.

![Change by channel for the same plan](images/planner_by_channel.png)

Ranges come from 500 draws of the fitted model, so they carry its uncertainty through to every
number. Budgets are limited to between $0 and 2x today's, because the exported curves stop
there. Each category shows its own caveats: a note when a channel is calibrated with an
experiment, and a note when the model's cheapest next dollar differs from the truth. A "Compare
with the truth" switch overlays the true values and curves (dashed line below). That switch is
only possible because the data is simulated; with real data, nobody has the dashed line.

![Response curves with the true curve shown](images/planner_response_curves.png)

In the example above, moving $500K from paid social to TV for the auto dealer group adds about
93 vehicles a year by the model's estimate (likely range −89 to +223, 84% chance of beating
today's plan). The truth is +108.

## Limits of this approach

- **MMM is correlational.** It finds patterns in history; it doesn't run experiments. Anything
  that moves together with spend, like promotions, seasons or illness, can be mistaken for a
  media effect or hide one.
- **Results depend on the priors.** With Meridian's defaults, saturation points and weakly
  measured channels mostly reflect the starting assumptions. Different priors would give
  different answers from the same data.
- **Data quality sets the ceiling.** This simulation has exactly the equations the model
  assumes, perfect spend and impression data, no missing channels and no surprises. Real data
  has all of those problems, so real accuracy will be worse than what's shown here.
- **Small channels can't be measured.** A channel with a few percent of the budget, or one
  that is always on at a steady level, gives the model too little variation to learn from.

## What a real implementation would need

- **Real, clean data:** at least two to three years of weekly spend and impressions by channel
  and market, the outcome by market, and the non-media drivers (promotions, pricing,
  competitors, economic conditions). Market-level data matters: most of what these models
  learned came from differences between markets.
- **Experiments to calibrate it:** geo holdouts or other lift tests on the biggest and most
  uncertain channels, repeated over time, used as priors. Search, the channel these models
  consistently undervalued, is the first candidate.
- **Priors chosen on purpose:** from past experiments or industry evidence, written down before
  fitting, especially for saturation, where the data says little.
- **Analyst support:** someone to check convergence and fit, test sensitivity to priors,
  refresh the model as new data arrives and explain its limits to the people using it.
- **Decision rules set in advance:** what counts as good enough to act on, including whether
  the channel being tested actually got closer to an independent measurement.

## Reproducing this

Setup and commands are in the [README](../README.md). Every assumption and source is in
[`docs/assumptions.md`](assumptions.md), including the fits that failed and the decisions made
along the way.
