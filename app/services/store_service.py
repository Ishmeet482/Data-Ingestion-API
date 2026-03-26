import csv
import io
import time
from typing import BinaryIO, Dict, List, Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert

from app.models import StoreBrand, StoreType, City, State, Country, Region, Store
from app.schemas import ErrorDetail, IngestionResponse
from app.validators import StoreValidator
from app.config import settings
from app.services.lookup_cache import LookupCache


class StoreIngestionService:
    """Service for ingesting store master data with bulk operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.cache = LookupCache()

    async def _bulk_create_lookups(
        self,
        model,
        cache: Dict[str, int],
        names: Set[str]
    ):
        """Bulk create missing lookup entries."""
        new_names = [n for n in names if n and n not in cache]
        if not new_names:
            return

        for name in new_names:
            new_item = model(name=name)
            self.db.add(new_item)
        await self.db.flush()

        result = await self.db.execute(select(model).where(model.name.in_(new_names)))
        for item in result.scalars():
            cache[item.name] = item.id

    async def _process_chunk(
        self,
        chunk: List[tuple],
        errors: List[ErrorDetail]
    ) -> int:
        """Process a chunk of validated rows - create lookups and insert stores."""
        # Collect lookup values for this chunk
        chunk_brands: Set[str] = set()
        chunk_types: Set[str] = set()
        chunk_cities: Set[str] = set()
        chunk_states: Set[str] = set()
        chunk_countries: Set[str] = set()
        chunk_regions: Set[str] = set()

        for row_num, cleaned in chunk:
            if cleaned["store_brand"]:
                chunk_brands.add(cleaned["store_brand"])
            if cleaned["store_type"]:
                chunk_types.add(cleaned["store_type"])
            if cleaned["city"]:
                chunk_cities.add(cleaned["city"])
            if cleaned["state"]:
                chunk_states.add(cleaned["state"])
            if cleaned["country"]:
                chunk_countries.add(cleaned["country"])
            if cleaned["region"]:
                chunk_regions.add(cleaned["region"])

        # Create lookups for this chunk
        await self._bulk_create_lookups(StoreBrand, self.cache.store_brands, chunk_brands)
        await self._bulk_create_lookups(StoreType, self.cache.store_types, chunk_types)
        await self._bulk_create_lookups(City, self.cache.cities, chunk_cities)
        await self._bulk_create_lookups(State, self.cache.states, chunk_states)
        await self._bulk_create_lookups(Country, self.cache.countries, chunk_countries)
        await self._bulk_create_lookups(Region, self.cache.regions, chunk_regions)

        # Build and insert store batch
        batch: List[Dict] = []
        for row_num, cleaned in chunk:
            try:
                store_data = {
                    "store_id": cleaned["store_id"],
                    "store_external_id": cleaned["store_external_id"],
                    "name": cleaned["name"],
                    "title": cleaned["title"],
                    "store_brand_id": self.cache.store_brands.get(cleaned["store_brand"]),
                    "store_type_id": self.cache.store_types.get(cleaned["store_type"]),
                    "city_id": self.cache.cities.get(cleaned["city"]),
                    "state_id": self.cache.states.get(cleaned["state"]),
                    "country_id": self.cache.countries.get(cleaned["country"]),
                    "region_id": self.cache.regions.get(cleaned["region"]),
                    "latitude": cleaned["latitude"],
                    "longitude": cleaned["longitude"],
                    "is_active": cleaned["is_active"],
                }
                batch.append(store_data)
            except Exception as e:
                errors.append(ErrorDetail(
                    row=row_num,
                    column="",
                    value="",
                    reason=f"Processing error: {str(e)}"
                ))

        if batch:
            await self._bulk_insert_stores(batch)

        return len(batch)

    async def ingest(self, file_obj: BinaryIO) -> IngestionResponse:
        """Ingest store master CSV data with chunked file reading and processing."""
        start_time = time.time()
        errors: List[ErrorDetail] = []
        successful = 0
        total_rows = 0

        await self.cache.load_from_db(self.db)

        # Use hashes instead of strings to save ~23% memory
        existing_hashes = set()
        result = await self.db.execute(select(Store.store_id))
        for row in result:
            existing_hashes.add(hash(row[0]))

        seen_hashes = set()

        # Wrap file object with TextIOWrapper for streaming CSV reading
        text_stream = io.TextIOWrapper(file_obj, encoding='utf-8', errors='replace')
        reader = csv.DictReader(text_stream)
        
        chunk: List[tuple] = []
        batch_size = settings.BATCH_SIZE

        for row_num, row in enumerate(reader, start=2):
            total_rows += 1
            cleaned, row_errors = StoreValidator.validate_row(row, row_num)

            if row_errors:
                errors.extend(row_errors)
                continue

            store_id = cleaned["store_id"]
            store_id_hash = hash(store_id)
            if store_id_hash in existing_hashes or store_id_hash in seen_hashes:
                errors.append(ErrorDetail(
                    row=row_num,
                    column="store_id",
                    value=store_id,
                    reason=f"Duplicate store_id: '{store_id}' already exists"
                ))
                continue

            seen_hashes.add(store_id_hash)
            chunk.append((row_num, cleaned))

            # Process chunk when it reaches batch_size
            if len(chunk) >= batch_size:
                successful += await self._process_chunk(chunk, errors)
                chunk = []

        # Process remaining rows
        if chunk:
            successful += await self._process_chunk(chunk, errors)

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

    async def _bulk_insert_stores(self, batch: List[Dict]):
        """Bulk insert stores using insert statement."""
        if batch:
            await self.db.execute(insert(Store), batch)
            await self.db.flush()
