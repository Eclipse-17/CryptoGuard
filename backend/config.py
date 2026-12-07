"""Konfigurasi terpusat CryptoGuard. Nilai bisa di-override lewat environment variable."""
import os

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

FRONTEND_DIR = Path(
    os.getenv(
        "CRYPTOGUARD_FRONTEND_DIR",
        BASE_DIR.parent / "frontend"
    )
)

if os.getenv("VERCEL"):
    DB_PATH = Path("/tmp/cryptoguard.db")
else:
    DB_PATH = Path(
        os.getenv(
            "CRYPTOGUARD_DB",
            BASE_DIR / "data" / "cryptoguard.db"
        )
    )

APP_VERSION = "1.0.0"

# --- Kriptografi (lihat services/key_manager.py) ---
PBKDF2_ITERATIONS = 600_000      # rekomendasi OWASP 2023 untuk PBKDF2-HMAC-SHA256
SALT_SIZE = 16                   # byte
NONCE_SIZE = 12                  # byte (96 bit, ukuran standar GCM)
TAG_SIZE = 16                    # byte (128 bit)
KEY_SIZE = 32                    # byte (256 bit -> AES-256)

# --- Batas input ---
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 1024
MAX_TEXT_BYTES = 1 * 1024 * 1024                              # 1 MiB plaintext
MAX_IMAGE_BYTES = int(os.getenv("CRYPTOGUARD_MAX_IMAGE_MB", "10")) * 1024 * 1024
MAX_IMAGE_PIXELS = 50_000_000    # proteksi decompression bomb
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_IMAGE_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
ENCRYPTED_EXTENSION = ".cgenc"

CORS_ORIGIN_REGEX = os.getenv(
    "CRYPTOGUARD_CORS_REGEX", r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
)
