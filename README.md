# EduYield

**Countries pay for school. Children don't always get the learning.**
EduYield shows, for any country, how much school spending is not turning into learning, which similar countries do better, and the least wasteful way to spend the next budget, including what it means for paper, e-waste and carbon.

**[Open the live app → eduyield.streamlit.app](https://eduyield.streamlit.app)**

10Alytics Global Hackathon 2026 · Education track · **SDG 12** Responsible Consumption and Production (with SDG 4 Quality Education) · Team 345

![EduYield home page](docs/screenshots/home.png)

---

## Contents

1. [The problem](#the-problem)
2. [What EduYield does](#what-eduyield-does)
3. [A worked example: Côte d'Ivoire](#a-worked-example-côte-divoire)
4. [How it works](#how-it-works)
5. [Design decisions and why we made them](#design-decisions-and-why-we-made-them)
6. [Data sources](#data-sources)
7. [Limitations](#limitations)
8. [Run it on your computer](#run-it-on-your-computer)
9. [Tests](#tests)
10. [Deploy your own copy](#deploy-your-own-copy)
11. [Project structure](#project-structure)
12. [Team](#team)

---

## The problem

Almost every child in the world now goes to school: the share of people with some schooling rose from 17% in 1820 to 87% in 2020. But being in school is not the same as learning. In the typical country, only **66%** of the time children spend in school turns into learning; in many low-income countries it is closer to 50%.

That gap is an **SDG 12 problem**, not only an education problem:

- **Public money is consumed without producing the result it was meant for.** Every year of schooling that does not become learning is a resource spent with little return.
- **The usual fixes can create new waste.** Single-use textbooks reprinted every year use hundreds of tonnes of paper. Programmes that give one tablet to every pupil, in places where most rural homes have no electricity, create e-waste and carbon long before they create learning.
- **Decision-makers rarely see both sides at once:** how much learning their spending buys, and what each way of spending it costs the environment.

EduYield is a decision-support tool for **ministries of education, donors and NGOs** that puts those numbers side by side for one country at a time.

## What EduYield does

You pick a country and go through four steps. Every step opens with a plain-English answer, shows at most three key numbers and one chart, and keeps the method and raw tables in expandable sections.

| Step | Question it answers | What you see |
|---|---|---|
| **1 · Waste** | How much primary and secondary school spending is not turning into learning? | The **Ghost Spend** range: *avoidable* (the gap to similar countries that already do better) up to *total* (the gap to the world's best systems), plus the secondary-school money exposed to children dropping out |
| **2 · Peers** | Which countries at the same income get more learning? | Three **Positive Deviants**: same income group, similar population structure, more learning |
| **3 · Materials** | Books or tablets: what does each option cost, and what does it waste? | Five-year cost, paper, e-waste and CO₂e for 100,000 pupils: yearly printed books vs one tablet per pupil vs the option that fits the country's electricity supply |
| **4 · Plan** | You have a budget. Where should it go? | An optimised split across four kinds of spending, with safeguards, projected outcomes and a **one-page policy brief** to download |

**Nigeria** gets special treatment: international data has no primary/secondary spending split or secondary enrolment by gender for Nigeria, so EduYield rebuilds those inputs from Nigerian sources and runs the same formula (see [Nigeria: priced from national sources](#nigeria-priced-from-national-sources)).

## A worked example: Côte d'Ivoire

Côte d'Ivoire is the main demo country because its spending (2018) and learning (2020) data are recent and close together.

**Step 1: Waste.** Côte d'Ivoire spent **$1.55B** on primary and secondary schools in 2018. Children got **60%** of the learning those school years could deliver. So between **$203M** (avoidable, compared with similar countries) and **$624M** (compared with the world's best systems) a year did not turn into learning. Secondary enrolment is about 50 percentage points lower than primary enrolment, for girls and boys alike.

![Step 1](docs/screenshots/step1-waste.png)

**Step 2: Peers.** Senegal, Kenya and Uzbekistan are in the same income group and turn 66–76% of school time into learning. More is possible at the same income.

**Step 3: Materials.** Only 45% of rural homes have electricity. One tablet per pupil would cost **$52.3M** and leave **143 tonnes of e-waste** over five years. Shared, rugged classroom devices cost $30.1M with 73 tonnes. Printed books remain the cheapest ($8.0M), so the app says plainly that devices only make sense where they clearly improve learning.

**Step 4: Plan.** With a **$25M** budget, the optimiser puts **$18.8M** into keeping children in school and **$6.2M** into better teaching with reusable books. Girls are falling behind in secondary school, so at least 25% of the budget is protected for them. Projected (illustrative): about 131,000 children kept in school over five years.

![Step 4](docs/screenshots/step4-plan.png)

Try Chad next: with only 1% rural electricity, the same $25M budget is split across all four areas, including $3.2M for shared solar hubs.

## How it works

```mermaid
flowchart LR
    A[World Bank API v2<br/>OWID / UNESCO files] --> B[build_master_panel.py<br/>one row per country,<br/>each value with its year]
    B --> C[peer_engine.py<br/>income baseline + peers]
    C --> D[(eduyield_scored.parquet<br/>217 countries)]
    D --> E[ghost_spend.py<br/>Step 1]
    D --> F[peer_engine.py<br/>Step 2]
    D --> G[circular_matrix.py<br/>Step 3]
    D --> H[optimizer.py<br/>Step 4]
    E & F & G & H --> I[brief_exporter.py<br/>policy brief]
    E & F & G & H --> J[app.py<br/>Streamlit app]
```

The data pipeline runs once and saves two Parquet files in `data/processed/`. The app only reads those files, so it starts fast and needs no internet connection.

### Step 1: Learning yield and Ghost Spend

- **Learning yield (ERY)** = learning-adjusted years of school ÷ expected years of school, both from the World Bank Human Capital Index for the same year. It equals the country's harmonised test score ÷ 625. A country at 100% would learn as much per school year as the best-performing systems.
- **Total Ghost Spend** = primary + secondary public spending × (1 − learning yield).
- **Avoidable Ghost Spend** = spending × (median learning yield of the three peers − own learning yield).
- **At risk from drop-outs** = secondary spending × the gap between primary and secondary net enrolment.

Money is in nominal US dollars and covers primary and secondary only (universities are excluded). Ghost Spend is a **learning-shortfall index priced at what the system spends**. It is not a measure of fraud or theft.

### Step 2: Peers ("Positive Deviants")

For each country we fit a smooth curve of learning yield against income per person, using leave-one-out predictions so that no country helps predict itself. A country that learns more than its income predicts is a *Positive Deviant*. Peers are the three nearest Positive Deviants in the **same World Bank income group**, matched on income, share of young people and share of rural population. Countries with fewer than 1 million people are excluded as peers, because micro-states are poor comparators for large countries. Peers show what is possible; they do not show what caused it.

### Step 3: Materials lifecycle model

For 100,000 pupils over five years, the model compares three options on cost, paper, e-waste and CO₂e:

1. **Yearly printed books** (today's default in many systems)
2. **One tablet per pupil**
3. **The option that fits the grid**, chosen from rural electricity access (a stand-in for school power):
   - below 40% → long-lasting books shared over 4–5 years plus one shared solar hub per 40 pupils
   - 40–75% → shared rugged classroom devices (about 3 pupils per device) plus reusable print and slate kits
   - 75% and above → open-licence digital textbooks with refurbishment and take-back

All 34 constants (book cost and weight, device lifespan, embodied carbon, grid emission factor and others) live in [`config/assumptions.csv`](config/assumptions.csv) with a low, base and high value and a source. Most cite a published source (manufacturer carbon reports, UK government conversion factors, World Bank textbook studies); the 14 that don't are labelled as team assumptions. The full simulator in the app lets you move any constant ±25% and shows whether the ranking changes.

**The honest result:** one tablet per pupil is the worst option on cost, e-waste and carbon in every grid tier. In low-power countries, the grid-matched option costs about the same as yearly printing (+4%), uses 73% less paper and adds offline digital lessons, but emits slightly more carbon. We do not claim it beats paper on carbon.

### Step 4: Budget optimiser

The optimiser splits a budget across four kinds of spending:

| Lever | In the app | Target group |
|---|---|---|
| 1 | Better teaching + reusable books | all children |
| 2 | Solar hubs & shared devices | rural children without electricity |
| 3 | Keeping children in school | children who drop out between primary and secondary |
| 4 | Sustainability lessons | all children |

It is a **linear program** solved with SciPy's HiGHS solver (`scipy.optimize.linprog`). It maximises a weighted score of children kept in school, learning gained and CO₂e avoided (default weights 40/40/20, adjustable in the app).

- **Diminishing returns:** each lever has three spending steps with falling impact (weights 1.0, 0.7, 0.4), so the budget spreads instead of going all into one lever.
- **Room follows need:** each lever's room in the budget is proportional to the size of its problem in that country, i.e. the cost of reaching its whole target group. A country with few drop-outs has little room for retention spending; a country where every rural home has power gets no solar money.
- **Country context:** impact per dollar is adjusted for income per person (costs), the drop-out gap of the disadvantaged gender (retention) and the learning shortfall (learning gains).
- **Safeguards:**
  - Solar hubs and devices are only funded alongside teaching (at most $0.50 per $1 of teaching), because hardware without pedagogy rarely improves learning.
  - When girls or boys are clearly behind in secondary school (gender parity index outside 0.95–1.05), at least 25% of the budget goes to keeping the disadvantaged group in school.
  - The optimiser never buys one device per pupil.
- **Robustness:** a feasibility check explains when a safeguard cannot be met (for example, "maximum feasible floor at this budget: 12%"). If the solver fails, a rule-based fallback applies the same rules and says so.

> **Important:** the impact-per-dollar coefficients in [`config/coef_table.csv`](config/coef_table.csv) are **provisional team assumptions**, not evidence-backed estimates. Step 4 outcomes are illustrative scenarios that show how the method works; the app labels them that way.

### Nigeria: priced from national sources

World Bank data has Nigeria's learning yield (49% in 2020) but not the spending split or the gender enrolment data that the receipt needs. Instead of leaving Nigeria blank or guessing, [`src/nigeria_estimate.py`](src/nigeria_estimate.py) fills exactly those inputs from sourced figures in [`config/nigeria_national.csv`](config/nigeria_national.csv) (value, year, source, page and link for each), and the app runs the same `ghost_spend_receipt()` as for every other country.

| Step | Lower bound | Upper bound | Source |
|---|---|---|---|
| States' actual education spending (36 states, 2022) | ₦1,010B | ₦1,010B | NGF *Education Sector Expenditure & Institutional Review* 2024, p. 8 |
| Share for primary + secondary | 32.2% (budget lines tagged to these levels) | 48.1% (ministry overhead spread across levels) | same report, p. 17, Table 2 (2022 budgets) |
| Federal basic-education transfers (UBEC) | not added (already booked in state budgets) | + ₦89B | UBEC audited accounts 2022, pp. 18, 23–25 |
| **Primary + secondary spending** | **₦326B ($764M)** | **₦575B ($1.35B)** | World Bank 2022 rate, ₦425.98 per $ |

Result: **at least $178M–$315M a year** of avoidable Ghost Spend (₦76B–₦134B), and $386M–$682M against the world's best systems. Drop-out and gender come from the 2021 MICS survey (NBS and UNICEF): secondary attendance is 19 points below primary for girls and 23 for boys, so nationally boys drop off more and the Step 4 safeguard protects boys. National averages hide large regional gaps.

Both bounds are a **floor**: Local Government pay for primary teachers, federal unity colleges and the FCT are not reported by level in these sources. The national figures were gathered and checked by the team (state spending: Lawal Abdulmuiz; UBEC and MICS: Onabiyi Samson Ayomide), including three data-integrity issues in the NGF report that we avoided (a mislabelled sentence on p. xi, an arithmetic overflow in one 2021 row, and the June 2023 exchange-rate unification, which is why 2022 is the base year).

### Policy brief

The brief is a one-page Markdown file built only from the numbers computed in Steps 1–4: the waste range, the peers, the materials choice, the budget plan, the evidence tier of each lever and the data caveats. Nothing in it is typed by hand.

## Design decisions and why we made them

| Decision | Why |
|---|---|
| **A range, not one "waste" number** | Measured against the world's best systems, even strong countries show a shortfall. The *avoidable* figure, based on similar countries that already do better, is the realistic target, so we show both. |
| **Missing data stays missing** | No value is filled in silently. Every number carries its year and a quality tier: Observed (2018–2021), Recent (2015–2017), Historical (2010–2014) or Missing. The app warns when spending and learning come from different years. |
| **Nigeria priced from national sources, as a range** | Nigeria has the most out-of-school children in the world, but World Bank data can't price it. Rather than guess, we rebuilt the two missing inputs from Nigerian public-finance and survey data, kept every step visible, and show a lower and upper bound instead of one number. |
| **"Fits the grid", not "go digital"** | A device that cannot be charged becomes e-waste. Matching the option to rural electricity access is the core SDG 12 idea in Step 3. |
| **Peers within the same income group** | Comparing Côte d'Ivoire with Finland teaches little. Comparing it with Senegal and Kenya shows what is achievable with similar resources. |
| **A linear program with explicit safeguards** | Every constraint is a readable rule a ministry can question (bundling, equity floor, no one-to-one devices). The solver is transparent, fast and deterministic. |
| **Python and Streamlit only** | One language from data pipeline to interface let a three-person team build, test and deploy in the hackathon window, with free hosting on Streamlit Community Cloud. |
| **One answer per page** | A first-time visitor should understand each page without explanation. Methods and tables are one click away, not in the way. |

## Data sources

| Source | Used for |
|---|---|
| [World Bank World Development Indicators](https://data.worldbank.org/) (API v2) | Spending, enrolment, population, GDP, electricity, pupil-teacher ratio, out-of-school children |
| [World Bank Human Capital Index](https://www.worldbank.org/en/publication/human-capital) | Learning-adjusted years of school, expected years of school |
| [Our World in Data](https://ourworldindata.org/) / UNESCO Institute for Statistics | Long-run schooling access, gender enrolment, out-of-school data |
| [NGF Education Sector Expenditure & Institutional Review 2024](http://ngfrepository.org.ng:8080/jspui/handle/123456789/6306), [UBEC audited financial statements 2022](https://documents1.worldbank.org/curated/en/099090524022030159/pdf/P160430-80040e44-7304-45b5-93e7-29ca5db9aff1.pdf), [Nigeria MICS 2021](https://www.unicef.org/nigeria/media/6316/file/2021%20MICS%20full%20report%20.pdf) | Nigeria spending and attendance estimate ([`config/nigeria_national.csv`](config/nigeria_national.csv)) |
| UNICEF Nigeria, MICS 2021, UBEC, Nigerian federal budget (via news sources) | Nigeria context facts ([`config/nigeria_facts.csv`](config/nigeria_facts.csv)) |
| Manufacturer product carbon reports (Apple, Amazon, Dell, Getac), UK DESNZ conversion factors, Ember, World Bank textbook studies | Materials model constants (links in [`config/assumptions.csv`](config/assumptions.csv)) |

**Coverage:** 217 countries in the panel; 172 with a learning yield; 153 with primary + secondary spending; 134 with a full Ghost Spend receipt from international data, plus Nigeria from national sources.

## Limitations

- **Step 4 coefficients are team assumptions.** The method is real; the impact numbers are illustrative until they are calibrated against evaluations (for example, the Global Education Evidence Advisory Panel's cost-effectiveness reviews).
- **Spending and learning years can differ.** The app shows both years and lowers its confidence label when the gap is large.
- **Rural electricity is a stand-in for school electricity**, which is not reported for most countries.
- **Nigeria's estimate is a floor built from budget shares.** The NGF report has no actual spending split by level, so 2022 budget shares are applied to 2022 actual spending; LGA teacher pay is not included.
- **National averages hide regional gaps.** The Nigeria method works state by state (each state's budget by level plus its MICS attendance), which is the natural next step.
- **Peers are associations, not causes.** They point to where to look, not what to copy.

## Run it on your computer

You need **Python 3.12** (newer versions should also work) and Git.

```bash
# 1. Get the code
git clone https://github.com/Chiarinze/TEAM-345.git
cd TEAM-345

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install the dependencies
pip install -r requirements.txt

# 4. Start the app
streamlit run app.py
```

The app opens at **http://localhost:8501**. It reads the panels already saved in `data/processed/`, so no internet connection or API key is needed.

<details>
<summary>Your system Python is older than 3.12?</summary>

Install [uv](https://docs.astral.sh/uv/) and let it fetch Python 3.12 just for this project, without touching your system Python:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
streamlit run app.py
```
</details>

### Rebuild the data (optional)

```bash
python src/build_scored_panel.py
```

This re-reads the files in `data/raw/`, refreshes World Bank indicators through API v2 if the cache is incomplete, and rewrites both Parquet panels plus `data/processed/coverage_report.csv`. You only need this if you change source data or the panel logic.

## Tests

```bash
python -m pytest tests -q
```

**46 tests** cover:

- **Materials model (Module C):** every constant has a value range and source; grid-tier thresholds; missing electricity data is flagged; paper totals match a hand calculation; one tablet per pupil never beats the grid-matched option in low-power countries; durable print cuts paper; sensitivity scales outputs; bad inputs are rejected.
- **Nigeria estimate:** every input has a year and link; spending matches a hand calculation; attendance gives the right drop-off and parity; the receipt uses the standard formula; only Nigeria can be estimated this way.
- **Optimiser (Module D):** the budget is never exceeded; diminishing returns spread the budget; the bundling rule holds; the equity floor goes to girls or boys as the data says; infeasible floors are explained; bad inputs are rejected; one device per pupil is never offered; countries with missing data still solve; the fallback obeys the same rules; splits differ between real countries; no solar money where every rural home has power; every country in the panel runs.

## Deploy your own copy

1. Fork this repository (it must be public, or give Streamlit access to private repos).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub and click **Create app**.
3. Choose your fork, branch `main`, main file `app.py`.
4. Under **Advanced settings**, choose **Python 3.12**.
5. Click **Deploy**. The first build takes a few minutes; every push to `main` redeploys automatically.

Keep `data/processed/*.parquet` committed: the deployed app has no other data source.

## Project structure

```text
app.py                       Streamlit app: home page, 4 steps, Nigeria page
.streamlit/config.toml       theme
requirements.txt             pinned dependencies

src/
  fetch_wb.py                World Bank API v2 downloads
  build_master_panel.py      aligns sources; keeps each value's year and quality tier
  build_scored_panel.py      builds both panels and the coverage report
  ghost_spend.py             Step 1: learning yield and Ghost Spend receipt
  peer_engine.py             Step 2: income baseline, residuals, peers
  circular_matrix.py         Step 3: materials lifecycle model
  optimizer.py               Step 4: budget optimiser (SciPy HiGHS)
  nigeria_estimate.py        Nigeria inputs from national sources
  brief_exporter.py          one-page policy brief
views/
  modality_view.py           full materials simulator (inside Step 3)

config/
  assumptions.csv            materials constants with low/base/high values and sources
  coef_table.csv             optimiser coefficients (provisional team assumptions)
  nigeria_national.csv       Nigeria spending and attendance inputs, each with source, page and link
  nigeria_facts.csv          context facts for the Nigeria page
data/
  raw/                       source files and cached World Bank downloads
  processed/                 master and scored panels read by the app
  stub/                      synthetic rows for interface development only

tests/                       pytest suite (46 tests)
docs/screenshots/            images used in this README
CONTRACT.md                  function signatures shared between modules
MODULE_C_NOTES.md            materials model notes
PITCH_STORY.md               evidence sheet behind the pitch numbers
```

## Team

**Team 345**

- **Lawal Abdulmuiz** (team lead): product specification, data panels, learning yield and Ghost Spend (Module A), peer engine (Module B), optimiser coefficients, Nigeria state spending data, pitch story
- **Onabiyi Samson Ayomide**: World Bank data pipeline, coverage report, materials lifecycle model and simulator (Module C), materials assumptions and sources, policy brief exporter, Nigeria facts, UBEC and MICS data
- **Chidera Arinze**: Streamlit app and user experience, budget optimiser (Module D), Nigeria estimate module, tests, deployment, documentation

Built for the 10Alytics Global Hackathon 2026.
