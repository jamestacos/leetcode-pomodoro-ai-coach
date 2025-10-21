import time
import streamlit as st


def init_timer_state(focus_minutes=30, break_minutes=10):
    st.session_state.timer = {
        "config_focus": int(focus_minutes),
        "config_break": int(break_minutes),
        "phase": "idle",  # 'idle' | 'focus' | 'break'
        "remaining_s": int(focus_minutes) * 60,
        "running": False,
        "last_tick": int(time.time()),
        "play_chime": False,
        "sound": True,
        "autostart": True,
        "problem": None,
    }


def fmt_mmss(sec: int) -> str:
    m = max(sec, 0) // 60
    s = max(sec, 0) % 60
    return f"{m:02d}:{s:02d}"


def _switch_phase():
    t = st.session_state.timer
    if t["phase"] == "focus":
        t["phase"] = "break"
        t["remaining_s"] = t["config_break"] * 60
    else:
        t["phase"] = "focus"
        t["remaining_s"] = t["config_focus"] * 60
    t["play_chime"] = True


def tick_timer():
    t = st.session_state.timer
    now = int(time.time())
    # Cap elapsed to avoid large jumps on wake
    elapsed = min(now - t.get("last_tick", now), 2)
    t["last_tick"] = now

    if not t["running"]:
        return

    t["remaining_s"] -= elapsed
    if t["remaining_s"] <= 0:
        _switch_phase()
