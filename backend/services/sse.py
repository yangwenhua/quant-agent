"""SSE (Server-Sent Events) manager for progress streaming."""
import asyncio
import json
from typing import AsyncGenerator


class SSEManager:
    """Manages SSE event queues for multiple analysis sessions."""

    def __init__(self):
        self._queues: dict[str, asyncio.Queue] = {}

    def create_session(self, task_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._queues[task_id] = queue
        return queue

    def remove_session(self, task_id: str):
        self._queues.pop(task_id, None)

    def emit(self, task_id: str, event: dict):
        """Thread-safe emit — puts an event into the session queue."""
        queue = self._queues.get(task_id)
        if queue:
            try:
                loop = asyncio.get_event_loop()
                loop.call_soon_threadsafe(queue.put_nowait, event)
            except RuntimeError:
                pass

    async def stream(self, task_id: str) -> AsyncGenerator[str, None]:
        """Async generator that yields SSE-formatted events."""
        queue = self._queues.get(task_id)
        if not queue:
            yield f"data: {json.dumps({'error': 'session not found'}, ensure_ascii=False)}\n\n"
            return

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=600)
            except asyncio.TimeoutError:
                yield f"data: {json.dumps({'phase': 'timeout', 'status': 'error'}, ensure_ascii=False)}\n\n"
                break

            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            if event.get("status") in ("completed", "error") and event.get("phase") == "report_generation":
                break

        self.remove_session(task_id)


sse_manager = SSEManager()
