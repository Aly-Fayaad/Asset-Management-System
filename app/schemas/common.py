from enum import Enum
from typing import Generic, List, Optional, TypeVar
from pydantic import BaseModel

T = TypeVar("T")

class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"

class ResponseStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"

class APIResponse(BaseModel, Generic[T]):
    """Standardized top-level response envelope."""
    status: ResponseStatus = ResponseStatus.SUCCESS
    data: Optional[T] = None
    message: Optional[str] = None

class PaginatedData(BaseModel, Generic[T]):
    """Payload envelope for paginated results."""
    items: List[T]
    total: int
    offset: int
    limit: int

class PaginatedResponse(APIResponse[PaginatedData[T]], Generic[T]):
    """Standardized response envelope for paginated results."""
    pass
