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
| Random seed | 20261117 by default; a category can set its own (healthcare: 20261121) | n/a | Makes each dataset reproducible: rerunning the script gives identical data. Separate seeds give each category its own markets. |
| Fixed market sizes (optional) | A category can give each market's share of the population instead of random sizes | n/a | Lets car insurance mimic one state's market mix. |
| Monthly seasonality (optional) | A category can give 12 monthly values; the simulator draws a smooth weekly curve through the middle of each month | n/a | Lets a category use a sourced monthly pattern (automotive does). |
| Non-media factors | Each is one of five shapes: the same weeks in every market, short random windows by market, a lasting change from an opening week, a yearly wave that varies by season and market, or a slow random drift by market (added for retail). Each raises or lowers baseline demand by its `effect` when at 1.0. | Assumption | Covers promotions, competitor events, illness-type demand swings and local economic conditions. The shapes and sizes are invented. |
| Spending that follows a factor | A channel's `driver_spend_boost` raises its spend when the category's `spend_driver` factor is high | Assumption | Advertisers often spend more when demand is up. Spend and demand then move together, which is a realistic trap for the model. |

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

## Healthcare: Halderin Health (regional health system)

**Brand name check (2026-11-20):** web searches for "Halderin" with health, hospital,
clinic and medical found no organization by that name; the near matches were drug names.
Rejected candidates: "Tenbrook" (sounds like the real Ten Broeck Hospital), "Larkmoor"
(close to the real Larkin Health System and Larkridge Clinic), "Velmoor" (close to the
Velmora clinic group) and "Merrivane" (close to Merivale). Halderin Health is invented and is
not meant to resemble any real health system.

**Outcome:** appointment requests per week, by market.

### Markets and baseline demand

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Total population, market spread | 6,000,000 across 10 markets; lognormal sd 0.6 | Assumption | Same footprint as the bank, so categories are comparable. |
| Baseline requests | 40 per 100,000 people per week | Assumption | Sets the scale (about 2,300 a week with no media). Not based on health-system data. |
| Market baseline differences | lognormal, sd 0.15 | Assumption | As for the bank. |
| Underlying growth | +2% a year | Assumption | A mild trend. |
| Late-summer bump | +8% at week 32, width 3 weeks | Assumption | School and sports physicals. Plausible timing, not sourced. |
| Thanksgiving dip | -12% at week 47, about one week | Assumption | Fewer people book care over the holiday. Not sourced. |
| Winter holiday dip | -18% at week 52, about one week | Assumption | As above. |
| Random noise | sd = 8% of expected requests | Assumption | As for the bank. |

### Non-media factors

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Respiratory illness index: timing | A yearly wave peaking around week 6 (early February), shifted at random by about 3 weeks each season and 1.5 weeks by market, width 4 weeks | Sourced [C1] for timing; spreads are assumptions | CDC: flu activity most often peaks between December and February, and February is the most common peak month. |
| Respiratory illness index: severity | Varies by season (lognormal sd 0.35) and market (sd 0.20); a typical peak is about 1.0 | Sourced [C1] that impact varies by season; sizes are assumptions | CDC says flu's impact "varies from season to season." |
| Respiratory illness index: effect | +25% appointment requests at a typical peak | Assumption | Invented size. |
| Respiratory illness index as a model input | Given to the model as a weekly, market-level control | Sourced [C2] that such data exists | Real analysts could use CDC's weekly ILINet data (the share of outpatient visits for influenza-like illness), published nationally, by HHS region and by state. The simulated index is cleaner than real data. |
| Competitor clinic opening | Opens in 3 of 10 markets, at a random week between weeks 26 and 130 | Assumption | A lasting local change, unlike the bank's competitor's short promotions. |
| Competitor clinic effect | -10% appointment requests from the opening week on | Assumption | Invented size. |
| Spending follows illness | Search +40% and social +25% at a typical illness peak | Assumption | Health systems push urgent-care and flu-shot messages when illness is spreading. This makes illness a confounder the model has to separate from media. |

### Channels

The brief's draft for healthcare is brand TV and out-of-home plus search. **The mix and
budgets are assumptions, not a sourced health-system media plan.**

| Channel | Annual spend | Cost per 1,000 impressions | Spend pattern | Label |
|---|---|---|---|---|
| TV | $1.8M | $25 | Flights: about 6 weeks on, 4 off | Assumption |
| Out-of-home | $1.0M | $5 | Long flights: about 12 weeks on, 4 off (billboards are bought in blocks) | Assumption |
| Paid search | $1.4M | $40 | Follows seasonal demand and illness | Assumption |
| Paid social | $0.8M | $9 | Always on, rises with illness | Assumption |

Spend variation by market and week uses the same approach as the bank (market spread 0.30–0.40,
weekly noise 0.10–0.25; see `config/categories.yaml`). All of it is assumption.

### True channel effects

| Channel | Weekly carryover (decay) | Decay label | Saturation point (`true_ec`) | True average cost per request |
|---|---|---|---|---|
| TV | 0.55 | Within sourced range [R1] | 2.0 | $200 |
| Out-of-home | 0.25 | Within sourced range [R1] | 0.6 | $250 |
| Paid search | 0.10 | Within sourced range [R1] | 0.5 | $80 |
| Paid social | 0.15 | Within sourced range [R1] | 1.2 | $150 |

Saturation points and costs are **assumptions**, chosen so out-of-home saturates early and TV
late. They are not findings about health systems.

**Resulting numbers (from the simulation, not inputs):** average / marginal cost per request:
TV $200 / $293, out-of-home $250 / $617, paid search $80 / $245, paid social $150 / $278.
Media drives about 23% of appointment requests. Full values are in
`data/healthcare/ground_truth.json`.

---

## Automotive: Ostrawick Auto Group (regional dealer group)

**Brand name check (2026-11-24):** web searches for "Ostrawick" with auto, motors, dealership
and company found no business by that name. Rejected candidates: "Trenmore" (close to the real
Trenton Motor Group), "Corvallen" (reads as Corvallis, Oregon) and "Velderwood" (close to the
real Elderwood Motors). Ostrawick Auto Group is invented and is not meant to resemble any real
dealer group.

**Outcome:** new vehicles sold per week, by market (John's choice over test-drive bookings).

**Departure from the brief's draft:** the draft says "heavy TV and radio." NADA's 2025 data
[N1] shows franchised dealerships put about 17% of their advertising into TV (10.5%) and radio
(6.9%), and most of it into search, listing sites, SEO and social. The channel mix here follows
NADA's data.

### Markets and baseline demand

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Total population, market spread | 6,000,000 across 10 markets; lognormal sd 0.6 | Assumption | Same footprint as the other categories. |
| Baseline sales | 6.0 new vehicles per 100,000 people per week | Assumption | About 360 a week with no media. For scale: NADA reports 16,990 franchised dealers sold 16.2 million light vehicles in 2025 [N1]. |
| Market baseline differences, growth | lognormal sd 0.15; +1% a year | Assumption | As for the other categories; slower growth. |
| Monthly seasonality | Jan 0.80, Feb 0.91, Mar 1.10, Apr 0.99, May 1.08, Jun 1.04, Jul 0.99, Aug 1.06, Sep 0.98, Oct 0.95, Nov 0.98, Dec 1.12 (share of the year's average month), smoothed week by week | Sourced [B1] | U.S. total vehicle sales, not seasonally adjusted, averaged over 2016–2019 and 2023–2024 (2020–2022 skipped: pandemic and chip shortage). National, not regional, and partly reflects holiday events and incentives, which this simulation also adds separately (below), so peaks are somewhat exaggerated. |
| Random noise | sd = 12% of expected sales | Assumption | Higher than the other categories because weekly counts are small (median 30 vehicles per market-week, 14 in the smallest market). Real small-count noise could be larger still. |

### Non-media factors

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Dealer sales events: timing | 2-week events at Presidents' Day, Memorial Day, the Fourth of July, Labor Day, Black Friday and year-end | Sourced [D1], [X1] | Edmunds names Presidents' Day, Memorial Day, the Fourth of July and Labor Day as busy showroom holidays, and both sources point to Black Friday and year-end. Exact weeks and lengths are assumptions. |
| Dealer sales events: effect | +12% to baseline sales | Assumption | Invented size. |
| TV and radio heavy-up during events | Spend x1.8 (search x1.2, social x1.3) | Assumption | Dealers concentrate broadcast around events. This ties broadcast spend to a demand spike, the confounding trap for this category. |
| Manufacturer incentives: timing | The last 4 weeks of each quarter | Sourced [X1] for quarter-end timing | Experian notes an advantage "at the end of March, June, September and December." Treating them as automaker incentive windows is an assumption. |
| Manufacturer incentives: effect | +8% to baseline sales | Assumption | Invented size. Outside the dealer's control. |

### Channels

| Channel | Annual spend | Cost per 1,000 impressions | Spend pattern | Label |
|---|---|---|---|---|
| Paid search | $3.7M | $40 | Follows seasonal demand; x1.2 during events | Split sourced [N1]; total and pattern assumptions |
| Paid social | $2.5M | $9 | Always on; x1.3 during events | Split sourced [N1] |
| TV | $1.8M | $25 | Flights about 4 weeks on, 4 off; x1.8 during events | Split sourced [N1] |
| Radio | $1.2M | $12 | Flights about 3 weeks on, 3 off; x1.8 during events | Split sourced [N1]; CPM an assumption |

- **Split:** NADA's 2025 average dealership spent $123,698 on search engine marketing,
  $83,247 on social, $61,556 on TV and $40,451 on radio [N1]: 40% / 27% / 20% / 13% of those
  four. The budgets above follow that split.
- **Total:** $9.2M a year, about $390 per vehicle sold. As a check: NADA's $739 of advertising
  per new vehicle sold in 2025 [N1], times these four channels' 52.7% share of dealer ad
  budgets, is about $389. The rest of a dealer's budget (listing sites, SEO, direct mail,
  newspaper) isn't modeled.

### True channel effects

| Channel | Weekly carryover (decay) | Decay label | Saturation point (`true_ec`) | True average cost per vehicle |
|---|---|---|---|---|
| Paid search | 0.10 | Within sourced range [R1] | 0.5 | $1,400 |
| Paid social | 0.20 | Within sourced range [R1] | 1.0 | $2,400 |
| TV | 0.50 | Within sourced range [R1] | 2.2 | $1,600 |
| Radio | 0.30 | Within sourced range [R1] | 0.9 | $2,600 |

Saturation points and costs are **assumptions**, not findings about dealers.

**Resulting numbers (from the simulation, not inputs):** average / marginal cost per vehicle:
search $1,400 / $4,313, social $2,400 / $5,134, TV $1,600 / $2,164, radio $2,600 / $4,761.
Media drives about 23% of vehicles sold. As with the bank, search is cheapest on average and TV
is cheapest at the margin. Full values are in `data/automotive/ground_truth.json`.

---

## Car insurance: Brindlecrest Insurance (regional auto insurer)

**Brand name check (2026-11-24):** web searches for "Brindlecrest" with insurance, mutual and
company found no business by that name (the nearest, BrickStreet Mutual, is not a close
match). Brindlecrest Insurance is invented and is not meant to resemble any real insurer.

**Outcome:** online quotes started per week, by market.

**A simulated state's markets.** The 10 markets stand in for one state's TV markets, because
auto insurers price and file rates state by state [T1], [NC1]. They are **fictional**: their
sizes are invented to look like a state's market mix (one dominant market, two mid-size, a
tail of small ones), not taken from any real state. The case study must say so. (Real Census
figures for Virginia were considered and set aside: TV-market (DMA) populations depend on
Nielsen's licensed county lists, and real place names next to simulated numbers invite
misreading.)

### Markets and baseline demand

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Market sizes | 6,000,000 people; shares 34%, 18%, 14%, 8%, 6%, 5%, 5%, 4%, 3%, 3% (largest about 11x the smallest) | Assumption | Shaped like a state with one large metro TV market. Not a real state. |
| Baseline quotes | 60 online quotes started per 100,000 people per week | Assumption | About 3,600 a week with no media. |
| Market differences, growth | lognormal sd 0.15; +2% a year | Assumption | As for the other categories. |
| Seasonality | The shape of U.S. new-vehicle sales by month [B1], at 40% of its swing (Jan 0.92 ... Mar 1.04 ... Dec 1.05) | Shape sourced [B1]; the 40% scaling is an assumption | Buying a car sends people shopping for insurance, but most quotes come from renewals and rate shopping, so the swing is muted. |
| Random noise | sd = 8% of expected quotes | Assumption | As for the bank. |

### Non-media factors

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Competitor rate increase | A rival raises rates in some markets: one 12-week window per market per year, at random times | Assumption for timing and length; the link is sourced [I1] | J.D. Power's 2025 shopping study, as reported: "When consumers hear rates are changing, they start shopping," and record rate increases "put record numbers of customers into the market shopping for lower-priced policies." |
| Competitor rate increase: effect | +12% to baseline quotes while it lasts | Assumption | Invented size. Varies by market, like healthcare's competitor clinics. |
| Discount promotion | Brindlecrest's own promotion in every market: 4 weeks at the new year, in spring and in the fall | Assumption | Timing invented. |
| Discount promotion: effect | +10% to baseline quotes | Assumption | Invented size. |
| Spend rises during promotions | TV x1.6, search x1.4, social x1.3, online video x1.2 | Assumption | The confounding trap for this category, like the bank's sign-up bonus. |

### Channels

The brief's draft for car insurance is heavy TV and search. **The mix and budgets are
assumptions, not a sourced insurer media plan.**

| Channel | Annual spend | Cost per 1,000 impressions | Spend pattern | Label |
|---|---|---|---|---|
| TV | $3.0M | $25 | Flights about 5 weeks on, 3 off; x1.6 during promotions | Assumption |
| Paid search | $2.8M | $40 | Follows seasonal demand; x1.4 during promotions | Assumption |
| Paid social | $1.2M | $9 | Always on; x1.3 during promotions | Assumption |
| Online video | $1.0M | $20 | Flights about 6 on, 6 off; x1.2 during promotions | Assumption |

### True channel effects

| Channel | Weekly carryover (decay) | Decay label | Saturation point (`true_ec`) | True average cost per quote |
|---|---|---|---|---|
| TV | 0.55 | Within sourced range [R1] | 1.8 | $130 |
| Paid search | 0.10 | Within sourced range [R1] | 0.6 | $90 |
| Paid social | 0.20 | Within sourced range [R1] | 1.1 | $190 |
| Online video | 0.30 | Within sourced range [R1] | 0.9 | $220 |

Saturation points and costs are **assumptions**, not findings about insurers. They produce the
same pattern as the bank and the dealer group (search cheapest on average, TV cheapest at the
margin), because search is set to saturate early and TV late. That is a modeling choice, not
evidence that the pattern holds across industries.

**Resulting numbers (from the simulation, not inputs):** average / marginal cost per quote: TV
$130 / $190, paid search $90 / $242, paid social $190 / $373, online video $220 / $420. Media
drives about 24% of quotes. Full values are in `data/car_insurance/ground_truth.json`.

---

## Quick-service restaurants: Dunmarrow Burgers (regional burger chain)

**Brand name check (2026-11-29):** web searches for "Dunmarrow" with burger, restaurant and
company found no business by that name or a close one. Rejected candidates: "Marlowby" (close
to the UK chain Marlowe's Burgers), "Kettlemoor" (close to Kettle Restaurants, a U.S. diner
chain) and "Brackenford" (shares a prefix with the UK's Brack Burger). Dunmarrow Burgers is
invented and is not meant to resemble any real chain.

**Outcome:** guest transactions per week (in store, drive-thru and digital), by market.
Ordinary simulated markets, like the bank, healthcare and automotive.

**Departures from the brief's draft:** the draft says "high broadcast and social reach." For
*local* quick-service advertising, BIA ranks mobile first, then PC/laptop (both digital), then
direct mail, then broadcast TV [Q2], so digital gets the largest budget here and TV the second.
Direct mail isn't one of the brief's seven channel types, so it's left out.

### Markets and baseline demand

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Total population, market spread | 6,000,000 across 10 markets; lognormal sd 0.6 | Assumption | Same footprint as the other categories. |
| Baseline transactions | 7,000 per 100,000 people per week | Assumption | About 420,000 a week with no media: roughly 120 restaurants (one per 50,000 people) serving about 3,500 transactions a week each. Both figures are invented for scale. |
| Market baseline differences, growth | lognormal sd 0.15; +2% a year | Assumption | As for the other categories. |
| Monthly seasonality | Jan 0.896, Feb 0.976, Mar 1.015, Apr 1.010, May 1.041, Jun 1.048, Jul 1.023, Aug 1.027, Sep 0.990, Oct 0.986, Nov 0.981, Dec 1.006 (share of the year's average), smoothed week by week | Shape sourced [Q1]; applying it to burger-chain transactions is an assumption | U.S. sales at restaurants and other eating places, not seasonally adjusted, 2023–2025, divided by the days in each month (so February isn't low just for being short), each year scaled to its own average, then averaged. It covers full-service restaurants too, and it's dollar sales, so check-size changes are mixed in with traffic. |
| Random noise | sd = 8% of expected transactions | Assumption | As for the bank, healthcare and car insurance, so the categories stay comparable. |

### Non-media factors

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Limited-time offers: timing | Four 5-week offers a year, starting in weeks 6, 17, 28 and 41 | Assumption | Quick-service chains run offers through the year; the exact calendar is invented. |
| Limited-time offers: effect | +5% to baseline transactions | Range sourced [P1], [P2], [P3]; the 5% is an assumption | Placer.ai's weekly readings of chain offers range from +2.2% (McDonald's Big Arch launch week) and +2.5% (McDonald's $5 meal, week vs. its weekly average) to +3.8% (Burger King $5 meal, year over year) and +5.5% (Shamrock Shake, year over year). One-day value deals spiked much higher, and the bumps are often short-lived [P3]. |
| Spend surge behind offers | TV x1.8, radio x1.5, social x1.4, online video x1.3; out-of-home x1.0 | Assumption | Chains advertise their offers. This ties spend to a demand bump, the confounding trap for this category. Billboards are booked in advance, so they don't surge. |
| Competitor value deals | A rival's value promotion: 2 six-week windows a year per market, at random times; −4% to baseline transactions while it runs | Assumption | The 2024 value-meal promotions Placer.ai tracked [P1], [P2] drew traffic to the chains that ran them. How much a rival's deal costs Dunmarrow is invented. |

### Channels

| Channel | Annual spend | Cost per 1,000 impressions | Spend pattern | Label |
|---|---|---|---|---|
| TV | $2.6M | $25 | Flights about 4 weeks on, 2 off; x1.8 during offers | Rank sourced [Q2]; amount an assumption |
| Radio | $0.23M | $12 | Flights about 4 weeks on, 4 off; x1.5 during offers | Ratio to TV sourced [Q3] |
| Paid social | $2.6M | $9 | Always on; x1.4 during offers | Rank sourced [Q2]; amount an assumption |
| Online video | $1.6M | $20 | Flights about 6 weeks on, 2 off; x1.3 during offers | Rank sourced [Q2]; amount an assumption |
| Out-of-home | $0.8M | $5 | Long blocks, about 12 weeks on, 4 off | Assumption (no source found) |

- **Digital vs. TV:** BIA's 2024 local forecast puts quick-service restaurants at $5.0B of
  local advertising and ranks mobile, then PC/laptop, then direct mail, then broadcast TV
  [Q2]. It gives the order, not shares. Here digital (social + online video) gets $4.2M and
  TV $2.6M.
- **Radio:** quick-service traditional spend splits about 92% TV, 8% AM/FM radio, per Vivvix
  as reported by Radio Ink [Q3]. The article doesn't state the year or say exactly what the
  92% is a share of; it's read here as TV + radio only. Radio is 8% of TV + radio here. That
  makes radio tiny (about 0.4% of transactions), so the model should learn almost nothing
  about it: a realistic limit worth showing.
- **Out-of-home:** John's choice to include it. No source was found for its share; the budget
  is an assumption.
- **Total:** $7.8M a year. An assumption; no source was used for a regional chain's budget.
- CPMs are the same as in the other categories.

### True channel effects

| Channel | Weekly carryover (decay) | Decay label | Saturation point (`true_ec`) | True average cost per transaction |
|---|---|---|---|---|
| TV | 0.50 | Within sourced range [R1] | 2.0 | $1.80 |
| Radio | 0.30 | Within sourced range [R1] | 0.9 | $2.00 |
| Paid social | 0.20 | Within sourced range [R1] | 1.0 | $2.20 |
| Online video | 0.30 | Within sourced range [R1] | 1.0 | $2.80 |
| Out-of-home | 0.30 | Within sourced range [R1] | 0.6 | $3.20 |

Saturation points and costs are **assumptions**, set the same way as in the earlier categories
(TV saturates late, out-of-home early). They were not changed to suit the model after the
saturation-prior finding ("Across categories" below).

**Resulting numbers (from the simulation, not inputs):** average / marginal cost per
transaction: TV $1.80 / $2.56, radio $2.00 / $3.77, paid social $2.20 / $4.51, online video
$2.80 / $5.30, out-of-home $3.20 / $8.31. Media drives about 13% of transactions, less than
in the other categories (21–24%). TV is cheapest both on average and at the margin. Full
values are in `data/quick_service_restaurants/ground_truth.json`.

---

## Retail (omnichannel): Larkhollow Home (home goods retailer)

**Brand name check (2026-11-29):** a web search for "Larkhollow" with home found no business
by that name, only unrelated street and subdivision names (Lark Hill, Larkwood). Rejected
candidate: "Corvale" (close to Corvallis and to CorLiving, a furniture brand). "Tessbury" was
also clear and was offered as the alternative. Larkhollow Home is invented and is not meant to
resemble any real retailer.

**Outcome: sales dollars, online + in-store (John's choice).** This is the first category whose
outcome is money rather than a count. Meridian treats revenue differently (`kpi_type: revenue`):

| Item | Value | Label | Rationale |
|---|---|---|---|
| Default ROI prior | LogNormal(0.2, 0.9) on every channel: median $1.22 of sales per $1, 90% range about $0.28–5.37 | Sourced (Meridian 2.2.0 `prior_distribution.py`) | With a count outcome, Meridian instead gives every channel one shared prior sized so media drives about 40% of the outcome. So retail's priors aren't set the same way as the other six categories'. That's what an analyst using the defaults would get. |
| "Cost per outcome" in the data and validation | Dollars of spend per dollar of extra sales (e.g., $0.42 = $2.40 of sales per $1 spent) | n/a | Keeps the simulator and validation math unchanged. The planner and validation will need wording for return per dollar before this category is shown. |
| Lift-test calibration | Not set up for revenue yet; `fit_model.py --calibrate` stops with a message | n/a | The calibration code rebuilds the count-outcome default for untested channels, which would be wrong here. |

**Departures from the brief's draft:**
- *"Strong Q4 holiday peak":* not supported for this kind of store. Census sales at furniture and
  home furnishings stores run 8.7% above the year's daily average in November and 4.7% in
  December, with the low point in January (−8.1%) [S1]. That's a modest peak, and the data uses
  it as is. Bigger holiday spikes in the simulated data come from Larkhollow's own sales events.
- *Channel mix:* for local furniture-store advertising, BIA ranks direct mail first, then
  broadcast TV, then PC/laptop, then mobile ($4.4B in 2024) [Q2]. Direct mail isn't one of the
  brief's seven channel types, so it's left out, and TV is the largest single channel here.

### Markets and baseline demand

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Total population, market spread | 6,000,000 across 10 markets; lognormal sd 0.6 | Assumption | Same footprint as the other categories. Ordinary simulated markets. |
| Baseline sales | $70,000 per 100,000 people per week | Assumption | About $4.2M a week, or roughly $255M a year with media, seasonality and factors included. Invented for scale. |
| Market baseline differences, growth | lognormal sd 0.15; +2% a year | Assumption | As for the other categories. |
| Monthly seasonality | Jan 0.919, Feb 1.002, Mar 1.008, Apr 0.979, May 1.005, Jun 0.992, Jul 0.988, Aug 1.020, Sep 0.993, Oct 0.960, Nov 1.087, Dec 1.047 (share of the year's average), smoothed week by week | Shape sourced [S1]; applying it to one retailer is an assumption | U.S. sales at furniture and home furnishings stores, not seasonally adjusted, 2023–2025, divided by the days in each month, each year scaled to its own average, then averaged (same method as restaurants). The narrower "home furnishings stores" series stopped in September 2020, so the combined series is used. It counts store-based retailers; online-only sellers aren't in it. |
| Random noise | sd = 8% of expected sales | Assumption | As for most other categories, so they stay comparable. |

### Non-media factors

| Parameter | Value | Label | Rationale |
|---|---|---|---|
| Sales events: timing | Five 2-week events a year: Presidents' Day (week 7), Memorial Day (21), Fourth of July (26), Labor Day (35), Black Friday through Cyber Monday (47) | Assumption | Holiday-weekend sales are common in home furnishings retail; the exact calendar is invented. |
| Sales events: effect | +10% to baseline sales while one runs | Assumption | No source found for the size. The national November bump [S1] already includes the industry's Black Friday; this is Larkhollow's own event on top. |
| Spend surge behind events | TV x1.8, search x1.5, social x1.5, display x1.4, online video x1.3 | Assumption | Retailers advertise their sales. Spend and demand rise together, the confounding trap for this category. |
| Local home sales | Each market's existing-home sales drift above and below normal: sd 10%, half-life 26 weeks, markets independent | Assumption | Housing turnover differs by market and moves over months. The size and speed are invented. A real model would use a published local index instead. |
| Local home sales: effect | Sales change 0.5% for each 1% change in local home sales | Ratio sourced [Z1]; the 0.5 is an assumption | Zelman & Associates: in years when existing-home sales rose a median 9%, furniture units rose 5% (about 0.55); years when furniture units fell more than 4% saw home sales fall a median 11%. Those are national, yearly, correlational figures for furniture, not a measured local effect for home goods. |

The simulator gained a fifth factor shape for this (`market_drift` in `src/simulate.py`). The
existing categories regenerate byte for byte identical.

### Channels

| Channel | Annual spend | Cost per 1,000 impressions | Spend pattern | Label |
|---|---|---|---|---|
| TV | $3.0M | $25 | Flights about 4 weeks on, 3 off; x1.8 during events | Rank sourced [Q2]; amount an assumption |
| Paid search | $2.0M | $40 | Follows demand; x1.5 during events | Assumption |
| Paid social | $1.4M | $9 | Always on; x1.5 during events | Assumption |
| Programmatic display | $0.9M | $4 | Always on; x1.4 during events | Assumption |
| Online video | $1.1M | $20 | Flights about 6 weeks on, 2 off; x1.3 during events | Assumption |

- **Budget size:** Schonfeld & Associates' 2023 ratios put advertising at 5.86% of sales for
  home furniture, furnishings and equipment stores (fiscal 2022, weighted by company sales) and
  3.70% for furniture stores alone [S2]. Their advertising figure covers all marketing,
  including direct mail, point-of-purchase and production. Spending roughly half of that on
  these five media channels is an assumption: $8.4M a year, 3.3% of simulated sales.
- **Split:** TV gets the most of any single channel, following BIA's rank [Q2], and the four
  digital channels together get more than TV. The amounts are assumptions.
- CPMs are the same as in the other categories.

### True channel effects

| Channel | Weekly carryover (decay) | Decay label | Saturation point (`true_ec`) | True average return (sales per $1) | Same as cost per sales dollar |
|---|---|---|---|---|---|
| TV | 0.50 | Within sourced range [R1] | 2.0 | $2.40 | $0.42 |
| Paid search | 0.10 | Within sourced range [R1] | 0.5 | $4.00 | $0.25 |
| Paid social | 0.20 | Within sourced range [R1] | 1.0 | $2.20 | $0.45 |
| Programmatic display | 0.15 | Within sourced range [R1] | 1.2 | $1.40 | $0.71 |
| Online video | 0.30 | Within sourced range [R1] | 1.0 | $1.80 | $0.56 |

Returns and saturation points are **assumptions**, set the same way as in the earlier
categories: search has the highest average return but saturates early, TV saturates late, and
display is the weakest. They were not chosen to suit the model. All five average returns fall
inside the 90% range of Meridian's default revenue prior, but all five sit above its median
($1.22; the lowest is display's $1.40), so the prior pulls the estimates down somewhat.

**Resulting numbers (from the simulation, not inputs):** average / marginal cost per sales
dollar: TV $0.42 / $0.60, paid search $0.25 / $0.77, paid social $0.45 / $0.94, programmatic
display $0.71 / $1.37, online video $0.56 / $1.11. In return-per-dollar terms, the next dollar
returns $1.67 on TV, $1.30 on search, $1.06 on social, $0.90 on video and $0.73 on display.
TV is the cheapest next dollar; search is the best on average but already past its steep part.
Media drives 8.4% of sales, less than any other category (restaurants 13%, others 21–24%), so
the model has the least signal to work with here. Display drives only 0.5% of sales and will
be hard to learn. Full values are in `data/retail/ground_truth.json`.

---

## Model fitting (Phase 2): financial services

The model is fit with `src/fit_model.py` in a GitHub Codespace (2-core CPU, Python 3.12),
because current Meridian can't be installed on the project's Intel Mac.

| Item | Value | Label | Rationale |
|---|---|---|---|
| Model | Google Meridian 2.2.0, market-level (geo) model | Sourced [M2] | The tool named in the project brief. |
| Outcome type | Non-revenue (account counts), no revenue per account | Assumption | We don't assign a dollar value to an account. So Meridian's "ROI" here means extra accounts per dollar, and its "CPIK" (cost per incremental KPI) means cost per account. |
| Priors | Meridian's defaults throughout | Sourced [M4] | An analyst with no experiments to calibrate against would start here. The priors are deliberately **not** tuned toward the true answers. |
| Media prior | Total paid media contribution prior: mean 40%, sd 20% | Sourced [M4] | Meridian's default when the outcome isn't revenue. The true share is 21%, so this tests how far the default pulls. |
| Saturation (`ec`) prior | TruncatedNormal(0.8, 0.8, 0.1, 10) | Sourced [M4] | Default. The true values for search (0.4) and TV (2.5) sit on either side of it, which tests prior pull. |
| Baseline over time | One effect per week (156), shared by all markets | Sourced [M6] | Meridian's default for market-level models (`knots = None`). |
| Controls | Competitor promotion only | Assumption | The sign-up bonus runs in every market at the same time, so the weekly effects absorb it completely and the model can't estimate it separately. Its effect stays in the weekly baseline. |
| Carryover window | 8 weeks | Sourced [M3] | Meridian's default `max_lag`, the same as the simulation. |
| Sampling | 10 chains; 1,000 adaptation, 500 burn-in and 1,000 kept draws per chain; 500 prior draws; seed 20261118 | Sourced [M8] | The settings in Meridian's getting-started notebook. |
| Sampler target acceptance | 0.85 | Sourced [M7] | The sampler's default. Checked against 0.95 (below). |

### Convergence check, and which fit is used

Two full fits were run, identical except for the sampler's step size (target acceptance).
The standards come from Vehtari et al. [V1]: R-hat below 1.01 and effective sample size
(ESS) above 400. Meridian's own check uses a looser R-hat limit of 1.2.

| | Fit 1: target 0.85 (default) | Fit 2: target 0.95 (smaller steps) |
|---|---|---|
| Divergent draws | 90 of 10,000 (0.9%) | 9 of 10,000 (0.09%) |
| Worst R-hat: weekly baseline / market baseline | 1.05 / 1.04 | 1.37 / 1.27 |
| Worst R-hat: channel ROI | 1.008 | 1.09 |
| Lowest bulk ESS: weekly baseline / market-level media / channel ROI | 110 / 194 / 591 | 29 / 46 / 108 |
| Meridian's health check | Pass | Fail (convergence) |
| Media share of accounts (estimate) | 18.5% | 18.5% |
| Cost per account, search / TV (estimate) | $209 / $335 | $211 / $335 |

**Decision between these two: Fit 1** (`models/financial_services/`). Fit 2 is kept in
`models/financial_services/target_accept_0.95/` as the robustness check. Fit 1 was later
replaced as the main model by the automatic-knots model (next section).

- Smaller steps cut divergences tenfold, and every media estimate moved by about 1% or less.
  So Fit 1's divergences weren't distorting the media estimates.
- Smaller steps also made the sampler explore much more slowly, so Fit 2's chains no longer
  agree on the baseline. Fit 1 is the better-mixed fit.
- Fit 1's media parameters (carryover, saturation, ROI) meet the strict standard.

**Known weaknesses of Fit 1:**

- The weekly and market baseline parameters, and the market-level media coefficients, miss
  the strict standard (R-hat up to 1.05, ESS as low as 110). The likely cause, not yet
  confirmed: the model can shift weight between the weekly and the market baselines without
  changing its predictions, so the sampler drifts along that trade-off. The fit statistics
  and media estimates being identical across both fits are consistent with this.
- 0.9% of kept draws are divergent.
- The fit statistics flatter the model (R-squared 0.96, average error 1.3%). With one
  baseline per week, the model can absorb week-to-week noise shared by all markets. A close
  fit is **not** evidence that the media estimates are right. Phase 3 checks them against
  the truth.

### Second model: automatic knot selection (the main model from Phase 4 on)

Meridian's knot guide says: "We recommend starting with AKS for most use cases" [M9]. So a
second model was fit with Automatic Knot Selection (`python src/fit_model.py --aks`), saved
in `models/financial_services/aks/`.

| Item | Value | Label | Rationale |
|---|---|---|---|
| Baseline over time | Automatic Knot Selection: 38 knots chosen from the data | Sourced [M9], [M10] | Instead of one baseline per week, the baseline bends only at selected weeks. AKS fits a bendy line to the accounts data, pooled across markets, and keeps the bends that improve AIC (a fit score that penalizes extra parameters). |
| Controls | Sign-up bonus and competitor promotion | Sourced [M9] | With fewer knots, a national variable is no longer absorbed by weekly effects. The bonus affects both accounts and the bank's search and social spend, and Meridian's guide says controls should be variables that affect both media and the outcome. |
| Everything else | Same as Fit 1: default priors, sampling settings, seed | n/a | So the comparison isolates the baseline choice. |

AKS put knots at the start and end of each sign-up bonus, so the baseline can partly take
on the promotion's shape. The bonus control and the baseline compete to explain those
weeks, so the model's separation of the two shouldn't be assumed to be clean.

| | Fit 1: one baseline per week | Automatic knots: 38 knots |
|---|---|---|
| Worst R-hat: baseline | 1.05 | 1.016 |
| Lowest bulk ESS, any parameter | 110 | 464 |
| Divergent draws | 0.9% | 0.8% |
| R-squared | 0.96 | 0.91 |
| Sampling time (2-core codespace) | 30.5 min | 15.9 min |

**Decision: the automatic-knots model is the main model**, and the scenario planner uses
it. It meets the effective-sample-size standard, its baseline R-hat is close to the strict
1.01 limit, it is Google's recommended starting point, and in Phase 3 it came closer to the
truth on media's overall share of accounts (20.2% vs. Fit 1's 18.3%; true 21.1%) and on
search's average cost per account ($168 vs. $197; true $150). Fit 1 is kept for comparison.

**Known weaknesses of the automatic-knots model:**

- 0.8% of kept draws are divergent, and the baseline's R-hat (1.016) is slightly above the
  strict 1.01 limit.
- Saturation points are barely learned from the data. Search and TV miss the truth (see
  `models/financial_services/aks/validation/`).
- It ranks paid search as the cheapest place for the next dollar; the truth is TV. Its
  search marginal cost ($292 per account) is well below the true $510 and outside its 90%
  interval. Fit 1 makes the same ranking mistake, which suggests the limit is what the data
  can reveal, not the baseline setup.

---

## Healthcare model (Phase 5)

Fit the same way as the bank's main model (`python src/fit_model.py --category healthcare
--aks`): Meridian 2.2.0 defaults, automatic knot selection (47 knots), both non-media factors
as controls, 10 chains, 12 minutes. Saved in `models/healthcare/aks/`.

**Diagnostics:** media parameters converge cleanly (R-hat at most 1.005, ESS above 3,000).
The baseline and the two controls miss the strict standard (R-hat up to 1.05, lowest ESS
325–385), and 0.86% of draws are divergent. Meridian's health check passes.

**Validation (`models/healthcare/aks/validation/`): poor on paid search, the most important
channel.**

- TV, out-of-home and paid social: the true average cost, marginal cost, carryover and
  saturation point are inside the model's 90% intervals. TV is close on all four.
- **Paid search:** the model puts its average cost per request at $249, more than 3x the
  true $80, and the truth is outside the interval. Its marginal cost is $599 vs. a true $245.
- So the model ranks paid search as the *worst* place for the next dollar, when it is truly
  the best. Media's share of requests is 16.8% vs. a true 22.7%, also outside the interval.
- Search spend rises with the illness index (within-market correlation 0.49), and both the
  illness control and the automatic-knot baseline can explain the same winter rises. The
  likely explanation, not yet confirmed, is that the model credits illness and the baseline
  with part of what search did. This is the confounding trap built into the data.

**Decision: healthcare is not in the scenario planner** until this is fixed. Per the project
brief, a category that validates poorly is fixed or left out.

### Calibrating paid search with a simulated lift test

A real team facing this would run an experiment on the channel and feed the result to the
model as its prior. `src/lift_test.py` simulates that experiment, and `src/fit_model.py
--calibrate` uses it. Meridian calls this calibration [M13], [M14].

| Item | Value | Label | Rationale |
|---|---|---|---|
| Test design | Geo holdout: paid search paused in 3 of 10 markets (picked at random) for 8 weeks from Sept. 8, 2025; 2 more weeks measured while carryover fades; 12-week reference period before | Assumption | Measures average lift against zero spend, the estimand Meridian's calibration expects [M13], [M14]. Run outside flu season so illness doesn't distort it, and inside the modeling window so recency isn't an issue [M14]. |
| Estimator | Difference-in-differences: the test markets' drop below what the 7 control markets' trend predicts | Assumption | A standard, simple way to read a geo test. |
| Standard error | Spread of the estimate across 2,000 reruns with fresh noise | Assumption | A real test estimates this from its own data. Reruns capture outcome noise but not the method's small built-in bias (below). |
| Modeling data | Unchanged: the pause doesn't appear in the data the model is fit on | Assumption | A simplification. In reality the paused weeks would also be in the data and would help the model directly. |
| Prior for paid search (main) | LogNormal with mean 0.0126 and sd 0.0075 appointment requests per $: the test's result adjusted the way Meridian's CalibrationBuilder does | Sourced [M13] | Meridian widens the sd for differences between the test and the modeled channel. Spend rate: the test withheld $1,075/day vs. the channel's $3,846/day average (ratio 0.28, tau 2.58). Recency: the test ended 8 weeks before the data does (tau 0.11). Duration: 8 weeks against an 8-week carryover window (p 0.998, negligible). Mean adjustment: divided by p (negligible). Uses CalibrationBuilder's default carryover settings (alpha 0.5, 8 weeks), not the channel's true value. |
| Prior for paid search (first try, kept for comparison) | The raw result: mean 0.0126, sd 0.0039 | Assumption | `--raw-lift-test`, saved in `models/healthcare/aks_calibrated_raw/`. More confident than Meridian's guidance allows. |
| Priors for the other channels | Exactly Meridian's default for a non-revenue outcome: ROI mean 0.0127, sd 0.0122 appointment requests per $ | Sourced [M15] | Rebuilt with Meridian's own formula, so only paid search differs from the uncalibrated fit. |

**Result of the simulated test:** measured ROI 0.0126 ± 0.0039 appointment requests per
dollar (about $80 per request). True ROI during the test weeks: 0.0133 ($75). Across 2,000
reruns, the method averages 0.0118 ($85): a slight underestimate, because other channels'
flights differ between test and control markets. True ROI over all 3 years: 0.0125 ($80). The
uncalibrated model's estimate was $249.

Meridian's default prior for search was already centered near the truth (about $79 per
request) but very wide (sd ±96% of the mean). The test mainly **narrows** it: ±31% raw,
±60% after Meridian's adjustments.

**First calibrated fit (raw test result, `models/healthcare/aks_calibrated_raw/`):** the
estimates improved a lot. All 16 true values (4 measures x 4 channels) and media's share of
requests fell inside the 90% intervals. Paid search's average cost went from $249 to $111
(true $80), and its marginal cost from $599 to $360 (true $245). The other channels barely
changed, as intended. **But the sampler did not converge:** Meridian's convergence check
failed (R-hat up to 1.29 on the market baseline, 1.25 on the weekly baseline), 4.6% of draws
were divergent, and effective sample size fell as low as 19. The likely cause, not confirmed:
the tight search prior and the data pull in opposite directions, and the chains settle in
different compromises. Its estimates can't be trusted until a fit converges. So the next try
follows Meridian's guidance and widens the prior (the main row above).

**Second calibrated fit (Meridian-adjusted prior, `models/healthcare/aks_calibrated/`):**

| | Uncalibrated | Raw calibration | Meridian-adjusted |
|---|---|---|---|
| Paid search avg. cost per request (true $80) | $249 (outside interval) | $111 | $168 (just outside: 87–339) |
| Paid search marginal cost (true $245) | $599 (outside) | $360 | $439 |
| Media share of requests (true 22.7%) | 16.8% (outside) | 21.2% | 18.6% |
| Divergent draws | 0.86% | 4.6% | 1.1% |
| Worst R-hat: media parameters / baseline and controls | 1.005 / 1.05 | 1.07 / 1.29 | 1.01 / 1.27 |
| Meridian's convergence check | Pass | Fail | Fail |

- The media parameters now converge cleanly (R-hat at most 1.01, effective sample size above
  800). The baseline and the two controls do not (R-hat up to 1.27, ESS as low as 34): the
  chains disagree about how to split the winter rises between the illness index and the
  baseline.
- The tighter the prior on search, the closer its estimate to the truth, but the harder the
  model is to sample. The experiment and the observational data disagree, and the model has to
  reconcile them.
- None of the three gets the cheapest-next-dollar ranking right (true: search first). All
  three correctly put out-of-home last.

**Stopping rule, decided on 2026-11-23 before running the next fit:** one more fit of the
Meridian-adjusted calibrated model, unchanged except sampled twice as long (`--long`: 2,000
tuning steps, 1,000 burn-in, 2,000 kept draws per chain). If it passes Meridian's
convergence check, healthcare goes into the scenario planner using that fit, labeled as
experiment-calibrated. If it fails, healthcare stays out of the planner and is written up as a
case-study chapter, with no further attempts. The purpose is to test whether the chains were
just slow (more steps fix it) or the experiment and the data genuinely conflict (they won't),
without tuning the model until it passes.

**Outcome (2026-11-24): it passed, so healthcare is in the planner** with
`planner_model: aks_calibrated_long`. The long run (31.6 minutes) converged:
worst R-hat 1.020, effective sample size above 500 for every parameter group, 0.21% divergent
draws, Meridian's checks all pass. So the chains had been slow, not stuck between two answers.
Its media estimates match the 2,500-step run almost exactly, which shows that run's baseline
problems weren't distorting them.

Validation of the long run (`models/healthcare/aks_calibrated_long/validation/`): 15 of 16
true values inside the 90% intervals, and media's share of requests too (18.3% vs. a true
22.7%). The one miss is paid search's average cost: $173 per request vs. a true $80 (interval
$90–355), down from $249 uncalibrated. The model still ranks search third for the next dollar
(true: first) and correctly ranks out-of-home last. That is a similar level of accuracy to the
bank's main model, which also gets the ranking wrong. The planner shows a note that paid search
is calibrated with an experiment, and its "Compare with the truth" switch shows the remaining
gap.

---

## Automotive model (Phase 5)

Fit with Meridian 2.2.0 defaults and automatic knot selection (57 knots), with both non-media
factors as controls. No lift test.

| | Short run (`models/automotive/aks/`) | Long run (`models/automotive/aks_long/`) |
|---|---|---|
| Sampling | 10 chains x 2,500 steps, 10.8 min | 10 chains x 5,000 steps (`--long`) |
| Worst R-hat | 1.07 | 1.016 |
| Lowest effective sample size | 56 | 704 |
| Divergent draws | 3.8% | 1.4% |
| Meridian's checks | Pass | Pass |

The short run passed Meridian's check, but its effective sample sizes were far below 400. So
it got the same longer run healthcare needed, to hold every planner model to the same
standard. The estimates moved by about 3% or less between the two runs.

**Validation (long run, `models/automotive/aks_long/validation/`): good.** All 16 true values
(4 measures x 4 channels) are inside the 90% intervals, and so is media's share of vehicles
sold (19.6% vs. a true 22.7%). It is the first category where the model picks the right
cheapest place for the next dollar: TV at $2,151 per vehicle vs. a true $2,164.

Limits: the intervals are wide (paid search's average cost: $1,194–5,620 vs. a true $1,400),
and most saturation and carryover estimates are about as wide as their priors. Small weekly
counts and higher noise mean the data says less. TV is the best-pinned channel because its
on-off flights create clear variation.

**Decision:** automotive is in the scenario planner with `planner_model: aks_long`.

---

## Car insurance model (Phase 5)

Fit with Meridian 2.2.0 defaults and automatic knot selection (42 knots), with both non-media
factors as controls. No lift test.

| | Short run (`models/car_insurance/aks/`) | Long run, smaller steps (`models/car_insurance/aks_long_target_accept_0.95/`) |
|---|---|---|
| Sampling | 10 chains x 2,500 steps, 10.9 min | 10 chains x 5,000 steps, target acceptance 0.95, 42.3 min |
| Worst R-hat | 3.41 (each market's baseline); 2.58 (how much paid search's effect varies by market) | 1.006 |
| Lowest effective sample size | 13 | 919 |
| Divergent draws | 12.6% | 0.21% |
| Meridian's checks | Convergence fails; the other four pass | All pass |

This is the worst-converging fit in the project so far. Earlier short runs had worst R-hats
of 1.07–1.29 and at most 4.6% divergent draws. The failures are concentrated in the
market-level parts of the model: each market's baseline, each market's media effects, and how
much those effects vary between markets. The data was checked for an obvious cause (spend
correlation between channels, spend per person across markets, market sizes) and looks
similar to financial services, which converged. The short run's estimates aren't trusted
and weren't validated.

**Stopping rule, decided on 2026-11-25 before running the next fit:** one more fit of the
same model, unchanged except sampled twice as long with smaller sampler steps (`--long
--target-accept 0.95`: 2,000 tuning steps, 1,000 burn-in, 2,000 kept draws per chain, target
acceptance 0.95 instead of 0.85). Each change fixed a different problem earlier: smaller steps
cut financial services' divergent draws from 0.9% to 0.09%, and the longer run raised
automotive's lowest effective sample size from 56 to 704. It passes if Meridian's convergence
check passes, under 2% of draws diverge, and every parameter group's effective sample size is
above 400. If it passes, it gets the usual validation. If it fails, there is no more sampler
tuning: the next step is a change to the model's structure, discussed before it's made, or car
insurance stays out of the planner and becomes a case-study chapter.

**Outcome (2026-11-25): it passed** (table above), and it even meets the stricter R-hat
standard of 1.01. The estimates barely moved from the short run (each channel's median average
cost changed by 7% or less), so the short run had the right answer, but its chains hadn't agreed on it yet.

**Validation (`models/car_insurance/aks_long_target_accept_0.95/validation/`): mixed, the
weakest score so far, but the budget ranking is right.** 13 of 16 true values are inside the
90% intervals, and so is media's share of quotes (20.7% vs. a true 23.9%). The misses:

- **Paid search's average cost: $172 per quote vs. a true $90.** The model gives search about
  half its true credit. It's the same direction as healthcare's search miss, though smaller
  (healthcare's uncalibrated model had $249 vs. a true $80).
- **TV's average cost: $102 vs. a true $130**, just outside the interval ($80–130).
- **TV's saturation point: 0.89 vs. a true 1.8.** The model thinks TV saturates sooner and
  overstates TV's total effect. The two errors offset at today's spend: TV's marginal cost is
  $189 vs. a true $190.

The model ranks all four channels for the next dollar in the true order (TV, search, social,
video), the first category where the whole ranking is right. For the budget changes the
planner shows, TV's projected change is within 10% of the truth from half to double today's
spend. Search, social and video changes come out too small: halving search loses 5,540 quotes
a year in the model vs. 8,410 in truth. So the planner would be cautious about search, not
wrong about its direction.

### Calibrating paid search with a simulated lift test

John chose to test search before deciding on the planner. Same method as healthcare
(`src/lift_test.py`, then `fit_model.py --calibrate`), with one change of timing.

| Item | Value | Label | Rationale |
|---|---|---|---|
| Test design | Geo holdout: paid search paused in 3 of 10 markets (picked at random) for 8 weeks from June 23, 2025; 2 more weeks measured while carryover fades; 12-week reference period before | Assumption | Same design as healthcare's test. Moved from healthcare's Sept. 8 start because that week is the start of Brindlecrest's fall promotion, when search spend runs about 25% above normal. A test then would measure search at unusually high (more saturated) spend. The measured weeks end before the promotion; the reference period includes the spring one, which hits test and control markets alike. |
| Estimator, standard error, modeling data | Same as healthcare: difference-in-differences, spread across 2,000 reruns, modeling data unchanged | Assumption | See the healthcare table. |
| Random seed | 20261126, set before the test was run, and kept | Assumption | Rerunning with other seeds until a test lands near the truth would be cherry-picking. |
| Prior for paid search | LogNormal with mean 0.0081 and sd 0.0074 quotes per $: the test's result adjusted the way Meridian's CalibrationBuilder does | Sourced [M13] | Spend rate: the test withheld $3,026/day vs. the channel's $7,692/day (ratio 0.39, tau 1.54). Recency: the test ended 19 weeks before the data does (tau 0.29). Duration: p 0.998, negligible. |
| Priors for the other channels | Meridian's default for a non-revenue outcome: ROI mean 0.0135, sd 0.0123 quotes per $ | Sourced [M15] | Only paid search differs from the uncalibrated fit. |

**Result of the simulated test:** the test markets were markets 1, 3 and 9 (34%, 14% and 3%
of the population). $169,428 of search spend was withheld. Measured ROI: **0.0081 ± 0.0044
quotes per dollar (about $124 per quote).** True ROI during the test weeks: 0.0128 ($78), and
the method averages 0.0129 across reruns, so it's unbiased. This run came in about one
standard error low by chance, which happens in about 1 of 7 tests. True ROI over all 3 years:
0.0111 ($90). The uncalibrated model's estimate is 0.0058 ($172).

**Why this test may not help much:** after Meridian's adjustments, the test's prior for search
(mean 0.0081) is centered *below* the default prior the uncalibrated model already used
(0.0135), and it is about as wide relative to its mean (sd ±91% vs. ±91%). In healthcare, the
test landed near the truth and mainly narrowed the prior. Here it would mostly move the
prior's center down. The model's current estimate (0.0058) is below both, so the test should
still pull search up, but probably by less than in healthcare.

The calibrated fit is run anyway: a real team would calibrate with the test it got, since only
the simulation shows this result is low. Skipping it because of that would use information
no real team has.

**Decision rule, set on 2026-11-25 before running the calibrated fit:** one fit with
`--aks --calibrate --long --target-accept 0.95` (the settings that made the uncalibrated model
converge). It replaces the uncalibrated long run as the planner model only if both of these
hold:

1. It converges by the same standard: Meridian's convergence check passes, under 2% of draws
   diverge, and every parameter group's effective sample size is above 400.
2. It validates at least as well: at least 13 of 16 true values inside the 90% intervals, and
   the next-dollar ranking still in the true order.

Otherwise the uncalibrated long run (`aks_long_target_accept_0.95`) goes into the planner.
Either way, both fits are written up, and there are no further attempts.

**Outcome (2026-11-25): the calibrated fit passed both parts, so it became the planner
model** (until the QA change below). It made paid search slightly *worse*.

| | Uncalibrated long run | Calibrated long run | Truth |
|---|---|---|---|
| Sampling time | 42.3 min | 28.3 min | |
| Worst R-hat / divergent draws / lowest ESS | 1.006 / 0.21% / 919 | 1.022 / 0.13% / 613 | |
| True values inside 90% intervals | 13 of 16 | 13 of 16 (same misses) | |
| Next-dollar ranking | TV, search, social, video | TV, search, social, video | TV, search, social, video |
| Paid search avg. cost per quote | $172 (93–389) | $207 (105–519) | $90 |
| Paid search marginal cost per quote | $352 | $413 | $242 |
| Quotes lost a year if search is halved | 5,540 | 4,600 | 8,410 |
| Media share of quotes | 20.7% | 19.6% | 23.9% |

TV, social and video barely changed. Search moved away from the truth because the test came
in low: its prior (median about 0.0060 quotes per $ once the lognormal's skew is counted) sits
below the default prior's (about 0.0100), so it pulled search down. In healthcare, a test
that landed near the truth fixed most of search's error. Here, one test that came in low
by chance made it slightly worse, and a real team would have had no way to know.

The decision rule had a gap: it checked how many truths fell inside the intervals and the
ranking, but not whether search, the channel the test was for, got closer to the truth. The
rule was followed as written anyway, since changing it after seeing the results would defeat
the point of setting it in advance. It is also what a real team would do: use the
experiment-calibrated model. The difference for planning is modest. Both models rank the
channels correctly, and both understate what halving search would cost (the calibrated one
by about 45%, the uncalibrated one by about 34%).

**Change after QA (2026-11-29): the planner uses the uncalibrated long run**
(`planner_model: aks_long_target_accept_0.95`). John asked for the models to be as accurate
as reasonably possible. The two fits tie on the rule's checks, and the uncalibrated one is
closer to the truth on every measure where they differ (search's average and marginal cost,
the cost of halving search, media's share). This departs from the rule set in advance. It
doesn't tune anything: it picks the fit that already passed. Choosing by closeness to the
truth is only possible because the data is simulated. The calibrated fit and the lift test
stay in the repo as a case-study chapter on what one unlucky experiment does.

---

## Quick-service restaurant model (Phase 5)

Fit with Meridian 2.2.0 defaults and automatic knot selection (50 knots), with both non-media
factors as controls. Run with the long, smaller-step settings from the start
(`--aks --long --target-accept 0.95`, `models/quick_service_restaurants/aks_long_target_accept_0.95/`),
because the previous two categories needed them. No short run, no lift test.

| Check | Result |
|---|---|
| Sampling | 10 chains x 5,000 steps, 35.8 min |
| Worst R-hat | 1.013 (baseline); media parameters 1.007 or lower |
| Lowest effective sample size | 618 (baseline) |
| Divergent draws | 118 of 20,000 (0.59%) |
| Meridian's checks | Pass (all five) |

**Validation (`validation/`): good, with one channel off.** 18 of 20 true values (4 measures
x 5 channels) are inside the 90% intervals, and so is media's share of transactions (14.0%
vs. a true 13.4%). Both misses are TV:

| TV | Truth | Model (90% interval) |
|---|---|---|
| Average cost per transaction | $1.80 | $2.40 ($1.75–3.26), inside |
| Marginal cost per transaction | $2.56 | $3.86 ($2.81–5.70), outside |
| Carryover (weekly decay) | 0.50 | 0.32 (0.15–0.47), outside |
| Saturation point | 2.0 | 1.48 (0.77–2.45), inside |

The model gives TV about 25% too little credit, and too little of it lingers into later weeks.
At today's budget, the true TV curve sits at the top edge of the model's range.

Cheapest next dollar: the truth is TV ($2.56), then radio ($3.77). The model has radio ($2.91)
then TV ($3.86). Radio's range is very wide ($1.26–8.43) because it is about 3% of the budget,
so its first place rests on little data. The model also swaps social and video (true $4.51 and
$5.30; model $4.89 and $4.03). Out-of-home is last in both.

**Decision:** in the scenario planner with `planner_model: aks_long_target_accept_0.95`. This
follows the financial services precedent: the model's average costs are close, and its one
ranking error comes with wide intervals and a note in the planner. The planner now shows cents
for costs under $20, because whole dollars hid the differences at about $2 per transaction.

---

## Retail model (Phase 5)

Fit with Meridian 2.2.0 defaults for a revenue outcome (each channel's ROI prior LogNormal(0.2,
0.9), median $1.22 of sales per $1) and automatic knot selection (55 knots), with both non-media
factors as controls. Long, smaller-step settings from the start
(`models/retail/aks_long_target_accept_0.95/`). No lift test.

| Check | Result |
|---|---|
| Sampling | 10 chains x 5,000 steps, 28.1 min |
| Worst R-hat | 1.011 (baseline; ROI parameters also 1.011 at most) |
| Lowest effective sample size | 638 (baseline) |
| Divergent draws | 94 of 20,000 (0.47%) |
| Meridian's checks | Pass (all five; health score 100) |

**Validation (`validation/`): every true value is inside its interval, but only TV is
learned.** All 20 true values (4 measures x 5 channels) and media's share of sales (estimate
5.6%, 90% range 3.5–9.3%, true 8.4%) are inside the 90% intervals. That's because the
intervals are wide, not because the estimates are close:

| Channel | True average return per $1 | Model (median) | Model's share of the true return | Width of the 90% interval (high ÷ low) |
|---|---|---|---|---|
| TV | $2.38 | $1.90 | 80% | 2.6x |
| Paid search | $4.00 | $1.46 | 37% | 17.7x |
| Paid social | $2.22 | $1.08 | 49% | 14.4x |
| Programmatic display | $1.41 | $1.19 | 84% | 17.4x |
| Online video | $1.79 | $1.12 | 63% | 12.5x |

- The four digital channels' estimates sit near the prior's median ($1.22), and all 8 of their
  carryover and saturation intervals are about as wide as their priors. The data says
  little about them. Media drives 8.4% of sales here, the lowest of any category, and each
  digital channel 0.5–3%, against 8% weekly noise.
- Every channel's estimate is below its truth, because every true return is above the prior's
  median. Search, which saturates early, is furthest off (its saturation point is estimated at
  1.05 vs. a true 0.5, the cross-category pattern below).
- At the margin, the model ranks TV ($0.82 per sales dollar; true $0.60) and then search ($1.53;
  true $0.77) correctly, but gets the other three in the wrong order. It says the next dollar
  on search, social or video returns 46–66 cents, when the truth is $0.90–1.30. A planner built
  on it would make cutting digital look nearly free.

**Decision (2026-11-29): retail is not in the scenario planner** (no `planner_model`). The
brief says to fix a poorly validating model or leave it out. Coverage of 20 of 20 hides that
four of five channels are mostly the prior. A lift test on search would correct only one of
the four. It stays in the case study as the example where a model "passes" while mostly
repeating its starting assumptions.

---

## Across categories: saturation points come from the prior (QA, 2026-11-29)

Comparing the four planner models side by side shows a pattern no single category does. The
saturation point is barely learned from the data. Estimates land between 0.61 and 1.88
whatever the truth is (0.4 to 2.5), close to Meridian's default prior (centered on 0.8 [M4];
90% range about 0.2 to 2.2).

| Category | Search: true / estimated saturation point | Search: model's avg. cost ÷ true | TV: true / estimated saturation point | TV: model's avg. cost ÷ true |
|---|---|---|---|---|
| Financial services | 0.4 / 1.36 | 1.12 | 2.5 / 0.94 | 0.96 |
| Healthcare (calibrated) | 0.5 / 0.73 | 2.17 | 2.0 / 1.88 | 1.04 |
| Automotive | 0.5 / 1.10 | 1.69 | 2.2 / 1.64 | 0.92 |
| Car insurance | 0.6 / 1.17 | 1.91 | 1.8 / 0.89 | 0.78 |
| Quick-service restaurants (added after the QA) | no search | n/a | 2.0 / 1.48 | 1.33 |
| Retail (added after the QA; not in the planner) | 0.5 / 1.05 | 2.73 | 2.0 / 1.64 | 1.26 |

- Search was set to saturate early in every category (an assumption, see each category's
  table), and its saturation point is overestimated every time. A model that thinks search
  saturates later reads the same observed response as a straighter curve, so it infers a
  smaller total effect. Search's average cost comes out 1.1–2.2x the truth in all four.
- TV was set to saturate late, and its estimate is pulled down every time. Its average-cost
  error has no consistent direction: small in three categories, 0.78x in car insurance and
  1.33x in restaurants.
- Across the first four categories' 17 channels, the lower a channel's true saturation point,
  the more the model overstates its average cost (correlation of the logs: −0.51). Restaurants
  don't follow it: out-of-home saturates early but gets slightly too much credit (0.83x), and
  TV saturates late but gets too little (1.33x). With them, the correlation over 22 channels
  weakens to −0.33. The search pattern above still holds; restaurants have no search. Retail's
  search repeats it (2.73x); with retail, the correlation over 27 channels is −0.35.
- Marginal cost is not more accurate in general. Typical error (the median channel's "times
  off" factor) across the first 17 channels is about 32%, vs. about 20% for average cost; over
  all 22, it is 32% vs. 24%; over 27 with retail, 33% vs. 27%. For search and TV, marginal cost
  is closer in 5 of the first 8 cases.

This is a cause of the paid search misses in healthcare and car insurance. It probably adds
to the confounding with illness described for healthcare, and it is not a code error. In
the QA, the simulator's code was checked line by line against the Meridian equations and units
sourced above (normalized carryover, then saturation, with media scaled per person and by the
channel's median), and the true values use the same definitions Meridian reports.
The fixes that would be fair are a sourced prior for search's saturation point (none found
yet) or experiments that pin down each channel's total effect, as in healthcare. Using the
true values as priors would be cheating.

---

## Scenario planner (Phase 4)

The planner (`app/planner.py`, math in `app/scenario.py`) reads the main model's exported
draws. It never fits a model.

| Item | Value | Label | Rationale |
|---|---|---|---|
| Model used | The fit named by `planner_model` in `config/categories.yaml` (financial services: automatic knots) | n/a | Phase 3 decision. Keeping it in the config means a category change is a config edit. |
| How a budget change works | Each channel's spend is scaled up or down with its historical timing pattern (flights, markets, seasons) | Sourced [M11] | This is how Meridian defines a response curve. A real plan could change timing too, which the planner can't show. |
| Budget range | $0 to 2x each channel's current spend | Assumption | The exported curves stop at 2x. Beyond that, the planner would be guessing, so it refuses. |
| Between grid points | Straight-line interpolation between 5% steps of spend | Assumption | The curves are smooth, so this adds little error at this spacing. |
| Uncertainty ranges | 5th to 95th percentile across 500 model draws (a 90% range) | Assumption | 90% matches Meridian's default [M12]. The 500 draws are spread evenly across the fit's 10,000. Each draw is one consistent version of all five channels, so ranges on totals stay honest when money moves between channels. |
| "Next account" cost | 1 / the curve's slope, measured one grid step (5% of current spend) on each side | Assumption | At today's spend it matches the simulation's true marginal costs to within 1% for every channel. |
| Current spend | Rounded to the nearest $1,000 | Assumption | Matches the sliders exactly. The exported values carry cents of rounding error. |

---

## Limits to keep in mind

- Marketing mix modeling finds correlations in historical data. It does not run experiments,
  so it can be fooled by things that move together (for example, spend rising during promotions).
- Results depend on the model's priors and structural assumptions. Here the structure
  (carryover and saturation equations) is exactly right by construction, but the priors are
  Meridian's defaults, not the truth. Saturation points come mostly from those priors (see
  "Across categories" above). With real data the structure would not be exact either.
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
- **[M13]** Google Meridian, "Set custom ROI priors using past experiments" (calibration
  workflow; the standard error is widened for spend, recency and duration differences; designed
  for average-lift experiments against zero spend).
  https://developers.google.com/meridian/docs/advanced-modeling/set-custom-priors-past-experiments (accessed 2026-11-23)
- **[M14]** Google Meridian, "ROI priors and calibration" (estimand, timing and population
  differences between experiments and the model; `lognormal_dist_from_mean_std`).
  https://developers.google.com/meridian/docs/advanced-modeling/roi-priors-and-calibration (accessed 2026-11-23)
- **[M15]** Google Meridian 2.2.0 source code, `meridian/model/prior_distribution.py`
  (`_get_total_media_contribution_prior`: ROI mean = P_MEAN x total KPI / total spend, sd =
  P_SD x total KPI / sqrt(sum of squared channel spend)) and `meridian/constants.py`
  (`P_MEAN = 0.4`, `P_SD = 0.2`). A custom `roi_m` prior replaces this default.
  https://github.com/google/meridian/blob/v2.2.0/meridian/model/prior_distribution.py (accessed 2026-11-23)
- **[N1]** National Automobile Dealers Association, *NADA Data 2025: Annual Financial Profile
  of America's Franchised New-Car Dealerships* (dealership advertising: $739 per new unit sold
  in 2025; average per-dealership spend by medium; 16,990 dealers sold 16.2 million light
  vehicles). https://www.nada.org/media/4695 (accessed 2026-11-24)
- **[B1]** U.S. Bureau of Economic Analysis, Total Vehicle Sales (TOTALNSA, not seasonally
  adjusted, monthly), via FRED, Federal Reserve Bank of St. Louis. Monthly indices computed
  from 2016–2019 and 2023–2024. https://fred.stlouisfed.org/series/TOTALNSA (accessed 2026-11-24)
- **[X1]** Experian, "When Is the Best Time to Buy a Car?" (Ben Luthi, Jan. 15, 2026): deals
  around Memorial Day, the Fourth of July, Labor Day, Black Friday and New Year's; an advantage
  at the end of March, June, September and December.
  https://www.experian.com/blogs/ask-experian/should-you-buy-car-at-end-of-year/ (accessed 2026-11-24)
- **[D1]** Edmunds (Ronald Montoya), "The best time to buy a car, according to Edmunds data,"
  syndicated by Stacker, Nov. 13, 2026: Presidents Day, Memorial Day, Fourth of July and Labor
  Day showroom traffic; Black Friday; December discounts. (Edmunds' own page blocked automated
  access.) https://stacker.com/stories/autos-transportation/best-time-buy-car-according-edmunds-data (accessed 2026-11-24)
- **[T1]** Federal Insurance Office, U.S. Department of the Treasury, *Report on Personal Auto
  Insurance Markets and Technological Change* (January 2025): "Usually, insurers must submit
  these rates to state regulators for approval."
  https://home.treasury.gov/system/files/311/Report%20on%20Personal%20Auto%20Insurance%20Markets%20and%20Technological%20Change.pdf (accessed 2026-11-24)
- **[NC1]** National Association of Insurance Commissioners, "State Insurance Charts: Rate
  Filing Methods for Property/Casualty Insurance, Workers' Compensation, Title" (state-by-state
  filing methods such as prior approval and file-and-use).
  https://content.naic.org/sites/default/files/model-law-chart-pa-10-rate-filing-methods-for-property-casualty-insurance-workers-comp-title.pdf (accessed 2026-11-24)
- **[I1]** Insurance Journal, "JD Power: Drivers Keep Shopping Even as Auto Insurance Price
  Increases Slow" (May 2, 2025), reporting J.D. Power's 2025 U.S. Insurance Shopping Study
  (fielded April 2024–January 2025; 12,720 respondents). J.D. Power's own page blocked
  automated access. https://www.insurancejournal.com/news/national/2025/05/02/822373.htm (accessed 2026-11-24)
- **[C1]** U.S. Centers for Disease Control and Prevention, "Flu Season" (flu activity most
  often peaks December–February, with February the most common peak month; impact varies
  by season). https://www.cdc.gov/flu/about/season.html (page dated 2025-09-26; accessed 2026-11-20)
- **[C2]** U.S. Centers for Disease Control and Prevention, "U.S. Influenza Surveillance:
  Purpose and Methods" (ILINet: weekly outpatient influenza-like illness data, national, by HHS
  region and by state). https://www.cdc.gov/fluview/overview/index.html (accessed 2026-11-20)
- **[M6]** Google Meridian 2.2.0 source code, `meridian/model/spec.py` (`knots = None` means one
  knot per time period for geo models).
  https://github.com/google/meridian/blob/v2.2.0/meridian/model/spec.py (accessed 2026-11-19)
- **[M7]** Google Meridian 2.2.0 source code, `meridian/model/posterior_sampler.py` (default
  `target_accept_prob` of 0.85; divergences counted in kept draws).
  https://github.com/google/meridian/blob/v2.2.0/meridian/model/posterior_sampler.py (accessed 2026-11-19)
- **[M8]** Google Meridian, "Getting started" notebook (sampling settings).
  https://developers.google.com/meridian/notebook/meridian-getting-started (accessed 2026-11-18)
- **[V1]** Vehtari, A., Gelman, A., Simpson, D., Carpenter, B., & Bürkner, P.-C. (2021).
  Rank-normalization, folding, and localization: An improved R-hat for assessing convergence
  of MCMC. *Bayesian Analysis*, 16(2), 667–718. https://arxiv.org/abs/1903.08008
- **[M9]** Google Meridian, "Setting knots" (recommends starting with Automatic Knot
  Selection; national variables are redundant when every time period has its own knot).
  https://developers.google.com/meridian/docs/advanced-modeling/setting-knots (accessed 2026-11-20)
- **[M10]** Google Meridian 2.2.0 source code, `meridian/model/knots.py` (AKS fits a spline
  to the population-scaled KPI and selects knots by AIC).
  https://github.com/google/meridian/blob/v2.2.0/meridian/model/knots.py (accessed 2026-11-20)
- **[M11]** Google Meridian 2.2.0 source code, `meridian/analysis/analyzer.py`,
  `response_curves` (curves assume "the historical flighting pattern across geos and time
  periods for each media channel").
  https://github.com/google/meridian/blob/v2.2.0/meridian/analysis/analyzer.py (accessed 2026-11-19)
- **[M12]** Google Meridian 2.2.0 source code, `meridian/constants.py`
  (`DEFAULT_CONFIDENCE_LEVEL = 0.9`).
  https://github.com/google/meridian/blob/v2.2.0/meridian/constants.py (accessed 2026-11-19)
- **[Q1]** U.S. Census Bureau, "Retail Sales: Restaurants and Other Eating Places"
  (MRTSSM7225USN), monthly, not seasonally adjusted, millions of dollars, Monthly Retail Trade
  and Food Services release, via FRED (last updated 2026-11-17).
  https://fred.stlouisfed.org/series/MRTSSM7225USN (accessed 2026-11-29)
- **[Q2]** BIA Advisory Services, "2024 U.S. Local Ad Forecast: Category and Vertical Spending
  by Media," April 2024 (Quick Service Restaurants/Fast Foods: $5.0B of local advertising in
  2024; media ranker: mobile, then PC/laptop, direct mail, TV OTA).
  https://www.bia.com/wp-content/uploads/BIA-Vertical-Local-Ad-Spend-Analysis-Report-April-2024.pdf (accessed 2026-11-29)
- **[Q3]** Radio Ink, "Radio Advertising Feeds Fast Food Restaurant Success," March 19, 2024
  ("92% allocated to TV and only 8% to AM/FM radio," per Vivvix; year and base not stated).
  https://radioink.com/2024/03/19/radio-advertising-feeds-fast-food-restaurant-success/ (accessed 2026-11-29)
- **[P1]** Placer.ai, "Limited Time Offers: Price Wars Boost Visits," July 11, 2024.
  https://www.placer.ai/anchor/articles/limited-time-offers-price-wars-boost-visits (accessed 2026-11-29)
- **[P2]** Placer.ai, "Limited Time Only: The Trend Continues," August 15, 2024.
  https://www.placer.ai/anchor/articles/limited-time-only-the-trend-continues (accessed 2026-11-29)
- **[P3]** Restaurant Dive, "McDonald's Big Arch Burger drives only mild traffic boost," March
  23, 2026 (Placer.ai data).
  https://www.restaurantdive.com/news/mcdonalds-big-arch-burger-traffic-impact-placerai/815397/ (accessed 2026-11-29)
- **[S1]** U.S. Census Bureau, "Retail Sales: Furniture and Home Furnishings Stores"
  (MRTSSM442USN), monthly, millions of dollars, not seasonally adjusted, via FRED (last updated
  2026-11-17). https://fred.stlouisfed.org/series/MRTSSM442USN (accessed 2026-11-29)
- **[S2]** Schonfeld & Associates, "Advertising Ratios & Budgets, 2023," as published by the
  Radio Advertising Bureau ("2023 Ad To Sales"): SIC 5700, retail home furniture, furnishings &
  equipment stores, ad dollars 5.86% of sales; SIC 5712, furniture stores, 3.70% (fiscal 2022).
  https://www.rab.com/unusual/pdfs/june2024/2023%20Ad%20To%20Sales.pdf (accessed 2026-11-29)
- **[Z1]** Zelman & Associates (Marius Morar), "Furniture Demand Faces the Elasticity Test, but
  Housing Turnover and Home Price Appreciation Hold the Key," February 13, 2026 (PCE furniture
  units; NAR existing-home sales).
  https://www.zelmanassociates.com/resources/zelman-insights/2026-02-(1)/furniture-demand-faces-the-elasticity-test,-but-ho (accessed 2026-11-29)
