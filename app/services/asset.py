import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.asset import Asset, AssetType, AssetStatus
from app.repositories.asset import AssetRepository
from app.repositories.tag import TagRepository
from app.schemas.asset import AssetCreate, AssetUpdate
from app.schemas.common import SortOrder
from app.core.exceptions import EntityNotFoundException, DuplicateEntityException

def merge_metadata(dict1: dict, dict2: dict) -> dict:
    """Recursively merges dict2 into dict1 (deep merge)."""
    merged = dict1.copy()
    for key, value in dict2.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = merge_metadata(merged[key], value)
        else:
            merged[key] = value
    return merged

class AssetService:
    """Service orchestrating business flows for Asset resources."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.asset_repo = AssetRepository(db)
        self.tag_repo = TagRepository(db)

    async def get_asset(self, id: uuid.UUID) -> Asset:
        """Retrieve an asset by ID, raising EntityNotFoundException if missing."""
        asset = await self.asset_repo.get_with_tags(id)
        if not asset:
            raise EntityNotFoundException(f"Asset with ID '{id}' not found.")
        return asset

    async def create_asset(self, asset_in: AssetCreate) -> Asset:
        """Create a new asset, ensuring no duplicate type+value combo exists."""
        existing = await self.asset_repo.get_by_type_and_value(asset_in.type, asset_in.value)
        if existing:
            raise DuplicateEntityException(
                f"Asset with type '{asset_in.type}' and value '{asset_in.value}' already exists."
            )

        # Resolve tags
        resolved_tags = []
        if asset_in.tags:
            resolved_tags = await self.tag_repo.get_or_create_multiple(asset_in.tags)

        now = datetime.now(timezone.utc)
        new_asset = Asset(
            type=asset_in.type,
            value=asset_in.value,
            status=asset_in.status,
            source=asset_in.source,
            first_seen=asset_in.first_seen if asset_in.first_seen else now,
            last_seen=asset_in.last_seen if asset_in.last_seen else now,
            metadata_json=asset_in.metadata,
            tags=resolved_tags
        )
        return await self.asset_repo.create(new_asset)

    async def update_asset(self, id: uuid.UUID, asset_in: AssetUpdate) -> Asset:
        """Update an existing asset, including metadata merging and tag overwrite."""
        asset = await self.get_asset(id)

        update_dict = asset_in.model_dump(exclude_unset=True)

        # Handle tag update if provided (overwrites current tags)
        if "tags" in update_dict:
            tag_names = update_dict.pop("tags")
            if tag_names is not None:
                asset.tags = await self.tag_repo.get_or_create_multiple(tag_names)

        # Handle metadata deep merging if provided
        if "metadata" in update_dict:
            new_metadata = update_dict.pop("metadata")
            if new_metadata is not None:
                asset.metadata_json = merge_metadata(asset.metadata_json, new_metadata)

        # Apply other scalar fields
        for field, value in update_dict.items():
            if hasattr(asset, field):
                setattr(asset, field, value)

        self.db.add(asset)
        await self.db.flush()
        return asset

    async def delete_asset(self, id: uuid.UUID) -> Asset:
        """Delete an asset by ID."""
        asset = await self.get_asset(id)
        await self.db.delete(asset)
        await self.db.flush()
        return asset

    async def list_assets(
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
        """Fetch, filter, and sort assets."""
        return await self.asset_repo.filter_assets(
            type=type,
            status=status,
            tag=tag,
            value_contains=value_contains,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=limit
        )

    async def search_assets(
        self,
        query: str,
        *,
        offset: int = 0,
        limit: int = 100
    ) -> Tuple[List[Asset], int]:
        """Search assets across values, sources, and tag names."""
        return await self.asset_repo.search_assets(query, offset=offset, limit=limit)

    async def mark_stale(self, id: uuid.UUID) -> Asset:
        """Explicitly transition an asset to stale status."""
        asset = await self.get_asset(id)
        asset.status = AssetStatus.STALE
        self.db.add(asset)
        await self.db.flush()
        return asset

    async def bulk_import(self, assets_in: List[AssetCreate]) -> Dict[str, Any]:
        """
        Bulk imports a list of assets. Deduplicates incoming sight-entries by (type + value).
        Merges metadata & tags, and moves stale assets back to active.
        """
        created_count = 0
        updated_count = 0
        imported_assets: List[Asset] = []

        # Gather all distinct tag names from the bulk request
        all_tag_names = set()
        for item in assets_in:
            if item.tags:
                all_tag_names.update(item.tags)

        # Batch resolve all tags
        resolved_tags = await self.tag_repo.get_or_create_multiple(list(all_tag_names))
        tags_by_name = {t.name: t for t in resolved_tags}

        for item in assets_in:
            # Map input tags to resolved tag models
            item_tags = [
                tags_by_name[name.strip()]
                for name in item.tags
                if name.strip() in tags_by_name
            ] if item.tags else []

            # Query database for duplicates
            existing = await self.asset_repo.get_by_type_and_value(item.type, item.value)
            now = datetime.now(timezone.utc)

            if existing:
                # Sighting duplicate found -> Deduplication & sighting merge
                new_last_seen = item.last_seen if item.last_seen else now
                
                # Normalize timezones to naive before comparing
                existing_ls_naive = existing.last_seen.replace(tzinfo=None) if existing.last_seen.tzinfo else existing.last_seen
                new_ls_naive = new_last_seen.replace(tzinfo=None) if new_last_seen.tzinfo else new_last_seen

                if existing_ls_naive < new_ls_naive:
                    existing.last_seen = new_last_seen

                # Merge metadata using recursive deep merge
                existing.metadata_json = merge_metadata(existing.metadata_json, item.metadata)

                # Merge tags (append only missing)
                existing_tag_ids = {t.id for t in existing.tags}
                for t in item_tags:
                    if t.id not in existing_tag_ids:
                        existing.tags.append(t)

                # Stale assets become active again on re-import
                if existing.status == AssetStatus.STALE:
                    existing.status = AssetStatus.ACTIVE

                self.db.add(existing)
                updated_count += 1
                imported_assets.append(existing)
            else:
                # New asset insertion
                new_asset = Asset(
                    type=item.type,
                    value=item.value,
                    status=item.status,
                    source=item.source,
                    first_seen=item.first_seen if item.first_seen else now,
                    last_seen=item.last_seen if item.last_seen else now,
                    metadata_json=item.metadata,
                    tags=item_tags
                )
                created = await self.asset_repo.create(new_asset)
                # Flush immediately so that potential duplicates later in the same batch session can be caught
                await self.db.flush()
                created_count += 1
                imported_assets.append(created)

        return {
            "created": created_count,
            "updated": updated_count,
            "assets": imported_assets
        }
