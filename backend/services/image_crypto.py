"""Enkripsi/dekripsi file gambar dengan AES-256-GCM.

Container `.cgenc` (versi 1):
    MAGIC "CGENC1"[6] || salt[16] || nonce[12] || ciphertext || tag[16]
MAGIC diautentikasi sebagai AAD. Plaintext yang dienkripsi:
    meta_len[2, big-endian] || meta JSON (nama file asli + mime) || byte gambar asli
Nama file asli ikut terenkripsi, sehingga file .cgenc tidak membocorkan nama/jenis gambar.
Gambar TIDAK di-decode ulang/di-encode ulang: hasil dekripsi identik bit-per-bit dengan file asli.
"""
import json
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import config
from services import key_manager
from services.errors import AuthenticationFailed, InvalidFormat
from utils import validator
from utils.file_handler import sanitize_filename

MAGIC = b"CGENC1"


def encrypt_image(data: bytes, filename: str, password: str) -> dict:
    info = validator.validate_image_bytes(data, filename)
    name = sanitize_filename(filename, "image")
    meta = json.dumps({"name": name, "mime": info["mime"]}, separators=(",", ":")).encode("utf-8")
    plaintext = struct.pack(">H", len(meta)) + meta + data

    salt = key_manager.generate_salt()
    nonce = key_manager.generate_nonce()
    key = key_manager.derive_key(password, salt)
    sealed = AESGCM(key).encrypt(nonce, plaintext, MAGIC)
    container = MAGIC + salt + nonce + sealed
    return {"container": container, "nonce_hex": nonce.hex(), "name": name, "info": info}


def decrypt_image(container: bytes, password: str) -> dict:
    header = len(MAGIC) + config.SALT_SIZE + config.NONCE_SIZE
    if not container:
        raise InvalidFormat("The file is empty.")
    if not container.startswith(MAGIC):
        raise InvalidFormat("Not a CryptoGuard encrypted file (.cgenc).")
    if len(container) < header + config.TAG_SIZE + 2:
        raise InvalidFormat("The .cgenc file is too short or corrupted.")

    salt = container[len(MAGIC): len(MAGIC) + config.SALT_SIZE]
    nonce = container[len(MAGIC) + config.SALT_SIZE: header]
    key = key_manager.derive_key(password, salt)
    try:
        plaintext = AESGCM(key).decrypt(nonce, container[header:], MAGIC)
    except InvalidTag:
        raise AuthenticationFailed()

    try:
        (meta_len,) = struct.unpack(">H", plaintext[:2])
        meta = json.loads(plaintext[2: 2 + meta_len].decode("utf-8"))
        image = plaintext[2 + meta_len:]
        name = sanitize_filename(str(meta.get("name", "")), "decrypted-image")
    except (struct.error, ValueError, UnicodeDecodeError, AttributeError):
        raise InvalidFormat("The .cgenc file structure is invalid.")

    info = validator.inspect_image(image)  # pertahanan tambahan: hasil harus berupa gambar valid
    return {"image": image, "name": name, "info": info, "nonce_hex": nonce.hex()}
