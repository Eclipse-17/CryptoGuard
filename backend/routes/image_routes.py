import time
from urllib.parse import quote

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import Response

import config
from services import history_store, image_crypto
from services.errors import CryptoGuardError
from utils import validator
from utils.file_handler import download_headers, read_upload, sanitize_filename

router = APIRouter(prefix="/api/image", tags=["image"])


def _log(operation, started, *, status, label=None, size=None, nonce=None, error=None):
    history_store.log_activity(
        kind="image", operation=operation, status=status, label=label, size_bytes=size, nonce_hex=nonce,
        duration_ms=round((time.perf_counter() - started) * 1000, 2), error_code=error)


def _meta_headers(name, original_size, output_size, info) -> dict:
    return {
        "X-CG-Original-Name": quote(name),
        "X-CG-Original-Size": str(original_size),
        "X-CG-Output-Size": str(output_size),
        "X-CG-Width": str(info["width"]),
        "X-CG-Height": str(info["height"]),
        "X-CG-Mode": info["mode"],
        "X-CG-Format": info["format"],
    }


@router.post("/encrypt")
def encrypt(file: UploadFile = File(...), password: str = Form(...)):
    started = time.perf_counter()
    label = sanitize_filename(file.filename, "image")
    try:
        validator.validate_password(password, for_encryption=True)
        data = read_upload(file, config.MAX_IMAGE_BYTES)
        result = image_crypto.encrypt_image(data, file.filename or "", password)
    except CryptoGuardError as exc:
        _log("encrypt", started, status="failed", label=label, error=exc.code)
        raise
    _log("encrypt", started, status="success", label=label, size=len(data), nonce=result["nonce_hex"])
    out_name = result["name"] + config.ENCRYPTED_EXTENSION
    headers = {**download_headers(out_name),
               **_meta_headers(result["name"], len(data), len(result["container"]), result["info"])}
    return Response(content=result["container"], media_type="application/octet-stream", headers=headers)


@router.post("/decrypt")
def decrypt(file: UploadFile = File(...), password: str = Form(...)):
    started = time.perf_counter()
    label = sanitize_filename(file.filename, "container")
    try:
        validator.validate_password(password, for_encryption=False)
        # container sedikit lebih besar dari gambar (header + metadata + tag)
        data = read_upload(file, config.MAX_IMAGE_BYTES + 4096)
        result = image_crypto.decrypt_image(data, password)
    except CryptoGuardError as exc:
        _log("decrypt", started, status="failed", label=label, error=exc.code)
        raise
    _log("decrypt", started, status="success", label=result["name"], size=len(result["image"]),
         nonce=result["nonce_hex"])
    headers = {**download_headers(result["name"]),
               **_meta_headers(result["name"], len(result["image"]), len(data), result["info"])}
    return Response(content=result["image"], media_type=result["info"]["mime"], headers=headers)
