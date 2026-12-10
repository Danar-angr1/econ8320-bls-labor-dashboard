# U.S. Labor Market Dashboard

A Streamlit dashboard of monthly U.S. labor market statistics from the Bureau of Labor Statistics (BLS). A GitHub Action collects new data each month, so the dashboard stays current without anyone re-running code.

**Live dashboard:** https://danar-bls-version.streamlit.app

Course project for Econ 8320, Tools for Data Analysis.

## What the dashboard shows

The dashboard has five tabs:

- **Overview:** pick any series and see its latest value and history (with a slider for how many years to show), plus the average monthly job growth in total nonfarm employment over the last 3, 6 and 12 months.
- **Good / Bad:** a chart that marks each month green or red depending on whether the series moved in the good or bad direction, a verdict for the latest month, two worker ratios (quits per layoff and hires per job opening), and a correlation heatmap showing which series move together.
- **Sectors:** tiles for seven sectors, each with its latest level, 12-month growth and a trend line.
- **Labor Demand:** job openings, hires, quits and layoffs on one chart.
- **Sources:** every series ID used, color-coded by group.

Most series are seasonally adjusted, so slower or faster months are not automatically good or bad news. "Good" and "bad" are simple rules about direction, not official BLS labels, and one month can be noise. The data shows what happened, not why employers and workers made their decisions.

## Data

All data comes from the BLS Public API (https://www.bls.gov/developers/). The project keeps about ten years of history, and new months are added as BLS releases them.

| Group | Series | BLS series ID |
|---|---|---|
| Required | Total Nonfarm Employment | CES0000000001 |
| Required | Unemployment Rate | LNS14000000 |
| Jobs report | Labor Force Participation Rate | LNS11300000 |
| Jobs report | Average Hourly Earnings | CES0500000003 |
| Jobs report | Total Private Employment | CES0500000001 |
| Sector | Construction | CES2000000001 |
| Sector | Manufacturing | CES3000000001 |
| Sector | Trade, Transportation, and Utilities | CES4000000001 |
| Sector | Financial Activities | CES5500000001 |
| Sector | Education and Health Services | CES6500000001 |
| Sector | Leisure and Hospitality | CES7000000001 |
| Sector | Government | CES9000000001 |
| JOLTS | Job Openings | JTS000000000000000JOL |
| JOLTS | Hires | JTS000000000000000HIL |
| JOLTS | Quits | JTS000000000000000QUL |
| JOLTS | Layoffs and Discharges | JTS000000000000000LDL |
| Productivity | Labor Productivity (% change) | PRS85006092 |
| Productivity | Unit Labor Costs (% change) | PRS85006112 |

JOLTS is released on a different schedule from the jobs report, and productivity is quarterly (each quarter is stored on the first day of its first month). If BLS revises a number, the newest value replaces the old one.

## How it works

1. `BLS_PROJECT/scripts/collect_data.py` requests the series from the BLS API, cleans them, and merges them into `BLS_PROJECT/data/bls_data.csv`. It never creates duplicate rows.
2. `BLS_PROJECT/app.py` reads that saved CSV and builds the dashboard. It does not call the API when a page loads.
3. `.github/workflows/update.yml` runs the collection script on the 12th of every month and commits the updated CSV, and Streamlit Community Cloud redeploys from the repository. The workflow can also be started by hand from the **Actions** tab.

## Repository layout

```
.github/workflows/update.yml   Monthly update (GitHub Actions)
BLS_PROJECT/
  app.py                       Streamlit dashboard
  requirements.txt             Python packages
  scripts/collect_data.py      Data collection and cleaning
  data/bls_data.csv            Saved data
```

The `BLScale` class in `collect_data.py` also has `range` and `regression` methods for checking a series' trend and the relationship between two series. The dashboard does not use them.

## Run it yourself

You need Python 3.12 or newer.

```
git clone https://github.com/Danar-angr1/econ8320-bls-labor-dashboard.git
cd econ8320-bls-labor-dashboard
pip install -r BLS_PROJECT/requirements.txt
python BLS_PROJECT/scripts/collect_data.py
streamlit run BLS_PROJECT/app.py
```

The saved data is already included, so you can skip the collection step and run the dashboard right away.

**BLS API key (optional).** The script works without a key using version 1 of the API, which has a smaller daily limit. For version 2, register for a free key at https://data.bls.gov/registrationEngine/ and set it as an environment variable:

```
export BLS_API_KEY="your key here"
```

For the monthly GitHub Action, the key is stored as a repository secret named `BLS_API_KEY` (**Settings → Secrets and variables → Actions**). It is never written into the code.

## Limits

- The dashboard shows what the data says. It does not forecast or explain causes.
- The correlation heatmap shows which series move together, not that one causes another.
- BLS data is revised, so recent months can change.

## Tools

Python, Pandas, NumPy, Requests, Streamlit, Plotly, the BLS Public API, GitHub Actions, Streamlit Community Cloud, and Google Colab for development.

## Source

U.S. Bureau of Labor Statistics, Public Data API: https://www.bls.gov/developers/
