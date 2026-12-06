"""Validasi input: password, teks, dan file gambar."""
import io

from PIL import Image, UnidentifiedImageError

import config
from services.errors import PayloadTooLarge, UnsupportedMedia, ValidationFailed
from utils.file_handler import extension_of

Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS


def validate_password(password: str, *, for_encryption: bool) -> None:
    if not password:
        raise ValidationFailed("Password is required.")
    if len(password) > config.MAX_PASSWORD_LENGTH:
        raise ValidationFailed(f"Password is too long (max {config.MAX_PASSWORD_LENGTH} characters).")
    # Aturan panjang minimum hanya saat enkripsi; saat dekripsi password apa pun boleh dicoba.
    if for_encryption and len(password) < config.MIN_PASSWORD_LENGTH:
        raise ValidationFailed(f"Password must be at least {config.MIN_PASSWORD_LENGTH} characters.")


def validate_text(text: str) -> bytes:
    if text is None or text.strip() == "":
        raise ValidationFailed("Text must not be empty.")
    data = text.encode("utf-8")
    if len(data) > config.MAX_TEXT_BYTES:
        raise PayloadTooLarge(f"Text is too large (max {config.MAX_TEXT_BYTES // 1024} KB).")
    return data


def validate_image_bytes(data: bytes, filename: str) -> dict:
    """Pastikan data benar-benar gambar PNG/JPEG/WEBP (diperiksa dari ISI file, bukan hanya ekstensi)."""
    if not data:
        raise ValidationFailed("The file is empty.")
    if len(data) > config.MAX_IMAGE_BYTES:
        raise PayloadTooLarge(f"File exceeds the {config.MAX_IMAGE_BYTES // (1024 * 1024)} MB size limit.")
    ext = extension_of(filename)
    if ext not in config.ALLOWED_IMAGE_EXTENSIONS:
        raise UnsupportedMedia("Unsupported file type. Use PNG, JPG, JPEG, or WEBP.")
    return inspect_image(data)


def inspect_image(data: bytes) -> dict:
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt, size, mode = img.format, img.size, img.mode
            img.verify()  # memeriksa integritas struktur file
    except Image.DecompressionBombError:
        raise UnsupportedMedia("Image dimensions are too large.")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise UnsupportedMedia("The file is not a valid image or is corrupted.")
    if fmt not in config.ALLOWED_IMAGE_FORMATS:
        raise UnsupportedMedia("Unsupported image format. Use PNG, JPG, JPEG, or WEBP.")
    return {"format": fmt, "mime": config.ALLOWED_IMAGE_FORMATS[fmt],
            "width": size[0], "height": size[1], "mode": mode}
