"""
Fernet symmetric encryption for storing DB connection credentials in memory.
Credentials are NEVER stored in plaintext — only as encrypted bytes.
The ENCRYPTION_KEY lives in .env and never leaves the server.
"""
import json
import base64
import os
from cryptography.fernet import Fernet, InvalidToken


def _get_fernet() -> Fernet:
    key = os.getenv("ENCRYPTION_KEY", "")
    if not key:
        # Auto-generate a key for the current process lifetime if not set.
        # This means restarts invalidate all sessions, which is fine.
        key = Fernet.generate_key().decode()
        os.environ["ENCRYPTION_KEY"] = key
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_credentials(data: dict) -> str:
    """Encrypt a dict of credentials to a URL-safe base64 string."""
    f = _get_fernet()
    plaintext = json.dumps(data).encode("utf-8")
    return f.encrypt(plaintext).decode("utf-8")


def decrypt_credentials(token: str) -> dict:
    """Decrypt an encrypted credentials token back to a dict."""
    try:
        f = _get_fernet()
        plaintext = f.decrypt(token.encode("utf-8"))
        return json.loads(plaintext.decode("utf-8"))
    except (InvalidToken, Exception) as e:
        raise ValueError(f"Failed to decrypt credentials: {str(e)}")


def generate_new_key() -> str:
    """Utility: generate a fresh Fernet key (run once, store in .env)."""
    return Fernet.generate_key().decode()
