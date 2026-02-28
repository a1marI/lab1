from fastapi import APIRouter, HTTPException, Header, Request, Depends
from typing import Optional, List
from datetime import datetime, timedelta
import hashlib
import json

from app.api.v1 import models
from app.db.database import db
from app.core.auth import get_current_user
from app.core.rate_limit import limiter

router = APIRouter()


@router.post(
    "/tasks",
    response_model=models.Task,
    status_code=201,
    summary="Создать новую задачу",
    description="Создает новую задачу с указанными параметрами"
)
@limiter.limit("10/minute")
async def create_task(
        request: Request,
        task: models.TaskCreate,
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
        current_user: dict = Depends(get_current_user)
):
    """
    Создание новой задачи с поддержкой идемпотентности.

    - **idempotency-key**: Уникальный ключ для предотвращения дубликатов
    - **title**: Название задачи (обязательно)
    - **description**: Описание задачи (опционально)
    - **completed**: Статус выполнения (по умолчанию false)
    """
    # Проверка ключа идемпотентности
    if idempotency_key:
        existing = db.check_idempotency_key(idempotency_key)
        if existing:
            return existing

    # Добавляем пользователя в задачу
    task_data = task.dict()
    task_data["user_id"] = current_user["user_id"]

    # Создание задачи
    new_task = db.save_task(task_data)

    # Сохраняем ключ идемпотентности
    if idempotency_key:
        db.save_idempotency_key(idempotency_key, new_task)

    return new_task


@router.get(
    "/tasks",
    response_model=models.TasksList,
    summary="Получить список задач",
    description="Возвращает список задач с пагинацией"
)
@limiter.limit("30/minute")
async def get_tasks(
        request: Request,
        skip: int = 0,
        limit: int = 10,
        current_user: dict = Depends(get_current_user)
):
    """
    Получение списка задач с поддержкой пагинации.

    - **skip**: Количество пропускаемых записей
    - **limit**: Максимальное количество записей
    """
    tasks = db.get_tasks(skip=skip, limit=limit)

    # Фильтруем задачи текущего пользователя
    user_tasks = [t for t in tasks if t.get("user_id") == current_user["user_id"]]

    return models.TasksList(
        items=user_tasks,
        total=len(user_tasks),
        skip=skip,
        limit=limit
    )


@router.get(
    "/tasks/{task_id}",
    response_model=models.Task,
    summary="Получить задачу по ID",
    description="Возвращает информацию о конкретной задаче"
)
@limiter.limit("30/minute")
async def get_task(
        request: Request,
        task_id: str,
        current_user: dict = Depends(get_current_user)
):
    """
    Получение информации о задаче по её идентификатору.
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if task.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Нет доступа к этой задаче")

    return task


@router.patch(
    "/tasks/{task_id}",
    response_model=models.Task,
    summary="Обновить задачу",
    description="Обновляет существующую задачу"
)
@limiter.limit("20/minute")
async def update_task(
        request: Request,
        task_id: str,
        task_update: models.TaskUpdate,
        current_user: dict = Depends(get_current_user)
):
    """
    Обновление существующей задачи.
    Можно обновлять только переданные поля.
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if task.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Нет доступа к этой задаче")

    # Обновляем только переданные поля
    update_data = {k: v for k, v in task_update.dict().items() if v is not None}
    updated_task = db.update_task(task_id, update_data)

    return updated_task


@router.delete(
    "/tasks/{task_id}",
    status_code=204,
    summary="Удалить задачу",
    description="Удаляет существующую задачу"
)
@limiter.limit("10/minute")
async def delete_task(
        request: Request,
        task_id: str,
        current_user: dict = Depends(get_current_user)
):
    """
    Удаление задачи по идентификатору.
    """
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if task.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Нет доступа к этой задаче")

    if not db.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")

    return None