"""Тесты шифрования."""

import tempfile
from pathlib import Path

import pytest

from clipsync.crypto_utils import ClientCrypto, create_key_file, load_key


def test_encrypt_decrypt():
    with tempfile.TemporaryDirectory() as d:
        key_path = Path(d) / "key.enc"
        key = create_key_file(path=key_path, password=None)
        assert key is not None
        crypto = ClientCrypto(key=key)
        data = b"secret text"
        encrypted = crypto.encrypt(data)
        assert encrypted != data
        decrypted = crypto.decrypt(encrypted)
        assert decrypted == data


def test_key_from_password():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "key"
        key = create_key_file(path=path, password="testpass123")
        assert key is not None
        loaded = load_key(path=path, password="testpass123")
        assert loaded == key
        crypto = ClientCrypto(key=loaded)
        assert crypto.decrypt(crypto.encrypt(b"x")) == b"x"
