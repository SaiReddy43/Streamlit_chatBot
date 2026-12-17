import os
import requests
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")

api_key = os.getenv("ALPHA_VANTAGE_API_KEY")

print("API Key Loaded:", bool(api_key))

if not api_key:
    raise ValueError("API key is missing")

response = requests.get(
    "https://www.alphavantage.co/query",
    params={
        "function": "GLOBAL_QUOTE",
        "symbol": "TSLA",
        "apikey": api_key
    },
    timeout=15
)

print("Status Code:", response.status_code)
print("API Response:", response.json())