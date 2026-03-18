from __future__ import annotations
import base64
import logging
import os
from pathlib import Path
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

_KEY_FILE = Path("./data/.encryption_key")


class EncryptionManager:
    def __init__(self, key: str = ""):
        if key:
            # Ensure key is valid base64
            try:
                self._fernet = Fernet(key.encode() if isinstance(key, str) else key)
            except Exception:
                logger.warning("Invalid encryption key, generating new one")
                self._fernet = self._load_or_create_key()
        else:
            self._fernet = self._load_or_create_key()

    def _load_or_create_key(self) -> Fernet:
        _KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        if _KEY_FILE.exists():
            key = _KEY_FILE.read_bytes()
        else:
            key = Fernet.generate_key()
            _KEY_FILE.write_bytes(key)
            logger.info("Generated new encryption key")
        return Fernet(key)

    def encrypt(self, data: str) -> str:
        return self._fernet.encrypt(data.encode()).decode()

    def decrypt(self, data: str) -> str:
        return self._fernet.decrypt(data.encode()).decode()

    def encrypt_bytes(self, data: bytes) -> bytes:
        return self._fernet.encrypt(data)

    def decrypt_bytes(self, data: bytes) -> bytes:
        return self._fernet.decrypt(data)


_encryption_manager: EncryptionManager | None = None


def get_encryption_manager(key: str = "") -> EncryptionManager:
    global _encryption_manager
    if _encryption_manager is None:
        _encryption_manager = EncryptionManager(key)
    return _encryption_manager
