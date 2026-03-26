# Data Ingestion API

A FastAPI-based backend service for ingesting retail platform CSV data (stores, users, and store-user mappings) into a SQL database with validation, error reporting, and performance optimization.

## Features

- **CSV Upload & Validation**: Accepts 3 file types with comprehensive validation
- **Data Normalization**: Prevents duplicate lookup entries via whitespace/case normalization
- **Get-or-Create Logic**: Dynamically populates lookup tables (brands, types, cities, etc.)
- **Detailed Error Reporting**: Row number, column name, and reason for each validation failure
- **Batch Processing**: Optimized for large files (500K+ rows) with chunked inserts
- **Partial Success Policy**: Valid rows are ingested even when some rows fail

## Quick Start

### 1. Install Dependencies

```bash
cd data-ingestion-api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Access the API

- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/upload/stores` | POST | Upload store master CSV |
| `/upload/users` | POST | Upload user master CSV |
| `/upload/mappings` | POST | Upload store-user mapping CSV |

## Example Usage with curl

```bash
# Upload stores
curl -X POST "http://localhost:8000/upload/stores" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_data/stores_master.csv"

# Upload users
curl -X POST "http://localhost:8000/upload/users" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_data/users_master.csv"

# Upload mappings
curl -X POST "http://localhost:8000/upload/mappings" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test_data/store_user_mapping.csv"
```

## Response Format

```json
{
  "status": "partial_success",
  "total_rows": 100,
  "successful": 92,
  "failed": 8,
  "errors": [
    {
      "row": 17,
      "column": "latitude",
      "value": "invalid_lat",
      "reason": "Field 'latitude' must be a valid number"
    },
    {
      "row": 25,
      "column": "store_id",
      "value": "ST001",
      "reason": "Duplicate store_id: 'ST001' already exists"
    }
  ],
  "processing_time_seconds": 1.23,
  "warning": null
}
```

## Upload Order

**Important**: Files must be uploaded in this order:

1. `stores_master.csv` → `/upload/stores`
2. `users_master.csv` → `/upload/users`
3. `store_user_mapping.csv` → `/upload/mappings` (depends on stores & users)

## CSV File Formats

### stores_master.csv

| Column | Required | Validation |
|--------|----------|------------|
| store_id | Yes | Unique, max 255 chars |
| store_external_id | No | Max 255 chars |
| name | Yes | Max 255 chars |
| title | Yes | Max 255 chars |
| store_brand | No | Normalized (title case) |
| store_type | No | Normalized |
| city | No | Normalized |
| state | No | Normalized |
| country | No | Normalized |
| region | No | Normalized |
| latitude | No | -90 to 90 |
| longitude | No | -180 to 180 |
| is_active | No | Boolean (true/false/1/0) |

### users_master.csv

| Column | Required | Validation |
|--------|----------|------------|
| username | Yes | Unique, max 150 chars |
| first_name | No | Max 150 chars |
| last_name | No | Max 150 chars |
| email | Yes | Valid email format |
| user_type | No | Must be 1, 2, 3, or 7 |
| phone_number | No | Valid phone format |
| supervisor_username | No | Must exist in users |
| is_active | No | Boolean |

### store_user_mapping.csv

| Column | Required | Validation |
|--------|----------|------------|
| username | Yes | Must exist in users table |
| store_id | Yes | Must exist in stores table |
| date | No | YYYY-MM-DD format |
| is_active | No | Boolean |



