import time

from fastapi import APIRouter
from pydantic import BaseModel, Field

from services import history_store, text_crypto
from services.errors import CryptoGuardError, ValidationFailed
from utils import validator

router = APIRouter(prefix="/api/text", tags=["text"])


class TextEncryptRequest(BaseModel):
    text: str
    password: str


class TextDecryptRequest(BaseModel):
    ciphertext: str = Field(max_length=3_000_000)
    password: str


def _log(operation, started, *, status, size=None, nonce=None, error=None):
    history_store.log_activity(
        kind="text", operation=operation, status=status, size_bytes=size, nonce_hex=nonce,
        duration_ms=round((time.perf_counter() - started) * 1000, 2), error_code=error)


@router.post("/encrypt")
def encrypt(req: TextEncryptRequest):
    started = time.perf_counter()
    try:
        validator.validate_password(req.password, for_encryption=True)
        data = validator.validate_text(req.text)
        result = text_crypto.encrypt_text(data, req.password)
    except CryptoGuardError as exc:
        _log("encrypt", started, status="failed", error=exc.code)
        raise
    _log("encrypt", started, status="success", size=len(data), nonce=result["nonce_hex"])
    return {"ciphertext": result["ciphertext"], "payload_bytes": result["payload_bytes"],
            "algorithm": "AES-256-GCM", "kdf": "PBKDF2-HMAC-SHA256"}


@router.post("/decrypt")
def decrypt(req: TextDecryptRequest):
    started = time.perf_counter()
    try:
        validator.validate_password(req.password, for_encryption=False)
        if not req.ciphertext.strip():
            raise ValidationFailed("Ciphertext must not be empty.")
        result = text_crypto.decrypt_text(req.ciphertext, req.password)
    except CryptoGuardError as exc:
        _log("decrypt", started, status="failed", error=exc.code)
        raise
    _log("decrypt", started, status="success", size=result["payload_bytes"], nonce=result["nonce_hex"])
    return {"plaintext": result["plaintext"], "payload_bytes": result["payload_bytes"],
            "algorithm": "AES-256-GCM"}
