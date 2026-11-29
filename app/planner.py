"""Media budget scenario planner (Phase 4).

Run from the project folder, with the virtual environment active:

    streamlit run app/planner.py

Pick a category, move budget between channels and see what the model projects,
with ranges. It never fits a model: it reads the exported model draws (see
app/scenario.py for the math). The "Compare with the truth" switch is possible
only because the data is simulated.
"""

import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scenario as sc  # noqa: E402

# Colors follow the project's chart palette (same as the Phase 1 and 3 charts).
BLUE, BAND = "#2a78d6", "#cde2fb"
INK, INK_2, MUTED, AXIS = "#0b0b0b", "#52514e", "#898781", "#c3c2b7"
STEP_K = 10  # sliders move in $10K steps

st.set_page_config(page_title="Media Budget Scenario Planner", layout="wide")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@st.cache_resource
def load(key):
    return sc.load_category(key)


def money(x):
    return f"${x / 1e6:,.2f}M"


def dollars(x):
    return f"${x:,.2f}" if abs(x) < 20 else f"${x:,.0f}"  # cents for small costs (about $2 per transaction)


def slider_key(cat, ch):
    return f"budget:{cat.key}:{ch}"


def reset_budgets(cat):
    for ch in cat.channels:
        st.session_state[slider_key(cat, ch)] = round(cat.current_spend[ch] / 1000)


def in_sentence(label):
    """'Paid search' -> 'paid search', but keep acronyms like 'TV'."""
    return label if label.isupper() else label[0].lower() + label[1:]


def range_text(s, signed=False):
    f = "{:+,.0f}" if signed else "{:,.0f}"
    return f"Likely range: {f.format(s['low'])} to {f.format(s['high'])}"


# ---------------------------------------------------------------------------
# Header and category
# ---------------------------------------------------------------------------

categories = sc.available_categories()
st.title("Media budget scenario planner")
st.caption("If we move money between channels, what happens? Projections come from a "
           "marketing mix model (Google Meridian) fit to simulated data for a "
           "fictional brand.")
key = st.selectbox("Category", options=list(categories), format_func=categories.get)
cat = load(key)
st.markdown(f"**{cat.brand}** · outcome: **{cat.outcome_label.lower()}** per year")
U = cat.outcome_unit          # e.g. "account"
US = f"{U}s"                  # e.g. "accounts"
for test in cat.lift_tests:
    st.caption(f"**{cat.channel_labels[test['channel']]} is calibrated with an experiment.** "
               f"A simulated geo holdout test ({test['test_start']} to {test['test_end']}) "
               f"measured about {dollars(1 / test['measured_roi'])} per {U}, and the model "
               "used it as its starting belief for that channel.")

# ---------------------------------------------------------------------------
# Sidebar: the plan
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Annual media budget")
    st.caption("Drag to set each channel's yearly budget. The model covers $0 up to "
               f"{cat.max_multiplier:g}x today's spend, so the sliders stop there.")
    for ch in cat.channels:
        k = slider_key(cat, ch)
        if k not in st.session_state:
            st.session_state[k] = round(cat.current_spend[ch] / 1000)
        current_k = round(cat.current_spend[ch] / 1000)
        st.slider(cat.channel_labels[ch], min_value=0,
                  max_value=int(current_k * cat.max_multiplier), step=STEP_K,
                  format="$%,dK", key=k, help=f"Today: {money(cat.current_spend[ch])}")
    budgets = {ch: st.session_state[slider_key(cat, ch)] * 1000 for ch in cat.channels}
    total, total_now = sum(budgets.values()), sum(cat.current_spend.values())
    st.metric("Total budget", money(total),
              delta=f"{(total - total_now) / 1e6:+,.2f}M vs. today", delta_color="off")
    st.button("Reset to today's plan", on_click=reset_budgets, args=(cat,))
    st.divider()
    show_truth = st.toggle(
        "Compare with the truth",
        help="Possible only because this data is simulated: shows the true answer "
             "next to the model's, so you can see where the model would mislead you.")

# ---------------------------------------------------------------------------
# Headline numbers
# ---------------------------------------------------------------------------

r = sc.evaluate(cat, budgets)
changed = any(abs(budgets[ch] - cat.current_spend[ch]) >= 500 for ch in cat.channels)
new, change = sc.summarize(r.total_new), sc.summarize(r.change)
RANGE_HELP = ("The model's 90% range: if its assumptions hold, there's a 9-in-10 chance "
              "the real number falls inside it.")

# A 2x2 grid, so the labels stay readable on narrower screens.
c1, c2 = st.columns(2)
c3, c4 = st.columns(2)
with c1:
    st.metric(f"Extra {US} per year from media", f"{new['median']:,.0f}",
              help=RANGE_HELP + f" Counts only {US} the media drove, not the ones "
                   "that would happen anyway.")
    st.caption(range_text(new) + (f"  \nTrue: {r.true_total_new:,.0f}" if show_truth else ""))
with c2:
    if changed:
        st.metric("Change vs. today's plan", f"{change['median']:+,.0f}", help=RANGE_HELP)
        st.caption(range_text(change, signed=True)
                   + (f"  \nTrue: {r.true_change:+,.0f}" if show_truth else ""))
    else:
        st.metric("Change vs. today's plan", "–")
        st.caption("Move a slider to compare a new plan.")
with c3:
    if changed:
        st.metric("Chance this plan beats today's", f"{r.chance_better():.0%}",
                  help="Share of the model's 500 versions of the curves in which this "
                       f"plan produces more {US} than today's.")
        if show_truth:
            st.caption("Truth: this plan is "
                       + ("better." if r.true_change > 0 else "worse."))
    else:
        st.metric("Chance this plan beats today's", "–")
with c4:
    with np.errstate(divide="ignore"):
        cost = sc.summarize(np.where(r.total_new > 0, r.total_budget / r.total_new, np.inf))
    st.metric(f"Average cost per extra {U}",
              dollars(cost["median"]) if np.isfinite(cost["median"]) else "–",
              help=f"Total media budget divided by the extra {US} it produces.")
    if show_truth and r.true_total_new > 0:
        st.caption(f"True: {dollars(r.total_budget / r.true_total_new)}")

if changed:
    sentence = (f"The model expects this plan to deliver **{change['median']:+,.0f} "
                f"{US} a year** vs. today ({change['low']:+,.0f} to "
                f"{change['high']:+,.0f}), with a **{r.chance_better():.0%} chance** of "
                f"beating today's plan.")
    if show_truth and np.sign(r.true_change) != np.sign(change["median"]):
        st.warning(sentence + f" **In the simulated truth, it would deliver "
                   f"{r.true_change:+,.0f}.** The model points the wrong way here.")
    elif show_truth:
        st.info(sentence + f" In the simulated truth: {r.true_change:+,.0f}.")
    else:
        st.info(sentence)

# ---------------------------------------------------------------------------
# Chart 1: what changed, by channel
# ---------------------------------------------------------------------------

st.subheader("What changes, by channel")
if not changed:
    st.caption("Nothing yet: today's plan is selected. Move a slider in the sidebar.")
rows = []
for ch in cat.channels:
    s = sc.summarize(r.channel_new[ch] - r.channel_current[ch])
    rows.append({
        "channel": f"{cat.channel_labels[ch]}: {money(cat.current_spend[ch])} → "
                   f"{money(budgets[ch])}",
        "Budget today": money(cat.current_spend[ch]),
        "Budget in plan": money(budgets[ch]),
        "Change (best estimate)": s["median"], "Low": s["low"], "High": s["high"],
        "True change": r.true_channel_new[ch] - r.true_channel_current[ch],
    })
by_channel = pd.DataFrame(rows)
order = list(by_channel["channel"])
base = alt.Chart(by_channel).encode(
    y=alt.Y("channel:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)))
tooltip = [alt.Tooltip("channel:N", title="Channel"),
           alt.Tooltip("Change (best estimate):Q", format="+,.0f"),
           alt.Tooltip("Low:Q", format="+,.0f", title="Likely range from"),
           alt.Tooltip("High:Q", format="+,.0f", title="to")]
if show_truth:
    tooltip.append(alt.Tooltip("True change:Q", format="+,.0f"))
layers = [
    alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=AXIS).encode(x="x:Q"),
    base.mark_bar(color=BLUE, height=16, cornerRadius=3).encode(
        x=alt.X("Change (best estimate):Q",
                title=f"Change in extra {US} per year"),
        tooltip=tooltip),
    base.mark_rule(color=INK_2, strokeWidth=2).encode(x="Low:Q", x2="High:Q",
                                                      tooltip=tooltip),
]
if show_truth:
    layers.append(base.mark_tick(color=INK, thickness=3, size=24).encode(
        x="True change:Q", tooltip=tooltip))
if changed:
    st.caption("Bar = the model's best estimate, gray line = likely range"
               + (", black tick = the true change." if show_truth else "."))
    st.altair_chart(alt.layer(*layers).properties(height=230), width="stretch")

# ---------------------------------------------------------------------------
# Chart 2: response curves
# ---------------------------------------------------------------------------

st.subheader("Where each channel saturates")
st.caption(f"Each curve shows extra {US} per year at each annual budget. Where it "
           "flattens, more money buys little. Blue line = the model's best estimate, "
           "shaded = likely range, hollow dot = today, filled dot = your plan"
           + (", black dashed line = the true curve." if show_truth else "."))
for ch in cat.channels:
    bands = sc.curve_bands(cat, ch)
    bands["spend_m"] = bands["spend"] / 1e6
    m_today, m_plan = 1.0, budgets[ch] / cat.current_spend[ch]
    points = pd.DataFrame({
        "which": ["Today", "Your plan"],
        "spend_m": [cat.current_spend[ch] / 1e6, budgets[ch] / 1e6],
        "outcome": [float(np.median(sc.read_curve(cat.grid, cat.draws[ch], m)))
                     for m in (m_today, m_plan)],
    })
    x = alt.X("spend_m:Q", title="Annual spend ($M)")
    curve_tip = [alt.Tooltip("spend_m:Q", title="Spend ($M)", format=",.2f"),
                 alt.Tooltip("median:Q", title=f"Extra {US} (best estimate)",
                             format=",.0f"),
                 alt.Tooltip("low:Q", title="Likely range from", format=",.0f"),
                 alt.Tooltip("high:Q", title="to", format=",.0f")]
    chart_layers = [
        alt.Chart(bands).mark_area(color=BAND).encode(
            # Long outcome names don't fit beside a small chart; the caption
            # above already names the unit.
            x=x, y=alt.Y("low:Q", title=f"Extra {US} / year" if len(US) <= 12
                         else "Extra per year"), y2="high:Q"),
        alt.Chart(bands).mark_line(color=BLUE, strokeWidth=2).encode(
            x=x, y="median:Q", tooltip=curve_tip),
    ]
    if show_truth:
        chart_layers.append(alt.Chart(bands).mark_line(
            color=INK, strokeWidth=2, strokeDash=[5, 3]).encode(
            x=x, y="truth:Q",
            tooltip=[alt.Tooltip("spend_m:Q", title="Spend ($M)", format=",.2f"),
                     alt.Tooltip("truth:Q", title=f"True extra {US}", format=",.0f")]))
    point_tip = [alt.Tooltip("which:N", title=""),
                 alt.Tooltip("spend_m:Q", title="Spend ($M)", format=",.2f"),
                 alt.Tooltip("outcome:Q", title=f"Extra {US}", format=",.0f")]
    chart_layers += [
        alt.Chart(points[points["which"] == "Today"]).mark_point(
            shape="circle", size=90, filled=False, color=INK, strokeWidth=2).encode(
            x=x, y="outcome:Q", tooltip=point_tip),
        alt.Chart(points[points["which"] == "Your plan"]).mark_point(
            shape="circle", size=90, filled=True, color=BLUE, stroke="white",
            strokeWidth=1.5, opacity=1).encode(x=x, y="outcome:Q", tooltip=point_tip),
    ]
    # One full-width chart per channel, stacked, so each stays readable.
    mc, true_mc = sc.marginal_cost(cat, ch, budgets[ch])
    st.markdown(f"**{cat.channel_labels[ch]}** · {money(budgets[ch])} in your plan "
                f"(today {money(cat.current_spend[ch])})")
    st.caption(f"Next {U} at this budget: about **{dollars(mc['median'])}** "
               f"(likely {dollars(mc['low'])} to {dollars(mc['high'])})"
               + (f" · True: {dollars(true_mc)}" if show_truth else ""))
    st.altair_chart(alt.layer(*chart_layers).properties(height=240), width="stretch")

# ---------------------------------------------------------------------------
# Numbers, limits and sources
# ---------------------------------------------------------------------------

with st.expander("Numbers behind the charts"):
    table = by_channel.drop(columns=[] if show_truth else ["True change"])
    st.dataframe(table.round(0), hide_index=True)

st.subheader("Read before deciding")
# Which channel is cheapest for the next outcome at today's budget: model vs. truth.
today_costs = {ch: sc.marginal_cost(cat, ch, cat.current_spend[ch]) for ch in cat.channels}
model_cheapest = min(cat.channels, key=lambda ch: today_costs[ch][0]["median"])
true_cheapest = min(cat.channels, key=lambda ch: today_costs[ch][1])
if model_cheapest != true_cheapest:
    ranking_note = (f" Here, at today's budget the model ranks "
                    f"{in_sentence(cat.channel_labels[model_cheapest])} as the cheapest "
                    f"next {U}; the truth is "
                    f"{in_sentence(cat.channel_labels[true_cheapest])}. "
                    "Turn on *Compare with the truth* to see it.")
else:
    ranking_note = (f" Here, the model and the truth agree that "
                    f"{in_sentence(cat.channel_labels[true_cheapest])} is the cheapest "
                    f"next {U} at today's budget.")
st.markdown(
    "- **These are a model's projections, not guarantees.** The data is simulated and "
    f"{cat.brand} is fictional.\n"
    "- **Marketing mix models find patterns in history; they don't run experiments.** "
    "Spending that moves together with other things (like promotions or seasons) can "
    "fool them.\n"
    "- **Results depend on the model's starting assumptions (priors),** especially "
    "where each channel saturates, which history rarely pins down."
    + ranking_note + "\n"
    "- **Plans are scaled versions of the past.** Each channel keeps its historical "
    f"timing pattern, and budgets stay between $0 and {cat.max_multiplier:g}x today's.\n"
    "- **Test before moving real money.** A geo lift test or holdout on the channels "
    "you'd change is the way to check a plan like this.")

info = cat.fit_info
st.caption(f"Model: Google Meridian {info['meridian version']}, {info['baseline']}, "
           f"fitted {info['fitted'][:10]} on 3 years of simulated weekly data for 10 "
           f"markets. Ranges are the model's 90% ranges, from 500 versions of its curves.")
