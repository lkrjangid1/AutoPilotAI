import json
import logging
from pathlib import Path
from urllib.parse import urlparse
from autopilotai.security import EncryptionManager

logger = logging.getLogger(__name__)


class SessionManager:
    def __init__(self, cookies_dir: Path, encryption_manager: EncryptionManager):
        self.cookies_dir = cookies_dir
        self.encryption = encryption_manager
        self.cookies_dir.mkdir(parents=True, exist_ok=True)

    def _session_path(self, domain: str) -> Path:
        safe_domain = domain.replace(".", "_").replace("/", "_")
        return self.cookies_dir / f"{safe_domain}_state.json"

    async def store_session(self, domain: str, context) -> None:
        path = self._session_path(domain)
        state = await context.storage_state()
        encrypted = self.encryption.encrypt(json.dumps(state))
        path.write_text(encrypted)
        logger.info(f"Session stored for {domain}")

    async def load_session(self, browser, domain: str):
        path = self._session_path(domain)
        if not path.exists():
            return await browser.new_context()
        try:
            encrypted = path.read_text()
            state = json.loads(self.encryption.decrypt(encrypted))
            context = await browser.new_context(storage_state=state)
            logger.info(f"Session loaded for {domain}")
            return context
        except Exception as e:
            logger.warning(f"Failed to load session for {domain}: {e}")
            return await browser.new_context()

    def _load_session_state(self, domain: str) -> dict | None:
        """Return the decrypted storage state dict, or None on failure."""
        path = self._session_path(domain)
        if not path.exists():
            return None
        try:
            encrypted = path.read_text()
            return json.loads(self.encryption.decrypt(encrypted))
        except Exception as e:
            logger.warning(f"Failed to read session state for {domain}: {e}")
            return None

    def has_session(self, domain: str) -> bool:
        return self._session_path(domain).exists()

    def clear_session(self, domain: str) -> None:
        path = self._session_path(domain)
        if path.exists():
            path.unlink()
            logger.info(f"Session cleared for {domain}")

    @staticmethod
    def extract_domain(url: str) -> str:
        parsed = urlparse(url)
        return parsed.netloc.replace("www.", "")
