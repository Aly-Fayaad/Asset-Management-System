import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, AliasChoices, model_validator
from app.models.asset import AssetType, AssetStatus
from app.schemas.tag import TagOut

class AssetBase(BaseModel):
    type: AssetType
    value: str = Field(..., min_length=1, max_length=255)
    status: AssetStatus = AssetStatus.ACTIVE
    source: str = Field(..., min_length=1, max_length=100)
    # Accepts 'metadata' or 'metadata_json'
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("metadata", "metadata_json")
    )

class AssetCreate(AssetBase):
    tags: Optional[List[str]] = Field(default=None, description="List of tag names to associate")
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None

class AssetUpdate(BaseModel):
    type: Optional[AssetType] = None
    value: Optional[str] = Field(None, min_length=1, max_length=255)
    status: Optional[AssetStatus] = None
    source: Optional[str] = Field(None, min_length=1, max_length=100)
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        validation_alias=AliasChoices("metadata", "metadata_json")
    )
    tags: Optional[List[str]] = Field(default=None, description="Full list of tag names (overwrites existing)")
    last_seen: Optional[datetime] = None

class AssetBulkImport(BaseModel):
    assets: List[AssetCreate]

class AssetOut(BaseModel):
    id: uuid.UUID
    type: AssetType
    value: str
    status: AssetStatus
    source: str
    first_seen: datetime
    last_seen: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)
    tags: List[TagOut] = []

    @model_validator(mode="before")
    @classmethod
    def resolve_metadata_collision(cls, data: Any) -> Any:
        if hasattr(data, "metadata_json"):
            return {
                "id": getattr(data, "id"),
                "type": getattr(data, "type"),
                "value": getattr(data, "value"),
                "status": getattr(data, "status"),
                "source": getattr(data, "source"),
                "first_seen": getattr(data, "first_seen"),
                "last_seen": getattr(data, "last_seen"),
                "metadata": getattr(data, "metadata_json"),
                "tags": getattr(data, "tags", [])
            }
        return data

    class Config:
        from_attributes = True
        populate_by_name = True
