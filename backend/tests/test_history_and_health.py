import sqlite3

import config
from tests.helpers import make_image


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    j = r.json()
    assert j["status"] == "ok" and j["algorithm"] == "AES-256-GCM" and j["database"] == "ok"


def test_history_records_and_never_stores_secrets(client):
    pw = "UniquePassw0rd-ZZZ-987"
    secret = "PLAINTEXT-RAHASIA-QWERTY-555"
    token = client.post("/api/text/encrypt", json={"text": secret, "password": pw}).json()["ciphertext"]
    client.post("/api/text/decrypt", json={"ciphertext": token, "password": pw})
    client.post("/api/text/decrypt", json={"ciphertext": token, "password": "salah-salah-salah"})
    client.post("/api/image/encrypt", files={"file": ("riwayat.png", make_image(), "image/png")}, data={"password": pw})

    h = client.get("/api/history", params={"limit": 4}).json()
    assert h["total"] >= 4 and len(h["items"]) == 4
    newest = h["items"][0]
    assert newest["kind"] == "image" and newest["operation"] == "encrypt" and newest["label"] == "riwayat.png"
    assert h["items"][1]["status"] == "failed" and h["items"][1]["error_code"] == "authentication_failed"
    assert h["items"][2]["status"] == "success" and h["items"][2]["operation"] == "decrypt"
    assert set(newest) == {"id", "created_at", "kind", "operation", "status", "label", "size_bytes",
                           "nonce_hint", "duration_ms", "error_code"}

    # Seluruh isi file database tidak boleh memuat password / plaintext / ciphertext
    raw = config.DB_PATH.read_bytes()
    con = sqlite3.connect(config.DB_PATH)
    dump = "\n".join(con.iterdump()).encode()
    for needle in (pw.encode(), secret.encode(), token.encode(), b"salah-salah-salah", token[4:30].encode()):
        assert needle not in raw and needle not in dump


def test_history_filters_and_stats(client):
    j = client.get("/api/history", params={"kind": "image", "operation": "encrypt", "status": "success"}).json()
    assert j["total"] >= 1 and all(i["kind"] == "image" for i in j["items"])
    assert client.get("/api/history", params={"limit": 0}).status_code == 422
    assert client.get("/api/history", params={"kind": "audio"}).status_code == 422

    s = client.get("/api/history/stats", params={"tz_offset": 480}).json()
    assert s["total"] == s["success"] + s["failed"]
    assert len(s["week"]) == 7 and s["this_week"] == sum(d["count"] for d in s["week"])
    assert s["auth_failures_24h"] >= 1 and s["image"]["encrypt"] >= 1 and s["image_bytes_encrypted"] > 0


def test_frontend_is_served(client):
    r = client.get("/text-crypto/TextCryptography.html")
    assert r.status_code == 200 and "Text Cryptography" in r.text
    assert client.get("/api/nope").status_code in (404, 405)
