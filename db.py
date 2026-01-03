import os
import motor.motor_asyncio
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

client = None
db = None

def get_db():
    global client, db
    if client is None:
        if not MONGO_URI:
            # Handle case where URI is missing (e.g. initial run)
            print("Warning: MONGO_URI not found in .env. Database features will fail.")
            return None
        client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URI)
        db = client.hotel_agent_db
    return db

async def log_search(query: str, response: str):
    database = get_db()
    if database is not None:
        await database.search_logs.insert_one({
            "query": query,
            "response": response,
            "timestamp": datetime.datetime.utcnow()
        })

async def save_booking(booking_data: dict):
    database = get_db()
    if database is not None:
        await database.test_bookings.insert_one(booking_data)

async def get_all_bookings():
    database = get_db()
    if database is not None:
        cursor = database.test_bookings.find({})
        items = await cursor.to_list(length=100)
        return items
    return []

# Need datetime for logging
import datetime
