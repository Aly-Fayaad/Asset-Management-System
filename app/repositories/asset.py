import uuid
from typing import List, Optional, Tuple
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.asset import Asset, AssetType, AssetStatus
from app.models.tag import Tag
from app.repositories.base import BaseRepository
from app.schemas.common import SortOrder

class AssetRepository(BaseRepository[Asset]):
    """Repository handling Asset operations, including searching and filtering."""

    def __init__(self, db: AsyncSession):
        super().__init__(Asset, db)

    async def get_with_tags(self, id: uuid.UUID) -> Optional[Asset]:
        """Retrieve an asset by ID with its tags preloaded."""
        query = select(Asset).where(Asset.id == id).options(selectinload(Asset.tags))
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_by_type_and_value(self, type: AssetType, value: str) -> Optional[Asset]:
        """Find a duplicate asset using its type and value."""
        query = (
            select(Asset)
            .where(Asset.type == type, Asset.value == value)
            .options(selectinload(Asset.tags))
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def filter_assets(
        self,
        *,
        type: Optional[AssetType] = None,
        status: Optional[AssetStatus] = None,
        tag: Optional[str] = None,
        value_contains: Optional[str] = None,
        sort_by: str = "last_seen",
        sort_order: SortOrder = SortOrder.DESC,
        offset: int = 0,
        limit: int = 100
    ) -> Tuple[List[Asset], int]:
        """
        Filters and sorts assets by type, status, tag name, and value.
        Returns a tuple of (matched_assets, total_count).
        """
        filters = []
        if type:
            filters.append(Asset.type == type)
        if status:
            filters.append(Asset.status == status)
        if value_contains:
            filters.append(Asset.value.ilike(f"%{value_contains}%"))

        # Base query to fetch matching assets (loading tags in one go)
        query = select(Asset).options(selectinload(Asset.tags))
        
        # Build count query
        if tag:
            query = query.join(Asset.tags).where(Tag.name == tag)
            count_query = select(func.count(Asset.id)).join(Asset.tags)
        else:
            count_query = select(func.count(Asset.id))

        if filters:
            query = query.where(*filters)
            count_query = count_query.where(*filters)

        # Execute total count
        count_res = await self.db.execute(count_query)
        total = count_res.scalar() or 0

        # Implement sorting
        sort_field = getattr(Asset, sort_by, Asset.last_seen)
        if sort_order == SortOrder.DESC:
            query = query.order_by(sort_field.desc())
        else:
            query = query.order_by(sort_field.asc())

        # Pagination limits
        query = query.offset(offset).limit(limit)
        result = await self.db.execute(query)
        assets = list(result.scalars().all())

        return assets, total

    async def search_assets(
        self,
        search_query: str,
        *,
        offset: int = 0,
        limit: int = 100
    ) -> Tuple[List[Asset], int]:
        """
        Searches across asset value, source, or associated tag names.
        Returns a tuple of (matched_assets, total_count).
        """
        if not search_query.strip():
            return await self.filter_assets(offset=offset, limit=limit)

        clean_query = f"%{search_query.strip()}%"

        # Filters matching columns in Asset or Tag
        search_filter = or_(
            Asset.value.ilike(clean_query),
            Asset.source.ilike(clean_query),
            Tag.name.ilike(clean_query)
        )

        # Query structure using distinct outer joins to handle duplicates and preloading
        query = (
            select(Asset)
            .distinct()
            .join(Asset.tags, isouter=True)
            .where(search_filter)
            .options(selectinload(Asset.tags))
            .order_by(Asset.last_seen.desc())
            .offset(offset)
            .limit(limit)
        )

        count_query = (
            select(func.count(Asset.id.distinct()))
            .join(Asset.tags, isouter=True)
            .where(search_filter)
        )

        # Execute queries
        count_res = await self.db.execute(count_query)
        total = count_res.scalar() or 0

        result = await self.db.execute(query)
        assets = list(result.scalars().all())

        return assets, total
