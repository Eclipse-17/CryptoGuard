"""Riwayat aktivitas (SQLite). TIDAK menyimpan password, kunci, plaintext, maupun ciphertext.

Kolom yang disimpan: waktu, jenis (text/image), operasi (encrypt/decrypt), status, label
(nama file untuk gambar), ukuran, 4 byte pertama nonce (hex, bukan rahasia), durasi, kode error.
"""
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS activities (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT    NOT NULL,
    kind        TEXT    NOT NULL CHECK (kind IN ('text','image')),
    operation   TEXT    NOT NULL CHECK (operation IN ('encrypt','decrypt')),
    status      TEXT    NOT NULL CHECK (status IN ('success','failed')),
    label       TEXT,
    size_bytes  INTEGER,
    nonce_hint  TEXT,
    duration_ms REAL,
    error_code  TEXT
);
CREATE INDEX IF NOT EXISTS idx_activities_created ON activities (created_at DESC);
"""


def _connect() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(_connect()) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def log_activity(*, kind: str, operation: str, status: str, label: str | None = None,
                 size_bytes: int | None = None, nonce_hex: str | None = None,
                 duration_ms: float | None = None, error_code: str | None = None) -> int:
    with closing(_connect()) as conn:
        cur = conn.execute(
            "INSERT INTO activities (created_at, kind, operation, status, label, size_bytes,"
            " nonce_hint, duration_ms, error_code) VALUES (?,?,?,?,?,?,?,?,?)",
            (_iso(datetime.now(timezone.utc)), kind, operation, status, label, size_bytes,
             (nonce_hex or "")[:8] or None, duration_ms, error_code),
        )
        conn.commit()
        return cur.lastrowid


def list_activities(limit: int = 20, offset: int = 0, kind: str | None = None,
                    operation: str | None = None, status: str | None = None) -> dict:
    where, params = [], []
    for col, val in (("kind", kind), ("operation", operation), ("status", status)):
        if val:
            where.append(f"{col} = ?")
            params.append(val)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    with closing(_connect()) as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM activities {clause}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT id, created_at, kind, operation, status, label, size_bytes, nonce_hint,"
            f" duration_ms, error_code FROM activities {clause} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
    return {"total": total, "items": [dict(r) for r in rows]}


def stats(tz_offset_minutes: int = 0) -> dict:
    """Ringkasan untuk dashboard. tz_offset_minutes = selisih zona waktu klien terhadap UTC (WITA = 480)."""
    tz = timezone(timedelta(minutes=tz_offset_minutes))
    now = datetime.now(timezone.utc)
    today_local = now.astimezone(tz).date()
    start_local = datetime.combine(today_local - timedelta(days=13), datetime.min.time(), tzinfo=tz)

    with closing(_connect()) as conn:
        def one(sql, *p):
            return conn.execute(sql, p).fetchone()[0]

        total = one("SELECT COUNT(*) FROM activities")
        success = one("SELECT COUNT(*) FROM activities WHERE status='success'")
        result = {
            "total": total,
            "success": success,
            "failed": total - success,
            "success_rate": round(100.0 * success / total, 2) if total else None,
            "text": {op: one("SELECT COUNT(*) FROM activities WHERE kind='text' AND operation=? AND status='success'", op)
                     for op in ("encrypt", "decrypt")},
            "image": {op: one("SELECT COUNT(*) FROM activities WHERE kind='image' AND operation=? AND status='success'", op)
                      for op in ("encrypt", "decrypt")},
            "image_bytes_encrypted": one(
                "SELECT COALESCE(SUM(size_bytes),0) FROM activities WHERE kind='image' AND operation='encrypt' AND status='success'"),
            "avg_duration_ms": one("SELECT AVG(duration_ms) FROM activities WHERE status='success'"),
            "auth_failures_24h": one(
                "SELECT COUNT(*) FROM activities WHERE error_code='authentication_failed' AND created_at >= ?",
                _iso(now - timedelta(hours=24))),
        }
        rows = conn.execute(
            "SELECT created_at FROM activities WHERE operation='encrypt' AND status='success' AND created_at >= ?",
            (_iso(start_local),),
        ).fetchall()

    per_day: dict = {}
    for r in rows:
        d = datetime.strptime(r["created_at"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc).astimezone(tz).date()
        per_day[d] = per_day.get(d, 0) + 1
    days = [today_local - timedelta(days=i) for i in range(13, -1, -1)]
    counts = [per_day.get(d, 0) for d in days]
    result["week"] = [{"date": d.isoformat(), "label": d.strftime("%a"), "count": c}
                      for d, c in zip(days[7:], counts[7:])]
    result["this_week"] = sum(counts[7:])
    result["prev_week"] = sum(counts[:7])
    return result
