"""Exercise 4: a local data lake on S3-compatible object storage.

Start the storage server first, in a SEPARATE terminal (keep it open):
    moto_server -p 9000
(If your lab has MinIO instead, set S3_ENDPOINT/keys in .env; this code works unchanged.)

Then run:  python s3_lake.py
"""
import io
from pathlib import Path

import boto3
import pandas as pd
from sqlalchemy import create_engine

import config

s3 = boto3.client("s3", endpoint_url=config.S3_ENDPOINT, region_name="us-east-1",
                  aws_access_key_id=config.S3_ACCESS_KEY, aws_secret_access_key=config.S3_SECRET_KEY)
B = config.S3_BUCKET

# 1. create the bucket (a top-level container, like a drive)
existing = [b["Name"] for b in s3.list_buckets().get("Buckets", [])]
if B not in existing:
    s3.create_bucket(Bucket=B)
print("bucket:", B)

# 2. BRONZE: upload every raw API file exactly as it is
raw = Path("data/raw")
n = 0
for f in sorted(raw.rglob("*.json")):
    key = "bronze/" + f.relative_to(raw).as_posix()        # e.g. bronze/dummyjson/date=2026-12-23/products_page_01.json
    s3.upload_file(str(f), B, key)
    n += 1
print(f"bronze: uploaded {n} raw JSON files")

# 3. SILVER: delivered orders from PostgreSQL as Parquet, partitioned by order date
engine = create_engine(config.DB_URL)
orders = pd.read_sql("SELECT order_id, customer_id, restaurant_id, rider_id, order_ts, payment_mode, "
                     "delivery_minutes, customer_rating, order_amount, items FROM order_totals "
                     "WHERE status = 'DELIVERED'", engine)
orders["order_date"] = orders["order_ts"].dt.date.astype(str)
for day, part in orders.groupby("order_date"):
    buf = io.BytesIO()
    part.drop(columns="order_date").to_parquet(buf, index=False)
    s3.put_object(Bucket=B, Key=f"silver/orders/order_date={day}/part-0000.parquet", Body=buf.getvalue())
print(f"silver: wrote {orders['order_date'].nunique()} daily Parquet partitions ({len(orders)} orders)")

# 4. list what is in the lake
print("\nObjects in the lake (first 12):")
listing = s3.list_objects_v2(Bucket=B)
for obj in listing.get("Contents", [])[:12]:
    print(f"   {obj['Size']:>8} bytes  {obj['Key']}")
print("   ... total objects:", listing.get("KeyCount"))

# 5. read ONE partition back (partition pruning by hand: we only fetch the folder we need)
day = "2026-12-20"
body = s3.get_object(Bucket=B, Key=f"silver/orders/order_date={day}/part-0000.parquet")["Body"].read()
back = pd.read_parquet(io.BytesIO(body))
print(f"\nRead back {day}: {len(back)} orders, revenue Rs {back['order_amount'].sum():,.2f}")
