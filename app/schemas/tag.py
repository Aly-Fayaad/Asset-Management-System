import uuid
from pydantic import BaseModel, Field

class TagBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)

class TagCreate(TagBase):
    pass

class TagOut(TagBase):
    id: uuid.UUID

    class Config:
        from_attributes = True
