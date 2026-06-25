import uuid
from typing import List, TYPE_CHECKING
from sqlalchemy import String, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
from app.models.association import asset_tag

if TYPE_CHECKING:
    from app.models.asset import Asset

class Tag(Base):
    __tablename__ = "tag"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False
    )

    # Many-to-many relationship with Asset
    assets: Mapped[List["Asset"]] = relationship(
        secondary=asset_tag,
        back_populates="tags"
    )
