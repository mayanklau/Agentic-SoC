import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Tenant, Event, Incident, Evidence, ActionRequest, AuditLog
from app.security.guardrails import allow_action

DEFAULT_TENANT_ID = "tenant_default"
SEV_TO_RISK = {"low": 25.0, "medium": 50.0, "high": 75.0, "critical": 90.0}

async def ensure_tenant(db: AsyncSession, tenant_id: str = DEFAULT_TENANT_ID) -> Tenant:
    res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = res.scalar_one_or_none()
    if tenant:
        return tenant
    tenant = Tenant(id=tenant_id, name="Default Tenant")
    db.add(tenant)
    db.add(AuditLog(tenant_id=tenant_id, who="SYSTEM", what="TENANT_CREATED", details=tenant_id))
    await db.commit()
    return tenant

async def ingest_one(db: AsyncSession, tenant_id: str, event_dict: dict) -> dict:
    await ensure_tenant(db, tenant_id)

    ev = Event(
        tenant_id=tenant_id,
        source=event_dict.get("source", "mock"),
        kind=event_dict.get("kind", "alert"),
        title=event_dict.get("title", ""),
        severity=event_dict.get("severity", "medium"),
        raw=event_dict.get("raw", "{}"),
    )
    db.add(ev)

    sev = (ev.severity or "medium").lower()
    risk = SEV_TO_RISK.get(sev, 50.0)

    inc = Incident(
        tenant_id=tenant_id,
        title=ev.title or "Untitled Incident",
        category="security",
        status="OPEN",
        risk_score=risk,
        confidence=0.7 if sev in ("high", "critical") else 0.6,
        ai_summary=f"Auto-triaged from event '{ev.title}' with severity '{sev}'.",
    )
    db.add(inc)
    await db.flush()

    db.add(Evidence(incident_id=inc.id, kind="event", content=ev.raw or "{}"))

    action_created = None
    if sev in ("high", "critical"):
        action_type = "ISOLATE_HOST"
        payload = {"reason": "High severity alert", "source_event": ev.title}
        ok, reason = allow_action(action_type, json.dumps(payload))
        status = "PENDING" if ok else "DENIED"
        ar = ActionRequest(
            incident_id=inc.id,
            action_type=action_type,
            payload=json.dumps(payload),
            requires_approval=1,
            status=status,
        )
        db.add(ar)
        action_created = {"action_type": action_type, "status": status, "policy": reason}

    db.add(AuditLog(tenant_id=tenant_id, who="AI_AGENT", what="INCIDENT_CREATED", details=f"incident_id={inc.id}"))
    await db.commit()

    return {"incident_id": inc.id, "risk_score": inc.risk_score, "action": action_created}

async def list_incidents(db: AsyncSession, tenant_id: str, limit: int = 50) -> list[dict]:
    q = select(Incident).where(Incident.tenant_id == tenant_id).order_by(Incident.created_utc.desc()).limit(limit)
    res = await db.execute(q)
    rows = res.scalars().all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "status": r.status,
            "category": r.category,
            "risk_score": r.risk_score,
            "confidence": r.confidence,
            "created_utc": r.created_utc.isoformat(),
        }
        for r in rows
    ]

async def get_incident_detail(db: AsyncSession, tenant_id: str, incident_id: int) -> dict | None:
    res = await db.execute(select(Incident).where(Incident.tenant_id == tenant_id, Incident.id == incident_id))
    inc = res.scalar_one_or_none()
    if not inc:
        return None

    ev_res = await db.execute(select(Evidence).where(Evidence.incident_id == incident_id).order_by(Evidence.created_utc.desc()))
    evidences = ev_res.scalars().all()

    ar_res = await db.execute(select(ActionRequest).where(ActionRequest.incident_id == incident_id).order_by(ActionRequest.created_utc.desc()))
    actions = ar_res.scalars().all()

    return {
        "id": inc.id,
        "title": inc.title,
        "status": inc.status,
        "category": inc.category,
        "risk_score": inc.risk_score,
        "confidence": inc.confidence,
        "ai_summary": inc.ai_summary,
        "created_utc": inc.created_utc.isoformat(),
        "evidence": [
            {"id": e.id, "kind": e.kind, "content": e.content, "created_utc": e.created_utc.isoformat()}
            for e in evidences
        ],
        "actions": [
            {
                "id": a.id,
                "action_type": a.action_type,
                "payload": a.payload,
                "requires_approval": a.requires_approval,
                "status": a.status,
                "created_utc": a.created_utc.isoformat(),
            }
            for a in actions
        ],
    }

async def set_action_status(db: AsyncSession, tenant_id: str, action_id: int, new_status: str, who: str = "HUMAN") -> dict | None:
    res = await db.execute(select(ActionRequest).where(ActionRequest.id == action_id))
    ar = res.scalar_one_or_none()
    if not ar:
        return None

    ar.status = new_status
    db.add(AuditLog(tenant_id=tenant_id, who=who, what="ACTION_STATUS_CHANGED", details=f"action_id={action_id} -> {new_status}"))
    await db.commit()
    return {"id": ar.id, "status": ar.status}
