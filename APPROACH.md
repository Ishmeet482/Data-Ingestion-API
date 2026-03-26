# Data Ingestion API - Approach Document

## High-Level Approach

I'm building a FastAPI-based backend service that handles CSV file uploads for a retail platform. The system processes three types of files: store master data, user master data, and store-user mapping (PJP).

### Architecture Decisions
- **Framework**: FastAPI - chosen for async support, automatic OpenAPI docs, and excellent performance
- **Database**: SQLite for development (easily swappable to PostgreSQL for production)
- **ORM**: SQLAlchemy with async support for efficient database operations

## Validation Strategy

### Multi-Layer Validation
1. **Schema Validation**: Check required fields, data types, field lengths
2. **Format Validation**: Email regex, phone number format, coordinate ranges
3. **Business Logic Validation**: 
   - Uniqueness checks (store_id, username)
   - Foreign key existence (supervisor_id, user/store references in PJP)
   - Enum constraints (user_type must be 1, 2, 3, or 7)

### Data Normalization (Critical for get-or-create)
Before lookup table operations, I normalize values to prevent duplicates:
- Strip leading/trailing whitespace
- Convert to title case for names (city, state, country, region, brand)
- Collapse multiple spaces into single space

This prevents "New York", "new york", " New York " from creating separate entries.

## Performance Strategy for 500K Rows

### Techniques Used

| Technique | Implementation |
|-----------|----------------|
| **Streamed File Reading** | `SpooledTemporaryFile` - file spooled to disk in 64KB chunks |
| **Async I/O** | `async/await` for all database operations |
| **Chunked Processing** | Process 5000 rows at a time (validate → create lookups → bulk insert) |
| **Bulk Insert** | `insert(Model), batch_list` instead of individual `db.add()` |
| **Lookup Caching** | In-memory dict for all lookup tables |
| **Pre-loaded IDs** | Existing store_ids/usernames loaded into set for O(1) duplicate checks |

### Processing Flow

```
Upload (65MB file)
    ↓
Read 64KB chunks → SpooledTemporaryFile (spools to disk if >1MB)
    ↓
TextIOWrapper (streaming decode)
    ↓
csv.DictReader (row by row)
    ↓
Process in 5000-row batches:
  1. Validate rows and collect lookup values
  2. Bulk create missing lookups (brands, cities, etc.)
  3. Build store data with resolved foreign keys
  4. Bulk insert stores
    ↓
Repeat for next chunk
```

### Memory Usage

| Component | Size |
|-----------|------|
| File (SpooledTemporaryFile) | On disk (not in RAM) |
| Processing chunk (5000 rows) | ~3MB |
| existing_hashes (set of ints) | ~17MB |
| seen_hashes (set of ints) | ~17MB |
| Lookup cache | ~1MB |
| **Total RAM** | **~38MB** |

### Actual Performance Results

| Metric | Value |
|--------|-------|
| **Total Time** | ~8 seconds |
| **Throughput** | ~62,000 rows/sec |
| **Memory** | ~38MB (file on disk, hash-based duplicate detection) |

## Failure Policy: Skip Bad Rows (Partial Success)

**Decision**: Skip invalid rows and ingest valid ones.

**Reasoning**:
1. **Business Reality**: In retail operations, getting 99% of data in is better than 0%. A single typo shouldn't block an entire 500K row upload.
2. **User Experience**: Operators can fix errors and re-upload just the failed rows.
3. **Auditability**: Detailed error reports show exactly what failed and why.
4. **Idempotency**: Using unique constraints means re-uploading fixed rows won't create duplicates.

**Safeguard**: If >50% of rows fail, return a warning suggesting the file format may be wrong.

## Tradeoffs Considered

| Decision | Tradeoff |
|----------|----------|
| SQLite vs PostgreSQL | Simpler setup vs production-ready features (chose SQLite for demo portability) |
| Sync vs Async processing | Simpler code vs better scalability (chose async for large file support) |
| In-memory lookup cache | Memory usage vs query performance (chose caching - lookup tables are small) |
| Skip vs Reject policy | Data completeness vs strict validation (chose skip for business practicality) |
| Title case normalization | May alter intended casing vs prevents duplicates (chose normalization) |

## Error Report Format

```json
{
  "status": "partial_success",
  "total_rows": 100,
  "successful": 95,
  "failed": 5,
  "errors": [
    {"row": 3, "column": "email", "value": "invalid-email", "reason": "Invalid email format"},
    {"row": 7, "column": "store_id", "value": "ST001", "reason": "Duplicate store_id"}
  ],
  "processing_time_seconds": 0.23
}
```
