from sqlalchemy import Table, Column, ForeignKey
from sqlalchemy import UUID
from app.models.base import Base

# Association table mapping assets to tags (many-to-many)
asset_tag = Table(
    "asset_tag",
    Base.metadata,
    Column(
        "asset_id",
        UUID(as_uuid=True),
        ForeignKey("asset.id", ondelete="CASCADE"),
        primary_key=True
    ),
    Column(
        "tag_id",
        UUID(as_uuid=True),
        ForeignKey("tag.id", ondelete="CASCADE"),
        primary_key=True
    )
)
