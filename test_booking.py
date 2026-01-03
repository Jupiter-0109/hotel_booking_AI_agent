from hotel_api import search_hotels, create_booking_amadeus
import json

print("1. Searching for hotels in PAR...")
results = search_hotels("PAR")

if not results or isinstance(results, dict) and "error" in results:
    print(f"Search failed: {results}")
    exit()

if not results:
    print("No results found.")
    exit()

first_offer = results[0]
offer_id = first_offer.get("offer_id")

if not offer_id:
    print("CRITICAL: offer_id is still missing from the search results!")
    print(first_offer)
    exit()

print(f"2. Attempting to book Offer ID: {offer_id}")
guests = [{"name": {"firstName": "Test", "lastName": "User"}}]

try:
    booking_result = create_booking_amadeus(offer_id, guests)
    print("Booking Result:")
    print(json.dumps(booking_result, indent=2))
except Exception as e:
    print(f"CRITICAL BOOKING ERROR: {e}")
