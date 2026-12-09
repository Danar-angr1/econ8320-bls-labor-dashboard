# Show the BLS labor data in a Streamlit dashboard

import pandas as pd
import plotly.express as px
import streamlit as st
from scripts.collect_data import BLScale, series_id, produce


@st.cache_data(ttl=3600, show_spinner="Loading BLS labor data...")
def load_data(series_map: dict, produce_map: dict) -> pd.DataFrame:
    df = BLScale(series_map, produce_map).clean_data().copy()
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["series_name", "date"]).reset_index(drop=True)


all_series = {**series_id, **produce}
df = load_data(series_id, produce)
by_series = {name: group.reset_index(drop=True) for name, group in df.groupby("series_name")}

st.title("U.S. Labor Market Dashboard")

st.write(
    "Major U.S. labor market statistics from the Bureau of Labor Statistics (BLS), "
    "organized in one place for your own analysis."
)

# Guide on the left side
with st.sidebar:
    st.header("About this dashboard")
    st.write(
        "This dashboard brings together major U.S. labor market statistics so anyone "
        "can see the big picture and find organized data for their own analysis."
    )
    st.write("**What you'll find here:**")
    st.write("- **Choose a series:** history of any series")
    st.write("- **Job growth:** average monthly change in nonfarm employment")
    st.write("- **Employment by sector:** latest level and 12-month growth")
    st.write("- **Labor demand:** openings, hires, quits and layoffs")
    st.write("- **Sources:** the BLS series ID behind every number")
    st.caption("Updated monthly after BLS releases new data. Most series are seasonally adjusted.")

# Pick any series and see its history
name = st.selectbox(":blue[**Choose a series**]", list(all_series.values()))
data = by_series.get(name, pd.DataFrame())

if data.empty:
    st.warning(f"No data available for {name}.")
else:
    latest = data.iloc[-1]
    st.metric(f"Latest ({latest['date']:%b %Y})", f"{latest['value']:,}")
    st.plotly_chart(px.line(data, x="date", y="value", title=name))

# Average monthly job growth
st.header("Job Growth: Total Nonfarm Employment")
st.write(
    "Total nonfarm employment counts jobs on business and government payrolls, which "
    "covers most U.S. workers. It is the main number BLS reports each month, which is "
    "why this dashboard highlights it."
)

jobs = by_series.get("Total Nonfarm Employment", pd.DataFrame()).copy()
if jobs.empty:
    st.warning("No data available for Total Nonfarm Employment.")
else:
    jobs["change"] = jobs["value"].diff()  # change from the month before

    col1, col2, col3 = st.columns(3)
    col1.metric("Last 3 months", f"{jobs['change'].tail(3).mean():,.0f}K per month")
    col2.metric("Last 6 months", f"{jobs['change'].tail(6).mean():,.0f}K per month")
    col3.metric("Last 12 months", f"{jobs['change'].tail(12).mean():,.0f}K per month")

    st.plotly_chart(px.bar(jobs.tail(12), x="date", y="change", title="Monthly job change (thousands)"))

# One tile per sector: latest level, 12-month growth, trend line
st.header("Employment by Sector (thousands of jobs)")

sectors = [
    "Construction", "Manufacturing", "Trade, Transportation, and Utilities",
    "Financial Activities", "Education and Health Services",
    "Leisure and Hospitality", "Government"
]

columns = st.columns(2)
for i, sector in enumerate(sectors):
    data = by_series.get(sector, pd.DataFrame())
    with columns[i % 2]:
        if data.empty:
            st.warning(f"No data available for {sector}.")
            continue

        latest = data.iloc[-1]
        year_ago = latest["date"] - pd.DateOffset(years=1)
        prior = data[data["date"] == year_ago]

        if not prior.empty:
            old = prior["value"].iloc[0]
            growth_delta = f"{(latest['value'] - old) / old * 100:.1f}% in 12 months"
        else:
            growth_delta = "N/A (no 12-mo prior)"

        st.metric(sector, f"{latest['value']:,.0f}", growth_delta)
        chart = px.line(data, x="date", y="value", height=200)
        chart.update_layout(xaxis_title=None, yaxis_title=None)
        st.plotly_chart(chart, key=sector)

# Job openings, hires, quits, and layoffs
st.header("Labor Demand (JOLTS, thousands)")
jolts = ["Job Openings", "Hires", "Quits", "Layoffs and Discharges"]
data = df[df["series_name"].isin(jolts)]
if data.empty:
    st.warning("No JOLTS labor demand data available.")
else:
    st.plotly_chart(px.line(data, x="date", y="value", color="series_name"))

# Sources
st.header("Sources")
st.write("U.S. Bureau of Labor Statistics Public API: https://www.bls.gov/developers/")
st.write("Red = JOLTS, Gold = jobs report, Green = rates, Orange = productivity")


# Color each source by its group
def color_id(sid):
    if sid.startswith("JTS"):
        return "color: red"
    if sid.startswith("CES"):
        return "color: goldenrod"
    if sid.startswith("LNS"):
        return "color: green"
    if sid.startswith("PRS"):
        return "color: orange"
    return ""


sources = pd.DataFrame(all_series.items(), columns=["Series ID", "Series"])
st.dataframe(sources.style.map(color_id, subset=["Series ID"]))
