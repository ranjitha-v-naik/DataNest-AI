# DataNest AI

Agentic Business Intelligence & Predictive Analytics Platform.

## Overview
DataNest AI helps users analyze business data, forecast sales, detect anomalies, and ask questions about uploaded datasets and documents.

## Features
- Business dashboard and KPIs
- CSV and Excel uploads
- Interactive sales analytics
- Sales forecasting
- Anomaly detection
- AI Business Analyst
- Document AI Chat (PDF, TXT, CSV)
- Excel report generation
- User authentication
- SQLite persistence
- Light and dark themes

## Technology Stack
- Python
- Streamlit
- FastAPI
- Pandas and NumPy
- Plotly
- SQLite
- pypdf
- openpyxl

## Installation

Clone the repository:

    git clone https://github.com/YOUR_USERNAME/DataNest-AI.git
    cd DataNest-AI

Create a virtual environment:

    python -m venv venv

Activate on Windows:

    .\venv\Scripts\Activate.ps1

Install dependencies:

    pip install -r requirements.txt

Copy `.env.example` to `.env` and configure a strong random `DATANEST_SECRET_KEY`.

## Run the Backend

    uvicorn backend.main:app --reload --port 8000

## Run the Frontend

Open another terminal:

    streamlit run frontend/app.py

## Upload Limits
Document AI supports files up to 20 MB per file. Dataset uploads have a separately configured limit.

## Run Tests

    python -m unittest discover -s tests -v

## Security
Never commit `.env`, real credentials, private databases, or uploaded user documents.

## Project Status
DataNest AI 1.0: 68 automated tests reported passing during development. Core workflows have been tested locally.

## Author
Developed as a BCA portfolio project.
