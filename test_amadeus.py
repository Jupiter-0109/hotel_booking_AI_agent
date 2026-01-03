from hotel_api import search_hotels
import json

print("Testing Amadeus API with city LON...")
try:
    results = search_hotels("LON")
    print(json.dumps(results, indent=2))
except Exception as e:
    print(f"CRITICAL ERROR: {e}")
