"""Enkripsi/dekripsi teks dengan AES-256-GCM (library `cryptography`, tidak ada algoritma buatan sendiri).

Format token (versi 1):
    "CG1:" + Base64( salt[16] || nonce[12] || ciphertext || tag[16] )
`AESGCM.encrypt` mengembalikan ciphertext||tag. Prefix "CG1" ikut diautentikasi sebagai AAD,
sehingga perubahan pada versi/header juga membuat dekripsi gagal.
"""
import base64
import binascii

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import config
from services import key_manager
from services.errors import AuthenticationFailed, InvalidFormat

PREFIX = "CG1:"
AAD = b"CG1"


def encrypt_text(plaintext: bytes, password: str) -> dict:
    salt = key_manager.generate_salt()
    nonce = key_manager.generate_nonce()
    key = key_manager.derive_key(password, salt)
    sealed = AESGCM(key).encrypt(nonce, plaintext, AAD)  # ciphertext || tag
    payload = salt + nonce + sealed
    return {
        "ciphertext": PREFIX + base64.b64encode(payload).decode("ascii"),
        "payload_bytes": len(payload),
        "nonce_hex": nonce.hex(),
    }


def decrypt_text(token: str, password: str) -> dict:
    token = "".join((token or "").split())  # buang spasi/newline hasil copy-paste
    if token.startswith(PREFIX):
        token = token[len(PREFIX):]
    try:
        payload = base64.b64decode(token, validate=True)
    except (binascii.Error, ValueError):
        raise InvalidFormat("Invalid ciphertext (not a CryptoGuard Base64 token).")
    minimum = config.SALT_SIZE + config.NONCE_SIZE + config.TAG_SIZE
    if len(payload) < minimum:
        raise InvalidFormat("Ciphertext is too short or corrupted.")

    salt = payload[: config.SALT_SIZE]
    nonce = payload[config.SALT_SIZE: config.SALT_SIZE + config.NONCE_SIZE]
    sealed = payload[config.SALT_SIZE + config.NONCE_SIZE:]
    key = key_manager.derive_key(password, salt)
    try:
        plaintext = AESGCM(key).decrypt(nonce, sealed, AAD)
    except InvalidTag:
        raise AuthenticationFailed()
    try:
        text = plaintext.decode("utf-8")
    except UnicodeDecodeError:
        raise InvalidFormat("Decrypted data is not valid UTF-8 text.")
    return {"plaintext": text, "payload_bytes": len(plaintext), "nonce_hex": nonce.hex()}
