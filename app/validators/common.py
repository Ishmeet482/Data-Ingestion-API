import re
from typing import Tuple, Any, Optional

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^[\d\s\-\+\(\)]{7,32}$")


def normalize_lookup_value(value: str) -> str:
    """Normalize lookup values to prevent duplicates from formatting differences."""
    if not value or not isinstance(value, str):
        return ""
    normalized = " ".join(value.strip().split())
    return normalized.title()


def validate_required(value: Any, field_name: str) -> Optional[str]:
    """Check if a required field has a value."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return f"Required field '{field_name}' is missing or empty"
    return None


def validate_string_length(value: str, field_name: str, max_length: int) -> Optional[str]:
    """Validate string length."""
    if value and len(str(value)) > max_length:
        return f"Field '{field_name}' exceeds maximum length of {max_length} characters"
    return None


def validate_email(value: str) -> Optional[str]:
    """Validate email format."""
    if not value:
        return None
    if not EMAIL_REGEX.match(str(value).strip()):
        return "Invalid email format"
    return None


def validate_phone(value: str) -> Optional[str]:
    """Validate phone number format."""
    if not value or str(value).strip() == "":
        return None
    if not PHONE_REGEX.match(str(value).strip()):
        return "Invalid phone number format"
    return None


def validate_float(value: Any, field_name: str) -> Tuple[Optional[float], Optional[str]]:
    """Validate and convert to float."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return 0.0, None
    try:
        return float(value), None
    except (ValueError, TypeError):
        return None, f"Field '{field_name}' must be a valid number"


def validate_integer(value: Any, field_name: str) -> Tuple[Optional[int], Optional[str]]:
    """Validate and convert to integer."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return None, None
    try:
        return int(float(value)), None
    except (ValueError, TypeError):
        return None, f"Field '{field_name}' must be a valid integer"


def validate_boolean(value: Any, field_name: str) -> Tuple[Optional[bool], Optional[str]]:
    """Validate and convert to boolean."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return True, None
    if isinstance(value, bool):
        return value, None
    if isinstance(value, str):
        lower_val = value.strip().lower()
        if lower_val in ("true", "1", "yes", "y"):
            return True, None
        if lower_val in ("false", "0", "no", "n"):
            return False, None
    return None, f"Field '{field_name}' must be a valid boolean"


def validate_user_type(value: Any) -> Tuple[Optional[int], Optional[str]]:
    """Validate user_type is one of allowed values."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return 1, None
    try:
        user_type = int(float(value))
        if user_type not in (1, 2, 3, 7):
            return None, "user_type must be one of: 1, 2, 3, 7"
        return user_type, None
    except (ValueError, TypeError):
        return None, "user_type must be a valid integer (1, 2, 3, or 7)"


def validate_latitude(value: Any) -> Tuple[Optional[float], Optional[str]]:
    """Validate latitude is within valid range."""
    parsed, error = validate_float(value, "latitude")
    if error:
        return None, error
    if parsed is not None and (parsed < -90 or parsed > 90):
        return None, "Latitude must be between -90 and 90"
    return parsed, None


def validate_longitude(value: Any) -> Tuple[Optional[float], Optional[str]]:
    """Validate longitude is within valid range."""
    parsed, error = validate_float(value, "longitude")
    if error:
        return None, error
    if parsed is not None and (parsed < -180 or parsed > 180):
        return None, "Longitude must be between -180 and 180"
    return parsed, None


def validate_date(value: Any, field_name: str) -> Tuple[Optional[str], Optional[str]]:
    """Validate date format (YYYY-MM-DD)."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return None, None
    from datetime import datetime
    date_str = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            parsed = datetime.strptime(date_str, fmt)
            return parsed.strftime("%Y-%m-%d"), None
        except ValueError:
            continue
    return None, f"Field '{field_name}' must be a valid date (YYYY-MM-DD)"
