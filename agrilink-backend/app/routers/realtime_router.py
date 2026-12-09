"""Server-Sent Events stream (live in-app updates). Web push was removed in v0.8."""
import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from .. import auth, realtime
from ..database import SessionLocal

router = APIRouter(prefix="/realtime", tags=["realtime"])


@router.post("/ticket")
def stream_ticket(user=Depends(auth.get_current_user)):
    """Short-lived, single-purpose credential for opening /realtime/stream."""
    return {"ticket": auth.create_stream_ticket(user), "expires_in": auth.STREAM_TICKET_SECONDS}


@router.get("/stream")
async def stream(ticket: str, request: Request):
    """Live event stream for the signed-in user. EventSource can't send an
    Authorization header, so the client first calls POST /realtime/ticket and
    passes the resulting 60-second ticket as ?ticket=. (The long-lived access
    token is never put in a URL.) Emits 'notification', 'message' and
    'location' events."""
    db = SessionLocal()
    try:
        user = auth.user_from_stream_ticket(ticket, db)
    finally:
        db.close()
    if not user:
        raise HTTPException(401, "Invalid token")
    uid = user.id
    q = await realtime.subscribe(uid)

    async def gen():
        try:
            yield realtime.sse_format({"type": "ready"})
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(q.get(), timeout=20)
                    yield realtime.sse_format(event)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"   # comment line keeps the connection open
        finally:
            realtime.unsubscribe(uid, q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
