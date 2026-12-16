from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")

class BaseSchema(BaseModel):
    """所有响应模型的基类,可以将普通类装换为pydantic类"""
    model_config = ConfigDict(from_attributes=True)

class PageResult(BaseSchema, Generic[T]):
    """通用分页结果"""
    items: list[T]
    page: int
    page_size: int
    total: int