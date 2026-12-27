# Laptop Repair Service Tracker
Streamlit frontend, FastAPI REST API, SQLite database.

Features: add, view, edit, delete, search/filter, status tracking, dashboard. A device is delivered only after payment.

## Run
    python -m venv venv
    venv\Scripts\activate        # Linux/macOS: source venv/bin/activate
    pip install -r requirements.txt
    uvicorn api:app              # terminal 1 (API docs: http://127.0.0.1:8000/docs)
    streamlit run app.py         # terminal 2
    python -m pytest             # tests

See PROMPTS.md and screenshots/.
