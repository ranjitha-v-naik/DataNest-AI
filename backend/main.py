
from fastapi import (
    FastAPI, HTTPException, UploadFile, File, Form,
    Depends, status
)
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from pathlib import Path
import shutil
import uuid
import traceback
import sqlite3
import re

from backend.database import (
    record_login_attempt,
    is_login_rate_limited,
    initialize_database,
    create_user,
    authenticate_user,
    get_connection,
    update_profile,
    get_user_theme,
    update_user_theme
)
from backend.auth import (
    create_access_token,
    verify_access_token
)

from backend.services.analytics import analyze_sales
from backend.services.forecasting import forecast_sales
from backend.services.anomaly import detect_anomalies
from backend.services.ai_analyst import analyze_question
from backend.services.report import create_sales_report
from backend.services.powerbi import create_powerbi_exports
from backend.services.rag.document_loader import process_document
from backend.services.rag.answer_engine import RAGAnswerEngine


app = FastAPI(
    title="DataNest AI API",
    description="Business Intelligence and Predictive Analytics Platform",
    version="1.0.0"
)

initialize_database()

UPLOAD_DIR = (
    Path(__file__).resolve().parent.parent
    / "data" / "uploads"
)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

security = HTTPBearer(auto_error=False)
USER_UPLOAD_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "user_uploads"
)

USER_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

RAG_UPLOAD_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "rag_documents"
)

RAG_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 20 MB
async def save_validated_upload(file: UploadFile) -> Path:
    original_filename = Path(file.filename or "").name
    extension = Path(original_filename).suffix.lower()

    if extension not in [".csv", ".xlsx"]:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported."
        )

    file_bytes = await file.read(MAX_UPLOAD_SIZE + 1)

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(file_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 20 MB limit."
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    file_path = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"
    file_path.write_bytes(file_bytes)

    return file_path


# ---------------- REQUEST MODELS ----------------

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str
class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)


class ThemeUpdateRequest(BaseModel):
    theme: str


# ---------------- AUTHENTICATION ----------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in to continue."
        )

    user_id = verify_access_token(credentials.credentials)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired login session."
        )

    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT id, full_name, email, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found."
        )

    return dict(user)


# ---------------- RAG DOCUMENT UPLOAD ----------------

@app.post("/rag/documents/upload", status_code=201)
async def upload_rag_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    original_filename = Path(file.filename or "").name
    extension = Path(original_filename).suffix.lower()

    if extension not in {".pdf", ".txt", ".csv"}:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, TXT and CSV files are supported."
        )

    file_bytes = await file.read(MAX_UPLOAD_SIZE + 1)

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded document is empty."
        )

    if len(file_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Document exceeds the 20 MB limit."
        )

    user_directory = RAG_UPLOAD_DIR / str(current_user["id"])
    user_directory.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = user_directory / stored_filename

    try:
        file_path.write_bytes(file_bytes)

        chunks = process_document(file_path)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this document."
            )

        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO rag_documents (
                    user_id,
                    filename,
                    storage_path
                )
                VALUES (?, ?, ?)
                """,
                (
                    current_user["id"],
                    original_filename,
                    str(file_path)
                )
            )

            document_id = cursor.lastrowid

        return {
            "message": "Document uploaded successfully.",
            "document_id": document_id,
            "filename": original_filename,
            "chunks_created": len(chunks)
        }

    except HTTPException:
        if file_path.exists():
            file_path.unlink()
        raise

    except Exception:
        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=400,
            detail="Unable to process the uploaded document."
        )


# ---------------- RAG DOCUMENT LIST ----------------

@app.get("/rag/documents")
def list_rag_documents(
    current_user: dict = Depends(get_current_user)
):
    with get_connection() as connection:
        documents = connection.execute(
            """
            SELECT id, filename, uploaded_at
            FROM rag_documents
            WHERE user_id = ?
            ORDER BY uploaded_at DESC
            """,
            (current_user["id"],)
        ).fetchall()

    return {
        "total_documents": len(documents),
        "documents": [dict(item) for item in documents]
    }


# ---------------- RAG QUESTION ANSWERING ----------------

class RAGQuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    document_id: int


@app.post("/rag/ask")
def ask_rag_question(
    data: RAGQuestionRequest,
    current_user: dict = Depends(get_current_user)
):
    with get_connection() as connection:
        documents = connection.execute(
            """
            SELECT id, filename, storage_path
            FROM rag_documents
            WHERE user_id = ?
            AND id = ?
            ORDER BY uploaded_at DESC
            """,
            (
                current_user["id"],
                data.document_id
            )
        ).fetchall()

    if not documents:
        raise HTTPException(
            status_code=404,
            detail="Please upload a document first."
        )

    all_chunks = []

    for document in documents:
        user_directory = (
            RAG_UPLOAD_DIR / str(current_user["id"])
        ).resolve()

        try:
            file_path = Path(document["storage_path"]).resolve()
            file_path.relative_to(user_directory)
        except (ValueError, OSError):
            continue

        if not file_path.is_file():
            continue

        try:
           chunks = process_document(file_path)

           for chunk in chunks:
               chunk["source"] = document["filename"]

           all_chunks.extend(chunks)

        except Exception:
            continue

    if not all_chunks:
        raise HTTPException(
            status_code=400,
            detail="No readable document content is available."
        )

    try:
        engine = RAGAnswerEngine()
        engine.index_documents(all_chunks)

        result = engine.answer_question(data.question)

        return result

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail="Unable to process this document question. Please try again."
        )



@app.post("/auth/register", status_code=201)
def register_user(data: RegisterRequest):

    full_name = data.full_name.strip()
    email = data.email.strip().lower()

    if len(full_name) < 2:
        raise HTTPException(400, "Please enter a valid name.")

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(400, "Please enter a valid email address.")

    try:
        user_id = create_user(
            full_name,
            email,
            data.password
        )

        return {
            "message": "Registration successful.",
            "user_id": user_id
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )



@app.post("/auth/login")
def login_user(data: LoginRequest):

    email = data.email.strip().lower()

    if is_login_rate_limited(email):
        raise HTTPException(
            status_code=429,
            detail="Too many failed login attempts. Try again after 15 minutes."
        )

    user = authenticate_user(email, data.password)

    if user is None:
        record_login_attempt(email, False)
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    record_login_attempt(email, True)

    token = create_access_token(user["id"])

    return {
        "message": "Login successful.",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
    }



@app.get("/auth/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return current_user
# ---------------- PROFILE API ----------------

@app.get("/profile")
def get_profile(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["id"],
        "full_name": current_user["full_name"],
        "email": current_user["email"]
    }


@app.put("/profile")
def save_profile(
    data: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    full_name = data.full_name.strip()
    email = data.email.strip().lower()

    if len(full_name) < 2:
        raise HTTPException(400, "Please enter a valid name.")

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(400, "Invalid email address.")

    try:
        update_profile(
            current_user["id"],
            full_name,
            email
        )

        return {
            "message": "Profile updated successfully.",
            "full_name": full_name,
            "email": email
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            409,
            "This email address is already registered."
        )


# ---------------- SETTINGS API ----------------

@app.get("/settings")
def get_settings(current_user: dict = Depends(get_current_user)):
    return {
        "theme": get_user_theme(current_user["id"])
    }


@app.put("/settings")
def save_settings(
    data: ThemeUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    if data.theme not in ["Light", "Dark"]:
        raise HTTPException(400, "Invalid theme.")

    update_user_theme(
        current_user["id"],
        data.theme
    )

    return {
        "message": "Settings saved successfully.",
        "theme": data.theme
    }


# ---------------- GENERAL ----------------

def log_error():
    traceback.print_exc()


@app.get("/")
def root():
    return {"message": "DataNest AI API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


# ---------------- ANALYTICS ----------------

@app.get("/analyze-sample")
def analyze_sample(current_user: dict = Depends(get_current_user)):
    try:
        file_path = (
            Path(__file__).resolve().parent.parent
            / "data" / "sample_sales.csv"
        )
        return analyze_sales(file_path)

    except Exception as e:
        log_error()
        raise HTTPException(status_code=400, detail="Unable to process the request. Please check your input and try again.")



@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    original_filename = Path(file.filename or "dataset").name
    extension = Path(original_filename).suffix.lower()

    if extension not in [".csv", ".xlsx"]:
        raise HTTPException(
            400,
            "Only CSV and XLSX files are supported."
        )

    # Read and validate upload size
    try:
        file_bytes = await file.read(MAX_UPLOAD_SIZE + 1)

        if not file_bytes:
            raise HTTPException(400, "Uploaded file is empty.")

        if len(file_bytes) > MAX_UPLOAD_SIZE:
            raise HTTPException(
                413,
                "File size exceeds the 20 MB limit."
            )

        # Create a user-specific storage directory
        user_id = current_user["id"]
        user_directory = USER_UPLOAD_DIR / str(user_id)
        user_directory.mkdir(parents=True, exist_ok=True)

        # Generate a safe unique storage filename
        safe_name = re.sub(
            r"[^A-Za-z0-9._-]",
            "_",
            original_filename
        )

        storage_name = f"{uuid.uuid4().hex}_{safe_name}"
        file_path = user_directory / storage_name

        # Save permanently
        with file_path.open("wb") as buffer:
            buffer.write(file_bytes)

        try:
            # Analyze the saved dataset
            result = analyze_sales(file_path)

            # Record dataset ownership in SQLite
            with get_connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO datasets (
                        user_id,
                        filename,
                        storage_path
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        user_id,
                        original_filename,
                        str(file_path)
                    )
                )

                dataset_id = cursor.lastrowid

            # Preserve existing analytics response
            if isinstance(result, dict):
                result["dataset_id"] = dataset_id
                result["filename"] = original_filename

            return result

        except Exception:
            # Remove the saved file if analysis or database
            # registration fails
            if file_path.exists():
                file_path.unlink()
            raise

    except HTTPException:
        raise

    except Exception as e:
        log_error()
        raise HTTPException(
            status_code=400,
            detail="Unable to process the request. Please check your input and try again."
        )

    finally:
        await file.close()
# ---------------- DATASET HISTORY ----------------

# ---------------- DATASET RELOAD ----------------

@app.get("/datasets/{dataset_id}/load")
def load_saved_dataset(
    dataset_id: int,
    current_user: dict = Depends(get_current_user)
):
    with get_connection() as connection:
        dataset = connection.execute(
            """
            SELECT id, filename, storage_path
            FROM datasets
            WHERE id = ? AND user_id = ?
            """,
            (dataset_id, current_user["id"])
        ).fetchone()

    if dataset is None:
        raise HTTPException(404, "Dataset not found.")

    file_path = Path(dataset["storage_path"]).resolve()
    user_directory = (
        USER_UPLOAD_DIR / str(current_user["id"])
    ).resolve()

    if not file_path.is_relative_to(user_directory):
        raise HTTPException(403, "Invalid dataset location.")

    if not file_path.is_file():
        raise HTTPException(404, "Dataset file is missing.")

    try:
        result = analyze_sales(file_path)

        if isinstance(result, dict):
            result["dataset_id"] = dataset_id
            result["filename"] = dataset["filename"]

        return result

    except Exception as e:
        log_error()
        raise HTTPException(400, detail="Unable to process the request. Please check your input and try again.")
@app.get("/datasets")
def get_dataset_history(
    current_user: dict = Depends(get_current_user)
):
    with get_connection() as connection:
        datasets = connection.execute(
            """
            SELECT id, filename, uploaded_at
            FROM datasets
            WHERE user_id = ?
            ORDER BY uploaded_at DESC
            """,
            (current_user["id"],)
        ).fetchall()

    return {
        "datasets": [dict(item) for item in datasets]
    }
@app.post("/forecast")
async def create_forecast(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    file_path = None

    try:
        file_path = await save_validated_upload(file)

        return forecast_sales(file_path, days=7)

    except HTTPException:
        raise

    except Exception as e:
        log_error()
        raise HTTPException(status_code=400, detail="Unable to process the request. Please check your input and try again.")

    finally:
        await file.close()

        if file_path and file_path.exists():
            file_path.unlink()


@app.post("/anomalies")
async def analyze_anomalies(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    file_path = None

    try:
        file_path = await save_validated_upload(file)

        return detect_anomalies(file_path)

    except HTTPException:
        raise

    except Exception as e:
        log_error()
        raise HTTPException(status_code=400, detail="Unable to process the request. Please check your input and try again.")

    finally:
        await file.close()

        if file_path and file_path.exists():
            file_path.unlink()


@app.post("/ask")
async def ask_business_analyst(
    file: UploadFile = File(...),
    question: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    file_path = None

    try:
        if not question.strip():
            raise HTTPException(
                status_code=400,
                detail="Please enter a business question."
            )

        file_path = await save_validated_upload(file)

        result = analyze_question(file_path, question)

        return {
            "question": question,
            "analysis": result
        }

    except HTTPException:
        raise

    except Exception as e:
        log_error()
        raise HTTPException(status_code=400, detail="Unable to process the request. Please check your input and try again.")

    finally:
        await file.close()

        if file_path and file_path.exists():
            file_path.unlink()


@app.post("/report")
async def download_report(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    file_path = None

    try:
        file_path = await save_validated_upload(file)

        report_file = create_sales_report(file_path)

        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO report_history (user_id, report_name)
                VALUES (?, ?)
                """,
                (
                    current_user["id"],
                    "DataNest_AI_Business_Report.xlsx"
                )
            )

        return StreamingResponse(
            report_file,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition":
                'attachment; filename="DataNest_AI_Business_Report.xlsx"'
            }
        )

    except HTTPException:
        raise

    except Exception as e:
        log_error()
        raise HTTPException(status_code=400, detail="Unable to process the request. Please check your input and try again.")

    finally:
        await file.close()

        if file_path and file_path.exists():
            file_path.unlink()


@app.post("/powerbi/export")
async def export_powerbi_data(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    file_path = None

    try:
        file_path = await save_validated_upload(file)

        export_file = create_powerbi_exports(file_path)

        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO report_history (user_id, report_name)
                VALUES (?, ?)
                """,
                (
                    current_user["id"],
                    "DataNest_AI_PowerBI_Export.xlsx"
                )
            )

        return StreamingResponse(
            export_file,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition":
                'attachment; filename="DataNest_AI_PowerBI_Export.xlsx"'
            }
        )

    except HTTPException:
        raise

    except Exception:
        log_error()
        raise HTTPException(
            status_code=400,
            detail="Unable to generate Power BI export."
        )

    finally:
        if file_path and file_path.exists():
            file_path.unlink()



@app.get("/reports/history")
def get_report_history(
    current_user: dict = Depends(get_current_user)
):
    with get_connection() as connection:
        reports = connection.execute(
            """
            SELECT id, report_name, created_at
            FROM report_history
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (current_user["id"],)
        ).fetchall()

    return {
        "reports": [dict(item) for item in reports]
    }
