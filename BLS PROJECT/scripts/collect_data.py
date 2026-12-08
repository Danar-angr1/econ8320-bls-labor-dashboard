# Collect labor data from the BLS Public API and save it to a CSV file

import os
import datetime
import requests
import numpy as np
import pandas as pd
import termcolor

url = "https://api.bls.gov/publicAPI/v1/timeseries/data/"

series_id = {
   "CES0000000001": "Total Nonfarm Employment",
    "LNS14000000": "Unemployment Rate",
    "LNS11300000": "Labor Force Participation Rate",
    "CES0500000003": "Average Hourly Earnings",
    "CES0500000001": "Total Private Employment",
    "CES2000000001": "Construction",
    "CES3000000001": "Manufacturing",
    "CES4000000001": "Trade, Transportation, and Utilities",
    "CES5500000001": "Financial Activities",
    "CES6500000001": "Education and Health Services",
    "CES7000000001": "Leisure and Hospitality",
    "CES9000000001": "Government",
    "JTS000000000000000JOL": "Job Openings",
    "JTS000000000000000HIL": "Hires",
    "JTS000000000000000QUL": "Quits",
    "JTS000000000000000LDL": "Layoffs and Discharges",
}

produce = {
    "PRS85006092": "Labor Productivity (% change)",
    "PRS85006112": "Unit Labor Costs (% change)",
}


class BLScale:

    def __init__(self, core, produce, file_path=None):
        self.core = core          # Monthly jobs series
        self.produce = produce    # Quarterly productivity series

        files = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "data"
        )

        self.file_path = file_path or os.path.join(files, "bls_data.csv")

    def acquire_data(self):
        # Ask BLS for the data and add it to the saved CSV file
        series = {**self.core, **self.produce}  # Combine both groups

        year = datetime.date.today().year

        request = {
            "seriesid": list(series.keys()),
            "startyear": str(year - 2),
            "endyear": str(year)
        }

        address = url
        key = os.environ.get("BLS_API_KEY")
        if key:  # Use version 2 when a key is available
            request["registrationkey"] = key
            address = url.replace("v1", "v2")

        response = requests.post(address, json=request, timeout=30)
        response.raise_for_status()
        result = response.json()

        if result["status"] != "REQUEST_SUCCEEDED":
            raise SystemExit(f"BLS request failed: {result['message']}")

        quarters = {"Q01": "01", "Q02": "04", "Q03": "07", "Q04": "10"}
        rows = []
        for item in result["Results"]["series"]:
            for point in item["data"]:
                period = point["period"]
                if period in quarters:                            # quarterly
                    month = quarters[period]
                elif period.startswith("M") and period != "M13":  # monthly
                    month = period[1:]
                else:                                             # yearly average
                    continue
                rows.append({
                    "date": f"{point['year']}-{month}-01",
                    "series_id": item["seriesID"],
                    "series_name": series[item["seriesID"]],
                    "value": point["value"]
                })

        if not rows:
            raise SystemExit("BLS returned no data")

        new_data = pd.DataFrame(rows)
        new_data["value"] = pd.to_numeric(new_data["value"], errors="coerce")
        new_data = new_data.dropna(subset=["value"])  # Skip months with no value

        # Add to the old data, keeping the newest number when BLS revises it
        if os.path.exists(self.file_path):
            new_data = pd.concat([pd.read_csv(self.file_path), new_data])

        new_data = new_data.drop_duplicates(subset=["date", "series_id"], keep="last")

        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        new_data.to_csv(self.file_path, index=False)
        print("Saved", len(new_data), "rows")

    def receive_data(self):
        # Read the saved CSV file
        df = pd.read_csv(self.file_path, parse_dates=["date"])
        return df

    def clean_data(self):
        # Make values numeric, drop missing months, sort
        df = self.receive_data()
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df = df.sort_values(["series_id", "date"])
        return df

    def range(self, name):
        # Slope of the trend line (change per month) and if it is between 0 and 1
        df = self.clean_data()
        values = df[df["series_name"] == name]["value"].values
        slope, intercept = np.polyfit(np.arange(len(values)), values, 1)
        return slope, 0 < slope < 1

    def regression(self, y_name, x_name):
        # Regress one series (y) on another (x) using months they share
        df = self.clean_data()
        wide = df.pivot(index="date", columns="series_name", values="value")
        wide = wide[[y_name, x_name]].dropna()
        slope, intercept = np.polyfit(wide[x_name], wide[y_name], 1)
        r = np.corrcoef(wide[x_name], wide[y_name])[0, 1]
        return slope, intercept, r ** 2


if __name__ == "__main__":
    BLScale(series_id, produce).acquire_data()
