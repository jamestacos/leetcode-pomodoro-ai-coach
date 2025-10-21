import json
import time
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
SESSIONS_PATH = DATA_DIR / "sessions.json"


def load_sessions() -> pd.DataFrame:
    if not SESSIONS_PATH.exists():
        return pd.DataFrame(
            columns=[
                "timestamp",
                "timestamp_dt",
                "phase",
                "problem_title",
                "problem_url",
                "difficulty",
                "tags",
                "rating",
                "takeaway",
                "reflection",
            ]
        )
    with open(SESSIONS_PATH, "r", encoding="utf-8") as f:
        rows = json.load(f)
    df = pd.DataFrame(rows)
    if not df.empty:
        df["timestamp_dt"] = pd.to_datetime(df["timestamp"], unit="s")
    else:
        df["timestamp_dt"] = pd.to_datetime([])
    return df


def append_session(**kwargs):
    rows = []
    if SESSIONS_PATH.exists():
        with open(SESSIONS_PATH, "r", encoding="utf-8") as f:
            rows = json.load(f)
    rec = {
        "timestamp": kwargs.get("timestamp", int(time.time())),
        "phase": kwargs.get("phase", "focus"),
        "problem_title": kwargs.get("problem_title", ""),
        "problem_url": kwargs.get("problem_url", ""),
        "difficulty": kwargs.get("difficulty", ""),
        "tags": kwargs.get("tags", ""),
        "rating": kwargs.get("rating", ""),
        "takeaway": kwargs.get("takeaway", ""),
        "reflection": kwargs.get("reflection", ""),
    }
    rows.append(rec)
    with open(SESSIONS_PATH, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)
