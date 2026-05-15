"""QuantAgent V2.0 — FastAPI backend."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.search import router as search_router
from backend.api.analyze import router as analyze_router

app = FastAPI(title="QuantAgent API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search_router, prefix="/api")
app.include_router(analyze_router, prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok"}
