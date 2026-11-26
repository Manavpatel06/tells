from tells.config import ECO_LOADOUT_THRESHOLD, FULL_BUY_LOADOUT_THRESHOLD


def classify_round(round_no: int, average_loadout: float | None) -> str:
    if round_no in {1, 13}:
        return "pistol"
    if average_loadout is None:
        return "unknown"
    if average_loadout < ECO_LOADOUT_THRESHOLD:
        return "eco"
    if average_loadout >= FULL_BUY_LOADOUT_THRESHOLD:
        return "full"
    return "half"