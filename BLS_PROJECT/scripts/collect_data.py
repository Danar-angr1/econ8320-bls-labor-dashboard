

import os
import datetime
import requests
import numpy as np
import pandas as pd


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
        self.core = core         
        self.produce = produce    

        files = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "data"
        )

        self.file_path = file_path or os.path.join(files, "bls_data.csv")

    def acquire_data(self):
        
        series = {**self.core, **self.produce}  

        year = datetime.date.today().year

        request = {
            "seriesid": list(series.keys()),
            "startyear": str(year - 9),
            "endyear": str(year)
        }

        address = url
        key = os.environ.get("BLS_API_KEY")
        if key:  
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
                if period in quarters:                           
                    month = quarters[period]
                elif period.startswith("M") and period != "M13": 
                    month = period[1:]
                else:                                             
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
        new_data = new_data.dropna(subset=["value"])  

        
        if os.path.exists(self.file_path):
            new_data = pd.concat([pd.read_csv(self.file_path), new_data])

        new_data = new_data.drop_duplicates(subset=["date", "series_id"], keep="last")

        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        new_data.to_csv(self.file_path, index=False)
        print("Saved", len(new_data), "rows")

    def receive_data(self):
      
        df = pd.read_csv(self.file_path, parse_dates=["date"])
        return df

    def clean_data(self):
       
        df = self.receive_data()
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df = df.sort_values(["series_id", "date"])
        return df

    def range(self, name):
       
        df = self.clean_data()
        values = df[df["series_name"] == name]["value"].values
        slope, intercept = np.polyfit(np.arange(len(values)), values, 1)
        return slope, 0 < slope < 1

    def regression(self, y_name, x_name):
        
        df = self.clean_data()
        wide = df.pivot(index="date", columns="series_name", values="value")
        wide = wide[[y_name, x_name]].dropna()
        slope, intercept = np.polyfit(wide[x_name], wide[y_name], 1)
        r = np.corrcoef(wide[x_name], wide[y_name])[0, 1]
        return slope, intercept, r ** 2


if __name__ == "__main__":
    BLScale(series_id, produce).acquire_data()
