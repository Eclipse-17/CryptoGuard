"""Manajemen kunci: derivasi kunci AES-256 dari password memakai PBKDF2-HMAC-SHA256.

Password TIDAK pernah disimpan. Kunci hanya hidup di memori selama satu operasi.
Salt dan nonce dibuat acak (os.urandom / CSPRNG) pada SETIAP proses enkripsi.
"""
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

import config


def generate_salt() -> bytes:
    return os.urandom(config.SALT_SIZE)


def generate_nonce() -> bytes:
    return os.urandom(config.NONCE_SIZE)


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=config.KEY_SIZE,
        salt=salt,
        iterations=config.PBKDF2_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))
