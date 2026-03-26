from typing import Dict, List, Tuple, Any

from app.schemas import ErrorDetail
from app.validators.common import (
    validate_required,
    validate_date,
    validate_boolean,
)


class MappingValidator:
    """Validator for store-user mapping (PJP) data."""

    REQUIRED_FIELDS = ["username", "store_id"]

    @classmethod
    def validate_row(cls, row: Dict[str, Any], row_num: int) -> Tuple[Dict[str, Any], List[ErrorDetail]]:
        """Validate a single mapping row and return cleaned data with errors."""
        errors = []
        cleaned = {}

        for field in cls.REQUIRED_FIELDS:
            error = validate_required(row.get(field), field)
            if error:
                errors.append(ErrorDetail(row=row_num, column=field, value=str(row.get(field, "")), reason=error))

        cleaned["username"] = str(row.get("username", "")).strip()
        cleaned["store_id"] = str(row.get("store_id", "")).strip()

        date_val, error = validate_date(row.get("date"), "date")
        if error:
            errors.append(ErrorDetail(row=row_num, column="date", value=str(row.get("date", "")), reason=error))
        cleaned["date"] = date_val

        is_active, error = validate_boolean(row.get("is_active"), "is_active")
        if error:
            errors.append(ErrorDetail(row=row_num, column="is_active", value=str(row.get("is_active", "")), reason=error))
        cleaned["is_active"] = is_active if is_active is not None else True

        return cleaned, errors
