"""Reads settings from the .env file so that passwords never appear in the code."""
import os
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DB_URL")
S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://localhost:9000")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "student")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "student123")
S3_BUCKET = os.getenv("S3_BUCKET", "foodrush-lake")

if not DB_URL:
    raise SystemExit("DB_URL is missing. Copy .env.example to .env and fill in your PostgreSQL password.")
