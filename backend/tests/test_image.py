import hashlib
import io
from urllib.parse import unquote

import pytest
from PIL import Image, UnidentifiedImageError

from tests.helpers import make_image

E_URL, D_URL = "/api/image/encrypt", "/api/image/decrypt"
MIME = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def upload_enc(client, data, name, pw, ctype="application/octet-stream"):
    return client.post(E_URL, files={"file": (name, data, ctype)}, data={"password": pw})


def upload_dec(client, data, pw, name="x.cgenc"):
    return client.post(D_URL, files={"file": (name, data, "application/octet-stream")}, data={"password": pw})


@pytest.mark.parametrize("fmt,name", [("PNG", "foto.png"), ("JPEG", "foto.jpg"), ("JPEG", "foto.jpeg"), ("WEBP", "foto.webp")])
def test_roundtrip_is_bit_exact(client, password, fmt, name):
    original = make_image(fmt)
    r = upload_enc(client, original, name, password)
    assert r.status_code == 200
    assert r.headers["content-disposition"].startswith("attachment")
    assert unquote(r.headers["x-cg-original-name"]) == name
    container = r.content

    # hasil enkripsi tidak boleh lagi terbaca sebagai gambar & tidak mengandung data asli
    with pytest.raises(UnidentifiedImageError):
        Image.open(io.BytesIO(container))
    assert original[:32] not in container and container.startswith(b"CGENC1")

    d = upload_dec(client, container, password, name + ".cgenc")
    assert d.status_code == 200
    assert hashlib.sha256(d.content).digest() == hashlib.sha256(original).digest()
    assert d.headers["content-type"] == MIME[fmt]
    assert f'filename="{name}"' in d.headers["content-disposition"]
    assert Image.open(io.BytesIO(d.content)).size == (64, 48)


def test_unique_output_each_time(client, password):
    img = make_image("PNG")
    a, b = (upload_enc(client, img, "a.png", password).content for _ in range(2))
    assert a != b and a[6:22] != b[6:22] and a[22:34] != b[22:34]  # salt & nonce berbeda


def test_wrong_password(client, password):
    container = upload_enc(client, make_image(), "a.png", password).content
    r = upload_dec(client, container, "salah-total-password")
    assert r.status_code == 400 and r.json()["detail"]["code"] == "authentication_failed"


def test_tampered_container_detected(client, password):
    container = bytearray(upload_enc(client, make_image(), "a.png", password).content)
    for idx in (2, 10, 25, 40, len(container) // 2, len(container) - 1):  # magic, salt, nonce, ct, tag
        mod = bytearray(container)
        mod[idx] ^= 0x80
        r = upload_dec(client, bytes(mod), password)
        assert r.status_code == 400, idx
        assert r.json()["detail"]["code"] in ("authentication_failed", "invalid_format")


def test_truncated_container(client, password):
    container = upload_enc(client, make_image(), "a.png", password).content
    assert upload_dec(client, container[:-5], password).status_code == 400
    assert upload_dec(client, container[:20], password).json()["detail"]["code"] == "invalid_format"


def test_decrypt_rejects_non_container_and_empty(client, password):
    assert upload_dec(client, make_image(), password).json()["detail"]["code"] == "invalid_format"
    assert upload_dec(client, b"", password).status_code == 400
    assert upload_dec(client, b"halo dunia", password).status_code == 400


def test_invalid_files_rejected(client, password):
    r = upload_enc(client, b"ini bukan gambar", "fake.png", password)
    assert r.status_code == 415
    assert upload_enc(client, b"", "empty.png", password).status_code == 422
    assert upload_enc(client, make_image(), "doc.pdf", password).status_code == 415
    assert upload_enc(client, make_image(), "noext", password).status_code == 415
    gif = io.BytesIO()
    Image.new("RGB", (8, 8)).save(gif, "GIF")
    assert upload_enc(client, gif.getvalue(), "anim.png", password).status_code == 415     # isi GIF, ekstensi PNG
    assert upload_enc(client, b"\x89PNG\r\n\x1a\n" + b"\x00" * 50, "trunc.png", password).status_code == 415


def test_size_limit(client, password):
    big = make_image("PNG") + b"\x00" * (2 * 1024 * 1024)  # batas test = 2 MB
    r = upload_enc(client, big, "big.png", password)
    assert r.status_code == 413 and r.json()["detail"]["code"] == "payload_too_large"


def test_password_rules(client, password):
    assert upload_enc(client, make_image(), "a.png", "pendek").status_code == 422
    r = client.post(E_URL, files={"file": ("a.png", make_image(), "image/png")})
    assert r.status_code == 422                                   # password tidak dikirim
    r = client.post(E_URL, data={"password": password})
    assert r.status_code == 422                                   # file tidak dikirim


def test_filename_is_sanitized_and_hidden_inside_container(client, password):
    img = make_image()
    r = upload_enc(client, img, "../..\\etc/pa sswd.png", password)
    assert r.status_code == 200
    assert b"sswd" not in r.content and b"etc" not in r.content   # nama file terenkripsi
    assert unquote(r.headers["x-cg-original-name"]) == "pa sswd.png"  # path & tanda kutip dibuang
    d = upload_dec(client, r.content, password)
    assert 'filename="pa_sswd.png"' in d.headers["content-disposition"]


def test_container_made_with_other_password_wrong_payload(client, password):
    c1 = upload_enc(client, make_image(), "a.png", password).content
    assert upload_dec(client, c1, password + "x").status_code == 400
