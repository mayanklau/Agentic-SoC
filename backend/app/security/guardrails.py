def allow_action(action_type: str, payload_json: str) -> tuple[bool, str]:
    blocked = {"WIPE_HOST", "DELETE_DATA"}
    if action_type in blocked:
        return False, "Blocked by policy"
    return True, "Allowed by policy"
