import json
import logging
from datetime import datetime
from typing import Optional
from ..database import Database
from autopilotai.schemas import UserProfile

logger = logging.getLogger(__name__)


class ProfileRepository:
    def __init__(self, db: Database):
        self.db = db

    async def save_profile(self, profile: UserProfile) -> None:
        now = datetime.utcnow().isoformat()
        existing = await self.db.fetch_scalar("SELECT COUNT(*) FROM profiles")
        if existing and existing > 0:
            await self.db.execute(
                "UPDATE profiles SET data = ?, updated_at = ? WHERE id = 1",
                (profile.model_dump_json(), now),
            )
        else:
            await self.db.execute(
                "INSERT INTO profiles (data, created_at, updated_at) VALUES (?, ?, ?)",
                (profile.model_dump_json(), now, now),
            )

    async def get_profile(self) -> Optional[UserProfile]:
        row = await self.db.fetch_one("SELECT data FROM profiles ORDER BY id DESC LIMIT 1")
        if not row:
            return None
        return UserProfile.model_validate_json(row["data"])
