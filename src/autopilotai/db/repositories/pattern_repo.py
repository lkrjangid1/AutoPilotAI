import json
import logging
from datetime import datetime
from typing import Optional
from ..database import Database
from autopilotai.schemas import SelectorPattern, WorkflowPattern

logger = logging.getLogger(__name__)


class PatternRepository:
    def __init__(self, db: Database):
        self.db = db

    async def save_pattern(self, pattern: SelectorPattern) -> None:
        now = datetime.utcnow().isoformat()
        await self.db.execute(
            """
            INSERT INTO patterns
            (domain, page_type, element_purpose, selector, fallback_selectors, success_count,
             fail_count, last_verified, version, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(domain, page_type, element_purpose)
            DO UPDATE SET selector=excluded.selector, fallback_selectors=excluded.fallback_selectors,
            version=excluded.version, updated_at=excluded.updated_at
            """,
            (
                pattern.domain, pattern.page_type, pattern.element_purpose,
                pattern.selector, json.dumps(pattern.fallback_selectors),
                pattern.success_count, pattern.fail_count,
                pattern.last_verified.isoformat() if pattern.last_verified else None,
                pattern.version, now, now,
            ),
        )

    async def get_pattern(self, domain: str, page_type: str, element_purpose: str) -> Optional[SelectorPattern]:
        row = await self.db.fetch_one(
            "SELECT * FROM patterns WHERE domain=? AND page_type=? AND element_purpose=?",
            (domain, page_type, element_purpose),
        )
        return self._row_to_pattern(row) if row else None

    async def get_domain_patterns(self, domain: str) -> list[SelectorPattern]:
        rows = await self.db.fetch_all(
            "SELECT * FROM patterns WHERE domain = ?", (domain,)
        )
        return [self._row_to_pattern(r) for r in rows]

    async def increment_success(self, domain: str, page_type: str, element_purpose: str) -> None:
        await self.db.execute(
            "UPDATE patterns SET success_count = success_count + 1, last_verified = ?, updated_at = ? "
            "WHERE domain=? AND page_type=? AND element_purpose=?",
            (datetime.utcnow().isoformat(), datetime.utcnow().isoformat(), domain, page_type, element_purpose),
        )

    async def increment_fail(self, domain: str, page_type: str, element_purpose: str) -> None:
        await self.db.execute(
            "UPDATE patterns SET fail_count = fail_count + 1, updated_at = ? "
            "WHERE domain=? AND page_type=? AND element_purpose=?",
            (datetime.utcnow().isoformat(), domain, page_type, element_purpose),
        )

    async def save_workflow(self, workflow: WorkflowPattern) -> None:
        now = datetime.utcnow().isoformat()
        await self.db.execute(
            """
            INSERT INTO workflows (domain, steps, version, last_success, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(domain)
            DO UPDATE SET steps=excluded.steps, version=excluded.version,
            last_success=excluded.last_success, updated_at=excluded.updated_at
            """,
            (
                workflow.domain, json.dumps(workflow.steps), workflow.version,
                workflow.last_success.isoformat() if workflow.last_success else None,
                now, now,
            ),
        )

    async def get_workflow(self, domain: str) -> Optional[WorkflowPattern]:
        row = await self.db.fetch_one("SELECT * FROM workflows WHERE domain = ?", (domain,))
        if not row:
            return None
        return WorkflowPattern(
            id=row["id"],
            domain=row["domain"],
            steps=json.loads(row.get("steps") or "[]"),
            version=row["version"],
        )

    def _row_to_pattern(self, row: dict) -> SelectorPattern:
        return SelectorPattern(
            id=row["id"],
            domain=row["domain"],
            page_type=row["page_type"],
            element_purpose=row["element_purpose"],
            selector=row["selector"],
            fallback_selectors=json.loads(row.get("fallback_selectors") or "[]"),
            success_count=row["success_count"],
            fail_count=row["fail_count"],
            last_verified=datetime.fromisoformat(row["last_verified"]) if row.get("last_verified") else None,
            version=row["version"],
        )
