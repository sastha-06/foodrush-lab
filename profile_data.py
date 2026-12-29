"""Exercise 8: automated data profiling of the FoodRush orders.
Run:  python profile_data.py      Then open the two HTML files in the reports folder.
"""
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

import config

Path("reports").mkdir(exist_ok=True)
engine = create_engine(config.DB_URL)
df = pd.read_sql("""
    SELECT t.order_id, t.order_ts, t.status, t.payment_mode, t.delivery_minutes, t.customer_rating,
           t.order_amount, t.items, r.cuisine, r.city AS restaurant_city, c.segment, c.city AS customer_city
    FROM order_totals t
    JOIN restaurants r ON r.restaurant_id = t.restaurant_id
    JOIN customers c   ON c.customer_id   = t.customer_id""", engine)
df["order_amount"] = df["order_amount"].astype(float)
print("Loaded", df.shape[0], "orders x", df.shape[1], "columns")

os.environ.setdefault("YDATA_PROFILING_NO_ANALYTICS", "True")   # no usage tracking

# 1. ydata-profiling (formerly pandas-profiling): one report about the whole table
try:
    from ydata_profiling import ProfileReport
except ImportError:
    print("ydata-profiling is not installed (it does not support Python 3.14 yet): skipping this report.")
else:
    ProfileReport(df, title="FoodRush orders: data profile", minimal=True).to_file("reports/orders_profile.html")
    print("Saved reports/orders_profile.html")

# 2. Sweetviz: compare DELIVERED vs CANCELLED orders side by side
import sweetviz as sv
report = sv.compare_intra(df.drop(columns=["order_ts"]), df["status"] == "DELIVERED", ["Delivered", "Cancelled"])
report.show_html("reports/orders_sweetviz.html", open_browser=False)
print("Saved reports/orders_sweetviz.html")
