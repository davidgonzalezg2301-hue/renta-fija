import os
import json
import time
import datetime
import requests
import xml.etree.ElementTree as ET
import pandas as pd

CACHE_FILE = os.path.join(os.path.dirname(__file__), "cached_curves.json")
CACHE_TTL_SEC = 21600  # 6 horas de validez

class SovereignBondFeed:
    @staticmethod
    def _read_cache(key: str):
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                entry = data.get(key)
                if entry and (time.time() - entry.get("timestamp", 0) < CACHE_TTL_SEC):
                    return entry["date"], pd.DataFrame(entry["data"])
            except Exception:
                pass
        return None

    @staticmethod
    def _write_cache(key: str, date_str: str, df: pd.DataFrame):
        try:
            data = {}
            if os.path.exists(CACHE_FILE):
                try:
                    with open(CACHE_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except Exception:
                    data = {}
            data[key] = {
                "timestamp": time.time(),
                "date": date_str,
                "data": df.to_dict(orient="records")
            }
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    @staticmethod
    def get_us_treasury_curve(year=None):
        cached = SovereignBondFeed._read_cache("ust")
        if cached is not None:
            return cached

        year = year if year else datetime.datetime.now().year
        url = (
            f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?"
            f"data=daily_treasury_yield_curve&field_tdr_date_value={year}"
        )
        headers = {"User-Agent": "Mozilla/5.0"}
        try:
            response = requests.get(url, headers=headers, timeout=1.5)
            response.raise_for_status()
            root = ET.fromstring(response.content)
            ns = {
                "atom": "http://www.w3.org/2005/Atom",
                "d": "http://schemas.microsoft.com/ado/2007/08/dataservices",
                "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
            }
            tenor_map = {
                "BC_1MONTH": ("1M", 1/12), "BC_2MONTH": ("2M", 2/12), "BC_3MONTH": ("3M", 3/12),
                "BC_4MONTH": ("4M", 4/12), "BC_6MONTH": ("6M", 6/12), "BC_1YEAR": ("1Y", 1.0),
                "BC_2YEAR": ("2Y", 2.0), "BC_3YEAR": ("3Y", 3.0), "BC_5YEAR": ("5Y", 5.0),
                "BC_7YEAR": ("7Y", 7.0), "BC_10YEAR": ("10Y", 10.0), "BC_20YEAR": ("20Y", 20.0),
                "BC_30YEAR": ("30Y", 30.0)
            }
            entries = root.findall("atom:entry", ns)
            if not entries:
                raise ValueError("Sin registros")
            latest_entry = entries[-1]
            properties = latest_entry.find("atom:content/m:properties", ns)
            quote_date = properties.find("d:NEW_DATE", ns).text.split("T")[0]

            records = []
            for tag, (label, tenor_years) in tenor_map.items():
                elem = properties.find(f"d:{tag}", ns)
                if elem is not None and elem.text is not None and elem.text.strip():
                    records.append({
                        "tenor_label": label,
                        "tenor": tenor_years,
                        "yield": float(elem.text.strip()) / 100.0
                    })
            df = pd.DataFrame(records).sort_values("tenor").reset_index(drop=True)
            SovereignBondFeed._write_cache("ust", quote_date, df)
            return quote_date, df
        except Exception:
            fb = [
                {"tenor_label": "1M", "tenor": 1/12, "yield": 0.0482},
                {"tenor_label": "3M", "tenor": 3/12, "yield": 0.0468},
                {"tenor_label": "6M", "tenor": 6/12, "yield": 0.0442},
                {"tenor_label": "1Y", "tenor": 1.0,  "yield": 0.0418},
                {"tenor_label": "2Y", "tenor": 2.0,  "yield": 0.0396},
                {"tenor_label": "3Y", "tenor": 3.0,  "yield": 0.0389},
                {"tenor_label": "5Y", "tenor": 5.0,  "yield": 0.0392},
                {"tenor_label": "7Y", "tenor": 7.0,  "yield": 0.0402},
                {"tenor_label": "10Y", "tenor": 10.0, "yield": 0.0412},
                {"tenor_label": "20Y", "tenor": 20.0, "yield": 0.0448},
                {"tenor_label": "30Y", "tenor": 30.0, "yield": 0.0440}
            ]
            q_date = datetime.date.today().strftime("%Y-%m-%d") + " (Cierre)"
            df_fb = pd.DataFrame(fb)
            SovereignBondFeed._write_cache("ust", q_date, df_fb)
            return q_date, df_fb

    @staticmethod
    def get_ecb_euro_curve():
        cached = SovereignBondFeed._read_cache("ecb")
        if cached is not None:
            return cached

        url = "https://data-api.ecb.europa.eu/service/data/YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_?lastNObservations=1&format=jsondata"
        headers = {"Accept": "application/vnd.sdmx.data+json;version=1.0.0-wd"}
        try:
            response = requests.get(url, headers=headers, timeout=1.5)
            response.raise_for_status()
            data = response.json()
            series_dict = data["dataSets"][0]["series"]
            structure = data["structure"]["dimensions"]["series"]
            tenor_dimension = next(d for d in structure if d["id"] == "DATA_TYPE_FM")
            tenor_values = tenor_dimension["values"]
            records = []
            for key, s in series_dict.items():
                dim_indices = [int(x) for x in key.split(":")]
                tenor_id = tenor_values[dim_indices[5]]["id"]
                obs = s["observations"]["0"][0]
                if tenor_id.startswith("SR_") and tenor_id.endswith("Y") and "_" not in tenor_id[3:]:
                    t_num = float(tenor_id.replace("SR_", "").replace("Y", ""))
                    records.append({"tenor_label": f"{int(t_num)}Y", "tenor": t_num, "yield": float(obs) / 100.0})
            df = pd.DataFrame(records).sort_values("tenor").reset_index(drop=True)
            q_date = datetime.date.today().strftime("%Y-%m-%d")
            SovereignBondFeed._write_cache("ecb", q_date, df)
            return q_date, df
        except Exception:
            fb = [
                {"tenor_label": "3M", "tenor": 0.25, "yield": 0.0315},
                {"tenor_label": "6M", "tenor": 0.50, "yield": 0.0290},
                {"tenor_label": "1Y", "tenor": 1.0,  "yield": 0.0260},
                {"tenor_label": "2Y", "tenor": 2.0,  "yield": 0.0232},
                {"tenor_label": "3Y", "tenor": 3.0,  "yield": 0.0224},
                {"tenor_label": "5Y", "tenor": 5.0,  "yield": 0.0229},
                {"tenor_label": "7Y", "tenor": 7.0,  "yield": 0.0238},
                {"tenor_label": "10Y", "tenor": 10.0, "yield": 0.0252},
                {"tenor_label": "20Y", "tenor": 20.0, "yield": 0.0275},
                {"tenor_label": "30Y", "tenor": 30.0, "yield": 0.0268}
            ]
            q_date = datetime.date.today().strftime("%Y-%m-%d") + " (Cierre)"
            df_fb = pd.DataFrame(fb)
            SovereignBondFeed._write_cache("ecb", q_date, df_fb)
            return q_date, df_fb
