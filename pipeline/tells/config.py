import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
_configured_data_dir = Path(
    os.environ.get("STL_DATA_DIR", "../stl-hackathon-2026-grid-starter")
)
STL_DATA_DIR = (
    _configured_data_dir
    if _configured_data_dir.is_absolute()
    else PROJECT_ROOT / _configured_data_dir
).resolve()
CACHE_DIR = PROJECT_ROOT / ".cache"

HABIT_MIN_ROUNDS = 5
OCCASIONAL_THRESHOLD = 0.20
EARLY_WINDOW_SECONDS = 30
ECO_LOADOUT_THRESHOLD = 2000
FULL_BUY_LOADOUT_THRESHOLD = 3900
THIN_SAMPLE_THRESHOLD = 8