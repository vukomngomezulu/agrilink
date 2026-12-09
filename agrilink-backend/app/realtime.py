"""In-process pub/sub for Server-Sent Events.

Sync route handlers call publish(user_id, event); connected SSE clients for that
user receive it. Safe to call from the sync request thread: we hand the event to
the asyncio loop with call_soon_threadsafe.
"""
import asyncio
import json
from collections import defaultdict

_loop = None                       # the server's running event loop
_subs = defaultdict(set)           # user_id -> set[asyncio.Queue]


def set_loop(loop):
    global _loop
    _loop = loop


async def subscribe(user_id: str) -> asyncio.Queue:
    q = asyncio.Queue(maxsize=100)
    _subs[user_id].add(q)
    return q


def unsubscribe(user_id: str, q: asyncio.Queue):
    _subs[user_id].discard(q)
    if not _subs[user_id]:
        _subs.pop(user_id, None)


def publish(user_id: str, event: dict):
    """Deliver an event to all of a user's live SSE connections. No-op if the
    loop isn't running yet or the user has no open stream."""
    if _loop is None:
        return
    for q in list(_subs.get(user_id, ())):
        try:
            _loop.call_soon_threadsafe(q.put_nowait, event)
        except Exception:
            pass


def sse_format(event: dict) -> str:
    return f"event: {event.get('type', 'message')}\ndata: {json.dumps(event)}\n\n"
