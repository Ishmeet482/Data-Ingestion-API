from typing import Dict, List, Tuple, Any

from app.schemas import ErrorDetail
from app.validators.common import (
    validate_required,
    validate_string_length,
    validate_email,
    validate_phone,
    validate_user_type,
    validate_boolean,
)


class UserValidator:
    """Validator for user master data."""

    REQUIRED_FIELDS = ["username", "email"]
    FIELD_LENGTHS = {
        "username": 150,
        "first_name": 150,
        "last_name": 150,
        "email": 254,
        "phone_number": 32,
    }

    @classmethod
    def validate_row(cls, row: Dict[str, Any], row_num: int) -> Tuple[Dict[str, Any], List[ErrorDetail]]:
        """Validate a single user row and return cleaned data with errors."""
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

        email_error = validate_email(row.get("email"))
        if email_error:
            errors.append(ErrorDetail(row=row_num, column="email", value=str(row.get("email", "")), reason=email_error))

        phone_error = validate_phone(row.get("phone_number"))
        if phone_error:
            errors.append(ErrorDetail(row=row_num, column="phone_number", value=str(row.get("phone_number", "")), reason=phone_error))

        user_type, error = validate_user_type(row.get("user_type"))
        if error:
            errors.append(ErrorDetail(row=row_num, column="user_type", value=str(row.get("user_type", "")), reason=error))
        cleaned["user_type"] = user_type if user_type is not None else 1

        cleaned["username"] = str(row.get("username", "")).strip()
        cleaned["first_name"] = str(row.get("first_name", "")).strip() if row.get("first_name") else ""
        cleaned["last_name"] = str(row.get("last_name", "")).strip() if row.get("last_name") else ""
        cleaned["email"] = str(row.get("email", "")).strip().lower()
        cleaned["phone_number"] = str(row.get("phone_number", "")).strip() if row.get("phone_number") else ""
        cleaned["supervisor_username"] = str(row.get("supervisor_username", "")).strip() if row.get("supervisor_username") else None

        is_active, error = validate_boolean(row.get("is_active"), "is_active")
        if error:
            errors.append(ErrorDetail(row=row_num, column="is_active", value=str(row.get("is_active", "")), reason=error))
        cleaned["is_active"] = is_active if is_active is not None else True

        return cleaned, errors
