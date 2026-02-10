"""Шифрование на стороне клиента (ключ только у пользователя)."""

import base64
import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def _default_key_path() -> Path:
    return Path.home() / ".clipsync" / "key.enc"


def derive_key(password: str, salt: bytes) -> bytes:
    """Получить ключ из пароля и соли."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))


def create_key_file(path: Optional[Path] = None, password: Optional[str] = None) -> bytes:
    """
    Создать файл с ключом. Если password задан — ключ выводится из пароля (key file = salt).
    Иначе генерируется случайный ключ и сохраняется в path.
    """
    path = path or _default_key_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    if password:
        salt = os.urandom(16)
        key = derive_key(password, salt)
        path.write_bytes(salt)
        return key
    else:
        key = Fernet.generate_key()
        path.write_bytes(key)
        return key


def load_key(path: Optional[Path] = None, password: Optional[str] = None) -> Optional[bytes]:
    """Загрузить ключ из файла или вывести из пароля."""
    path = path or _default_key_path()
    if not path.exists():
        return None

    data = path.read_bytes()
    if password:
        return derive_key(password, data)  # data = salt
    return data if len(data) == 44 else None  # Fernet key length


class ClientCrypto:
    """Шифрование/дешифрование контента клиента."""

    def __init__(self, key: Optional[bytes] = None, key_path: Optional[Path] = None, password: Optional[str] = None):
        raw = key or load_key(key_path, password)
        if raw and len(raw) == 44:
            self._fernet = Fernet(raw)
        else:
            self._fernet = None

    @property
    def enabled(self) -> bool:
        return self._fernet is not None

    def encrypt(self, data: bytes) -> bytes:
        if not self._fernet:
            return data
        return self._fernet.encrypt(data)

    def decrypt(self, data: bytes) -> bytes:
        if not self._fernet:
            return data
        try:
            return self._fernet.decrypt(data)
        except InvalidToken:
            return data  # возможно, уже расшифровано или старые записи
