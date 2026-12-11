import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scripts.collect_data import BLScale, produce, series_id

st.set_page_config(page_title="U.S. Labor Market Dashboard", layout="wide")

all_series = {**series_id, **produce}
lower_is_better = ["Unemployment Rate", "Layoffs and Discharges"]

# Consistent caption colors
CAPTION_COLORS = {
    "lightblue": "#ADD8E6",
    "lightyellow": "#FFF59D",
    "gray": "#B0B3B8",
}


def styled_caption(text: str, color: str = "lightblue") -> None:
    hex_color = CAPTION_COLORS.get(color, color)
    st.caption(
        f'<span style="color: {hex_color}; font-size: 20px; font-weight: bold;">{text}</span>',
        unsafe_allow_html=True,
    )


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
    styled_caption(
        "Updated monthly after BLS releases new data. Most series are seasonally adjusted.",
        color="gray",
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
    st.plotly_chart(overview_fig, width="stretch")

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
        width="stretch",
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
            name= "Red = unfavorable move, Green = favorable move",
        )
    )
    add_date_controls(fig)
    fig.update_layout(showlegend=False, margin=dict(l=10, r=10, t=30, b=10))
    fig.update_yaxes(automargin=True)

    st.plotly_chart(fig, width="stretch")
    st.write("**Green dot** = moved the favorable way. **Red dot** = moved the unfavorable way.")
    styled_caption(
        "Each series is a complex formulation of data. Whether rises and drops are good or bad "
        "is left to the reader—these are simple directional rules, not official BLS labels. "
        "One month can be a short-term drop or rise, so the focus here is gathering a historical picture.",
        color="lightblue",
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
    styled_caption("Included series: " + ", ".join(monthly_cols), color="lightyellow")

    monthly = wide[monthly_cols].dropna()
    full_months = pd.date_range(monthly.index.min(), monthly.index.max(), freq="MS")
    corr = monthly.reindex(full_months).pct_change(fill_method=None).corr().round(2)
    st.plotly_chart(
        px.imshow(corr, text_auto=True, color_continuous_scale="RdBu", zmin=-1, zmax=1),
        width="stretch",
    )
    styled_caption(
        "Based on monthly percent changes. A strong link doesn't mean one causes the other.",
        color="gray",
    )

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
            st.plotly_chart(chart, key=sector, width="stretch")

with tab4:
    st.header("Labor Demand (JOLTS, thousands)")
    jolts = ["Job Openings", "Hires", "Quits", "Layoffs and Discharges"]
    data = df[df["series_name"].isin(jolts)].sort_values("date")
    jolts_fig = px.line(data, x="date", y="value", color="series_name")
    jolts_fig.update_layout(
        legend=dict(orientation="h", y=-0.2, title_text=""),
        margin=dict(l=10, r=10, t=30, b=10),
    )
    jolts_fig.update_yaxes(automargin=True)
    st.plotly_chart(jolts_fig, width="stretch")

with tab5:
    st.header("Sources")
    st.write("All data comes from the U.S. Bureau of Labor Statistics (BLS) Public API: https://www.bls.gov/developers/")

    def group_of(sid):
        if sid.startswith("JTS"):
            return "JOLTS"
        if sid.startswith("CES"):
            return "Jobs report"
        if sid.startswith("LNS"):
            return "Rates"
        return "Productivity"

    sources = pd.DataFrame({"Series": list(all_series.values()), "Series ID": list(all_series.keys())})
    sources["Group"] = sources["Series ID"].map(group_of)
    st.table(sources.set_index("Series"))
