"""Fetch and cache World Bank indicators and country metadata.

Pulls required indicators for 2010-2022 from World Bank API v2, saves:
- data/raw/wb_country_metadata.csv (iso3, country, region, income_group)
- data/raw/wb_indicators.csv (iso3, indicator_code, year, value)
"""
from __future__ import annotations

import logging
from pathlib import Path
import time
import requests
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

INDICATORS = {
    "HD.HCI.EYRS": "HCI Expected Years of School",
    "NY.GDP.MKTP.CD": "GDP (current US$)",
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "SP.POP.TOTL": "Population, total",
    "SP.POP.0014.TO": "Population ages 0-14",
    "SP.RUR.TOTL.ZS": "Rural population (% of total)",
    "SE.XPD.TOTL.GD.ZS": "Government expenditure on education (% of GDP)",
    "SE.XPD.PRIM.ZS": "Expenditure on primary education (% of gov edu exp)",
    "SE.XPD.SECO.ZS": "Expenditure on secondary education (% of gov edu exp)",
    "EG.ELC.ACCS.ZS": "Access to electricity (% of population)",
    "EG.ELC.ACCS.RU.ZS": "Access to electricity, rural (% of rural population)",
    "SE.PRM.ENRL.TC.ZS": "Pupil-teacher ratio, primary",
    "SE.XPD.PRIM.PC.ZS": "Initial government funding per primary student (% of GDP pc)",
    "SE.XPD.SECO.PC.ZS": "Initial government funding per secondary student (% of GDP pc)",
    "SE.PRM.ENRL": "Primary education pupils",
    "SE.SEC.ENRL": "Secondary education pupils",
}


def fetch_country_metadata() -> pd.DataFrame:
    """Fetch country metadata from World Bank API."""
    logger.info("Fetching World Bank country metadata...")
    url = "https://api.worldbank.org/v2/country?format=json&per_page=300"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    payload = resp.json()
    entries = payload[1]

    records = []
    for item in entries:
        iso3 = item.get("id")
        country = item.get("name")
        region = item.get("region", {}).get("value")
        income_group = item.get("incomeLevel", {}).get("value")

        # Exclude aggregate groupings
        if region == "Aggregates" or not iso3 or len(iso3) != 3:
            continue

        records.append({
            "iso3": iso3.upper(),
            "country": country,
            "region": region,
            "income_group": income_group,
        })

    df = pd.DataFrame(records).drop_duplicates(subset=["iso3"])
    output_path = RAW_DIR / "wb_country_metadata.csv"
    df.to_csv(output_path, index=False)
    logger.info("Saved %d sovereign country metadata rows to %s", len(df), output_path)
    return df


def fetch_indicator(code: str, date_range: str = "2010:2022") -> list[dict]:
    """Fetch all country observations for a single indicator across date range."""
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?date={date_range}&format=json&per_page=1000"
    records = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        page_url = f"{url}&page={page}"
        try:
            resp = requests.get(page_url, timeout=30)
            if resp.status_code != 200:
                logger.warning("Failed status %d for %s page %d", resp.status_code, code, page)
                break
            payload = resp.json()
            if len(payload) < 2 or not payload[1]:
                break

            total_pages = payload[0].get("pages", 1)
            for row in payload[1]:
                val = row.get("value")
                if val is not None:
                    iso3 = row.get("countryiso3code")
                    year = row.get("date")
                    if iso3 and len(iso3) == 3 and year:
                        records.append({
                            "iso3": iso3.upper(),
                            "indicator_code": code,
                            "year": int(year),
                            "value": float(val),
                        })
            page += 1
            time.sleep(0.1)
        except Exception as exc:
            logger.warning("Error fetching %s page %d: %s", code, page, exc)
            break

    logger.info("Fetched %d non-null records for indicator %s", len(records), code)
    return records


def fetch_all_indicators() -> pd.DataFrame:
    """Fetch and concatenate all indicators into wb_indicators.csv."""
    all_records = []
    for code, label in INDICATORS.items():
        logger.info("Pulling %s (%s)...", code, label)
        records = fetch_indicator(code)
        all_records.extend(records)

    df = pd.DataFrame(all_records)
    output_path = RAW_DIR / "wb_indicators.csv"
    df.to_csv(output_path, index=False)
    logger.info("Saved %d total indicator records to %s", len(df), output_path)
    return df


if __name__ == "__main__":
    fetch_country_metadata()
    fetch_all_indicators()
