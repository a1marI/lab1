from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class TaskBase(BaseModel):
    title: str = Field(..., description="Название задачи", min_length=1, max_length=100)
    description: Optional[str] = Field(None, description="Описание задачи")
    completed: bool = Field(False, description="Статус выполнения")
    priority: int = Field(1, description="Приоритет задачи (1-5)", ge=1, le=5)  # НОВОЕ ПОЛЕ


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=1, le=5)  # НОВОЕ ПОЛЕ


class Task(TaskBase):
    id: str = Field(..., description="Уникальный идентификатор")
    created_at: datetime = Field(..., description="Дата создания")
    updated_at: datetime = Field(..., description="Дата последнего обновления")
    user_id: int = Field(..., description="ID пользователя")  # НОВОЕ ПОЛЕ

    class Config:
        from_attributes = True


class TasksList(BaseModel):
    items: List[Task]
    total: int
    skip: int
    limit: int