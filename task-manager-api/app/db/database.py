from typing import Dict, List, Optional
from datetime import datetime
import uuid


# Имитация базы данных
class Database:
    def __init__(self):
        self.tasks = {}
        self.idempotency_keys = {}

    def save_task(self, task_data: dict) -> dict:
        task_id = str(uuid.uuid4())
        task = {
            "id": task_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            **task_data
        }
        self.tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> Optional[dict]:
        return self.tasks.get(task_id)

    def get_tasks(self, skip: int = 0, limit: int = 10) -> List[dict]:
        return list(self.tasks.values())[skip:skip + limit]

    def update_task(self, task_id: str, task_data: dict) -> Optional[dict]:
        if task_id in self.tasks:
            self.tasks[task_id].update(task_data)
            self.tasks[task_id]["updated_at"] = datetime.now().isoformat()
            return self.tasks[task_id]
        return None

    def delete_task(self, task_id: str) -> bool:
        if task_id in self.tasks:
            del self.tasks[task_id]
            return True
        return False

    def check_idempotency_key(self, key: str) -> Optional[dict]:
        """Проверка ключа идемпотентности"""
        return self.idempotency_keys.get(key)

    def save_idempotency_key(self, key: str, response: dict):
        """Сохранение результата по ключу идемпотентности"""
        self.idempotency_keys[key] = response


db = Database()