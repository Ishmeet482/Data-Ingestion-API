import csv
import io
import time
from datetime import datetime
from typing import Dict, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import User, Store, PermanentJourneyPlan
from app.schemas import ErrorDetail, IngestionResponse
from app.validators import MappingValidator
from app.config import settings


class MappingIngestionService:
    """Service for ingesting store-user mapping (PJP) data."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def ingest(self, file_content: bytes) -> IngestionResponse:
        """Ingest PJP mapping CSV data with batch processing."""
        start_time = time.time()
        errors: List[ErrorDetail] = []
        successful = 0
        total_rows = 0

        username_to_id: Dict[str, int] = {}
        result = await self.db.execute(select(User.username, User.id))
        for row in result:
            username_to_id[row[0]] = row[1]

        store_id_to_pk: Dict[str, int] = {}
        result = await self.db.execute(select(Store.store_id, Store.id))
        for row in result:
            store_id_to_pk[row[0]] = row[1]

        existing_mappings = set()
        result = await self.db.execute(
            select(PermanentJourneyPlan.user_id, PermanentJourneyPlan.store_id, PermanentJourneyPlan.date)
        )
        for row in result:
            existing_mappings.add((row[0], row[1], str(row[2]) if row[2] else None))

        seen_mappings = set()

        try:
            content = file_content.decode("utf-8")
        except UnicodeDecodeError:
            content = file_content.decode("latin-1")

        reader = csv.DictReader(io.StringIO(content))
        batch: List[Dict] = []
        batch_size = settings.BATCH_SIZE

        for row_num, row in enumerate(reader, start=2):
            total_rows += 1
            cleaned, row_errors = MappingValidator.validate_row(row, row_num)

            if row_errors:
                errors.extend(row_errors)
                continue

            username = cleaned["username"]
            store_id = cleaned["store_id"]
            date_val = cleaned["date"]

            if username not in username_to_id:
                errors.append(ErrorDetail(
                    row=row_num,
                    column="username",
                    value=username,
                    reason=f"User '{username}' not found in database"
                ))
                continue

            if store_id not in store_id_to_pk:
                errors.append(ErrorDetail(
                    row=row_num,
                    column="store_id",
                    value=store_id,
                    reason=f"Store '{store_id}' not found in database"
                ))
                continue

            user_pk = username_to_id[username]
            store_pk = store_id_to_pk[store_id]

            mapping_key = (user_pk, store_pk, date_val)
            if mapping_key in existing_mappings or mapping_key in seen_mappings:
                errors.append(ErrorDetail(
                    row=row_num,
                    column="",
                    value=f"{username},{store_id},{date_val}",
                    reason="Duplicate mapping (user_id, store_id, date) already exists"
                ))
                continue

            seen_mappings.add(mapping_key)

            mapping_data = {
                "user_id": user_pk,
                "store_id": store_pk,
                "date": datetime.strptime(date_val, "%Y-%m-%d").date() if date_val else None,
                "is_active": cleaned["is_active"],
            }
            batch.append(mapping_data)

            if len(batch) >= batch_size:
                await self._bulk_insert_mappings(batch)
                successful += len(batch)
                batch = []

        if batch:
            await self._bulk_insert_mappings(batch)
            successful += len(batch)

        await self.db.commit()

        processing_time = time.time() - start_time
        failed = len(set(e.row for e in errors))

        warning = None
        if total_rows > 0 and failed / total_rows > settings.MAX_ERRORS_BEFORE_WARNING:
            warning = f"High error rate ({failed}/{total_rows}). Check file format."

        status = "success" if failed == 0 else "partial_success" if successful > 0 else "failed"

        return IngestionResponse(
            status=status,
            total_rows=total_rows,
            successful=successful,
            failed=failed,
            errors=errors[:1000],
            processing_time_seconds=round(processing_time, 2),
            warning=warning
        )

    async def _bulk_insert_mappings(self, batch: List[Dict]):
        """Bulk insert PJP mappings."""
        for mapping_data in batch:
            mapping = PermanentJourneyPlan(**mapping_data)
            self.db.add(mapping)
        await self.db.flush()
