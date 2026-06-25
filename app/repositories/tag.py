from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.tag import Tag
from app.repositories.base import BaseRepository

class TagRepository(BaseRepository[Tag]):
    """Repository handling Tag operations."""

    def __init__(self, db: AsyncSession):
        super().__init__(Tag, db)

    async def get_by_name(self, name: str) -> Optional[Tag]:
        """Look up a tag by its case-sensitive name."""
        query = select(Tag).where(Tag.name == name)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_or_create_multiple(self, names: List[str]) -> List[Tag]:
        """Bulk lookup tags by name, creating any that do not exist yet."""
        if not names:
            return []

        # Clean names
        unique_names = list(set(name.strip() for name in names if name.strip()))
        if not unique_names:
            return []

        # Query existing tags
        query = select(Tag).where(Tag.name.in_(unique_names))
        result = await self.db.execute(query)
        existing_tags = list(result.scalars().all())
        existing_names = {t.name for t in existing_tags}

        # Add missing tags
        created_tags = []
        for name in unique_names:
            if name not in existing_names:
                new_tag = Tag(name=name)
                self.db.add(new_tag)
                created_tags.append(new_tag)

        if created_tags:
            await self.db.flush()

        return existing_tags + created_tags
