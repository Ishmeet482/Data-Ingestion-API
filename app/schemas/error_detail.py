from pydantic import BaseModel
from typing import Optional


class ErrorDetail(BaseModel):
    row: int
    column: str
    value: Optional[str] = None
    reason: str
