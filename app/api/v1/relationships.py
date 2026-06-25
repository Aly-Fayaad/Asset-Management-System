import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.relationship import Relationship
from app.schemas.relationship import RelationshipCreate, RelationshipOut, AssetGraph
from app.schemas.asset import AssetOut
from app.schemas.common import APIResponse, PaginatedResponse, PaginatedData
from app.services.relationship import RelationshipService

router = APIRouter()

@router.post("", response_model=APIResponse[RelationshipOut], status_code=201)
async def create_relationship(
    rel_in: RelationshipCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> APIResponse[RelationshipOut]:
    """Create a new relationship between two assets. Protected by JWT auth."""
    service = RelationshipService(db)
    rel = await service.create_relationship(rel_in)
    return APIResponse(
        data=RelationshipOut.model_validate(rel),
        message="Relationship created successfully."
    )

@router.get("", response_model=PaginatedResponse[RelationshipOut])
async def list_relationships(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
) -> PaginatedResponse[RelationshipOut]:
    """List all relationships with pagination. Public endpoint."""
    service = RelationshipService(db)
    
    # Simple count query
    count_res = await db.execute(select(func.count(Relationship.id)))
    total = count_res.scalar() or 0

    rels = await service.list_relationships(offset=offset, limit=limit)
    items = [RelationshipOut.model_validate(r) for r in rels]
    
    return PaginatedResponse(
        data=PaginatedData(
            items=items,
            total=total,
            offset=offset,
            limit=limit
        )
    )

@router.get("/graph/{asset_id}", response_model=APIResponse[AssetGraph])
async def get_asset_graph(
    asset_id: uuid.UUID,
    depth: int = Query(1, ge=1, le=3, description="BFS depth (1 to 3 hops)"),
    db: AsyncSession = Depends(get_db)
) -> APIResponse[AssetGraph]:
    """Fetch the asset relationship graph starting from a root asset. Public endpoint."""
    service = RelationshipService(db)
    nodes, edges = await service.get_asset_graph(asset_id, depth)
    
    nodes_out = [AssetOut.model_validate(n) for n in nodes]
    edges_out = [RelationshipOut.model_validate(e) for e in edges]
    
    return APIResponse(
        data=AssetGraph(nodes=nodes_out, edges=edges_out)
    )
