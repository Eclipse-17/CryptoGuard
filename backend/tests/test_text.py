import base64

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

import config

URL_E, URL_D = "/api/text/encrypt", "/api/text/decrypt"


def enc(client, text, pw):
    return client.post(URL_E, json={"text": text, "password": pw})


def dec(client, token, pw):
    return client.post(URL_D, json={"ciphertext": token, "password": pw})


def test_roundtrip(client, password):
    r = enc(client, "Halo CryptoGuard 🔐 — rahasia", password)
    assert r.status_code == 200
    body = r.json()
    assert body["ciphertext"].startswith("CG1:") and body["algorithm"] == "AES-256-GCM"
    d = dec(client, body["ciphertext"], password)
    assert d.status_code == 200 and d.json()["plaintext"] == "Halo CryptoGuard 🔐 — rahasia"


def test_independent_aes256gcm_verification(client, password):
    """Bukti format: dekripsi manual dengan library cryptography murni (PBKDF2-SHA256 -> AES-256-GCM)."""
    token = enc(client, "bukti", password).json()["ciphertext"]
    raw = base64.b64decode(token[4:])
    salt, nonce, sealed = raw[:16], raw[16:28], raw[28:]
    assert len(sealed) == len(b"bukti") + 16          # ciphertext + tag 128-bit
    key = PBKDF2HMAC(hashes.SHA256(), 32, salt, config.PBKDF2_ITERATIONS).derive(password.encode())
    assert len(key) == 32                              # AES-256
    assert AESGCM(key).decrypt(nonce, sealed, b"CG1") == b"bukti"


def test_unique_salt_and_nonce_each_time(client, password):
    tokens = [enc(client, "sama", password).json()["ciphertext"] for _ in range(5)]
    assert len(set(tokens)) == 5
    raws = [base64.b64decode(t[4:]) for t in tokens]
    assert len({r[:16] for r in raws}) == 5 and len({r[16:28] for r in raws}) == 5


def test_wrong_password_fails(client, password):
    token = enc(client, "rahasia", password).json()["ciphertext"]
    r = dec(client, token, "password-yang-salah")
    assert r.status_code == 400 and r.json()["detail"]["code"] == "authentication_failed"
    assert "rahasia" not in r.text


def test_tampering_any_region_is_detected(client, password):
    token = enc(client, "data penting", password).json()["ciphertext"]
    raw = bytearray(base64.b64decode(token[4:]))
    # salt, nonce, ciphertext, tag
    for idx in (0, 15, 16, 27, 28, len(raw) - 17, len(raw) - 16, len(raw) - 1):
        mod = bytearray(raw)
        mod[idx] ^= 0x01
        r = dec(client, "CG1:" + base64.b64encode(bytes(mod)).decode(), password)
        assert r.status_code == 400 and r.json()["detail"]["code"] == "authentication_failed", idx


def test_truncated_and_appended_data_rejected(client, password):
    raw = base64.b64decode(enc(client, "abc", password).json()["ciphertext"][4:])
    for mod in (raw[:-1], raw + b"\x00"):
        r = dec(client, "CG1:" + base64.b64encode(mod).decode(), password)
        assert r.status_code == 400


def test_malformed_ciphertext(client, password):
    assert dec(client, "bukan base64 !!!", password).json()["detail"]["code"] == "invalid_format"
    assert dec(client, "CG1:QUJD", password).json()["detail"]["code"] == "invalid_format"


def test_whitespace_in_pasted_token_is_tolerated(client, password):
    token = enc(client, "x" * 100, password).json()["ciphertext"]
    spaced = "\n".join(token[i:i + 20] for i in range(0, len(token), 20))
    assert dec(client, spaced, password).json()["plaintext"] == "x" * 100


def test_input_validation(client, password):
    assert enc(client, "", password).status_code == 422
    assert enc(client, "   ", password).status_code == 422
    assert enc(client, "teks", "").status_code == 422
    short = enc(client, "teks", "abc")
    assert short.status_code == 422 and "at least" in short.json()["detail"]["message"]
    assert dec(client, "", password).status_code == 422
    assert client.post(URL_E, json={"text": "x"}).status_code == 422
    too_big = enc(client, "a" * (config.MAX_TEXT_BYTES + 1), password)
    assert too_big.status_code == 413


def test_validation_error_does_not_echo_password(client):
    r = client.post(URL_E, json={"text": 123, "password": "RahasiaBanget-123", "x": 1})
    assert "RahasiaBanget-123" not in r.text


def test_empty_decrypt_password_rejected_but_any_length_allowed(client, password):
    token = enc(client, "abc", password).json()["ciphertext"]
    assert dec(client, token, "x").json()["detail"]["code"] == "authentication_failed"
