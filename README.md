# 📣 Marketing Campaign Performance Analytics

Analyses multi-channel campaign data to answer the questions marketing leaders ask:
**Which channels and campaigns actually pay back? Where should the next rupee go? Which A/B test wins?**

## Metrics covered
CTR - CPC - CPM - CVR - CPL - **CPA / CAC** - **ROAS** - **ROI %** - funnel drop-off

## Analyses
| Analysis | Output |
|---|---|
| Channel scorecard | ROAS, CPA, spend share vs revenue share, **Scale / Maintain / Reduce** action |
| Campaign scorecard | Best and worst campaigns, CTR-vs-CVR bubble chart |
| Trend analysis | 7-day rolling ROAS and CTR, weekday pattern |
| Creative fatigue | How CTR decays week by week after launch |
| Funnel | Impressions -> clicks -> leads -> conversions |
| A/B testing | Two-proportion z-test, lift, p-value, 95% CI, ship / keep decision |
| Budget what-if | Reallocate spend between channels with a diminishing-returns model |

## Project Structure
```
marketing-campaign-analytics/
├── main.py                  # full analysis -> outputs/
├── app.py                   # Streamlit dashboard
├── requirements.txt
├── data/
│   ├── campaigns.csv        # campaign attributes
│   ├── daily_performance.csv
│   └── ab_tests.csv
├── outputs/                 # charts and result tables
└── src/
    ├── generate_data.py
    ├── data_loader.py
    └── metrics.py
```

## Run Locally
```bash
git clone https://github.com/Divya-techie-cmd/marketing-campaign-analytics.git
cd marketing-campaign-analytics
python -m venv .venv
.venv\Scripts\activate           # Windows
pip install -r requirements.txt
python src/generate_data.py
python main.py
streamlit run app.py
```

## Using Your Own Data
- `daily_performance.csv`: `date, campaign_id, impressions, clicks, spend, leads, conversions, revenue`
- `campaigns.csv`: `campaign_id, campaign_name, channel, objective, target_segment, region, start_date, end_date, planned_budget`
- `ab_tests.csv`: `test_id, campaign_id, test_name, variant (A/B), visitors, conversions`

## Notes on method
- KPIs are always computed from **summed** raw metrics (never by averaging daily ratios).
- A/B significance uses a two-sided two-proportion z-test at alpha = 0.05.
- The budget what-if uses revenue = k x spend^0.8 per channel. The exponent is an **assumption**;
  validate it against historical spend-vs-revenue data before acting on the projection.

## Tech Stack
Python - Pandas - NumPy - Matplotlib - Plotly - Streamlit

## Author
**Divytosh Upadhyay** - [GitHub](https://github.com/Divya-techie-cmd)
