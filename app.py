"""EduYield: where does school money stop turning into learning?

10Alytics Global Hackathon 2026 · Education track · SDG 12 (with SDG 4)
Run locally:  streamlit run app.py

Pages only display function outputs; metric logic lives in src/ (contract in CONTRACT.md).
Every page follows one template: a question, a plain-English answer, three key numbers,
one simple chart, then details tucked into expanders.
"""
from __future__ import annotations

import base64
import html
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.brief_exporter import brief_markdown
from src.circular_matrix import lifecycle_comparison, load_assumptions
from src.ghost_spend import ghost_spend_receipt
from src.nigeria_estimate import attendance, load_national, nigeria_row, spending_estimate
from src.optimizer import GUARDRAILS, LEVER_NAMES, load_coef_table, optimize
from src.peer_engine import match_peers, peer_scorecard
from views.modality_view import render_modality_view

ROOT = Path(__file__).resolve().parent
TEAM_NAME = "Team 345"
TEAM_MEMBERS: list[str] = []  # e.g. ["Full Name 1", "Full Name 2", "Full Name 3"]
DEFAULT_ISO3 = "CIV"  # demo country: complete, recent data
SUGGESTED = ["CIV", "SEN", "RWA", "TCD", "NGA"]
PEER_MIN_POPULATION = 1_000_000  # same filter as src/build_scored_panel.py (no micro-states as peers)

HOME = "Home"
STEPS = ["1 · Waste", "2 · Peers", "3 · Materials", "4 · Plan"]
NIGERIA = "Nigeria"
PAGES = [HOME, *STEPS, NIGERIA]

GREEN, GREEN_LIGHT, AMBER, RED, GREY, INK = "#1F6F54", "#DCEFE6", "#B7791F", "#C0392B", "#C9CED6", "#1F2933"
PLAIN_LEVERS = {1: "Better teaching + reusable books", 2: "Solar hubs & shared devices",
                3: "Keeping children in school", 4: "Sustainability lessons"}

st.set_page_config(page_title="EduYield", page_icon=str(ROOT / "assets" / "favicon.png"), layout="wide",
                   initial_sidebar_state="collapsed")
LOGO_SRC = "data:image/svg+xml;base64," + base64.b64encode((ROOT / "assets" / "logo.svg").read_bytes()).decode()

st.markdown(f"""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], header[data-testid="stHeader"] {{display: none;}}
.block-container {{padding-top: 1.4rem; max-width: 1120px;}}
h1 {{font-size: 2.0rem !important; line-height: 1.2 !important;}}
.ey-brand {{font-size: 1.45rem; font-weight: 800; color: {INK}; letter-spacing: -0.01em; display: flex;
  align-items: center; gap: 10px;}}
.ey-logo {{width: 36px; height: 36px; flex: 0 0 36px;}}
/* Step tabs: a little larger so they match the logo and the country box */
[data-testid="stButtonGroup"] button {{min-height: 46px; padding: 0.45rem 1.05rem;}}
[data-testid="stButtonGroup"] button p {{font-size: 1.02rem;}}
.ey-word span {{color: {GREEN};}}
.ey-tag {{color: #6B7280; font-size: 0.85rem; margin-top: -2px;}}
.ey-step {{color: {GREEN}; font-weight: 700; font-size: 0.8rem; letter-spacing: 0.08em; text-transform: uppercase;}}
.ey-answer {{background: {GREEN_LIGHT}; border-left: 5px solid {GREEN}; border-radius: 8px;
  padding: 16px 20px; font-size: 1.12rem; line-height: 1.55; color: {INK}; margin: 6px 0 18px;}}
.ey-hero {{font-size: 2.5rem; font-weight: 800; line-height: 1.15; color: {INK}; margin: 18px 0 10px;}}
.ey-hero span {{color: {GREEN};}}
.ey-lead {{font-size: 1.15rem; color: #374151; line-height: 1.6; max-width: 760px;}}
.ey-stat {{background: #F7F5EF; border-radius: 10px; padding: 18px 20px; height: 100%;}}
.ey-stat .n {{font-size: 2.0rem; font-weight: 800; color: {INK};}}
.ey-stat .l {{font-size: 0.95rem; color: #374151; margin-top: 2px;}}
.ey-stat .s {{font-size: 0.75rem; color: #6B7280; margin-top: 8px;}}
.ey-howcard {{border: 1px solid #E5E7EB; border-radius: 10px; padding: 16px 18px; height: 100%; background: #fff;}}
.ey-howcard .num {{display: inline-block; width: 28px; height: 28px; border-radius: 50%; background: {GREEN};
  color: #fff; text-align: center; line-height: 28px; font-weight: 700; margin-bottom: 8px;}}
.ey-howcard .t {{font-weight: 700; color: {INK}; margin-bottom: 4px;}}
.ey-howcard .d {{font-size: 0.9rem; color: #4B5563;}}
.ey-option {{border: 1px solid #E5E7EB; border-radius: 10px; padding: 16px 18px; height: 100%; background: #fff;}}
.ey-option.best {{border: 2px solid {GREEN}; background: #F3FAF6;}}
.ey-option .t {{font-weight: 700; color: {INK}; font-size: 1.0rem;}}
.ey-option .tag {{display: inline-block; font-size: 0.72rem; font-weight: 700; color: #fff; background: {GREEN};
  padding: 2px 8px; border-radius: 10px; margin-bottom: 6px;}}
.ey-option .tag.bad {{background: {RED};}}
.ey-option .tag.neutral {{background: #6B7280;}}
.ey-option .row {{display: flex; justify-content: space-between; font-size: 0.92rem; padding: 5px 0;
  border-bottom: 1px dashed #E5E7EB;}}
.ey-option .row b {{color: {INK};}}
.ey-fact {{background: #F7F5EF; border-radius: 10px; padding: 14px 16px; height: 100%;}}
.ey-fact .v {{font-size: 1.05rem; font-weight: 700; color: {INK}; line-height: 1.35;}}
.ey-fact .k {{font-size: 0.85rem; color: #4B5563; margin-top: 4px;}}
.ey-fact .s {{font-size: 0.72rem; color: #6B7280; margin-top: 6px;}}
.ey-fact .s a {{color: {GREEN};}}
.ey-pill {{display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 0.78rem; font-weight: 600;
  margin: 2px 4px 2px 0; color: #fff;}}
[data-testid="stMetricValue"] {{font-size: 1.9rem; font-weight: 800; color: {INK};}}
/* Phones: columns stack, so give each card its own space */
@media (max-width: 640px) {{
  .ey-stat, .ey-howcard, .ey-option, .ey-fact {{height: auto; margin-bottom: 14px;}}
  .ey-hero {{font-size: 1.9rem;}}
  [data-testid="stButtonGroup"], [data-testid="stButtonGroup"] > div {{flex-wrap: wrap !important; overflow: visible !important;}}
  [data-testid="stButtonGroup"] button {{flex: 1 1 30%;}}
  h1 {{font-size: 1.55rem !important;}}
}}
[data-testid="stMetricLabel"] p {{font-size: 0.92rem;}}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_scored() -> pd.DataFrame:
    df = pd.read_parquet(ROOT / "data" / "processed" / "eduyield_scored.parquet")
    for col in ("region", "income_group", "country"):
        df[col] = df[col].astype("string").str.strip()
    return df


@st.cache_data(show_spinner=False)
def load_history() -> pd.DataFrame:
    raw = pd.read_csv(ROOT / "data" / "raw" / "basic_edu_share.csv")
    raw.columns = ["entity", "code", "year", "no_education", "some_education"]
    return raw[raw.entity == "World"].sort_values("year")


@st.cache_data(show_spinner=False)
def load_nigeria_facts() -> pd.DataFrame:
    return pd.read_csv(ROOT / "config" / "nigeria_facts.csv")


@st.cache_resource(show_spinner=False)
def load_static():
    return load_assumptions(), load_coef_table()


scored = load_scored()
ASSUMPTIONS, COEF = load_static()
NAMES = dict(zip(scored.iso3, scored.country))
ORDER = sorted(scored.iso3, key=lambda i: str(NAMES.get(i)))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def ok(v) -> bool:
    if v is None:
        return False
    try:
        return not pd.isna(v)
    except (TypeError, ValueError):
        return True


def usd(v) -> str:
    if not ok(v):
        return "n/a"
    v = float(v)
    if abs(v) >= 1e9:
        return f"${v/1e9:,.2f}B"
    if abs(v) >= 1e6:
        return f"${v/1e6:,.0f}M" if abs(v) >= 1e8 else f"${v/1e6:,.1f}M"
    return f"${v:,.0f}"


def pct(v, digits: int = 0) -> str:
    return f"{float(v)*100:.{digits}f}%" if ok(v) else "n/a"


def num(v, digits: int = 0) -> str:
    return f"{float(v):,.{digits}f}" if ok(v) else "n/a"


def yr(v) -> str:
    return str(int(v)) if ok(v) else "unknown year"


def go_to(page: str, iso3: str | None = None):
    st.session_state.page = page
    if iso3:
        st.session_state.iso3 = iso3


def keep_page():
    """segmented_control can be clicked twice; never leave it empty."""
    if not st.session_state.get("page"):
        st.session_state.page = st.session_state.get("last_page", HOME)
    st.session_state.last_page = st.session_state.page


def answer(text: str):
    st.markdown(f"<div class='ey-answer'>{text}</div>", unsafe_allow_html=True)


def step_header(n: int | None, question: str):
    if n:
        st.markdown(f"<div class='ey-step'>Step {n} of 4</div>", unsafe_allow_html=True)
    st.title(question)


def nav_buttons(back: str | None, nxt: str | None, next_label: str = "Next"):
    st.write("")
    c1, _, c3 = st.columns([1, 3, 1.4])
    if back:
        c1.button("← Back", on_click=go_to, args=(back,), width="stretch")
    if nxt:
        c3.button(f"{next_label} →", type="primary", on_click=go_to, args=(nxt,), width="stretch")


def pill(text: str, color: str) -> str:
    return f"<span class='ey-pill' style='background:{color}'>{html.escape(text)}</span>"


CONF_COLORS = {"High": GREEN, "Medium": AMBER, "Low": "#C05621", "Missing": "#9B2C2C", "Available": GREEN}


# ---------------------------------------------------------------------------
# Top bar: brand · step navigation · country
# ---------------------------------------------------------------------------
if "iso3" not in st.session_state:
    st.session_state.iso3 = DEFAULT_ISO3 if DEFAULT_ISO3 in NAMES else ORDER[0]
if "page" not in st.session_state:
    st.session_state.page = HOME

top_l, top_m, top_r = st.columns([1.05, 4.1, 1.45], vertical_alignment="center")
with top_l:
    st.markdown(f"<div class='ey-brand'><img src='{LOGO_SRC}' alt='' class='ey-logo'><span class='ey-word'>Edu<span>Yield</span></span></div>"
                "<div class='ey-tag'>School money → learning</div>", unsafe_allow_html=True)
with top_m:
    st.segmented_control("Go to", PAGES, key="page", required=True, on_change=keep_page,
                         label_visibility="collapsed")
with top_r:
    st.selectbox("Country", ORDER, key="iso3", format_func=lambda i: f"{NAMES.get(i)} ({i})",
                 label_visibility="collapsed")
st.divider()

iso3 = st.session_state.iso3
row = scored[scored.iso3 == iso3].iloc[0]
NAME = NAMES[iso3]
receipt_high = None
if iso3 == "NGA":
    # International data can't price Nigeria; fill the missing inputs from sourced national figures
    # (config/nigeria_national.csv) and run the same receipt. Lower bound everywhere, upper bound shown alongside.
    row_high = nigeria_row(row, "high")
    row = nigeria_row(row, "low")
    receipt_high = ghost_spend_receipt(row_high, ASSUMPTIONS)
receipt = ghost_spend_receipt(row, ASSUMPTIONS)
if iso3 == "NGA":
    receipt["spend_scope"] = "primary + secondary, national-source estimate (lower bound)"
peers = match_peers(scored, iso3, min_population=PEER_MIN_POPULATION)
page = st.session_state.page or HOME

# Streamlit redraws the same browser page when you switch steps, so the browser keeps the old
# scroll position. When the page changes, scroll back to the top like a normal website.
if st.session_state.get("rendered_page") != page:
    st.session_state.scroll_nonce = st.session_state.get("scroll_nonce", 0) + 1
    st.html(f"""<script>/* scroll-top {st.session_state.scroll_nonce} */
(() => {{
  const go = () => {{
    for (const sel of ['[data-testid="stMain"]', '[data-testid="stAppViewContainer"]', 'section.main']) {{
      const el = document.querySelector(sel);
      if (el) el.scrollTo({{top: 0, behavior: 'instant'}});
    }}
    window.scrollTo({{top: 0, behavior: 'instant'}});
  }};
  go(); setTimeout(go, 50); setTimeout(go, 250);
}})();
</script>""", unsafe_allow_javascript=True)
    st.session_state.rendered_page = page


def circular_for(row_: pd.Series) -> dict:
    stored = st.session_state.get("circular", {}).get(row_["iso3"])
    return stored or lifecycle_comparison(row_.to_dict(), ASSUMPTIONS)


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------
def view_home():
    hist = load_history()
    st.markdown("<div class='ey-hero'>Countries pay for school.<br>"
                "<span>Children don't always get the learning.</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='ey-lead'>EduYield shows, for any country, how much school spending is not turning "
                "into learning, which similar countries do better, and the least wasteful way to spend the next "
                "budget, including what it means for paper, e-waste and carbon.</div>", unsafe_allow_html=True)
    st.write("")
    s1, s2, s3 = st.columns(3)
    for col, n, label, src in [
        (s1, f"{hist.some_education.iloc[-1]:.0f}%", "of people worldwide now have some schooling "
         f"(up from {hist.some_education.iloc[0]:.0f}% in 1820)", "Our World in Data, 2020"),
        (s2, f"{scored.ery.median():.0%}", "of school time turns into learning in the typical country",
         f"Median learning yield, {scored.ery.notna().sum()} countries, World Bank 2020"),
        (s3, f"{(scored.ery.notna() & scored.edu_spend_prim_sec_nominal_usd.notna()).sum()}",
         "countries with a full 'Ghost Spend' receipt in EduYield", "World Bank spending data, 2010–2021"),
    ]:
        col.markdown(f"<div class='ey-stat'><div class='n'>{n}</div><div class='l'>{label}</div>"
                     f"<div class='s'>{src}</div></div>", unsafe_allow_html=True)

    st.write("")
    st.subheader("How it works: four steps for one country")
    cols = st.columns(4)
    how = [("Measure the waste", "How much primary and secondary school spending didn't become learning?"),
           ("Learn from peers", "Which countries at the same income get more learning?"),
           ("Pick greener materials", "Books or tablets? Compare cost, paper, e-waste and CO₂."),
           ("Plan the budget", "Split a budget for the most impact, then download a policy brief.")]
    for i, (col, (t, d)) in enumerate(zip(cols, how), start=1):
        col.markdown(f"<div class='ey-howcard'><div class='num'>{i}</div><div class='t'>{t}</div>"
                     f"<div class='d'>{d}</div></div>", unsafe_allow_html=True)

    st.write("")
    st.subheader("Start here")
    c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
    with c1:
        st.markdown(f"Selected country: **{NAME}**. Change it in the country box at the top, or try one of these:")
        chip_cols = st.columns(len(SUGGESTED))
        for col, code in zip(chip_cols, SUGGESTED):
            if code in NAMES:
                col.button(NAMES[code].replace("Cote d'Ivoire", "Côte d'Ivoire"), key=f"chip_{code}",
                           on_click=go_to, args=(STEPS[0], code), width="stretch")
    with c2:
        st.button(f"Start with {NAME} →", type="primary", on_click=go_to, args=(STEPS[0],), width="stretch")
    st.caption("Built for ministries of education, donors and NGOs. Data: World Bank, UNESCO / Our World in Data, "
               "UNICEF, UBEC. Missing data is shown as missing, never guessed.")


# ---------------------------------------------------------------------------
# Step 1: Waste (Ghost Spend)
# ---------------------------------------------------------------------------
def view_waste():
    step_header(1, f"How much of {NAME}'s school money isn't turning into learning?")
    r = receipt
    if not ok(r.get("ery")):
        answer(f"We can't tell yet: there is no recent learning measure for {NAME} in World Bank data, "
               "so EduYield does not guess.")
        nav_buttons(HOME, STEPS[1])
        return
    if not ok(r.get("spend_usd")):
        answer(f"Children in {NAME} get <b>{pct(r['ery'])}</b> of the learning their school years could deliver. "
               "But there is no reliable primary and secondary spending figure, so we can't put a dollar value "
               "on the shortfall.")
        st.metric("Learning yield", pct(r["ery"]),
                  help="Learning-adjusted years ÷ expected years of school (World Bank). 100% = the learning the "
                       "best school systems deliver in the same time.")
        if iso3 == "NGA":
            st.button("Why is Nigeria's spending missing? →", on_click=go_to, args=(NIGERIA,))
        nav_buttons(HOME, STEPS[1])
        return

    spend, total, avoid = r["spend_usd"], r["ghost_spend_total_usd"], r.get("ghost_spend_avoidable_usd")
    rh = receipt_high
    if rh:
        st.markdown(pill("Estimate from Nigerian sources: NGF 2024, UBEC 2022, MICS 2021", GREEN),
                    unsafe_allow_html=True)
        answer(f"States and the federal government spent an estimated <b>{usd(spend)}–{usd(rh['spend_usd'])}</b> on "
               f"primary and secondary schools in {yr(r.get('spend_year'))}. Children got <b>{pct(r['ery'])}</b> of "
               f"the learning those school years could deliver, so at least <b>{usd(avoid)}–"
               f"{usd(rh['ghost_spend_avoidable_usd'])}</b> a year did not turn into learning compared with similar "
               f"countries, and <b>{usd(total)}–{usd(rh['ghost_spend_total_usd'])}</b> compared with the world's best.")
    else:
        rng = f"between <b>{usd(avoid)}</b> and <b>{usd(total)}</b>" if ok(avoid) else f"up to <b>{usd(total)}</b>"
        answer(f"{NAME} spent <b>{usd(spend)}</b> on primary and secondary schools ({yr(r.get('spend_year'))}). "
               f"Children got <b>{pct(r['ery'])}</b> of the learning those school years could deliver, so {rng} "
               "a year did not turn into learning.")

    k1, k2, k3 = st.columns(3)
    with k1.container(border=True):
        st.metric("Avoidable waste", usd(avoid) + (f"–{usd(rh['ghost_spend_avoidable_usd'])}" if rh else ""),
                  help="The gap to similar-income countries that already learn more (Step 2). This is the part "
                       "that is realistically fixable.")
        st.caption("Gap to similar countries that do better")
    with k2.container(border=True):
        st.metric("Total learning shortfall", usd(total) + (f"–{usd(rh['ghost_spend_total_usd'])}" if rh else ""),
                  help="Spending × (1 − learning yield). Measured against the 625-point international test "
                       "benchmark, so even strong systems never reach zero.")
        st.caption("Against the world's best systems")
    with k3.container(border=True):
        st.metric("At risk from drop-outs", usd(r.get("spend_lost_to_dropouts_est_usd"))
                  + (f"–{usd(rh['spend_lost_to_dropouts_est_usd'])}" if rh else ""),
                  help="Secondary-school spending exposed to the gap between primary and secondary enrolment. "
                       "An estimate from enrolment rates, not observed lost spending.")
        st.caption("Secondary money exposed to children leaving")

    # One chart: where each dollar went
    learned = spend - total
    rest = total - (avoid if ok(avoid) else 0)
    fig = go.Figure()
    for label, val, color in [(f"Turned into learning: {usd(learned)}", learned, GREEN),
                              (f"Avoidable gap: {usd(avoid)}", avoid if ok(avoid) else 0, RED),
                              (f"Rest of the shortfall: {usd(rest)}", rest, GREY)]:
        fig.add_bar(y=[""], x=[val / 1e6], orientation="h", name=label, marker_color=color,
                    hovertemplate=f"{label}<extra></extra>")
    fig.update_layout(barmode="stack", height=150, showlegend=True, margin=dict(l=0, r=0, t=30, b=0),
                      legend=dict(orientation="h", y=-0.15, x=0, font=dict(size=13), traceorder="normal"),
                      title=dict(text=f"Where {NAME}'s {usd(spend)} went" + (" (lower estimate)" if rh else ""),
                                 font=dict(size=14)),
                      xaxis=dict(visible=False), yaxis=dict(visible=False), uniformtext=dict(minsize=10, mode="hide"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    cliff = r.get("cliff") or {}
    if ok(cliff.get("female")) or ok(cliff.get("male")):
        measure = "attendance (MICS survey)" if rh else "enrolment"
        st.markdown(f"**Drop-out:** secondary {measure} is **{num(cliff.get('female'))} points lower** than primary "
                    f"for girls and **{num(cliff.get('male'))} points lower** for boys "
                    f"({yr(r['provenance'].get('gender', {}).get('year'))}).")
    conf = r.get("confidence", {})
    st.markdown("Data confidence: " + pill(f"learning {conf.get('ery')}", CONF_COLORS.get(conf.get("ery"), GREY))
                + pill(f"spending {conf.get('spending')}", CONF_COLORS.get(conf.get("spending"), GREY)),
                unsafe_allow_html=True)
    if rh:
        st.caption("This is a floor: it leaves out Local Government pay for primary teachers, federal unity colleges and "
                   "the FCT, which national sources don't report by level. See the Nigeria page for every step.")
        st.button("How we built Nigeria's estimate →", on_click=go_to, args=(NIGERIA,))
    if r.get("temporal_alignment_warning"):
        st.caption(f"⚠ Spending is from {yr(r.get('spend_year'))} and learning from {yr(r.get('ery_year'))}: "
                   "read the dollar amounts as approximate.")

    with st.expander("How is this calculated?"):
        st.markdown(
            "- **Learning yield** = learning-adjusted years of school ÷ expected years of school (World Bank Human "
            "Capital Index, same year). It equals the country's harmonised test score ÷ 625.\n"
            "- **Total shortfall** = primary + secondary public spending × (1 − learning yield).\n"
            "- **Avoidable waste** = spending × (peers' median learning yield − own learning yield), using the "
            "three similar-income countries in Step 2.\n"
            "- **At risk from drop-outs** = secondary spending × the average gap between primary and secondary "
            "enrolment.\n\n"
            "Money is in nominal US dollars, primary + secondary only (universities excluded). This is a "
            "learning-shortfall index, **not an audit of fraud or waste**.")
    with st.expander("Data sources and years"):
        prov = pd.DataFrame([{"Input": k, "Year": v.get("year"), "Quality": v.get("tier")}
                             for k, v in r.get("provenance", {}).items()])
        st.dataframe(prov, hide_index=True, width="stretch")
        st.caption("Observed = 2018–2021 · Recent = 2015–2017 · Historical = 2010–2014 · Missing = no value.")
    nav_buttons(HOME, STEPS[1], "Next: who does better")


# ---------------------------------------------------------------------------
# Step 2: Peers
# ---------------------------------------------------------------------------
def view_peers():
    step_header(2, f"Which countries like {NAME} get more learning?")
    plist = peers.get("peers") or []
    if not ok(row.get("ery")) or not plist:
        answer(f"No comparison is possible for {NAME} with the data available.")
        nav_buttons(STEPS[0], STEPS[2])
        return
    names = ", ".join(p["country"] for p in plist[:-1]) + f" and {plist[-1]['country']}"
    answer(f"<b>{names}</b> have similar incomes but turn <b>{pct(min(p['ery'] for p in plist))}–"
           f"{pct(max(p['ery'] for p in plist))}</b> of school time into learning, compared with "
           f"<b>{pct(row['ery'])}</b> in {NAME}. They show more is possible at the same income.")

    d = pd.DataFrame([{"country": NAME, "ery": row["ery"], "me": True}]
                     + [{"country": p["country"], "ery": p["ery"], "me": False} for p in plist])
    fig = go.Figure(go.Bar(x=d.ery * 100, y=d.country, orientation="h",
                           marker_color=[RED if m else GREEN for m in d.me],
                           text=[f"{v:.0%}" for v in d.ery], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.update_layout(height=260, margin=dict(l=0, r=40, t=30, b=0),
                      title=dict(text="Share of school time that becomes learning", font=dict(size=14)),
                      xaxis=dict(range=[0, 100], ticksuffix="%", showgrid=False), yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Peers are in the same World Bank income group and are matched on income, share of young people "
               "and share living in rural areas. They show what is possible, not what caused it.")

    cols = st.columns(len(plist))
    for col, p in zip(cols, plist):
        col.button(f"See {p['country']}'s numbers", key=f"peer_{p['iso3']}", on_click=go_to,
                   args=(STEPS[0], p["iso3"]), width="stretch")

    with st.expander("Compare in detail"):
        card = peer_scorecard(scored, iso3, [p["iso3"] for p in plist])
        labels = {"ery": "Learning yield", "cliff_f": "Drop-off to secondary, girls (pts)",
                  "cliff_m": "Drop-off to secondary, boys (pts)", "gpi_sec": "Girls per boy in secondary",
                  "ptr_primary": "Pupils per teacher (primary)", "edu_exp_pct_gdp": "Education spending, % of GDP",
                  "oos_burden": "Out-of-school, share of ages 0–14"}
        card.columns = [NAMES.get(c, c) for c in card.columns]
        card.index = [labels.get(i, i) for i in card.index]
        st.dataframe(card.style.format("{:,.2f}", na_rep="—"), width="stretch")
    with st.expander("See every country: learning vs income"):
        dd = scored.dropna(subset=["ery", "gdp_pc_usd"])
        fig2 = go.Figure()
        fig2.add_scatter(x=dd.gdp_pc_usd, y=dd.ery, mode="markers", marker=dict(color=GREY, size=7),
                         text=dd.country, name="Countries",
                         hovertemplate="%{text}<br>$%{x:,.0f} per person<br>%{y:.0%}<extra></extra>")
        base = dd.dropna(subset=["ery_expected"]).sort_values("gdp_pc_usd")
        fig2.add_scatter(x=base.gdp_pc_usd, y=base.ery_expected, mode="lines", name="Expected for income",
                         line=dict(color=INK, dash="dot"), hoverinfo="skip")
        pp = dd[dd.iso3.isin([p["iso3"] for p in plist])]
        fig2.add_scatter(x=pp.gdp_pc_usd, y=pp.ery, mode="markers+text", text=pp.country, textposition="top center",
                         marker=dict(color=GREEN, size=12, symbol="diamond"), name="Peers")
        me = dd[dd.iso3 == iso3]
        fig2.add_scatter(x=me.gdp_pc_usd, y=me.ery, mode="markers+text", text=me.country,
                         textposition="bottom center", marker=dict(color=RED, size=16, symbol="star"), name=NAME)
        ticks = [500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]
        fig2.update_layout(height=420, margin=dict(t=10), legend=dict(orientation="h", y=-0.2),
                           xaxis=dict(type="log", tickvals=ticks, ticktext=[f"${t:,}" for t in ticks],
                                      title="Income per person (log scale)"),
                           yaxis=dict(tickformat=".0%", title="Learning yield"))
        st.plotly_chart(fig2, width="stretch")
    nav_buttons(STEPS[0], STEPS[2], "Next: books or tablets")


# ---------------------------------------------------------------------------
# Step 3: Materials (Module C)
# ---------------------------------------------------------------------------
def view_materials():
    step_header(3, "Books or tablets: what does each option cost, and what does it waste?")
    out = lifecycle_comparison(row.to_dict(), ASSUMPTIONS)
    sc = out["scenarios"]
    elec = row.get("elec_rural")
    elec_txt = f"only {num(elec)}% of rural homes have electricity" if ok(elec) and float(elec) < 75 else (
        f"{num(elec)}% of rural homes have electricity" if ok(elec) else "electricity data is missing")
    tab, best = sc["naive_1to1_tablets"], sc["grid_matched"]
    pr = sc["status_quo_print"]
    lead = (f"In {NAME}, {elec_txt}. Giving every pupil a tablet would cost <b>{usd(tab['tco_usd'])}</b> and leave "
            f"<b>{num(tab['ewaste_kg'] / 1000)} tonnes of e-waste</b> (100,000 pupils, 5 years). ")
    if out["tier"] == 1:
        paper_cut = 1 - best["paper_t"] / pr["paper_t"] if pr["paper_t"] else 0
        cost_gap = best["tco_usd"] / pr["tco_usd"] - 1 if pr["tco_usd"] else 0
        carbon = "slightly more" if best["co2e_t"] > pr["co2e_t"] else "less"
        answer(lead + f"The option that fits the grid, <b>long-lasting books plus a shared solar hub</b>, costs "
               f"<b>{usd(best['tco_usd'])}</b> (about {cost_gap:+.0%} vs printing every year), uses "
               f"<b>{paper_cut:.0%} less paper</b> and adds offline digital lessons, with {carbon} carbon than printing.")
    else:
        answer(lead + f"If {NAME} goes digital, the option that fits the grid costs <b>{usd(best['tco_usd'])}</b> "
               f"with <b>{num(best['ewaste_kg'] / 1000)} tonnes</b> of e-waste. Printed books stay the cheapest "
               f"({usd(pr['tco_usd'])}), so devices only make sense where they clearly improve learning.")

    options = [("status_quo_print", "New textbooks every year", "Today", "neutral"),
               ("naive_1to1_tablets", "One tablet per pupil", "Avoid", "bad"),
               ("grid_matched", f"Matched to {NAME}'s grid", "Fits the grid" if out["tier"] == 1 else "Best digital option", "")]
    cols = st.columns(3)
    for col, (key, title, tag, cls) in zip(cols, options):
        s = sc[key]
        rows = [("5-year cost", usd(s["tco_usd"])), ("Paper", f"{num(s['paper_t'])} t"),
                ("E-waste", f"{num(s['ewaste_kg'] / 1000, 1)} t"), ("Carbon (CO₂e)", f"{num(s['co2e_t'])} t")]
        body = "".join(f"<div class='row'><span>{k}</span><b>{v}</b></div>" for k, v in rows)
        extra = f"<div style='font-size:0.82rem;color:#4B5563;margin:6px 0'>{html.escape(out['modality'])}</div>" \
            if key == "grid_matched" else ""
        col.markdown(f"<div class='ey-option {'best' if key == 'grid_matched' else ''}'>"
                     f"<div class='tag {cls}'>{tag}</div><div class='t'>{title}</div>{extra}{body}</div>",
                     unsafe_allow_html=True)
    st.caption(f"For 100,000 pupils over 5 years. Grid tier {out['tier']} is based on rural electricity access, used as "
               "a stand-in for school power. A scenario model: every assumption and its source is in the simulator below.")
    if out.get("ranking_flip_detail"):
        st.caption(f"Sensitivity: {out['ranking_flip_detail']['note']}")

    with st.expander("Open the full simulator (change pupils, years and assumptions)"):
        full = render_modality_view(row, ASSUMPTIONS)
        st.session_state.setdefault("circular", {})[iso3] = full
    nav_buttons(STEPS[1], STEPS[3], "Next: plan the budget")


# ---------------------------------------------------------------------------
# Step 4: Plan (optimiser + brief)
# ---------------------------------------------------------------------------
def view_plan():
    step_header(4, "You have a budget. Where should it go?")
    c1, c2 = st.columns([1, 2], vertical_alignment="bottom")
    budget_m = c1.number_input("Budget (US$ millions)", 0.1, 10_000.0, 25.0, step=5.0)
    with c2.popover("Change priorities and safeguards"):
        st.markdown("**What matters most?**")
        w_r = st.slider("Keeping children in school", 0, 100, 40)
        w_l = st.slider("Learning gained", 0, 100, 40)
        w_s = st.slider("Lower carbon", 0, 100, 20)
        scenario = st.selectbox("Impact assumptions", ["conservative", "base", "optimistic"], index=1)
        st.markdown("**Safeguards**")
        floor = st.slider("Minimum for keeping children in school when girls or boys lag (% of budget)",
                          0, 50, int(GUARDRAILS["equity_floor_share"] * 100), step=5)
        rho = st.slider("Max spend on devices/solar per $1 on teaching", 0.0, 1.0, GUARDRAILS["bundling_ratio"], 0.1)
    total = w_r + w_l + w_s
    weights = (w_r / total, w_l / total, w_s / total) if total else (1 / 3, 1 / 3, 1 / 3)
    guardrails = {"equity_floor_share": floor / 100, "bundling_ratio": rho,
                  "parity_band": GUARDRAILS["parity_band"]}
    plan = optimize(row, budget_m * 1e6, weights, scenario, guardrails, COEF)

    if plan["status"] != "optimal":
        answer(f"With these settings there is no valid plan for {NAME}. " + html.escape(plan["diagnostics"][0]))
        st.caption("Try a smaller budget or a lower safeguard minimum.")
        nav_buttons(STEPS[2], None)
        return

    by = plan["by_lever"]
    funded = sorted([k for k in by if by[k] > 0.5], key=lambda k: -by[k])
    parts = [f"<b>{usd(by[k])}</b> into {PLAIN_LEVERS[k].lower()}" for k in funded]
    sentence = ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]
    eq = plan["equity"]
    why = ""
    if eq.get("guardrail_active"):
        who = "girls" if eq["disadvantaged"] == "female" else "boys"
        why = f" {who.capitalize()} are falling behind in secondary school, so at least {floor}% protects them."
    left_over = ""
    if plan["spent_usd"] < budget_m * 1e6 - 1:
        left_over = (f" Only {usd(plan['spent_usd'])} of the {usd(budget_m * 1e6)} can be used well: "
                     f"{NAME} is small enough that these options reach every child before the budget runs out.")
    answer(f"Put {sentence}.{why}{left_over}")

    left, right = st.columns([3, 2], gap="large")
    with left:
        ks = list(by)
        fig = go.Figure(go.Bar(x=[by[k] / 1e6 for k in ks], y=[PLAIN_LEVERS[k] for k in ks], orientation="h",
                               marker_color=[GREEN if by[k] > 0.5 else GREY for k in ks],
                               text=[usd(by[k]) if by[k] > 0.5 else "not funded" for k in ks], textposition="outside",
                               hovertemplate="%{y}: $%{x:,.1f}M<extra></extra>"))
        fig.update_layout(height=240, margin=dict(l=0, r=10, t=10, b=0), yaxis=dict(autorange="reversed"),
                          xaxis=dict(visible=False, range=[0, max(by.values()) / 1e6 * 1.35]))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with right:
        o = plan["outcomes"]
        st.metric("Children kept in school (5 yrs)", num(o["learners_retained_5y"]),
                  help="Scenario estimate from the optimiser's assumed impact per dollar, adjusted for this "
                       "country's costs and drop-out rate.")
        st.metric("Extra years of real learning", num(o["lays_gain"]),
                  help="Learning-adjusted years gained across all pupils reached. Scenario estimate.")
        st.metric("CO₂e avoided", f"{num(o['co2e_avoided_t'])} t", help="Scenario estimate.")
    st.caption("⚠ Illustrative: impact-per-dollar figures are team assumptions, not evidence-backed estimates. "
               "Devices are never bought one per pupil, and solar/devices are only funded alongside teaching.")

    with st.expander("Why this plan? (details)"):
        st.markdown(f"- How much each option can take depends on how big its problem is in {NAME}: children who drop out "
                    f"(keeping children in school), rural children without electricity (solar hubs and devices) and "
                    f"all children (teaching, sustainability lessons).\n"
                    f"- Each option has three spending steps with falling returns, so the budget spreads instead of "
                    f"going all into one option.\n"
                    f"- Binding limits: {'; '.join(plan['binding']) or 'none'}.\n"
                    f"- Country adjustments: costs × {plan['context']['cost_multiplier']} (income), "
                    f"retention impact × {plan['context']['retention_multiplier_lever3']} (drop-out gap), "
                    f"learning impact × {plan['context']['learning_multiplier']} (learning shortfall).\n"
                    f"- Solver: {plan['method'].replace('_', ' ')}.")
        for d in plan["diagnostics"]:
            st.caption(f"ⓘ {d}")

    st.divider()
    st.subheader("Take it away: the policy brief")
    md = brief_markdown(receipt, peers, circular_for(row), plan, ASSUMPTIONS)
    b1, b2 = st.columns([1, 2], vertical_alignment="center")
    b1.download_button("Download policy brief", md, f"eduyield_brief_{iso3}.md", mime="text/markdown",
                       type="primary", width="stretch")
    b2.caption("One page for a minister or donor: the waste, the peers, the materials choice and this plan. "
               "Every number comes from the steps above.")
    with st.expander("Preview the brief"):
        st.markdown(md)
    nav_buttons(STEPS[2], HOME, "Start again")


# ---------------------------------------------------------------------------
# Nigeria
# ---------------------------------------------------------------------------
def view_nigeria():
    step_header(None, "How EduYield prices Nigeria from national sources")
    nat = load_national()
    est, att = spending_estimate(nat), attendance(nat)
    ng_raw = scored[scored.iso3 == "NGA"].iloc[0]
    low = ghost_spend_receipt(nigeria_row(ng_raw, "low", nat), ASSUMPTIONS)
    high = ghost_spend_receipt(nigeria_row(ng_raw, "high", nat), ASSUMPTIONS)
    fx = est["fx_ngn_per_usd"]

    def naira(v):
        return f"₦{v / 1e9:,.0f}B"

    answer("International data can't price Nigeria's waste: it has no primary/secondary spending split and no "
           "secondary enrolment by gender. So we rebuilt those inputs from Nigerian sources and ran the same formula "
           f"as every other country. Result: at least <b>{usd(low['ghost_spend_avoidable_usd'])}–"
           f"{usd(high['ghost_spend_avoidable_usd'])}</b> a year in avoidable Ghost Spend "
           f"({naira(low['ghost_spend_avoidable_usd'] * fx)}–{naira(high['ghost_spend_avoidable_usd'] * fx)}).")

    k1, k2, k3 = st.columns(3)
    with k1.container(border=True):
        st.metric("Primary + secondary spending, 2022", f"{usd(est['low']['usd'])}–{usd(est['high']['usd'])}",
                  help="States' actual education spending (NGF 2024) scoped to primary + secondary, plus federal UBEC "
                       "transfers in the upper bound. Converted at the World Bank 2022 rate.")
        st.caption(f"{naira(est['low']['ngn'])}–{naira(est['high']['ngn'])}")
    with k2.container(border=True):
        st.metric("Learning yield", pct(ng_raw["ery"]), help="World Bank Human Capital Index 2020.")
        st.caption(f"Typical country: {pct(scored.ery.median())}")
    with k3.container(border=True):
        st.metric("Avoidable Ghost Spend / year", f"{usd(low['ghost_spend_avoidable_usd'])}–"
                  f"{usd(high['ghost_spend_avoidable_usd'])}",
                  help="Spending × (peers' learning yield − Nigeria's). Peers: see Step 2.")
        st.caption(f"Total vs the world's best: {usd(low['ghost_spend_total_usd'])}–{usd(high['ghost_spend_total_usd'])}")

    st.subheader("How the spending estimate is built")
    steps = pd.DataFrame([
        {"Step": "1. States' actual education spending, 36 states",
         "Lower bound": naira(est["state_actual_ngn"]), "Upper bound": naira(est["state_actual_ngn"]),
         "Source": "NGF 2024 review, p. 8 (Figure 2)"},
        {"Step": "2. Share for primary + secondary",
         "Lower bound": f"{est['share_direct']:.1%} (budget lines tagged to these levels)",
         "Upper bound": f"{est['share_prorata']:.1%} (ministry overhead spread across levels)",
         "Source": "NGF 2024 review, p. 17 (Table 2, 2022 budgets)"},
        {"Step": "3. Federal basic-education transfers (UBEC)",
         "Lower bound": "not added (already inside state budgets)", "Upper bound": f"+ {naira(est['ubec_ngn'])}",
         "Source": "UBEC audited accounts 2022, pp. 18, 23–25"},
        {"Step": "4. Primary + secondary spending",
         "Lower bound": naira(est["low"]["ngn"]), "Upper bound": naira(est["high"]["ngn"]),
         "Source": "steps 1–3"},
        {"Step": f"5. In US dollars (₦{fx:,.2f} per $)",
         "Lower bound": usd(est["low"]["usd"]), "Upper bound": usd(est["high"]["usd"]),
         "Source": "World Bank official rate, 2022"},
    ])
    st.dataframe(steps, hide_index=True, width="stretch")
    st.caption("Both bounds are a floor: Local Government pay for primary teachers, federal unity colleges and the FCT "
               "are not reported by level in these sources. The report has no actual spending split by level, so 2022 "
               "budget shares are applied to 2022 actual spending.")

    st.subheader("Who leaves school between primary and secondary")
    att_df = pd.DataFrame([
        {"": "Girls", "Primary": f"{att['prim']['f']:.1f}%", "Secondary": f"{att['sec']['f']:.1f}%",
         "Drop-off (points)": f"{att['cliff']['f']:.1f}"},
        {"": "Boys", "Primary": f"{att['prim']['m']:.1f}%", "Secondary": f"{att['sec']['m']:.1f}%",
         "Drop-off (points)": f"{att['cliff']['m']:.1f}"},
    ])
    st.dataframe(att_df, hide_index=True, width="stretch")
    st.caption(f"Adjusted net attendance, MICS 2021 (secondary = average of junior and senior). Nationally, boys drop "
               f"off more (girls per boy in secondary: {att['gpi_sec']:.2f}), so the Step 4 safeguard protects boys. "
               "National averages hide large regional gaps: in parts of the north, girls are far behind.")

    facts = load_nigeria_facts()
    picks = [0, 3, 8, 6]  # out-of-school, foundational learning, unaccessed UBEC funds, federal budget
    st.subheader("Context")
    cols = st.columns(4)
    for col, i in zip(cols, picks):
        if i < len(facts):
            f = facts.iloc[i]
            col.markdown(f"<div class='ey-fact'><div class='v'>{html.escape(str(f['value']))}</div>"
                         f"<div class='k'>{html.escape(str(f['fact']))}</div>"
                         f"<div class='s'>{html.escape(str(f['year']))} · <a href='{html.escape(str(f['url']))}' "
                         f"target='_blank'>{html.escape(str(f['source_name']))}</a></div></div>",
                         unsafe_allow_html=True)
    st.write("")
    with st.expander("Every input, with its source and page"):
        src = pd.DataFrame(nat.values())[["key", "value", "unit", "year", "source_name", "page", "url", "found_by"]]
        st.dataframe(src, hide_index=True, width="stretch",
                     column_config={"url": st.column_config.LinkColumn("link")})
    with st.expander("All 10 context facts"):
        st.dataframe(facts[["fact", "value", "year", "source_name", "url"]], hide_index=True, width="stretch",
                     column_config={"url": st.column_config.LinkColumn("link")})
    st.info("**Next step:** the same method works state by state (each state's budget by level plus its MICS "
            "attendance), which would show where in Nigeria school money turns into the least learning.")
    c1, c2 = st.columns(2)
    c1.button("See Nigeria step by step →", type="primary", on_click=go_to, args=(STEPS[0], "NGA"), width="stretch")
    c2.button("Back to home", on_click=go_to, args=(HOME,), width="stretch")


# ---------------------------------------------------------------------------
# Router + footer
# ---------------------------------------------------------------------------
{HOME: view_home, STEPS[0]: view_waste, STEPS[1]: view_peers, STEPS[2]: view_materials,
 STEPS[3]: view_plan, NIGERIA: view_nigeria}.get(page, view_home)()

st.divider()
team = TEAM_NAME + (": " + ", ".join(TEAM_MEMBERS) if TEAM_MEMBERS else "")
st.caption(f"{team} · 10Alytics Global Hackathon 2026 · SDG 12 Responsible Consumption and Production · "
           "Ghost Spend is a learning-shortfall index, not an audit of fraud or waste.")
