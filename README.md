# Media Budget Scenario Planner

*If we move money from one channel to another, what happens?*

This project answers that question with a marketing mix model (MMM), and then checks the
answer. It simulates three years of weekly data for six fictional brands with channel effects
set in advance, fits Google's [Meridian](https://github.com/google/meridian) to each, and
scores every estimate against the known truth. A Streamlit planner lets a non-analyst move
budget between channels and see the projected effect with its uncertainty.

**Try the planner: [mmm-scenario-planner.streamlit.app](https://mmm-scenario-planner.streamlit.app)**
· **Read the case study: [docs/case-study.md](docs/case-study.md)**

![Model estimate divided by the truth, for every channel in all six categories](figures/case_study/accuracy_all_categories.png)

The short version: with the model's structure exactly right and clean data, Meridian recovered
total media effects and most channels' average costs. It was much less reliable on where
channels saturate and on the next dollar, which is the number budget decisions need. It
consistently undervalued paid search, and in one category it "passed" every check while
learning almost nothing about four of five channels.

## Important caveats

- **All data is simulated.** The brands (Quillmont Bank, Halderin Health, Ostrawick Auto
  Group, Brindlecrest Insurance, Dunmarrow Burgers, Larkhollow Home) are invented. No real
  company's spend or sales were used. The car insurance markets are a simulated state's
  markets, not a real state.
- **This is a best case for MMM.** The simulator uses the same equations the model assumes.
  Real data won't, so real accuracy will be worse.
- **MMM is correlational and sensitive to its priors.** Results depend on data quality and on
  starting assumptions, and they should be checked with experiments before money moves.
- Every sourced number and every assumption is listed in
  [docs/assumptions.md](docs/assumptions.md).

## The planner

![Scenario planner](docs/images/planner_headline.png)

Five categories are in the planner. Retail is left out because its model didn't validate well
enough (see the case study). A "Compare with the truth" switch shows the true values next to
the model's.

## What's here

```
config/categories.yaml    every category's settings (brand, channels, seasonality, true effects)
src/simulate.py           generates each category's data, ground truth and charts
src/fit_model.py          fits Meridian (run in a GitHub Codespace)
src/export_results.py     exports estimates and response curves to plain files (Codespace)
src/lift_test.py          simulates a geo holdout experiment for calibration
src/validate.py           scores a fit against the truth (scorecards, response curves)
src/summarize.py          cross-category chart and table for the case study
app/planner.py            the Streamlit scenario planner (math in app/scenario.py)
data/<category>/          simulated data, ground truth, true response curves
figures/<category>/       charts of each simulated dataset
models/<category>/<fit>/  fit summaries, diagnostics, exported estimates, validation
docs/                     case study, assumptions and sources, screenshots
```

Saved Meridian model files are not committed (size). Everything the planner and validation
need is in each fit's `export/` folder.

## Running it

Two environments, because Meridian (TensorFlow 2.21) has no build for Intel Macs:

- **Locally** (Python 3.13 was used): simulation, validation and the planner.
- **GitHub Codespace** (Python 3.12, set up by `.devcontainer/devcontainer.json`): model
  fitting and export. A codespace installs `requirements-fit.txt` (Meridian 2.2.0) on creation.

### Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run the planner on the committed results:

```bash
streamlit run app/planner.py
```

Regenerate a category's data (the same seed gives identical data):

```bash
python src/simulate.py --category automotive
```

Score a fit against the truth, and rebuild the case-study chart:

```bash
python src/validate.py --category automotive --fit-dir models/automotive/aks_long
python src/summarize.py
```

### In the codespace

```bash
source .venv/bin/activate
python src/fit_model.py --category automotive --aks --long
python src/export_results.py --category automotive --fit-dir models/automotive/aks_long
```

Fit options: `--aks` (automatic knot selection for the baseline), `--long` (twice as many
sampling steps), `--target-accept 0.95` (smaller sampler steps when many draws diverge),
`--calibrate` (use a simulated lift test from `src/lift_test.py` as a channel's prior). The
output folder name records the options used. A full fit took 12 to 42 minutes on a 2-core
codespace.

Category keys: `financial_services`, `healthcare`, `automotive`, `car_insurance`,
`quick_service_restaurants`, `retail`. Each category's planner fit is its `planner_model` in
`config/categories.yaml`.

## Credits

Built with [Claude Code](https://claude.com/claude-code), Anthropic's AI coding assistant.
John March directed the project and made its decisions: the categories, outcomes and channels,
which fixes to try when a model missed, and what went into the planner. Claude Code wrote most
of the code and drafted the documentation, including this README and the case study.

Built on [Google Meridian](https://github.com/google/meridian) (Apache 2.0) and
[Streamlit](https://streamlit.io). Data sources for the simulation are cited in
[docs/assumptions.md](docs/assumptions.md).

## License

[MIT](LICENSE).
