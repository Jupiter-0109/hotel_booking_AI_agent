import os
import google.generativeai as genai
from google.generativeai.types import FunctionDeclaration, Tool
from dotenv import load_dotenv
from hotel_api import search_hotels, create_booking_amadeus
from db import log_search

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if GOOGLE_API_KEY:
    genai.configure(api_key=GOOGLE_API_KEY)

# Define Tools
search_hotels_tool = FunctionDeclaration(
    name="search_hotels",
    description="Finds hotels in a specific city. Returns a list of hotels with prices and IDs.",
    parameters={
        "type": "object",
        "properties": {
            "city_code": {
                "type": "string",
                "description": "The 3-letter IATA city code (e.g., LON, PAR, NYC, DEL)."
            }
        },
        "required": ["city_code"]
    }
)

create_booking_tool = FunctionDeclaration(
    name="create_booking",
    description="Creates a hotel booking given an offer ID and guest details.",
    parameters={
        "type": "object",
        "properties": {
            "offer_id": {
                "type": "string",
                "description": "The unique offer ID returned from the search_hotels tool."
            },
            "first_name": {
                "type": "string",
                "description": "First name of the guest."
            },
            "last_name": {
                "type": "string",
                "description": "Last name of the guest."
            }
        },
        "required": ["offer_id", "first_name", "last_name"]
    }
)

tools = [search_hotels_tool, create_booking_tool]

# Initialize Model
model = genai.GenerativeModel(
    model_name='gemini-2.5-flash', # Using Gemini 2.5 Flash as requested
    tools=tools,
    system_instruction="""You are a helpful Hotel Booking Agent.
    Your capabilities:
    1. Search for hotels using the 'search_hotels' tool. You NEED a city code (IATA). If the user provides a city name like 'London', convert it to 'LON' yourself or ask if unsure.
    2. Book a hotel using 'create_booking'. You need the 'offer_id' from the search results.
    
    Constraint:
    - You MUST use the tools to get information. Do NOT hallucinate hotel prices or availability.
    - If a tool returns an error, explain it to the user.
    - When showing hotels, present them nicely with Price and ID.
    - When asking for booking details, ask for First Name and Last Name.
    """
)

chat_session = None

def get_chat_session(history=[]):
    """
    Recreates a chat session with history.
    """
    global chat_session
    # Note: Gemini python SDK chat history format is specific. 
    # For stateless API usage, we might just pass history every time.
    # For now, let's just return a fresh chat object or use start_chat.
    # To properly handle history in Streamlit, we usually rebuild it.
    
    return model.start_chat(history=history, enable_automatic_function_calling=True)

async def process_user_message(user_message: str, history=[]):
    """
    Process a message from the user, run tools if needed, and return the response.
    """
    try:
        # We need to construct the history in the format Gemini expects if using start_chat
        formatted_history = []
        for msg in history:
            role = "user" if msg["role"] == "user" else "model"
            formatted_history.append({"role": role, "parts": [msg["content"]]})

        # Wrapper function for booking to ensure valid name and docstring for Gemini
        def create_booking(offer_id: str, first_name: str, last_name: str):
            """
            Creates a hotel booking.
            Args:
                offer_id: The unique offer ID returned from search_hotels.
                first_name: The guest's first name.
                last_name: The guest's last name.
            """
            guest_list = [{"name": {"firstName": first_name, "lastName": last_name}}]
            result = create_booking_amadeus(offer_id, guest_list)
            
            # Save to database if successful
            if result and "error" not in result:
                try:
                    # Use synchronous pymongo for the tool callback
                    import pymongo
                    import os
                    import datetime
                    
                    client = pymongo.MongoClient(os.getenv("MONGO_URI"))
                    db_sync = client.hotel_agent_db
                    
                    # Ensure timestamp (as string for JSON serialization)
                    result["timestamp"] = datetime.datetime.utcnow().isoformat()
                    
                    # Capture basic details if missing (e.g. from offer_id)
                    # Note: Amadeus booking response usually has 'data' with booking details.
                    # We just save whatever we got.
                    db_sync.test_bookings.insert_one(result)
                    
                    # Fix for "Unable to coerce value: ObjectId"
                    # insert_one adds '_id' (ObjectId) in-place, which is not JSON serializable by Gemini
                    if "_id" in result:
                        result["_id"] = str(result["_id"])
                        
                    client.close()
                    print("Booking saved to DB successfully.")
                except Exception as e:
                    print(f"DB Save Error: {e}") 
                
            return result

        # List of models to try in order (Deep Fallback Strategy)
        models_to_try = [
            'gemini-2.5-flash',
            'gemini-2.0-flash',
            'gemini-3-flash',
            'gemini-2.0-flash-lite-preview-02-05',
            'gemini-flash-latest',
            'gemini-flash-lite-latest',
            'gemini-pro-latest'
        ]

        last_error = None
        for model_name in models_to_try:
            try:
                # print(f"Trying model: {model_name}")
                current_model = genai.GenerativeModel(
                    model_name=model_name,
                    tools=[search_hotels, create_booking],
                    system_instruction="""You are a helpful Hotel Booking Agent.
                    Your capabilities:
                    1. Search for hotels using the 'search_hotels' tool. You NEED a city code (IATA). If the user provides a city name like 'London', convert it to 'LON' yourself or ask if unsure.
                    2. Book a hotel using 'create_booking'. You need the 'offer_id' from the search results.
                    
                    Constraint:
                    - You MUST use the tools to get information. Do NOT hallucinate hotel prices or availability.
                    - If a tool returns an error, explain it to the user.
                    - When showing hotels, present them nicely with Price and ID.
                    - When asking for booking details, ask for First Name and Last Name.
                    """
                )
                
                chat = current_model.start_chat(history=formatted_history, enable_automatic_function_calling=True)
                response = chat.send_message(user_message)
                
                # If successful, log and return
                await log_search(user_message, response.text)
                return response.text

            except Exception as e:
                last_error = e
                error_str = str(e)
                # If it's a quota error or 404 (not found), continue to next model
                if "429" in error_str or "Quota exceeded" in error_str or "404" in error_str or "not found" in error_str:
                    print(f"Model {model_name} failed with quota/availability error. Trying next...")
                    continue
                else:
                    # If it's another type of error (e.g. invalid argument), raise it
                    return f"Error processing message: {error_str}"
        
        # If all models failed
        return f"All models failed. Last error: {str(last_error)}"

    except Exception as e:
        return f"Critical error in agent: {str(e)}"
