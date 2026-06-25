import uuid
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.relationship import Relationship
from app.models.asset import Asset
from app.repositories.relationship import RelationshipRepository
from app.repositories.asset import AssetRepository
from app.schemas.relationship import RelationshipCreate
from app.core.exceptions import EntityNotFoundException, DuplicateEntityException

class RelationshipService:
    """Service class handling relationships between assets and graphing workflows."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.rel_repo = RelationshipRepository(db)
        self.asset_repo = AssetRepository(db)

    async def create_relationship(self, rel_in: RelationshipCreate) -> Relationship:
        """
        Creates a new relationship, verifying that source and target assets exist
        and that a relationship of the same endpoints & type does not already exist.
        """
        # Ensure source exists
        source = await self.asset_repo.get(rel_in.source_asset_id)
        if not source:
            raise EntityNotFoundException(
                f"Source asset with ID '{rel_in.source_asset_id}' not found."
            )

        # Ensure target exists
        target = await self.asset_repo.get(rel_in.target_asset_id)
        if not target:
            raise EntityNotFoundException(
                f"Target asset with ID '{rel_in.target_asset_id}' not found."
            )

        # Prevent duplicate relationship types between the exact same endpoints
        existing = await self.rel_repo.get_by_endpoints_and_type(
            rel_in.source_asset_id, rel_in.target_asset_id, rel_in.relationship_type
        )
        if existing:
            raise DuplicateEntityException(
                f"Relationship '{rel_in.relationship_type}' already exists between these assets."
            )

        # Create relationship
        new_rel = Relationship(
            source_asset_id=rel_in.source_asset_id,
            target_asset_id=rel_in.target_asset_id,
            relationship_type=rel_in.relationship_type
        )
        return await self.rel_repo.create(new_rel)

    async def list_relationships(self, offset: int = 0, limit: int = 100) -> List[Relationship]:
        """Fetch all relationships."""
        return await self.rel_repo.list(offset=offset, limit=limit)

    async def get_asset_graph(
        self, asset_id: uuid.UUID, depth: int = 1
    ) -> Tuple[List[Asset], List[Relationship]]:
        """
        Retrieves the connected asset graph up to a specific depth from the root asset.
        Raises EntityNotFoundException if the starting asset does not exist.
        """
        # Ensure starting asset exists
        asset = await self.asset_repo.get(asset_id)
        if not asset:
            raise EntityNotFoundException(f"Starting asset with ID '{asset_id}' not found.")

        # Build graph
        return await self.rel_repo.get_asset_graph(asset_id, depth)
