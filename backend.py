from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import agent
import db
import uvicorn

app = FastAPI(title="Hotel Booking Agent API")

class ChatRequest(BaseModel):
    message: str
    history: List[dict] = []

class BookingResponse(BaseModel):
    id: str
    details: dict

@app.on_event("startup")
async def startup_db():
    db.get_db()

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    response_text = await agent.process_user_message(request.message, request.history)
    return {"response": response_text}

@app.get("/bookings")
async def get_bookings():
    bookings = await db.get_all_bookings()
    # Convert ObjectIds to strings for JSON serialization
    for b in bookings:
        b["_id"] = str(b["_id"])
    return bookings

if __name__ == "__main__":
    uvicorn.run("backend:app", host="127.0.0.1", port=8000, reload=True)
