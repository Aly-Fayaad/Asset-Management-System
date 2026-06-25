import uuid
from typing import List
from pydantic import BaseModel, Field
from app.schemas.asset import AssetOut

class RelationshipBase(BaseModel):
    source_asset_id: uuid.UUID
    target_asset_id: uuid.UUID
    relationship_type: str = Field(..., min_length=1, max_length=100)

class RelationshipCreate(RelationshipBase):
    pass

class RelationshipOut(RelationshipBase):
    id: uuid.UUID

    class Config:
        from_attributes = True

class AssetGraph(BaseModel):
    nodes: List[AssetOut]
    edges: List[RelationshipOut]
