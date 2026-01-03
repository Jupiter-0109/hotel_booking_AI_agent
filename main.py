import streamlit as st
import requests
import json

# Set page configuration
st.set_page_config(
    page_title="Hotel Booking Agent",
    page_icon="🏨",
    layout="wide"
)

# Backend URL
API_URL = "http://127.0.0.1:8000"

# Custom CSS
st.markdown("""
    <style>
    .stChatFloatingInputContainer {
        bottom: 20px;
    }
    .booking-card {
        padding: 20px;
        border-radius: 10px;
        background-color: #f0f2f6;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🏨 AI Hotel Booking Agent")

# Sidebar
st.sidebar.header("About")
st.sidebar.info(
    "This agent uses Gemini 2.5 Flash and Amadeus API to find and book hotels."
)

# Tabs
tab1, tab2 = st.tabs(["💬 Chat & Search", "📊 Bookings Dashboard"])

# --- Chat Tab ---
with tab1:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat Input
    if prompt := st.chat_input("Ex: Find a 4-star hotel in London (LON)"):
        # Add user message to state
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Call Backend
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    payload = {
                        "message": prompt,
                        "history": st.session_state.messages[:-1] # Send history excluding current message (backend handles it?)
                        # Actually agent.py expects history of previous turns.
                    }
                    response = requests.post(f"{API_URL}/chat", json=payload)
                    
                    if response.status_code == 200:
                        bot_reply = response.json().get("response")
                        st.markdown(bot_reply)
                        st.session_state.messages.append({"role": "assistant", "content": bot_reply})
                    else:
                        error_msg = f"Error: {response.text}"
                        st.error(error_msg)
                except requests.exceptions.ConnectionError:
                    st.error("Could not connect to backend. Is it running?")

# --- Dashboard Tab ---
with tab2:
    st.header("Confirmed Test Bookings")
    if st.button("Refresh Bookings"):
        try:
            response = requests.get(f"{API_URL}/bookings")
            if response.status_code == 200:
                bookings = response.json()
                if not bookings:
                    st.info("No bookings found yet.")
                else:
                    for booking in bookings:
                        with st.container():
                            st.markdown(f"""
                            <div class="booking-card">
                                <h3>Booking ID: {booking.get('_id')}</h3>
                                <p><strong>Data:</strong> {booking}</p>
                            </div>
                            """, unsafe_allow_html=True)
            else:
                st.error("Failed to fetch bookings.")
        except requests.exceptions.ConnectionError:
             st.error("Could not connect to backend. Is it running?")
