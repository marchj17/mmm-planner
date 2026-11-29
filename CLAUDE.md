# Media Budget Scenario Planner — project brief

## What this is
A portfolio project. It answers a question marketing leaders ask all the time: "If we move money from one channel to another, what happens?"

It has three parts:
1. **A simulated media dataset** for a fictional brand, built with known "true" channel effects.
2. **A marketing mix model (MMM)** fit to that data, using Google's open-source Meridian.
3. **A scenario planner** that lets a non-analyst pick an industry category from a dropdown, move budget between channels and see the projected effect, with uncertainty shown.

**The angle that makes this project credible:** because we generate the data, we know the true answer. The case study shows how close the model gets to the truth, and where it misses. That's more honest and more convincing than a model fit to data nobody can check.

## Who I'm working with
- John: brand strategist with about 10 years in agency, in-house and political communications. M.S. in Creative Brand Management, B.A. in Mathematical Economics.
- **New to Python** (first used it in Nov 2026). Comfortable with the math concepts; not yet with tooling.
- Building this on his **personal computer and accounts**. It must not touch employer data or systems.

## How to work with John
- **Ask which operating system and computer he's using before giving any setup commands.**
- Before each step, say in 2–3 plain sentences what we're doing and why. After it runs, say what output to look for and what "good" looks like.
- Give exact terminal commands, one at a time, and say where to run them. Expect beginner issues (paths with spaces, `python` vs `python3`, virtual environments) and explain fixes plainly.
- Keep steps small. Get one thing working before adding the next.
- Ask before installing large packages or anything system-wide.
- Explain MMM concepts briefly the first time they come up (see the glossary below). He knows the math; connect terms to it.
- He prefers direct, honest feedback over reassurance. If something is a bad idea or the results are weak, say so.

## Hard rules
1. **Simulated data only.** Never use or ask for real company spend or sales data.
2. **Never fabricate statistics, benchmarks or research.** Any real-world number used in the simulation (typical channel ROI ranges, adstock decay rates, etc.) needs a cited source in `docs/assumptions.md`. If there's no source, label it clearly as an assumption.
3. **Verify tool details before using them.** Check Meridian's current install instructions, supported Python versions and API in its official GitHub repo and docs. Don't rely on memory, because the library changes.
4. **Every assumption goes in `docs/assumptions.md`** with a one-line rationale.
5. **Commit after each working step** with a plain-English message.
6. Be upfront about MMM limits in all written output: correlational modeling, sensitivity to priors and assumptions, and results that depend on data quality.

## Tech plan (confirm each piece before committing to it)
- **Language:** Python, in a virtual environment.
- **Model:** Google Meridian (Bayesian MMM). If installation or fitting turns out to be impractical on John's machine, stop and discuss alternatives (for example, PyMC-Marketing) before switching. Don't switch silently.
- **Scenario planner front end:** Streamlit, unless there's a clearly better simple option. Confirm with John first.
- **Version control:** Git, with a GitHub repo. It will eventually be public, so keep it clean and never commit secrets.

## Categories (users choose one from a dropdown)
Each category is a **preset**: one fictional brand with its own simulated dataset, channel mix, outcome metric, seasonality and fitted model. Brand names are invented and must not resemble real companies. Check names before using them.

| Category | Fictional brand type | Outcome metric (draft) | What should make it different (draft; source or label as assumption) |
|---|---|---|---|
| Financial services | Regional bank | New checking accounts | Heavy search and direct-response digital; promotions such as sign-up bonuses |
| Healthcare | Regional health system | Appointment requests | Brand TV/OOH plus search; strong seasonal patterns (e.g., flu season, open enrollment) |
| Automotive | Regional dealer group | Test drive bookings / leads | Heavy TV and radio; sales-event spikes; model-year timing |
| Car insurance | Regional auto insurer | Online quotes started | Heavy TV and search; quote volume tied to price competition |
| Quick-service restaurants | Regional burger chain | Transactions | High broadcast and social reach; short-lived limited-time offers |
| Retail (omnichannel) | Home goods retailer | Online + in-store sales | Strong Q4 holiday peak; heavy promotions |
| Higher education | Private university | Applications | Long consideration cycle; seasonality tied to application deadlines |

Shared rules for every category:
- About 2–3 years of weekly data.
- Channels are drawn from: TV, radio, out-of-home, paid search, paid social, online video, programmatic display. Each category uses the channels that are realistic for it, not necessarily all seven.
- Include baseline demand, seasonality, one or two non-media factors (such as a promotion or a competitor event), adstock (carryover), saturation (diminishing returns) and noise.
- **Store each category's settings in one config file** (`config/categories.yaml`), not hard-coded. Adding a category should mean adding a config entry, not rewriting code.
- Save each category's **ground-truth parameters** so its model can be scored against them.
- Category-specific claims (seasonality, typical channel mix, carryover) need a source in `docs/assumptions.md` or a clear "assumption" label. The table above is a draft starting point, not research.

**Build order:** get **one category** (financial services) working end to end through Phase 4 before adding the rest. Fitting a Bayesian model takes time and computing power. Seven categories means seven fits, so models are fit ahead of time and saved. The app loads saved results; it never fits a model live.

## Phases
**Phase 0: Setup.** Confirm OS. Install Python if needed, create the project folder and virtual environment, set up Git and GitHub, and run a hello-world script. Done when John can run a script and commit it on his own.

**Phase 1: Data simulator.** Write a script that generates a dataset from the settings in `config/categories.yaml`. Set up the config for all seven categories, but fill in and test financial services only. Plot each channel's spend and the outcome over time so the data looks plausible. Done when the dataset, a ground-truth file and charts exist, and every parameter is listed in `docs/assumptions.md`.

**Phase 2: Fit the model.** Install Meridian (verify the instructions first), fit it to the simulated data and run its diagnostics. Done when the model fits and John can explain what the diagnostics say.

**Phase 3: Validate against the truth.** Compare estimated ROI, response curves and carryover with the ground truth. Chart where the model gets it right and wrong. This chart is the centerpiece of the case study.

**Phase 4: Scenario planner.** Build the front end with the category dropdown (financial services only at first), sliders or inputs for channel budgets, projected outcome with uncertainty ranges, response curves showing where each channel saturates, and a comparison to the current split. Built for a marketing VP, not a data scientist.

**Phase 5: Add the remaining categories.** Fill in each category's config, generate its data, fit and validate its model, and add it to the dropdown, one at a time. If a category's model validates poorly, say so. Either fix it or leave it out instead of shipping it.

**Phase 6: Case study and README.** Problem, approach, what the model recovered, what it missed, what a real implementation would need (real data, lift tests to calibrate, analyst support), and screenshots or a short screen recording.

**Stretch:** Calibrate the model with a simulated lift test (incrementality experiment) used as a prior, and show how that changes accuracy.

## Suggested repo layout
```
mmm-planner/
  CLAUDE.md
  README.md
  docs/assumptions.md
  docs/case-study.md
  config/categories.yaml   # one entry per category preset
  data/            # generated data, one file per category (decide whether to commit it)
  models/          # saved model fits, one per category
  src/simulate.py
  src/fit_model.py
  src/validate.py
  app/             # scenario planner front end
  notebooks/       # optional exploration
```

## Glossary (explain these when they first come up)
- **Adstock / carryover:** advertising's effect lingers after the spend stops and decays over time.
- **Saturation / diminishing returns:** each extra dollar in a channel produces less than the one before.
- **ROI vs. marginal ROI:** average return on all the spend vs. the return on the next dollar. Budget decisions should use marginal ROI.
- **Priors:** the model's starting beliefs about parameters before it sees the data. Bayesian MMMs need them, and they shape the results.
- **Credible interval:** the model's uncertainty range for an estimate.
- **Response curve:** the predicted outcome at each spend level for one channel.

## Current status
- Phase 0 complete (2026-11-17): Python 3.13.17 venv in `.venv`, Git + private GitHub repo `marchj17/mmm-planner`, VS Code.
- Phase 1 complete (2026-11-18): `src/simulate.py` generates the financial services dataset (Quillmont Bank, 10 markets × 156 weeks, 5 channels), ground truth and charts. Every parameter is in `docs/assumptions.md`. The other six categories are draft entries. Finer channel splits (OOH, social platforms, CTV, audio) are deferred until after Phase 3.
- Phase 2 complete (2026-11-19): Fit 1 (`models/financial_services/`, Meridian defaults, one baseline per week). Media parameters converge cleanly; the baseline doesn't meet the strict R-hat/ESS standard, and 0.9% of draws diverge. A smaller-step refit (`target_accept_0.95/`) left media estimates unchanged.
- Phase 3 complete (2026-11-20): `src/export_results.py` (codespace) writes plain-file estimates to `<fit>/export/`; `src/validate.py` (Mac) compares them with the truth and writes `<fit>/validation/` (scorecard + response-curve charts). A second model with Automatic Knot Selection (`models/financial_services/aks/`, 38 knots, sign-up bonus added back as a control) converged better and is now **the main model**. Both models get average costs roughly right but miss saturation for search and TV, and both rank search (not TV, the truth) as the cheapest next dollar. Details are in `docs/assumptions.md`.
- Phase 4 complete (2026-11-20, financial services): Streamlit 1.67 planner (`streamlit run app/planner.py`), with the math in `app/scenario.py`. It reads `models/<category>/<planner_model>/export/`. It has a 2x2 headline grid, a per-channel change chart and stacked full-width response curves (John's request: side-by-side charts were unreadable), plus a "Compare with the truth" switch. Not deployed yet; hosting on Streamlit Community Cloud waits until the repo goes public (Phase 6).
- Channel decision (2026-11-20): Phase 5 categories use 4–6 channel *groups* from the brief's seven types, not line items (Meta, TikTok, CTV, etc.). A line-item granularity experiment on financial services comes later as a case-study chapter ("How granular can MMM go with 3 years of data?").
- Phase 5 in progress. The simulator's non-media factors are now generic config types (`national_windows`, `market_windows`, `market_step`, `market_wave`), plus a `spend_driver`. The financial services data regenerates byte-for-byte identical. **Healthcare (Halderin Health)** is fit (`models/healthcare/aks/`) and validated: TV, OOH and social are fine, but **paid search is badly underestimated** (avg cost $249 vs. true $80; ranked worst at the margin when it is truly best). So healthcare is **not in the planner yet** (no `planner_model`). Fix in progress (2026-11-23): a simulated geo holdout test for paid search (`src/lift_test.py`, result in `data/healthcare/lift_tests.json`) calibrates search's ROI prior via `fit_model.py --aks --calibrate` (output `models/healthcare/aks_calibrated/`). This is the stretch goal, applied where the model fails. The first try used the raw test result (now `aks_calibrated_raw/`): estimates fixed (all truths inside the intervals), but the sampler failed to converge (R-hat up to 1.29, 4.6% divergent). `--calibrate` now applies Meridian's CalibrationBuilder adjustments (search sd 0.0039 → 0.0075). That refit (`aks_calibrated/`): media parameters converge, but the baseline and controls don't (R-hat 1.27, Meridian check fails); search avg cost $168 vs. true $80. John chose one longer run (`--long`, output `aks_calibrated_long/`) with a stopping rule written into docs/assumptions.md beforehand. **It converged (R-hat 1.02, Meridian pass), so healthcare is in the planner (2026-11-24)** with `planner_model: aks_calibrated_long`. Validation: 15/16 truths inside intervals; paid search's avg cost $173 vs. true $80 is the one miss. The planner shows a calibration note for experiment-calibrated channels. **Healthcare is done.**
- **Automotive (Ostrawick Auto Group)** data generated (2026-11-24): outcome is new vehicles sold (John's choice); 4 channels (search, social, TV, radio) with budget split from NADA 2025 dealer ad data (not "heavy TV/radio" as the draft said); sourced monthly seasonality (BEA/FRED); dealer sales events (TV/radio heavy-up) and manufacturer incentives as non-media factors. Fit with `--aks --long` (R-hat 1.016, ESS > 700, 1.4% divergent): **all 16 truths inside intervals, and it picks TV as the cheapest next dollar correctly**. In the planner since 2026-11-24 (`planner_model: aks_long`). **Three of seven categories done; next in the brief's order is car insurance.**
- **Car insurance (Brindlecrest Insurance)** data generated (2026-11-24): online quotes started; TV, search, social, online video; competitor rate increases by market and Brindlecrest's own discount promotions (spend surges with them). Markets are **a simulated state's 10 TV markets, fictional** (fixed shares, one dominant market). John's requirement: **the case study must say the car insurance markets are a simulated state's markets.** Real Virginia Census/DMA data was considered and set aside. Next categories go back to ordinary simulated markets. Fitting (2026-11-25): the `--aks` short run failed badly (R-hat 3.41, 12.6% divergent); `--long --target-accept 0.95` converged (R-hat 1.006) and validated 13/16 with the true next-dollar ranking, but paid search got half its true credit. John chose a simulated search lift test (summer 2025, avoiding the fall promotion); it came in about one standard error low by chance ($124 vs. true $78 per quote). The calibrated fit (`aks_calibrated_long_target_accept_0.95`) passed the pre-set decision rule (converged, 13/16, ranking right), but search got slightly worse ($207 vs. $172; true $90). The rule checked counts and ranking, not whether search improved. In the 2026-11-29 QA, John asked for accuracy first, so the **planner uses the uncalibrated `aks_long_target_accept_0.95`** (closer to the truth on every measure that differs). Cross-category QA finding: saturation points come mostly from Meridian's default prior (centered near 0.8), so channels set to saturate early (search, true 0.4-0.6) get too little total credit (average cost 1.1-2.2x the truth in all four categories); marginal costs are not more accurate in general. Details in docs/assumptions.md ("Across categories"). **Four of seven categories done.**
- **Quick-service restaurants (Dunmarrow Burgers)** data generated (2026-11-29): transactions; TV, radio, paid social, online video, out-of-home (John added OOH; no source for its share); digital > TV per BIA's 2024 local ranking, radio 8% of TV + radio per Vivvix; Census restaurant seasonality (per day); limited-time offers (+5%, spend surges) and competitor value deals as non-media factors. Media is about 13% of transactions; TV cheapest on average and at the margin. Fit with `--aks --long --target-accept 0.95` (R-hat 1.013, ESS > 600, 0.59% divergent, Meridian pass): 18/20 truths inside intervals; both misses are TV (about 25% too little credit, decay 0.32 vs. 0.50), so the model ranks radio (wide interval) ahead of TV at the margin. In the planner since 2026-11-29 (`planner_model: aks_long_target_accept_0.95`); the planner now shows cents for costs under $20. Restaurants weaken the cross-category saturation pattern (correlation −0.51 → −0.33 over 22 channels). **Five of seven categories done; next is retail.**
- **Retail (Larkhollow Home)** data generated (2026-11-29): **outcome is sales dollars** (John's choice), the first revenue outcome: config `kpi_type: revenue`, which `fit_model.py` passes to Meridian, so the default ROI prior is LogNormal(0.2, 0.9) per channel, not the 40%-contribution prior; `--calibrate` refuses revenue for now. TV, search, social, programmatic display, online video ($8.4M, 3.3% of sales; Schonfeld 5.86% ad-to-sales, BIA rank TV first among our channels); Census furniture/home furnishings seasonality (modest Nov/Dec bump, not the draft's "strong Q4"); own holiday sales events (+10%, spend surges) and local home sales as a new `market_drift` factor (elasticity 0.5, Zelman). Media is 8.4% of sales (lowest of any category); TV cheapest next dollar, search best on average. "Cost per outcome" is $ spend per $ of sales; Fit (`models/retail/aks_long_target_accept_0.95/`): converged (R-hat 1.011, ESS > 600, 0.47% divergent, Meridian score 100) and 20/20 truths inside intervals, **but only TV is learned**: the four digital channels' estimates sit near the prior median ($1.22) with 12-25x-wide intervals; search gets 37% of its true return, social 49%; the model says digital's next dollar returns 46-66 cents vs. a true $0.90-1.30. **Retail is not in the planner** (no `planner_model`); it's the case study's "passes but mostly repeats its priors" example. The planner never got return-per-dollar display (not needed without retail).
- **Wrap-up decision (2026-11-29): John chose to skip higher education and wrap up the project.** Six categories built, five in the planner. Recommended (John to confirm): no retail lift test (the stretch goal is already shown twice, and one test would fix only one of four channels). Remaining: Phase 6 case study and README (must say car insurance uses a simulated state's markets), then the repo goes public and the planner deploys to Streamlit Community Cloud. The line-item granularity experiment and a uniform lift-test round become future work unless John says otherwise.
- **Phase 6 drafted (2026-11-29):** `docs/case-study.md`, `README.md`, cross-category chart (`src/summarize.py` → `figures/case_study/accuracy_all_categories.png`) and planner screenshots in `docs/images/` (800 px, from the app's browser; John may retake sharper ones). John's calls (2026-11-29): MIT license (`LICENSE`); `hello.py` deleted; case study stays neutral (not first person), edited with /humanizer; README credits Claude Code; CLAUDE.md stays public as is.
- **Published (2026-11-29):** the repo is public, and the planner is live at https://mmm-scenario-planner.streamlit.app (Streamlit Community Cloud, Python 3.14, the platform default; all five categories checked on the live app and match local numbers). **The project is wrapped up.** Possible future work: the line-item granularity experiment, a lift-test round across categories, higher education.
- Practice for each new category: fit `--aks` (and `--long` if effective sample sizes fall below about 400; add `--target-accept 0.95` if many draws diverge), export, validate, then add `planner_model` if it validates. Calibrate with a simulated lift test only where validation shows a channel is badly off. Validation and the planner now use each category's `outcome_unit` instead of "accounts".
- Fitting happens in a **GitHub Codespace** (decided 2026-11-18) because John's Mac is Intel and current Meridian (TensorFlow 2.21) has no Intel Mac build. `.devcontainer/devcontainer.json` sets up Python 3.12 and installs `requirements-fit.txt` (Meridian 2.2.0) into the codespace's own `.venv`. Colab with a GPU is the backup if fitting on CPU is too slow. The Mac's `.venv` keeps the simulator packages; the app must read exported plain files (estimates, response curves), not a saved Meridian model.
