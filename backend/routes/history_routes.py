from typing import Literal

from fastapi import APIRouter, Query

from services import history_store

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
def get_history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                kind: Literal["text", "image"] | None = None,
                operation: Literal["encrypt", "decrypt"] | None = None,
                status: Literal["success", "failed"] | None = None):
    return history_store.list_activities(limit, offset, kind, operation, status)


@router.get("/stats")
def get_stats(tz_offset: int = Query(0, ge=-840, le=840, description="menit di depan UTC, mis. WITA=480")):
    return history_store.stats(tz_offset)
