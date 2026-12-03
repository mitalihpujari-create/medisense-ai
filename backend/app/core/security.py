"""Password hashing helpers for demo seeding and credential verification."""

import hashlib
import hmac
import secrets


def hash_password(raw_password: str, iterations: int = 210_000) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt.

    Never stores or returns plaintext passwords.
    """
    if not raw_password:
        raise ValueError("Password must not be empty.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        raw_password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(raw_password: str, stored_hash: str) -> bool:
    """Verify a candidate password against a stored PBKDF2-SHA256 hash."""
    try:
        algorithm, iter_str, salt, expected_hex = stored_hash.split("$", 3)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    computed = hashlib.pbkdf2_hmac(
        "sha256",
        raw_password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iter_str),
    ).hex()
    return hmac.compare_digest(computed, expected_hex)
