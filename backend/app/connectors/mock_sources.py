import json
from datetime import datetime
from random import choice, randint

SEVERITIES = ["low", "medium", "high", "critical"]
TITLES = [
    "VPN login failures spike",
    "Suspicious OAuth consent grant",
    "Impossible travel detected",
    "New admin role assigned",
    "Kubernetes secret read anomaly",
    "Potential data exfil via unusual S3 access",
    "Multiple failed MFA challenges",
]

def generate_mock_event() -> dict:
    title = choice(TITLES)
    severity = choice(SEVERITIES)

    raw = {
        "title": title,
        "severity": severity,
        "ioc": {"ip": f"203.0.113.{randint(1,254)}"},
        "ts_utc": datetime.utcnow().isoformat() + "Z",
    }

    return {
        "source": "mock",
        "kind": "alert",
        "title": title,
        "severity": severity,
        "raw": json.dumps(raw),
    }
