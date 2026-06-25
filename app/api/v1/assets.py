import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.asset import AssetType, AssetStatus
from app.schemas.asset import AssetCreate, AssetUpdate, AssetOut, AssetBulkImport
from app.schemas.common import APIResponse, PaginatedResponse, PaginatedData, SortOrder
from app.services.asset import AssetService

router = APIRouter()

@router.post("", response_model=APIResponse[AssetOut], status_code=201)
async def create_asset(
    asset_in: AssetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> APIResponse[AssetOut]:
    """Create a new asset. Protected by JWT auth."""
    service = AssetService(db)
    asset = await service.create_asset(asset_in)
    return APIResponse(
        data=AssetOut.model_validate(asset),
        message="Asset created successfully."
    )

@router.get("", response_model=PaginatedResponse[AssetOut])
async def list_assets(
    type: Optional[AssetType] = Query(None, description="Filter by asset type"),
    status: Optional[AssetStatus] = Query(None, description="Filter by asset status"),
    tag: Optional[str] = Query(None, description="Filter by associated tag name"),
    value_contains: Optional[str] = Query(None, description="Filter by value substring (case-insensitive)"),
    sort_by: str = Query("last_seen", description="Field to sort by (first_seen, last_seen, value, type)"),
    sort_order: SortOrder = Query(SortOrder.DESC, description="Sorting direction"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=1000, description="Pagination limit"),
    db: AsyncSession = Depends(get_db)
) -> PaginatedResponse[AssetOut]:
    """List, filter, and page assets. Public endpoint."""
    service = AssetService(db)
    assets, total = await service.list_assets(
        type=type,
        status=status,
        tag=tag,
        value_contains=value_contains,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=offset,
        limit=limit
    )
    items = [AssetOut.model_validate(a) for a in assets]
    return PaginatedResponse(
        data=PaginatedData(
            items=items,
            total=total,
            offset=offset,
            limit=limit
        )
    )

@router.get("/search", response_model=PaginatedResponse[AssetOut])
async def search_assets(
    q: str = Query(..., min_length=1, description="Search term matching value, source, or tags"),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
) -> PaginatedResponse[AssetOut]:
    """Search assets across values, sources, and tag names. Public endpoint."""
    service = AssetService(db)
    assets, total = await service.search_assets(q, offset=offset, limit=limit)
    items = [AssetOut.model_validate(a) for a in assets]
    return PaginatedResponse(
        data=PaginatedData(
            items=items,
            total=total,
            offset=offset,
            limit=limit
        )
    )

@router.get("/{id}", response_model=APIResponse[AssetOut])
async def get_asset(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
) -> APIResponse[AssetOut]:
    """Retrieve details of a single asset by its UUID. Public endpoint."""
    service = AssetService(db)
    asset = await service.get_asset(id)
    return APIResponse(data=AssetOut.model_validate(asset))

@router.put("/{id}", response_model=APIResponse[AssetOut])
async def update_asset(
    id: uuid.UUID,
    asset_in: AssetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> APIResponse[AssetOut]:
    """Update asset fields, tags or merge metadata. Protected by JWT auth."""
    service = AssetService(db)
    asset = await service.update_asset(id, asset_in)
    return APIResponse(
        data=AssetOut.model_validate(asset),
        message="Asset updated successfully."
    )

@router.delete("/{id}", response_model=APIResponse[AssetOut])
async def delete_asset(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> APIResponse[AssetOut]:
    """Delete an asset. Protected by JWT auth."""
    service = AssetService(db)
    asset = await service.delete_asset(id)
    return APIResponse(
        data=AssetOut.model_validate(asset),
        message="Asset deleted successfully."
    )

@router.post("/bulk", response_model=APIResponse[dict])
async def bulk_import_assets(
    payload: AssetBulkImport,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> APIResponse[dict]:
    """Bulk import assets with automated deduplication, tag resolution and sighting updates. Protected by JWT auth."""
    service = AssetService(db)
    result = await service.bulk_import(payload.assets)
    return APIResponse(
        data={
            "created": result["created"],
            "updated": result["updated"]
        },
        message="Bulk asset import executed successfully."
    )

@router.post("/{id}/stale", response_model=APIResponse[AssetOut])
async def mark_asset_stale(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> APIResponse[AssetOut]:
    """Mark an asset status as stale. Protected by JWT auth."""
    service = AssetService(db)
    asset = await service.mark_stale(id)
    return APIResponse(
        data=AssetOut.model_validate(asset),
        message="Asset marked as stale."
    )
