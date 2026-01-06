from __future__ import annotations

from datetime import datetime
from typing import List

from sqlalchemy import String, Integer, Float, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, default="Default Tenant", index=True)
    created_utc: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    incidents: Mapped[List["Incident"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    events: Mapped[List["Event"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(String, ForeignKey("tenants.id"), index=True)

    source: Mapped[str] = mapped_column(String, default="mock", index=True)
    kind: Mapped[str] = mapped_column(String, default="alert", index=True)
    title: Mapped[str] = mapped_column(String, default="", index=True)
    severity: Mapped[str] = mapped_column(String, default="medium", index=True)
    raw: Mapped[str] = mapped_column(Text, default="{}")

    ts_utc: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    tenant: Mapped["Tenant"] = relationship(back_populates="events")

    __table_args__ = (Index("idx_events_tenant_ts", "tenant_id", "ts_utc"),)


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(String, ForeignKey("tenants.id"), index=True)

    title: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String, default="OPEN", index=True)
    category: Mapped[str] = mapped_column(String, default="security", index=True)

    risk_score: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.6, index=True)

    ai_summary: Mapped[str] = mapped_column(Text, default="")
    created_utc: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    tenant: Mapped["Tenant"] = relationship(back_populates="incidents")
    evidence: Mapped[List["Evidence"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    actions: Mapped[List["ActionRequest"]] = relationship(back_populates="incident", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(Integer, ForeignKey("incidents.id"), index=True)
    kind: Mapped[str] = mapped_column(String, index=True)  # event/ioc/note
    content: Mapped[str] = mapped_column(Text, default="")
    created_utc: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    incident: Mapped["Incident"] = relationship(back_populates="evidence")


class ActionRequest(Base):
    __tablename__ = "action_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(Integer, ForeignKey("incidents.id"), index=True)
    action_type: Mapped[str] = mapped_column(String, index=True)
    payload: Mapped[str] = mapped_column(Text, default="{}")
    requires_approval: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String, default="PENDING", index=True)
    created_utc: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    incident: Mapped["Incident"] = relationship(back_populates="actions")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(String, index=True)
    who: Mapped[str] = mapped_column(String, default="AI_AGENT")
    what: Mapped[str] = mapped_column(String, index=True)
    details: Mapped[str] = mapped_column(Text, default="")
    ts_utc: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (Index("idx_audit_tenant_ts", "tenant_id", "ts_utc"),)
