import json
import os
from datetime import datetime, timezone
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="FrameForge Central Bridge API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_FILE = "handoff_store.json"

class SceneHandoff(BaseModel):
    project_id: str
    project_title: str
    storyline: str
    scene_number: int
    scene_title: str
    scene_details: str
    character_anchor: str
    previous_scene_end: Optional[str] = ""
    non_repeat_rules: Optional[str] = ""
    reference_image_id: Optional[str] = ""
    reference_image_url: Optional[str] = ""

def load_store() -> Dict[str, dict]:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"latest": None, "projects": {}}

def save_store(store: Dict[str, dict]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)

STORE = load_store()

@app.get("/")
def health_check():
    return {"status": "online", "service": "FrameForge Bridge API"}

@app.post("/api/handoff")
def create_handoff(payload: SceneHandoff):
    record = payload.model_dump()
    record["updated_at"] = datetime.now(timezone.utc).isoformat()
    record["status"] = "ready_for_prompt"
    STORE["latest"] = record
    STORE["projects"][payload.project_id] = record
    save_store(STORE)
    return {
        "ok": True,
        "project_id": payload.project_id,
        "scene_number": payload.scene_number,
        "status": record["status"],
    }

@app.get("/api/handoff/latest")
def get_latest_handoff():
    if not STORE.get("latest"):
        raise HTTPException(status_code=404, detail="No active handoff found")
    return STORE["latest"]

@app.get("/api/handoff/{project_id}")
def get_project_handoff(project_id: str):
    data = STORE.get("projects", {}).get(project_id)
    if not data:
        raise HTTPException(status_code=404, detail="Project not found")
    return data
  
