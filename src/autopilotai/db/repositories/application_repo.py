import json
import logging
from datetime import datetime
from typing import Optional
from ..database import Database
from autopilotai.schemas import ApplicationState
from autopilotai.config.constants import ApplicationStatus, ApplicationFlowState

logger = logging.getLogger(__name__)


class ApplicationRepository:
    def __init__(self, db: Database):
        self.db = db

    async def create_application(self, state: ApplicationState) -> int:
        cursor = await self.db.execute(
            """
            INSERT INTO applications
            (job_id, platform, status, flow_state, current_step, steps_completed,
             error_log, retry_count, resume_path, notes, started_at, updated_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                state.job_id, state.platform, state.status.value, state.flow_state.value,
                state.current_step, json.dumps(state.steps_completed),
                json.dumps([e.model_dump() for e in state.error_log]),
                state.retry_count, state.resume_path, state.notes,
                state.started_at.isoformat(), state.updated_at.isoformat(),
                state.completed_at.isoformat() if state.completed_at else None,
            ),
        )
        return cursor.lastrowid

    async def update_state(self, app_id: int, state: ApplicationState) -> None:
        await self.db.execute(
            """
            UPDATE applications SET
            status=?, flow_state=?, current_step=?, steps_completed=?,
            error_log=?, retry_count=?, resume_path=?, notes=?,
            updated_at=?, completed_at=?
            WHERE id=?
            """,
            (
                state.status.value, state.flow_state.value, state.current_step,
                json.dumps(state.steps_completed),
                json.dumps([e.model_dump() for e in state.error_log]),
                state.retry_count, state.resume_path, state.notes,
                state.updated_at.isoformat(),
                state.completed_at.isoformat() if state.completed_at else None,
                app_id,
            ),
        )

    async def get_pending(self) -> list[dict]:
        return await self.db.fetch_all(
            "SELECT * FROM applications WHERE status = 'pending' ORDER BY started_at ASC"
        )

    async def get_failed_retryable(self, max_retries: int) -> list[dict]:
        return await self.db.fetch_all(
            "SELECT * FROM applications WHERE status = 'failed' AND retry_count < ?",
            (max_retries,),
        )

    async def get_by_job_id(self, job_id: str) -> Optional[dict]:
        return await self.db.fetch_one(
            "SELECT * FROM applications WHERE job_id = ? ORDER BY started_at DESC LIMIT 1",
            (job_id,),
        )

    async def count_by_status(self) -> dict:
        rows = await self.db.fetch_all(
            "SELECT status, COUNT(*) as count FROM applications GROUP BY status"
        )
        return {r["status"]: r["count"] for r in rows}

    async def get_recent(self, limit: int = 20) -> list[dict]:
        return await self.db.fetch_all(
            """
            SELECT a.*, j.title, j.company FROM applications a
            JOIN jobs j ON a.job_id = j.id
            ORDER BY a.started_at DESC LIMIT ?
            """,
            (limit,),
        )
