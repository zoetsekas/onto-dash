"""FastAPI backend serving spec compilation, LSP autocomplete/diagnostics, and React/Vite UI."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from compiler.catalog import Catalog, SpecError, UnknownTerm
from compiler.compile import compile_spec, interpretation, load_spec
from data.build_sample_db import build as build_db
from lsp_server.server import LanguageService

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DB = ROOT / "data" / "sample.sqlite"
DEFAULT_SPEC = ROOT / "spec" / "examples" / "portfolio_overview.json"
WEB_DIST = ROOT / "web" / "dist"

app = FastAPI(title="onto-dash API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_cat = Catalog()
_lsp = LanguageService(_cat)
if not SAMPLE_DB.exists():
    build_db(str(SAMPLE_DB))

_latest_preview: dict[str, Any] | None = None


class SpecPayload(BaseModel):
    spec: dict[str, Any]


class HoverPayload(BaseModel):
    token: str


class DiagnosePayload(BaseModel):
    text: str


def _execute_spec(spec: dict[str, Any]) -> dict[str, Any]:
    try:
        compiled = compile_spec(_cat, spec)
    except (SpecError, UnknownTerm) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    con = sqlite3.connect(SAMPLE_DB)
    widgets_out = []
    try:
        for w, c in zip(spec["widgets"], compiled):
            cur = con.execute(c.sql, c.params)
            rows = cur.fetchall()
            widgets_out.append(
                {
                    "id": w["id"],
                    "type": w["type"],
                    "title": w.get("title") or w["id"],
                    "interpretation": interpretation(_cat, w),
                    "columns": c.columns,
                    "rows": [list(r) for r in rows],
                    "sql": c.sql,
                    "params": c.params,
                    "lineage": c.lineage,
                }
            )
    finally:
        con.close()

    return {
        "title": spec["title"],
        "description": spec.get("description", ""),
        "spec": spec,
        "widgets": widgets_out,
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/terms")
def terms() -> dict[str, Any]:
    return {"items": _lsp.complete("", limit=100), "summary": _cat.all_terms()}


@app.get("/api/complete")
def complete(q: str = "", limit: int = 20) -> dict[str, Any]:
    return {"items": _lsp.complete(q, limit=limit)}


@app.post("/api/hover")
def hover(payload: HoverPayload) -> dict[str, str | None]:
    return {"markdown": _lsp.hover(payload.token)}


@app.post("/api/diagnose")
def diagnose(payload: DiagnosePayload) -> dict[str, Any]:
    return {"diagnostics": _lsp.diagnose_text(payload.text)}


@app.post("/api/compile")
def compile_endpoint(payload: SpecPayload) -> dict[str, Any]:
    return _execute_spec(payload.spec)


@app.get("/api/preview")
def get_preview() -> dict[str, Any]:
    if _latest_preview is None:
        return {"title": "", "description": "", "spec": None, "widgets": []}
    return _execute_spec(_latest_preview)


@app.post("/api/preview")
def set_preview(payload: SpecPayload) -> dict[str, Any]:
    global _latest_preview
    result = _execute_spec(payload.spec)
    _latest_preview = payload.spec
    return result


@app.websocket("/ws/lsp")
async def ws_lsp(ws: WebSocket) -> None:
    await ws.accept()
    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            action = msg.get("action")
            if action == "complete":
                await ws.send_json({"items": _lsp.complete(msg.get("prefix", ""), msg.get("limit", 20))})
            elif action == "hover":
                await ws.send_json({"markdown": _lsp.hover(msg.get("token", ""))})
            elif action == "diagnose":
                await ws.send_json({"diagnostics": _lsp.diagnose_text(msg.get("text", ""))})
            else:
                await ws.send_json({"error": f"Unknown action: {action}"})
    except WebSocketDisconnect:
        pass


if WEB_DIST.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(WEB_DIST / "index.html")
