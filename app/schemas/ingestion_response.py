from pydantic import BaseModel
from typing import List, Optional

from app.schemas.error_detail import ErrorDetail


class IngestionResponse(BaseModel):
    status: str
    total_rows: int
    successful: int
    failed: int
    errors: List[ErrorDetail]
    processing_time_seconds: float
    warning: Optional[str] = None
