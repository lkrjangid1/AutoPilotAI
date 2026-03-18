import json
import logging
from datetime import datetime
from ..database import Database
from autopilotai.schemas import ApplicationStats, DailyCount

logger = logging.getLogger(__name__)


class AnalyticsRepository:
    def __init__(self, db: Database):
        self.db = db

    async def record_event(self, event_type: str, data: dict) -> None:
        await self.db.execute(
            "INSERT INTO analytics_events (event_type, data, timestamp) VALUES (?, ?, ?)",
            (event_type, json.dumps(data), datetime.utcnow().isoformat()),
        )

    async def get_stats(self) -> ApplicationStats:
        counts = await self.db.fetch_all(
            "SELECT status, COUNT(*) as count FROM applications GROUP BY status"
        )
        stats_map = {r["status"]: r["count"] for r in counts}
        total_found = await self.db.fetch_scalar("SELECT COUNT(*) FROM jobs") or 0
        return ApplicationStats(
            total_found=total_found,
            total_applied=sum(stats_map.get(s, 0) for s in ["completed", "failed", "in_progress"]),
            successful=stats_map.get("completed", 0),
            failed=stats_map.get("failed", 0),
            pending=stats_map.get("pending", 0),
            skipped=stats_map.get("skipped", 0),
            duplicates_avoided=stats_map.get("duplicate", 0),
        )

    async def get_daily_counts(self, days: int = 7) -> list[DailyCount]:
        rows = await self.db.fetch_all(
            """
            SELECT DATE(started_at) as date,
                   COUNT(*) as applied,
                   SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) as successful,
                   SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) as failed
            FROM applications
            WHERE started_at >= datetime('now', ?)
            GROUP BY DATE(started_at)
            ORDER BY date DESC
            """,
            (f"-{days} days",),
        )
        return [DailyCount(date=r["date"], applied=r["applied"],
                           successful=r["successful"], failed=r["failed"])
                for r in rows]
