import enum
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, TYPE_CHECKING
from sqlalchemy import String, UUID, DateTime, Enum, UniqueConstraint, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
from app.models.association import asset_tag

if TYPE_CHECKING:
    from app.models.tag import Tag
    from app.models.relationship import Relationship

class AssetType(str, enum.Enum):
    DOMAIN = "domain"
    SUBDOMAIN = "subdomain"
    IP_ADDRESS = "ip_address"
    SERVICE = "service"
    CERTIFICATE = "certificate"
    TECHNOLOGY = "technology"

class AssetStatus(str, enum.Enum):
    ACTIVE = "active"
    STALE = "stale"
    ARCHIVED = "archived"

class Asset(Base):
    __tablename__ = "asset"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    type: Mapped[AssetType] = mapped_column(
        Enum(AssetType, name="asset_type"),
        nullable=False,
        index=True
    )
    value: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )
    status: Mapped[AssetStatus] = mapped_column(
        Enum(AssetStatus, name="asset_status"),
        nullable=False,
        default=AssetStatus.ACTIVE,
        index=True
    )
    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    
    # Store as 'metadata' in database but map to 'metadata_json' to avoid collision with Base.metadata
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(
        "metadata",
        JSONB().with_variant(JSON(), "sqlite"),
        nullable=False,
        default=dict
    )

    # Relationships
    tags: Mapped[List["Tag"]] = relationship(
        secondary=asset_tag,
        back_populates="assets"
    )

    outgoing_relationships: Mapped[List["Relationship"]] = relationship(
        "Relationship",
        foreign_keys="[Relationship.source_asset_id]",
        back_populates="source_asset",
        cascade="all, delete-orphan"
    )

    incoming_relationships: Mapped[List["Relationship"]] = relationship(
        "Relationship",
        foreign_keys="[Relationship.target_asset_id]",
        back_populates="target_asset",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("type", "value", name="uq_asset_type_value"),
    )
