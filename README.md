# Hotel Booking Agent

Full-stack automated Hotel Booking Agent using Python, FastAPI, Streamlit, and Gemini 2.5 Flash.

## Setup

1.  **Create Virtual Environment:**
    ```bash
    python -m venv venv
    ```

2.  **Activate Virtual Environment:**
    - Windows: `.\venv\Scripts\activate`
    - Mac/Linux: `source venv/bin/activate`

3.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Environment Variables:**
    - Open `.env` and fill in your API keys for Google Gemini, Amadeus, and MongoDB.

5.  **Run the Backend:**
    ```bash
    uvicorn backend:app --reload
    ```

6.  **Run the Frontend:**
    ```bash
    streamlit run main.py
    ```
