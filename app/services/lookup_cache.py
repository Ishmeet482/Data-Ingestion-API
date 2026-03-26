from typing import Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import StoreBrand, StoreType, City, State, Country, Region


class LookupCache:
    """In-memory cache for lookup tables to minimize DB queries."""

    def __init__(self):
        self.store_brands: Dict[str, int] = {}
        self.store_types: Dict[str, int] = {}
        self.cities: Dict[str, int] = {}
        self.states: Dict[str, int] = {}
        self.countries: Dict[str, int] = {}
        self.regions: Dict[str, int] = {}

    async def load_from_db(self, db: AsyncSession):
        """Load existing lookup values from database."""
        for model, cache_attr in [
            (StoreBrand, "store_brands"),
            (StoreType, "store_types"),
            (City, "cities"),
            (State, "states"),
            (Country, "countries"),
            (Region, "regions"),
        ]:
            result = await db.execute(select(model))
            items = result.scalars().all()
            setattr(self, cache_attr, {item.name: item.id for item in items})
