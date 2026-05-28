from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

DataType = TypeVar("DataType")


class AppBaseModel(BaseModel):
    """Base Pydantic model với config chung.

    from_attributes=True: cho phép tạo schema từ ORM object (model_validate(db_obj))
    """
    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(AppBaseModel, Generic[DataType]):
    """Response chuẩn cho list endpoints có phân trang."""
    items: list[DataType]
    total: int
    page: int
    page_size: int
    total_pages: int
