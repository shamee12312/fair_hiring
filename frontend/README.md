# Fair Hiring Network - Streamlit Frontend

A Streamlit-based user interface for the Fair Hiring Network multi-agent system.

## Features

- 🏠 **Home** - Overview of the Fair Hiring Network
- 🧑‍💻 **Developer Portal** - Submit skills, get verified credentials
- 🏢 **Employer Dashboard** - Post jobs, find matches, view bias reports
- 📋 **Audit Log** - Browse events, verify integrity
- 🎮 **Run Demo** - Execute the full demo flow

## Requirements

- Python 3.10+
- Streamlit
- Requests

## Installation

```bash
cd frontend
pip install -r requirements.txt
```

## Running

1. First, make sure the backend API is running:
   ```bash
   cd ../backend
   uvicorn fair_hiring.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. Then start the Streamlit app:
   ```bash
   cd frontend
   streamlit run app.py
   ```

3. Open your browser to http://localhost:8501

## Configuration

By default, the frontend connects to the API at `http://localhost:8000`.

To change this, edit the `API_BASE_URL` variable in `app.py`:

```python
API_BASE_URL = "http://your-api-host:port"
```

## Screenshots

### Home
Overview of the Fair Hiring Network with key features and system stats.

### Developer Portal
Submit your skills in plain English and receive verified credentials.

### Employer Dashboard
Post jobs, search for candidates, and view fairness reports.

### Audit Log
Browse all system events and verify audit log integrity.
