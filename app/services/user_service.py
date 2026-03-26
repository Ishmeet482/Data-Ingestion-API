import csv
import io
import time
from typing import Dict, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import User
from app.schemas import ErrorDetail, IngestionResponse
from app.validators import UserValidator
from app.config import settings


class UserIngestionService:
    """Service for ingesting user master data with bulk operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def ingest(self, file_content: bytes) -> IngestionResponse:
        """Ingest user master CSV data with batch processing."""
        start_time = time.time()
        errors: List[ErrorDetail] = []
        successful = 0
        total_rows = 0

        existing_usernames = set()
        result = await self.db.execute(select(User.username))
        for row in result:
            existing_usernames.add(row[0])

        seen_usernames = set()
        pending_users: List[tuple] = []

        try:
            content = file_content.decode("utf-8")
        except UnicodeDecodeError:
            content = file_content.decode("latin-1")

        reader = csv.DictReader(io.StringIO(content))

        for row_num, row in enumerate(reader, start=2):
            total_rows += 1
            cleaned, row_errors = UserValidator.validate_row(row, row_num)

            if row_errors:
                errors.extend(row_errors)
                continue

            username = cleaned["username"]
            if username in existing_usernames or username in seen_usernames:
                errors.append(ErrorDetail(
                    row=row_num,
                    column="username",
                    value=username,
                    reason=f"Duplicate username: '{username}' already exists"
                ))
                continue

            seen_usernames.add(username)
            pending_users.append((row_num, cleaned))

        username_to_id: Dict[str, int] = {}
        result = await self.db.execute(select(User.username, User.id))
        for row in result:
            username_to_id[row[0]] = row[1]

        batch: List[Dict] = []
        batch_size = settings.BATCH_SIZE

        for row_num, cleaned in pending_users:
            supervisor_username = cleaned.get("supervisor_username")
            supervisor_id = None

            if supervisor_username:
                if supervisor_username in username_to_id:
                    supervisor_id = username_to_id[supervisor_username]
                elif supervisor_username in seen_usernames:
                    pass
                else:
                    errors.append(ErrorDetail(
                        row=row_num,
                        column="supervisor_username",
                        value=supervisor_username,
                        reason=f"Supervisor '{supervisor_username}' not found"
                    ))
                    continue

            user_data = {
                "username": cleaned["username"],
                "first_name": cleaned["first_name"],
                "last_name": cleaned["last_name"],
                "email": cleaned["email"],
                "user_type": cleaned["user_type"],
                "phone_number": cleaned["phone_number"],
                "supervisor_id": supervisor_id,
                "is_active": cleaned["is_active"],
            }
            batch.append(user_data)

            if len(batch) >= batch_size:
                inserted = await self._bulk_insert_users(batch, username_to_id)
                successful += inserted
                batch = []

        if batch:
            inserted = await self._bulk_insert_users(batch, username_to_id)
            successful += inserted

        await self.db.commit()

        processing_time = time.time() - start_time
        failed = total_rows - successful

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

    async def _bulk_insert_users(self, batch: List[Dict], username_to_id: Dict[str, int]) -> int:
        """Bulk insert users and update username_to_id mapping."""
        count = 0
        for user_data in batch:
            user = User(**user_data)
            self.db.add(user)
            await self.db.flush()
            username_to_id[user.username] = user.id
            count += 1
        return count
