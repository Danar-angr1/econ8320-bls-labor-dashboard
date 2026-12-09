# Show the BLS labor data in a Streamlit dashboard

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scripts.collect_data import BLScale, series_id, produce


all_series = {**series_id, **produce}
df = BLScale(series_id, produce).clean_data()

# Series where a LOWER number is the good direction
lower_is_better = ["Unemployment Rate", "Layoffs and Discharges"]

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
    st.write("- **Overview:** history of any series and average monthly job growth")
    st.write("- **Good / Bad:** which way each series moved, plus worker ratios")
    st.write("- **Sectors:** latest level and 12-month growth for each sector")
    st.write("- **Labor Demand:** openings, hires, quits and layoffs")
    st.write("- **Sources:** the BLS series ID behind every number")
    st.caption("Updated monthly after BLS releases new data. Most series are seasonally adjusted.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Overview", "Good / Bad", "Sectors", "Labor Demand", "Sources"]
)

# ---------- Tab 1: pick a series, then average job growth ----------
with tab1:
    name = st.selectbox(":blue[**Choose a series**]", list(all_series.values()))
    years = st.slider("Years to show", 1, 10, 10)

    data = df[df["series_name"] == name]
    latest = data.iloc[-1]
    data = data[data["date"] >= latest["date"] - pd.DateOffset(years=years)]

    st.metric(f"Latest ({latest['date']:%b %Y})", f"{latest['value']:,}")
    st.plotly_chart(px.line(data, x="date", y="value", title=name))

    st.header("Job Growth: Total Nonfarm Employment")
    st.write(
        "Total nonfarm employment counts jobs on business and government payrolls, which "
        "covers most U.S. workers. It is the main number BLS reports each month, which is "
        "why this dashboard highlights it."
    )

    jobs = df[df["series_name"] == "Total Nonfarm Employment"].copy()
    jobs["change"] = jobs["value"].diff()   # change from the month before

    col1, col2, col3 = st.columns(3)
    col1.metric("Last 3 months", f"{jobs['change'].tail(3).mean():,.0f}K per month")
    col2.metric("Last 6 months", f"{jobs['change'].tail(6).mean():,.0f}K per month")
    col3.metric("Last 12 months", f"{jobs['change'].tail(12).mean():,.0f}K per month")

    st.plotly_chart(px.bar(jobs.tail(12), x="date", y="change",
                           title="Monthly job change (thousands)"))

# ---------- Tab 2: good or bad ----------
with tab2:
    pick = st.selectbox("Series", list(all_series.values()), key="good_bad")

    data = df[df["series_name"] == pick].copy()
    data["change"] = data["value"].diff()

    # Green when the change moved in the good direction, red when it did not
    if pick in lower_is_better:
        data["color"] = np.where(data["change"] < 0, "green", "red")
    else:
        data["color"] = np.where(data["change"] > 0, "green", "red")

    # Latest month's verdict
    if data["color"].iloc[-1] == "green":
        st.success("Latest month moved the good way.")
    else:
        st.error("Latest month moved the bad way.")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data["date"], y=data["value"], mode="lines",
                             line=dict(color="gray"), name=pick))
    fig.add_trace(go.Scatter(x=data["date"], y=data["value"], mode="markers",
                             marker=dict(color=data["color"], size=8),
                             name="Green = good way, Red = bad way"))
    st.plotly_chart(fig)
    st.caption("Good and bad are simple rules about direction, not official BLS labels. "
               "One month can be noise.")

    # Ratios built from the JOLTS series
    st.header("Worker Ratios")
    wide = df.pivot(index="date", columns="series_name", values="value")
    wide = wide.dropna(subset=["Quits", "Layoffs and Discharges", "Hires", "Job Openings"])
    ratios = pd.DataFrame({
        "Quits per Layoff": wide["Quits"] / wide["Layoffs and Discharges"],
        "Hires per Job Opening": wide["Hires"] / wide["Job Openings"],
    })
    st.line_chart(ratios)

    # Which series move together (correlation matrix)
    st.header("Which Series Move Together?")
    monthly = wide[["Total Nonfarm Employment", "Unemployment Rate",
                    "Labor Force Participation Rate", "Average Hourly Earnings",
                    "Job Openings", "Hires", "Quits", "Layoffs and Discharges"]].dropna()
    corr = monthly.pct_change().corr().round(2)
    st.plotly_chart(px.imshow(corr, text_auto=True, color_continuous_scale="RdBu",
                              zmin=-1, zmax=1))
    st.caption("Based on monthly percent changes. A strong link doesn't mean one causes the other.")

# ---------- Tab 3: sectors ----------
with tab3:
    st.header("Employment by Sector (thousands of jobs)")

    sectors = [
        "Construction", "Manufacturing", "Trade, Transportation, and Utilities",
        "Financial Activities", "Education and Health Services",
        "Leisure and Hospitality", "Government"
    ]

    columns = st.columns(2)
    for i, sector in enumerate(sectors):
        data = df[df["series_name"] == sector]
        latest = data.iloc[-1]

        year_ago = latest["date"] - pd.DateOffset(years=1)
        old = data[data["date"] == year_ago]["value"].iloc[0]
        growth = (latest["value"] - old) / old * 100

        with columns[i % 2]:
            st.metric(sector, f"{latest['value']:,.0f}", f"{growth:.1f}% in 12 months")
            chart = px.line(data, x="date", y="value", height=200)
            chart.update_layout(xaxis_title=None, yaxis_title=None)
            st.plotly_chart(chart, key=sector)

# ---------- Tab 4: job openings, hires, quits, layoffs ----------
with tab4:
    st.header("Labor Demand (JOLTS, thousands)")
    jolts = ["Job Openings", "Hires", "Quits", "Layoffs and Discharges"]
    data = df[df["series_name"].isin(jolts)]
    st.plotly_chart(px.line(data, x="date", y="value", color="series_name"))

# ---------- Tab 5: sources ----------
with tab5:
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


# lets create a interatice graph with the series graph
#% we are in bad % we are good
#lets link to investment
# start with df. series import plotly.graph_objects as go
#import pandas as pd
#df ( load series) st.tabs(write, (historical ratio, if market value employment or market was in this cas there was this percent of investment or jobs what do you think makes most senses combined. 
