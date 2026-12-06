"""Utilitas file: pembacaan upload dengan batas ukuran, sanitasi nama file, header download."""
import os
import re
from urllib.parse import quote

from fastapi import UploadFile

import config
from services.errors import PayloadTooLarge


def extension_of(filename: str) -> str:
    return os.path.splitext(filename or "")[1].lower()


def sanitize_filename(name: str, default: str = "file") -> str:
    """Ambil basename saja, buang karakter kontrol & pemisah path, batasi panjang."""
    name = (name or "").replace("\\", "/").split("/")[-1]
    name = re.sub(r"[\x00-\x1f\x7f\"]", "", name).strip().strip(".")
    return name[:120] or default


def read_upload(upload: UploadFile, max_bytes: int) -> bytes:
    """Baca upload maksimal max_bytes (+1 untuk mendeteksi kelebihan) agar memori tidak membengkak."""
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise PayloadTooLarge(f"File exceeds the {max_bytes // (1024 * 1024)} MB size limit.")
    return data


def download_headers(filename: str) -> dict:
    ascii_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename) or "download"
    return {
        "Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename)}",
    }
