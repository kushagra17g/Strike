import asyncio
import sqlite3
import json
from fastapi import FastAPI, BackgroundTasks, WebSocket, WebSocketDisconnect, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from database import init_db
from scanner.health import check_health
from scanner.orchestrator import ScanPipeline
from pathlib import Path

DB_PATH = Path.home() / ".autostrike" / "autostrike.db"

app = FastAPI(title="AutoStrike API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/api/health")
async def health_check():
    return check_health()

class ScanRequest(BaseModel):
    target_url: str
    scan_depth: str = "full"
    enabled_phases: list[str] = ["recon", "discovery", "active"]

@app.post("/api/scan/start")
async def start_scan(request: ScanRequest, background_tasks: BackgroundTasks):
    health = check_health()
    if not health["all_found"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error": "Incomplete Toolchain", "tools": health["tools"]}
        )
    
    pipeline = ScanPipeline(target=request.target_url)
    background_tasks.add_task(pipeline.run)
    return {"scan_id": pipeline.scan_id, "status": "started", "message": "Pipeline initiated successfully"}

@app.get("/api/scan/status")
async def get_scan_status(scan_id: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT phase, status FROM scans WHERE scan_id = ?", (scan_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Scan not found")
    phase_mapping = {"recon": 20, "discovery": 55, "active": 100, "done": 100}
    progress = phase_mapping.get(row[0], 0)
    return {"scan_id": scan_id, "status": row[1], "phase": row[0], "progress": progress}

@app.get("/api/scan/results")
async def get_scan_results(scan_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM findings WHERE scan_id = ?", (scan_id,))
    rows = c.fetchall()
    conn.close()
    findings = [dict(r) for r in rows]
    for f in findings:
        f["source_tools"] = json.loads(f["source_tools"])
    return {"scan_id": scan_id, "findings": findings}

@app.get("/api/findings/{finding_id}/triage")
async def get_triage(finding_id: str):
    from scanner.triage import TriageEngine
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT title, description, severity FROM findings WHERE finding_id = ?", (finding_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Finding not found")
        
    triage_info = TriageEngine.explain_finding(row["title"], row["description"], row["severity"])
    return triage_info

@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket, scan_id: str):
    await websocket.accept()
    last_log_id = 0
    try:
        while True:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT * FROM scan_logs WHERE scan_id = ? AND log_id > ? ORDER BY log_id ASC", (scan_id, last_log_id))
            rows = c.fetchall()
            conn.close()
            
            for row in rows:
                last_log_id = row["log_id"]
                log_obj = {
                    "timestamp": row["timestamp"],
                    "severity": row["severity"],
                    "tool": row["tool"],
                    "message": row["message"]
                }
                await websocket.send_json(log_obj)
            
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        print("WebSocket client disconnected")
    except Exception as e:
        print(f"WebSocket Error: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
