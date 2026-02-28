from fastapi import APIRouter, HTTPException, Header, Request, Depends, Query
from typing import Optional, List
from datetime import datetime, timedelta

from app.api.v2 import models
from app.db.database import db
from app.core.auth import get_current_user
from app.core.rate_limit import limiter

router = APIRouter()


@router.post("/tasks", response_model=models.Task, status_code=201)
@limiter.limit("10/minute")
async def create_task(
        request: Request,
        task: models.TaskCreate,
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
        current_user: dict = Depends(get_current_user)
):
    """Создание задачи с поддержкой приоритетов"""
    if idempotency_key:
        existing = db.check_idempotency_key(f"v2_{idempotency_key}")
        if existing:
            return existing

    task_data = task.dict()
    task_data["user_id"] = current_user["user_id"]

    new_task = db.save_task(task_data)

    if idempotency_key:
        db.save_idempotency_key(f"v2_{idempotency_key}", new_task)

    return new_task


@router.get("/tasks", response_model=models.TasksList)
@limiter.limit("30/minute")
async def get_tasks(
        request: Request,
        skip: int = 0,
        limit: int = 10,
        priority: Optional[int] = Query(None, ge=1, le=5),  # НОВЫЙ ПАРАМЕТР
        sort_by: str = Query("created_at", regex="^(created_at|priority|title)$"),  # НОВЫЙ ПАРАМЕТР
        current_user: dict = Depends(get_current_user)
):
    """Получение задач с фильтрацией и сортировкой"""
    tasks = db.get_tasks(skip=skip, limit=limit)

    # Фильтруем по пользователю
    user_tasks = [t for t in tasks if t.get("user_id") == current_user["user_id"]]

    # Фильтрация по приоритету
    if priority:
        user_tasks = [t for t in user_tasks if t.get("priority", 1) == priority]

    # Сортировка
    reverse = sort_by == "priority"  # Для приоритета сортируем по убыванию
    user_tasks.sort(key=lambda x: x.get(sort_by, ""), reverse=reverse)

    return models.TasksList(
        items=user_tasks,
        total=len(user_tasks),
        skip=skip,
        limit=limit
    )


@router.get("/tasks/{task_id}", response_model=models.Task)
@limiter.limit("30/minute")
async def get_task(
        request: Request,
        task_id: str,
        current_user: dict = Depends(get_current_user)
):
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if task.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Нет доступа к этой задаче")

    # Добавляем priority по умолчанию для старых задач
    if "priority" not in task:
        task["priority"] = 1

    return task


@router.patch("/tasks/{task_id}", response_model=models.Task)
@limiter.limit("20/minute")
async def update_task(
        request: Request,
        task_id: str,
        task_update: models.TaskUpdate,
        current_user: dict = Depends(get_current_user)
):
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if task.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Нет доступа к этой задаче")

    update_data = {k: v for k, v in task_update.dict().items() if v is not None}
    updated_task = db.update_task(task_id, update_data)

    return updated_task


@router.delete("/tasks/{task_id}", status_code=204)
@limiter.limit("10/minute")
async def delete_task(
        request: Request,
        task_id: str,
        current_user: dict = Depends(get_current_user)
):
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if task.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Нет доступа к этой задаче")

    if not db.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")

    return None