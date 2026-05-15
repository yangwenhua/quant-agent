"""Analysis API — start analysis and stream progress via SSE."""
import uuid
import threading
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.services.sse import sse_manager
from core.orchestration import QuantAnalysisOrchestrator

router = APIRouter()

# In-memory store for analysis results (reports are also saved to disk)
_results: dict[str, dict] = {}


def _run_analysis_in_thread(task_id: str, stock_code: str):
    """Run the full analysis in a background thread, emitting SSE events."""
    def progress_callback(event: dict):
        sse_manager.emit(task_id, event)

    try:
        orchestrator = QuantAnalysisOrchestrator()
        result = orchestrator.run_analysis(stock_code, progress_callback=progress_callback)
        _results[task_id] = {
            "status": "completed",
            "stock_code": stock_code,
            "report_content": result["report_content"],
            "report_path": result["report_path"],
            "elapsed_seconds": result["elapsed_seconds"],
        }
    except Exception as e:
        sse_manager.emit(task_id, {
            "phase": "report_generation",
            "status": "error",
            "agent_name": "系统",
            "agent_role": "",
            "summary": "",
            "error": str(e),
        })
        _results[task_id] = {
            "status": "error",
            "stock_code": stock_code,
            "error": str(e),
        }


@router.post("/analyze")
async def start_analysis(stock_code: str):
    """Start an analysis task. Returns a task_id for SSE streaming."""
    task_id = uuid.uuid4().hex[:12]
    sse_manager.create_session(task_id)

    thread = threading.Thread(
        target=_run_analysis_in_thread,
        args=(task_id, stock_code),
        daemon=True,
    )
    thread.start()

    return {"task_id": task_id, "stock_code": stock_code}


@router.get("/analyze/{task_id}/stream")
async def stream_progress(task_id: str):
    """SSE endpoint — streams progress events for the given analysis task."""
    if task_id not in sse_manager._queues:
        raise HTTPException(status_code=404, detail="Task not found")
    return StreamingResponse(
        sse_manager.stream(task_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/analyze/{task_id}/result")
async def get_result(task_id: str):
    """Get the final analysis result for a completed task."""
    result = _results.get(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    return result
