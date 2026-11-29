"""Fetch and cache World Bank indicators and country metadata.

Pulls required indicators for 2010-2022 from World Bank API v2, saves:
- data/raw/wb_country_metadata.csv (iso3, country, region, income_group)
- data/raw/wb_indicators.csv (iso3, indicator_code, year, value)
"""
from __future__ import annotations

import logging
import os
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


def fetch_indicator(code: str, date_range: str = "2010:2022", *,
                    per_page: int = 500, max_retries: int = 5) -> list[dict]:
    """Fetch every page, retrying transient API failures instead of returning partial data."""
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}"
    records = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        params = {"date": date_range, "format": "json", "per_page": per_page, "page": page}
        payload = None
        for attempt in range(max_retries):
            try:
                resp = requests.get(url, params=params, timeout=(10, 60))
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise requests.HTTPError(f"transient HTTP {resp.status_code}", response=resp)
                resp.raise_for_status()
                payload = resp.json()
                break
            except (requests.RequestException, ValueError) as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status is not None and 400 <= status < 500 and status != 429:
                    raise RuntimeError(f"World Bank rejected {code} page {page} (HTTP {status})") from exc
                if attempt + 1 == max_retries:
                    raise RuntimeError(
                        f"Unable to fetch {code} page {page} after {max_retries} attempts"
                    ) from exc
                delay = min(2 ** attempt, 30)
                logger.warning("Retrying %s page %d in %ds (%s)", code, page, delay, exc)
                time.sleep(delay)

        if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
            raise RuntimeError(f"Unexpected World Bank response for {code} page {page}")
        page_data = payload[1] if len(payload) > 1 else None
        total_pages = int(payload[0].get("pages") or 1)
        for row in page_data or []:
            val = row.get("value")
            if val is not None:
                iso3 = row.get("countryiso3code")
                year = row.get("date")
                if iso3 and len(iso3) == 3 and year:
                    records.append({
                        "iso3": iso3.upper(), "indicator_code": code,
                        "year": int(year), "value": float(val),
                    })
        page += 1
        time.sleep(0.1)

    logger.info("Fetched %d non-null records for indicator %s", len(records), code)
    return records


def fetch_all_indicators(codes: list[str] | None = None) -> pd.DataFrame:
    """Fetch selected indicators and atomically merge them into the existing cache."""
    selected = list(INDICATORS) if codes is None else list(dict.fromkeys(codes))
    unknown = set(selected) - set(INDICATORS)
    if unknown:
        raise ValueError(f"Unknown World Bank indicator codes: {sorted(unknown)}")
    all_records = []
    for code in selected:
        label = INDICATORS[code]
        logger.info("Pulling %s (%s)...", code, label)
        records = fetch_indicator(code)
        all_records.extend(records)

    output_path = RAW_DIR / "wb_indicators.csv"
    fetched = pd.DataFrame(all_records, columns=["iso3", "indicator_code", "year", "value"])
    existing = pd.read_csv(output_path) if output_path.exists() else pd.DataFrame(columns=fetched.columns)
    existing = existing[~existing["indicator_code"].isin(selected)]
    merged = pd.concat([existing, fetched], ignore_index=True)
    merged = merged.drop_duplicates(["iso3", "indicator_code", "year"], keep="last")
    temporary_path = output_path.with_suffix(".csv.tmp")
    merged.to_csv(temporary_path, index=False)
    os.replace(temporary_path, output_path)
    logger.info("Saved %d total indicator records to %s", len(merged), output_path)
    return merged


if __name__ == "__main__":
    fetch_country_metadata()
    fetch_all_indicators()
