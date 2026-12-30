# DataNest AI - Deployment Guide

## Requirements
- Python
- Git
- Dependencies listed in requirements.txt

## Local Setup

1. Clone the repository.
2. Create a virtual environment:

   python -m venv venv

3. Activate it on Windows:

   .\venv\Scripts\Activate.ps1

4. Install dependencies:

   pip install -r requirements.txt

5. Copy .env.example to .env.
6. Set a strong, unique DATANEST_SECRET_KEY in .env.

## Start Backend

   uvicorn backend.main:app --host 127.0.0.1 --port 8000

## Start Frontend

Open another terminal:

   streamlit run frontend/app.py

## Database
The application uses SQLite for local persistence. The database and uploaded documents should not be committed to Git.

## Security
- Keep environment secrets private.
- Use HTTPS in production.
- Use secure secret management.
- Restrict access to uploaded files.
- Configure database backups.
- Review authentication and file upload protections before deployment.

## Upload Limits
Document AI has a 20 MB per-file upload limit. Dataset uploads use a separate configuration.

## Automated Tests

   python -m unittest discover -s tests -v

## Production
This guide covers local setup. A public production deployment requires additional hosting, HTTPS, persistent storage, and security configuration.
