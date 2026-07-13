"""
Test the risk API to see if price_data_source is being returned.
"""

import urllib.request
import json

url = "http://127.0.0.1:8000/api/risk?county=Nairobi&crop=Tea"
with urllib.request.urlopen(url) as response:
    data = json.loads(response.read().decode())
    print(f"Status: {response.status}")
    print(f"Response: {data}")
    print(f"\nprice_data_source: {data.get('price_data_source', 'NOT FOUND')}")