import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scripts.collect_data import BLScale, produce, series_id

st.set_page_config(page_title="U.S. Labor Market Dashboard", layout="wide")

all_series = {**series_id, **produce}
lower_is_better = ["Unemployment Rate", "Layoffs and Discharges"]


@st.cache_data
def load_data() -> pd.DataFrame:
    df = BLScale(series_id, produce).clean_data()
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["series_id", "date"]).reset_index(drop=True)


def add_date_controls(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        xaxis=dict(
            rangeselector=dict(
                buttons=[
                    dict(count=1, label="1m", step="month", stepmode="backward"),
                    dict(count=6, label="6m", step="month", stepmode="backward"),
                    dict(count=1, label="YTD", step="year", stepmode="todate"),
                    dict(count=1, label="1y", step="year", stepmode="backward"),
                    dict(step="all"),
                ]
            ),
            rangeslider=dict(visible=True),
            type="date",
        )
    )
    return fig


df = load_data()

st.title("U.S. Labor Market Dashboard")
st.write(
    "Major U.S. labor market statistics from the Bureau of Labor Statistics (BLS), "
    "organized in one place for your own analysis."
)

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
    st.caption(
        "Updated monthly after BLS releases new data. Most series are seasonally adjusted."
    )

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Overview", "Good / Bad", "Sectors", "Labor Demand", "Sources"]
)

with tab1:
    name = st.selectbox(":blue[**Choose a series**]", list(all_series.values()))
    years = st.slider("Years to show", 1, 10, 10)

    data = df[df["series_name"] == name].sort_values("date")
    latest = data.iloc[-1]
    data = data[data["date"] >= latest["date"] - pd.DateOffset(years=years)]

    st.metric(f"Latest ({latest['date']:%b %Y})", f"{latest['value']:,}")
    overview_fig = px.line(data, x="date", y="value", title=name)
    add_date_controls(overview_fig)
    st.plotly_chart(overview_fig, use_container_width=True)

    st.header("Job Growth: Total Nonfarm Employment")
    st.write(
        "Total nonfarm employment counts jobs on business and government payrolls, which "
        "covers most U.S. workers. It is the main number BLS reports each month, which is "
        "why this dashboard highlights it."
    )

    jobs = df[df["series_name"] == "Total Nonfarm Employment"].sort_values("date").copy()
    jobs["change"] = jobs["value"].diff()

    col1, col2, col3 = st.columns(3)
    col1.metric("Last 3 months", f"{jobs['change'].tail(3).mean():,.0f}K per month")
    col2.metric("Last 6 months", f"{jobs['change'].tail(6).mean():,.0f}K per month")
    col3.metric("Last 12 months", f"{jobs['change'].tail(12).mean():,.0f}K per month")

    st.plotly_chart(
        px.bar(jobs.tail(12), x="date", y="change", title="Monthly job change (thousands)"),
        use_container_width=True,
    )

with tab2:
    pick = st.selectbox("Series", list(all_series.values()), key="good_bad")

    data = df[df["series_name"] == pick].sort_values("date").copy()
    data["change"] = data["value"].diff()

    if pick in lower_is_better:
        data["color"] = np.where(data["change"] < 0, "green", "red")
    else:
        data["color"] = np.where(data["change"] > 0, "green", "red")

    if data["color"].iloc[-1] == "green":
        st.success("Latest month moved the good way.")
    else:
        st.error("Latest month moved the bad way.")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=data["date"],
            y=data["value"],
            mode="lines",
            line=dict(color="#D97706"),
            name=pick,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=data["date"],
            y=data["value"],
            mode="markers",
            marker=dict(color=data["color"], size=8),
            name="Green = favorable move, Red = unfavorable move",
        )
    )
    add_date_controls(fig)

    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        '<span style="color: lightblue; font-size: 22px; font-weight: bold;">'
        "Each series is a complex formulation of data. Whether rises and drops are good or bad "
        "is left to the reader—these are simple directional rules, not official BLS labels. "
        "One month can be a short-term drop or rise, so the focus here is gathering a historical picture."
        "</span>",
        unsafe_allow_html=True,
)

    st.header("Worker Ratios")
    wide = df.pivot(index="date", columns="series_name", values="value").sort_index()
    wide_jolts = wide.dropna(subset=["Quits", "Layoffs and Discharges", "Hires", "Job Openings"])
    ratios = pd.DataFrame(
        {
            "Quits per Layoff": wide_jolts["Quits"] / wide_jolts["Layoffs and Discharges"],
            "Hires per Job Opening": wide_jolts["Hires"] / wide_jolts["Job Openings"],
        }
    )
    st.line_chart(ratios)

    st.header("Which Series Move Together?")
    monthly_cols = [
        "Total Nonfarm Employment",
        "Unemployment Rate",
        "Labor Force Participation Rate",
        "Average Hourly Earnings",
        "Job Openings",
        "Hires",
        "Quits",
        "Layoffs and Discharges",
    ]
    monthly = wide[monthly_cols].dropna()
    full_months = pd.date_range(monthly.index.min(), monthly.index.max(), freq="MS")
    corr = monthly.reindex(full_months).pct_change(fill_method=None).corr().round(2)
    st.plotly_chart(
        px.imshow(corr, text_auto=True, color_continuous_scale="RdBu", zmin=-1, zmax=1),
        use_container_width=True,
    )
    st.caption("Based on monthly percent changes. A strong link doesn't mean one causes the other.")

with tab3:
    st.header("Employment by Sector (thousands of jobs)")

    sectors = [
        "Construction",
        "Manufacturing",
        "Trade, Transportation, and Utilities",
        "Financial Activities",
        "Education and Health Services",
        "Leisure and Hospitality",
        "Government",
    ]

    columns = st.columns(2)
    for i, sector in enumerate(sectors):
        data = df[df["series_name"] == sector].sort_values("date")
        latest = data.iloc[-1]

        year_ago = latest["date"] - pd.DateOffset(years=1)
        past_matches = data[data["date"] <= year_ago]
        old = past_matches["value"].iloc[-1] if not past_matches.empty else data["value"].iloc[0]
        growth = (latest["value"] - old) / old * 100

        with columns[i % 2]:
            st.metric(sector, f"{latest['value']:,.0f}", f"{growth:.1f}% in 12 months")
            chart = px.line(data, x="date", y="value", height=200)
            chart.update_layout(xaxis_title=None, yaxis_title=None)
            st.plotly_chart(chart, key=sector, use_container_width=True)

with tab4:
    st.header("Labor Demand (JOLTS, thousands)")
    jolts = ["Job Openings", "Hires", "Quits", "Layoffs and Discharges"]
    data = df[df["series_name"].isin(jolts)].sort_values("date")
    st.plotly_chart(
        px.line(data, x="date", y="value", color="series_name"),
        use_container_width=True,
    )

with tab5:
    st.header("Sources")
    st.write("U.S. Bureau of Labor Statistics Public API: https://www.bls.gov/developers/")
    st.write("Red = JOLTS, Gold = jobs report, Green = rates, Orange = productivity")

    def color_id(sid: str) -> str:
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
    st.dataframe(sources.style.map(color_id, subset=["Series ID"]), use_container_width=True)
