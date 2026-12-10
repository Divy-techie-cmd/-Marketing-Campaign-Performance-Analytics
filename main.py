"""Run the full campaign analysis -> tables and charts in outputs/"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.data_loader import load_data, load_ab
from src.metrics import (aggregate, totals, daily_trend, weekday_pattern, fatigue_curve,
                         channel_actions, funnel, ab_results, project_revenue)

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(exist_ok=True)

df, ab = load_data(), load_ab()
t = totals(df)
print("OVERALL")
print(f"  Spend Rs{t['spend']:,.0f} | Revenue Rs{t['revenue']:,.0f} | ROAS {t['roas']} | ROI {t['roi_%']}% | "
      f"CPA Rs{t['cpa']} | CTR {t['ctr_%']}% | CVR {t['cvr_%']}%\n")

acts = channel_actions(df); acts.to_csv(OUT / "channel_actions.csv", index=False)
print("CHANNEL SCORECARD & RECOMMENDATION\n", acts.to_string(index=False), "\n")

camp = aggregate(df, ["campaign_id", "campaign_name", "channel", "objective"]).sort_values("roas", ascending=False)
camp.to_csv(OUT / "campaign_scorecard.csv", index=False)
print("TOP 5 CAMPAIGNS BY ROAS\n", camp.head(5)[["campaign_name", "spend", "revenue", "roas", "cpa"]].to_string(index=False))
print("\nBOTTOM 5\n", camp.tail(5)[["campaign_name", "spend", "revenue", "roas", "cpa"]].to_string(index=False), "\n")

aggregate(df, "objective").to_csv(OUT / "by_objective.csv", index=False)
aggregate(df, "target_segment").to_csv(OUT / "by_segment.csv", index=False)
f = funnel(df); f.to_csv(OUT / "funnel.csv", index=False)
fat = fatigue_curve(df); fat.to_csv(OUT / "creative_fatigue.csv", index=False)
print("CREATIVE FATIGUE (CTR by week since launch)\n", fat[["week", "ctr_%", "roas"]].to_string(index=False), "\n")

ab_res = ab_results(ab); ab_res.to_csv(OUT / "ab_test_results.csv", index=False)
print("A/B TESTS\n", ab_res[["test_name", "cvr_A_%", "cvr_B_%", "lift_%", "p_value", "decision"]].to_string(index=False), "\n")

# simple reallocation: move 20% of budget from 'Reduce' channels to 'Scale up' channels
reduce = acts[acts.action == "Reduce / fix"]["channel"].tolist()
scale = acts[acts.action == "Scale up"]["channel"].tolist()
new = {}
if reduce and scale:
    moved = acts[acts.channel.isin(reduce)]["spend"].sum() * 0.20
    for _, r in acts.iterrows():
        if r.channel in reduce:
            new[r.channel] = r.spend * 0.8
        elif r.channel in scale:
            new[r.channel] = r.spend + moved * r.spend / acts[acts.channel.isin(scale)]["spend"].sum()
    proj = project_revenue(acts, new)
    proj.to_csv(OUT / "budget_reallocation.csv", index=False)
    gain = proj["projected_revenue"].sum() - proj["revenue"].sum()
    print(f"BUDGET REALLOCATION: move Rs{moved:,.0f} from {reduce} to {scale}")
    print(f"  Projected revenue change at the same total spend: Rs{gain:,.0f} "
          f"({gain / proj['revenue'].sum() * 100:+.1f}%)  [assumes diminishing returns, exponent 0.8]\n")

# ---------------- charts ----------------
fig, ax = plt.subplots(figsize=(8, 4.5))
c = ["#2ca02c" if a == "Scale up" else "#d62728" if a == "Reduce / fix" else "#7f7f7f" for a in acts["action"]]
ax.bar(acts["channel"], acts["roas"], color=c); ax.axhline(t["roas"], ls="--", c="k", lw=1, label=f"Overall {t['roas']}")
ax.set(title="ROAS by Channel (green = scale, red = fix)", ylabel="Revenue per Rs1 spent"); ax.legend()
plt.xticks(rotation=25); fig.tight_layout(); fig.savefig(OUT / "roas_by_channel.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 4.5)); x = range(len(acts))
ax.bar([i - 0.2 for i in x], acts["spend_share_%"], 0.4, label="Spend share %")
ax.bar([i + 0.2 for i in x], acts["revenue_share_%"], 0.4, label="Revenue share %")
ax.set_xticks(list(x)); ax.set_xticklabels(acts["channel"], rotation=25); ax.legend()
ax.set_title("Where the money goes vs where revenue comes from")
fig.tight_layout(); fig.savefig(OUT / "spend_vs_revenue_share.png", dpi=150); plt.close(fig)

tr = daily_trend(df)
fig, ax = plt.subplots(figsize=(10, 4)); ax.plot(tr["date"], tr["roas_7d"])
ax.set(title="ROAS trend (7-day rolling)", ylabel="ROAS"); fig.autofmt_xdate()
fig.tight_layout(); fig.savefig(OUT / "roas_trend.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4)); ax.plot(fat["week"], fat["ctr_%"], "o-")
ax.set(title="Creative fatigue: CTR by week since launch", xlabel="Week", ylabel="CTR %")
fig.tight_layout(); fig.savefig(OUT / "creative_fatigue.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4)); ax.barh(f["stage"][::-1], f["volume"][::-1], color="#1f77b4")
ax.set_xscale("log"); ax.set_title("Marketing funnel (log scale)")
fig.tight_layout(); fig.savefig(OUT / "funnel.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 5))
sc = ax.scatter(camp["ctr_%"], camp["cvr_%"], s=camp["spend"] / camp["spend"].max() * 600 + 20,
                c=camp["roas"], cmap="RdYlGn", alpha=0.8, edgecolors="k")
fig.colorbar(sc, label="ROAS"); ax.set(title="Campaigns: CTR vs CVR (size = spend)", xlabel="CTR %", ylabel="CVR %")
fig.tight_layout(); fig.savefig(OUT / "campaign_ctr_cvr.png", dpi=150); plt.close(fig)

print(f"Saved all outputs to {OUT}")
