# DataNest AI
### Agentic Business Intelligence & Predictive Analytics Platform

DataNest AI is an intelligent business analytics platform designed to
transform raw business data into meaningful insights.

It helps users understand business performance, explore sales trends,
predict future revenue, identify unusual patterns, and interact with
their business data through an AI-powered analyst.

The platform combines data analytics, predictive techniques,
interactive visualizations, and AI-assisted insights in one application.

## Project Objectives

- Simplify business data analysis.
- Convert raw datasets into meaningful business insights.
- Forecast future sales and revenue trends.
- Detect unusual patterns in business data.
- Enable users to ask questions about their datasets.
- Generate downloadable analytical reports.

## What Makes DataNest AI Special?

DataNest AI brings multiple business intelligence capabilities
together in one platform, helping users move from raw data
to informed business decisions.

**Project Type:** Full-Stack Data & AI Application  
**Version:** 1.0  
**Primary Language:** Python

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


## Project Workflow

DataNest AI follows a simple workflow to transform uploaded business data into actionable insights.

### 1. User Authentication
Users register or log in to access their personalized application dashboard.

### 2. Data Upload
Users upload business datasets in CSV or Excel format.

### 3. Data Processing
The application validates, cleans and processes uploaded data using Pandas and NumPy.

### 4. Business Analytics
The platform calculates key performance indicators and presents sales, revenue, profit and product-level analytics through interactive charts.

### 5. Sales Forecasting
Historical sales data is analyzed to estimate future sales and revenue trends.

### 6. Anomaly Detection
The application identifies unusual patterns in business data to help users investigate potential irregularities.

### 7. AI Business Analyst
Users can interact with their business data and obtain analytical answers through the AI Business Analyst interface.

### 8. Document AI
Users can upload supported PDF, TXT and CSV documents and interact with their content.

### 9. Report Generation
Users can generate and download Excel reports containing business analysis results.

### 10. Data Persistence
SQLite supports persistent storage of application and user-related information.

## Key Benefits

- Faster business data exploration.
- Better understanding of business performance.
- Data-driven decision support.
- Identification of unusual business patterns.
- Convenient analytical report generation.


## Application Screenshots

### Dashboard
![DataNest AI Dashboard](docs/screenshots/dashboard.png)

### Business Analytics
![Analytics](docs/screenshots/analytics.png)

![Product Analytics](docs/screenshots/analytics-products.png)

![Detailed Analytics](docs/screenshots/analytics-details.png)

### Sales Forecasting
![Sales Forecast](docs/screenshots/forecast.png)

### Anomaly Detection
![Anomaly Detection](docs/screenshots/anomalies.png)

### AI Business Analyst
![AI Business Analyst](docs/screenshots/ai-analyst.png)

### Document AI
![Document AI Chat](docs/screenshots/document-ai.png)

![Document AI Answer](docs/screenshots/document-ai-answer.png)

### Reports
![Business Reports](docs/screenshots/reports.png)

### User Profile
![Demo User Profile](docs/screenshots/profile.png)

### Application Settings
![Settings](docs/screenshots/settings.png)


## System Architecture

DataNest AI follows a modular architecture consisting of a frontend interface, backend API, data processing layer, analytics engine, and database.

### Architecture Components

1. **Frontend – Streamlit**
   - Provides the interactive user interface.
   - Displays dashboards, charts, analytics and reports.
   - Allows users to upload datasets and interact with AI features.

2. **Backend – FastAPI**
   - Handles application API requests.
   - Processes uploaded files.
   - Connects frontend requests with analytics and application services.

3. **Data Processing – Pandas & NumPy**
   - Cleans and processes uploaded datasets.
   - Performs calculations and data transformations.
   - Prepares data for business analysis.

4. **Analytics & Predictive Engine**
   - Calculates business KPIs.
   - Analyzes sales and product performance.
   - Performs sales forecasting and anomaly detection.

5. **AI & Document Processing**
   - Supports AI-powered business data interaction.
   - Processes PDF, TXT and CSV documents.
   - Helps users obtain information from uploaded documents.

6. **Database – SQLite**
   - Stores application-related information.
   - Supports user authentication and persistent application data.


### Architecture Flow

```text
                 User
                   |
          Streamlit Frontend
                   |
            FastAPI Backend
                   |
          Application Services
                   |
          +--------+--------+
          |                 |
    Data Analytics      SQLite
          |
    Business Insights
          |
   Charts, Forecasts
      and Reports
```

## Technology Stack
- Python
- Streamlit
- FastAPI
- Pandas and NumPy
- Plotly
- SQLite
- pypdf
- openpyxl


## Installation & Setup

Follow these steps to install and run DataNest AI locally.

### 1. Clone the Repository

```bash
git clone https://github.com/ranjitha-v-naik/DataNest-AI.git
cd DataNest-AI
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure Environment Variables

Copy `.env.example` to `.env` and configure the required environment variables.

Set a strong, randomly generated `DATANEST_SECRET_KEY`.

Never share or commit your `.env` file.

### 6. Start the Backend Server

Open the first terminal and run:

```bash
uvicorn backend.main:app --reload --port 8000
```

Backend API:
`http://127.0.0.1:8000`

### 7. Start the Frontend Application

Open a second terminal, activate the virtual environment, and run:

```bash
streamlit run frontend/app.py
```

Frontend application:
`http://localhost:8501`

### 8. Access DataNest AI

Open the frontend URL in your browser and log in to access the application.

## Upload Limits
Document AI supports files up to 20 MB per file. Dataset uploads have a separately configured limit.

## Run Tests

Run the automated test suite using:

```bash
python -m unittest discover -s tests -v
```

## Security

Never commit `.env`, real credentials, private databases, or uploaded user documents.

## Project Status
DataNest AI 1.0: 68 automated tests reported passing during development. Core workflows have been tested locally.

## Author
Developed as a BCA portfolio project.
