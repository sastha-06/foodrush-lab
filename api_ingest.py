"""Exercise 3: ingest data from two public REST APIs into PostgreSQL.

  1. Open-Meteo: hourly weather forecast for Coimbatore (arrays that must be turned into rows)
  2. DummyJSON:  a product catalogue served page by page (pagination + nested JSON)

The raw JSON is saved first under data/raw/ (the "bronze" copy), then flattened and loaded.
Run:  python api_ingest.py
"""
import json, time, datetime as dt
from pathlib import Path

import pandas as pd
import requests
from sqlalchemy import create_engine, text

import config

RAW = Path("data/raw")
TODAY = dt.date.today().isoformat()


def get_json(url, params=None, max_tries=5):
    """GET a URL and return its JSON, retrying politely on 429 (rate limit) and 5xx errors."""
    wait = 2
    for attempt in range(1, max_tries + 1):
        try:
            resp = requests.get(url, params=params, timeout=20)
        except requests.exceptions.RequestException as e:      # network problem: retry
            print(f"   network error ({type(e).__name__}), retrying in {wait}s")
        else:
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code == 429 or resp.status_code >= 500:
                wait = int(resp.headers.get("Retry-After", wait))
                print(f"   HTTP {resp.status_code}, waiting {wait}s (attempt {attempt})")
            else:
                resp.raise_for_status()                          # 4xx other than 429: stop
        time.sleep(wait)
        wait *= 2                                                # exponential backoff
    raise RuntimeError(f"Gave up after {max_tries} tries: {url}")


def save_raw(source, name, payload):
    """Keep an untouched copy of every API response (bronze layer)."""
    folder = RAW / source / f"date={TODAY}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    return path


# ---------------------------------------------------------------- 1. weather
def ingest_weather():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {"latitude": 11.0168, "longitude": 76.9558, "timezone": "Asia/Kolkata",
              "hourly": "temperature_2m,precipitation,relative_humidity_2m,wind_speed_10m", "forecast_days": 3}
    data = get_json(url, params)
    save_raw("open_meteo", "coimbatore_hourly.json", data)
    hourly = data["hourly"]                       # {"time": [...], "temperature_2m": [...], ...}
    df = pd.DataFrame(hourly)                     # each array becomes a column, aligned by position
    df["time"] = pd.to_datetime(df["time"])
    df = df.rename(columns={"time": "forecast_time", "temperature_2m": "temp_c",
                            "precipitation": "rain_mm", "relative_humidity_2m": "humidity_pct", "wind_speed_10m": "wind_kmh"})
    df["city"] = "Coimbatore"
    df["ingested_at"] = pd.Timestamp.now()
    print(f"weather: {len(df)} hourly rows, {df['forecast_time'].min()} to {df['forecast_time'].max()}")
    return df


# ---------------------------------------------------------------- 2. products (paginated)
def ingest_products(page_size=30):
    url = "https://dummyjson.com/products"
    products, skip, page = [], 0, 1
    while True:
        data = get_json(url, {"limit": page_size, "skip": skip})
        save_raw("dummyjson", f"products_page_{page:02d}.json", data)
        products.extend(data["products"])
        print(f"   page {page}: got {len(data['products'])} products ({len(products)}/{data['total']})")
        skip += page_size
        page += 1
        if skip >= data["total"] or not data["products"]:
            break
        time.sleep(0.3)                           # be gentle with a free API

    # flatten: nested "dimensions" object -> columns; "reviews" list -> separate table
    prod = pd.json_normalize(products, sep="_")
    keep = ["id", "title", "category", "brand", "price", "discountPercentage", "rating", "stock",
            "dimensions_width", "dimensions_height", "dimensions_depth", "availabilityStatus"]
    prod = prod[[c for c in keep if c in prod.columns]].rename(columns={"id": "product_id",
            "discountPercentage": "discount_pct", "availabilityStatus": "availability"})
    reviews = pd.json_normalize(products, record_path="reviews", meta=["id"]).rename(
        columns={"id": "product_id", "reviewerName": "reviewer", "reviewerEmail": "reviewer_email"})
    if "reviewer_email" in reviews.columns:       # personal data is not needed for analysis
        reviews = reviews.drop(columns=["reviewer_email"])
    print(f"products: {len(prod)} rows · reviews: {len(reviews)} rows")
    return prod, reviews


def load(df, table, engine):
    df.to_sql(table, engine, if_exists="replace", index=False)
    with engine.connect() as con:
        print(f"   loaded {con.execute(text(f'SELECT COUNT(*) FROM {table}')).scalar()} rows into {table}")


if __name__ == "__main__":
    engine = create_engine(config.DB_URL)
    print("1) Open-Meteo weather")
    load(ingest_weather(), "weather_hourly", engine)
    print("2) DummyJSON products")
    prod, reviews = ingest_products()
    load(prod, "products", engine)
    load(reviews, "product_reviews", engine)
    print("Done. Raw JSON saved under", RAW.resolve())
