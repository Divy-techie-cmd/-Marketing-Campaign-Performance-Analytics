import pandas as pd
import plotly.express as px
import streamlit as st

from src.data_loader import load_data, load_ab
from src.metrics import (aggregate, totals, daily_trend, weekday_pattern, fatigue_curve,
                         channel_actions, funnel, ab_results, project_revenue)

st.set_page_config(page_title="Marketing Campaign Analytics", page_icon="📣", layout="wide")
st.title("📣 Marketing Campaign Performance Analytics")

try:
    df, ab = load_data(), load_ab()
except FileNotFoundError:
    st.error("Run `python src/generate_data.py` first to create the sample data."); st.stop()

# ---------- filters ----------
lo, hi = df["date"].min().date(), df["date"].max().date()
dr = st.sidebar.date_input("Date range", (lo, hi), min_value=lo, max_value=hi)
chs = st.sidebar.multiselect("Channel", sorted(df.channel.unique()), default=sorted(df.channel.unique()))
objs = st.sidebar.multiselect("Objective", sorted(df.objective.unique()), default=sorted(df.objective.unique()))
m = df.channel.isin(chs) & df.objective.isin(objs)
if len(dr) == 2:
    m &= df["date"].between(pd.Timestamp(dr[0]), pd.Timestamp(dr[1]))
v = df[m]
if v.empty:
    st.warning("No data for these filters."); st.stop()

t = totals(v)
c = st.columns(6)
c[0].metric("Spend", f"₹{t['spend']:,.0f}")
c[1].metric("Revenue", f"₹{t['revenue']:,.0f}")
c[2].metric("ROAS", f"{t['roas']:.2f}x")
c[3].metric("CPA (CAC)", f"₹{t['cpa']:,.0f}")
c[4].metric("CTR", f"{t['ctr_%']:.2f}%")
c[5].metric("CVR", f"{t['cvr_%']:.2f}%")

tabs = st.tabs(["📈 Trends", "📡 Channels", "🎯 Campaigns", "🔻 Funnel", "🧪 A/B Tests", "💰 Budget What-If"])

with tabs[0]:
    tr = daily_trend(v)
    a, b = st.columns(2)
    a.plotly_chart(px.line(tr, x="date", y="roas_7d", title="ROAS (7-day rolling)"), use_container_width=True)
    b.plotly_chart(px.line(tr, x="date", y="ctr_7d_%", title="CTR % (7-day rolling)"), use_container_width=True)
    a, b = st.columns(2)
    a.plotly_chart(px.bar(weekday_pattern(v), x="weekday", y="roas", title="ROAS by weekday"), use_container_width=True)
    b.plotly_chart(px.line(fatigue_curve(v), x="week", y="ctr_%", markers=True,
                           title="Creative fatigue: CTR by week since launch"), use_container_width=True)

with tabs[1]:
    acts = channel_actions(v)
    st.dataframe(acts, use_container_width=True)
    a, b = st.columns(2)
    a.plotly_chart(px.bar(acts, x="channel", y="roas", color="action", title="ROAS by channel",
                          color_discrete_map={"Scale up": "#2ca02c", "Maintain": "#7f7f7f", "Reduce / fix": "#d62728"}),
                   use_container_width=True)
    s = acts.melt("channel", ["spend_share_%", "revenue_share_%"], "metric", "share")
    b.plotly_chart(px.bar(s, x="channel", y="share", color="metric", barmode="group",
                          title="Spend share vs revenue share"), use_container_width=True)

with tabs[2]:
    camp = aggregate(v, ["campaign_id", "campaign_name", "channel", "objective"]).sort_values("roas", ascending=False)
    st.plotly_chart(px.scatter(camp, x="ctr_%", y="cvr_%", size="spend", color="roas", hover_name="campaign_name",
                               color_continuous_scale="RdYlGn", title="CTR vs CVR (bubble = spend)"),
                    use_container_width=True)
    st.dataframe(camp, use_container_width=True)
    st.download_button("Download scorecard", camp.to_csv(index=False), "campaign_scorecard.csv", "text/csv")

with tabs[3]:
    f = funnel(v)
    st.plotly_chart(px.funnel(f, x="volume", y="stage", title="Impressions to conversions"), use_container_width=True)
    st.dataframe(f, use_container_width=True)

with tabs[4]:
    res = ab_results(ab)
    st.dataframe(res, use_container_width=True)
    st.caption("Two-proportion z-test, 5% significance. 'No clear winner' means the observed difference "
               "could easily be random - collect more traffic before deciding.")
    st.plotly_chart(px.bar(res, x="test_name", y="lift_%", color="significant",
                           title="Observed lift of variant B (%)"), use_container_width=True)

with tabs[5]:
    st.write("Move budget between channels and see the projected revenue. "
             "Assumes **diminishing returns**: revenue ∝ spend^exponent.")
    expo = st.slider("Diminishing-returns exponent (1 = no diminishing returns)", 0.5, 1.0, 0.8, 0.05)
    base = aggregate(v, "channel")
    new = {}
    cols = st.columns(3)
    for i, r in enumerate(base.itertuples()):
        new[r.channel] = cols[i % 3].slider(f"{r.channel} budget (₹)", 0.0, float(r.spend) * 3,
                                            float(r.spend), float(r.spend) / 20 or 1.0)
    proj = project_revenue(base, new, expo)
    p = st.columns(3)
    p[0].metric("Current revenue", f"₹{proj['revenue'].sum():,.0f}")
    p[1].metric("Projected revenue", f"₹{proj['projected_revenue'].sum():,.0f}",
                f"{(proj['projected_revenue'].sum() / proj['revenue'].sum() - 1) * 100:+.1f}%")
    p[2].metric("Total budget change", f"₹{proj['new_spend'].sum() - proj['spend'].sum():+,.0f}")
    st.dataframe(proj, use_container_width=True)
