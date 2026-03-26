from datetime import datetime
from tempfile import SpooledTemporaryFile
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, init_db
from app.services import (
    StoreIngestionService,
    UserIngestionService,
    MappingIngestionService
)
from app.schemas import IngestionResponse, HealthResponse

# Files larger than 1MB spool to disk instead of memory
SPOOL_MAX_SIZE = 1 * 1024 * 1024

app = FastAPI(
    title="Data Ingestion API",
    description="Backend service for ingesting retail platform CSV data (stores, users, mappings)",
    version="1.0.0"
)

@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", timestamp=datetime.utcnow())


@app.post("/upload/stores", response_model=IngestionResponse)
async def upload_stores(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload and ingest store master data from CSV.
    
    Expected CSV columns:
    - store_id (required, unique)
    - store_external_id
    - name (required)
    - title (required)
    - store_brand
    - store_type
    - city
    - state
    - country
    - region
    - latitude
    - longitude
    - is_active
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    # Stream file in chunks - spools to disk if > 1MB (saves memory)
    with SpooledTemporaryFile(max_size=SPOOL_MAX_SIZE, mode='w+b') as tmp:
        while chunk := await file.read(64 * 1024):  # Read 64KB chunks
            tmp.write(chunk)
        tmp.seek(0)
        
        service = StoreIngestionService(db)
        result = await service.ingest(tmp)
    
    return result


@app.post("/upload/users", response_model=IngestionResponse)
async def upload_users(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload and ingest user master data from CSV.
    
    Expected CSV columns:
    - username (required, unique)
    - first_name
    - last_name
    - email (required, valid format)
    - user_type (1, 2, 3, or 7)
    - phone_number
    - supervisor_username
    - is_active
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    content = await file.read()
    service = UserIngestionService(db)
    result = await service.ingest(content)
    
    return result


@app.post("/upload/mappings", response_model=IngestionResponse)
async def upload_mappings(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload and ingest store-user mapping (PJP) data from CSV.
    
    Expected CSV columns:
    - username (required, must exist in users table)
    - store_id (required, must exist in stores table)
    - date (YYYY-MM-DD format)
    - is_active
    
    Note: Upload stores and users first before uploading mappings.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV")
    
    content = await file.read()
    service = MappingIngestionService(db)
    result = await service.ingest(content)
    
    return result