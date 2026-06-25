import uuid
from typing import List, Optional, Tuple
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.relationship import Relationship
from app.models.asset import Asset
from app.repositories.base import BaseRepository

class RelationshipRepository(BaseRepository[Relationship]):
    """Repository handling Relationship operations and graph building."""

    def __init__(self, db: AsyncSession):
        super().__init__(Relationship, db)

    async def get_by_endpoints_and_type(
        self, source_id: uuid.UUID, target_id: uuid.UUID, rel_type: str
    ) -> Optional[Relationship]:
        """Fetch a specific relationship by its endpoints and type."""
        query = select(Relationship).where(
            Relationship.source_asset_id == source_id,
            Relationship.target_asset_id == target_id,
            Relationship.relationship_type == rel_type
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_asset_graph(
        self, asset_id: uuid.UUID, depth: int = 1
    ) -> Tuple[List[Asset], List[Relationship]]:
        """
        Builds the asset relationship graph starting from a root asset ID.
        Uses a BFS approach up to the specified depth.
        """
        visited_assets = {asset_id}
        current_layer = {asset_id}
        all_relationships: List[Relationship] = []
        relationships_seen = set()

        for _ in range(depth):
            if not current_layer:
                break

            # Find relationships involving assets in the current layer
            query = select(Relationship).where(
                or_(
                    Relationship.source_asset_id.in_(current_layer),
                    Relationship.target_asset_id.in_(current_layer)
                )
            )
            result = await self.db.execute(query)
            relationships = result.scalars().all()

            next_layer = set()
            new_relations_found = False

            for rel in relationships:
                if rel.id not in relationships_seen:
                    relationships_seen.add(rel.id)
                    all_relationships.append(rel)
                    new_relations_found = True

                    # Add connected nodes to next layer
                    if rel.source_asset_id not in visited_assets:
                        next_layer.add(rel.source_asset_id)
                        visited_assets.add(rel.source_asset_id)
                    if rel.target_asset_id not in visited_assets:
                        next_layer.add(rel.target_asset_id)
                        visited_assets.add(rel.target_asset_id)

            if not new_relations_found:
                break
            current_layer = next_layer

        # Fetch all related Asset instances loading their tags in a single batch
        if visited_assets:
            assets_query = (
                select(Asset)
                .where(Asset.id.in_(visited_assets))
                .options(selectinload(Asset.tags))
            )
            assets_result = await self.db.execute(assets_query)
            assets = list(assets_result.scalars().all())
        else:
            assets = []

        return assets, all_relationships
