from __future__ import annotations

from dataclasses import dataclass

@dataclass
class LLMResult:
    summary: str
    risk_score: float
    confidence: float
    suggested_actions: list[str]

async def analyze_event(title: str, severity: str, raw: str) -> LLMResult:
    # Stub logic (no external API)
    sev = (severity or "medium").lower()
    risk_map = {"low": 20.0, "medium": 50.0, "high": 80.0, "critical": 95.0}
    risk = risk_map.get(sev, 50.0)
    confidence = 0.55 if sev in ("low", "medium") else 0.8

    actions = []
    if "malware" in title.lower() or sev in ("high", "critical"):
        actions.append("ISOLATE_HOST")
    if "login" in title.lower() and sev in ("high", "critical"):
        actions.append("DISABLE_USER")

    summary = f"Auto-analysis: severity={sev}. Derived risk={risk}. Raw preserved for investigation."
    return LLMResult(summary=summary, risk_score=risk, confidence=confidence, suggested_actions=actions)
