from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import engine, Base, get_db
from app.agents.pipeline import (
    ensure_tenant,
    ingest_one,
    list_incidents,
    get_incident_detail,
    set_action_status,
    DEFAULT_TENANT_ID,
)
from app.connectors.mock_sources import generate_mock_event

app = FastAPI(title="AI Sentinel", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.get("/health")
async def health():
    return {"ok": True}

@app.post("/tenant/init")
async def tenant_init(db: AsyncSession = Depends(get_db)):
    t = await ensure_tenant(db, DEFAULT_TENANT_ID)
    return {"tenant_id": t.id, "name": t.name}

@app.post("/ingest/mock")
async def ingest_mock(db: AsyncSession = Depends(get_db)):
    event = generate_mock_event()
    out = await ingest_one(db, DEFAULT_TENANT_ID, event)
    return {"event": event, "result": out}

@app.get("/incidents")
async def incidents(limit: int = 50, db: AsyncSession = Depends(get_db)):
    return {"items": await list_incidents(db, DEFAULT_TENANT_ID, limit=limit)}

@app.get("/incidents/{incident_id}")
async def incident_detail(incident_id: int, db: AsyncSession = Depends(get_db)):
    detail = await get_incident_detail(db, DEFAULT_TENANT_ID, incident_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Incident not found")
    return detail

@app.post("/actions/{action_id}/approve")
async def approve_action(action_id: int, db: AsyncSession = Depends(get_db)):
    out = await set_action_status(db, DEFAULT_TENANT_ID, action_id, "APPROVED", who="HUMAN")
    if not out:
        raise HTTPException(status_code=404, detail="Action not found")
    return out

@app.post("/actions/{action_id}/deny")
async def deny_action(action_id: int, db: AsyncSession = Depends(get_db)):
    out = await set_action_status(db, DEFAULT_TENANT_ID, action_id, "DENIED", who="HUMAN")
    if not out:
        raise HTTPException(status_code=404, detail="Action not found")
    return out
