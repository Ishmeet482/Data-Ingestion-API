from typing import Dict, List, Tuple, Any

from app.schemas import ErrorDetail
from app.validators.common import (
    normalize_lookup_value,
    validate_required,
    validate_string_length,
    validate_latitude,
    validate_longitude,
    validate_boolean,
)


class StoreValidator:
    """Validator for store master data."""

    REQUIRED_FIELDS = ["store_id", "name", "title"]
    FIELD_LENGTHS = {
        "store_id": 255,
        "store_external_id": 255,
        "name": 255,
        "title": 255,
    }

    @classmethod
    def validate_row(cls, row: Dict[str, Any], row_num: int) -> Tuple[Dict[str, Any], List[ErrorDetail]]:
        """Validate a single store row and return cleaned data with errors."""
        errors = []
        cleaned = {}

        for field in cls.REQUIRED_FIELDS:
            error = validate_required(row.get(field), field)
            if error:
                errors.append(ErrorDetail(row=row_num, column=field, value=str(row.get(field, "")), reason=error))

        for field, max_len in cls.FIELD_LENGTHS.items():
            value = row.get(field, "")
            error = validate_string_length(value, field, max_len)
            if error:
                errors.append(ErrorDetail(row=row_num, column=field, value=str(value)[:50], reason=error))

        cleaned["store_id"] = str(row.get("store_id", "")).strip()
        cleaned["store_external_id"] = str(row.get("store_external_id", "")).strip() if row.get("store_external_id") else ""
        cleaned["name"] = str(row.get("name", "")).strip()
        cleaned["title"] = str(row.get("title", "")).strip()

        cleaned["store_brand"] = normalize_lookup_value(str(row.get("store_brand", ""))) if row.get("store_brand") else None
        cleaned["store_type"] = normalize_lookup_value(str(row.get("store_type", ""))) if row.get("store_type") else None
        cleaned["city"] = normalize_lookup_value(str(row.get("city", ""))) if row.get("city") else None
        cleaned["state"] = normalize_lookup_value(str(row.get("state", ""))) if row.get("state") else None
        cleaned["country"] = normalize_lookup_value(str(row.get("country", ""))) if row.get("country") else None
        cleaned["region"] = normalize_lookup_value(str(row.get("region", ""))) if row.get("region") else None

        lat, error = validate_latitude(row.get("latitude"))
        if error:
            errors.append(ErrorDetail(row=row_num, column="latitude", value=str(row.get("latitude", "")), reason=error))
        cleaned["latitude"] = lat if lat is not None else 0.0

        lon, error = validate_longitude(row.get("longitude"))
        if error:
            errors.append(ErrorDetail(row=row_num, column="longitude", value=str(row.get("longitude", "")), reason=error))
        cleaned["longitude"] = lon if lon is not None else 0.0

        is_active, error = validate_boolean(row.get("is_active"), "is_active")
        if error:
            errors.append(ErrorDetail(row=row_num, column="is_active", value=str(row.get("is_active", "")), reason=error))
        cleaned["is_active"] = is_active if is_active is not None else True

        return cleaned, errors
