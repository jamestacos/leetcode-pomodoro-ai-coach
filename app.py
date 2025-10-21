import json
import time
import webbrowser
from pathlib import Path
from typing import List, Dict, Any

import numpy as np
import pandas as pd
import streamlit as st

from utils.timer import tick_timer, fmt_mmss, init_timer_state
from utils.storage import load_sessions, append_session
from ai.retriever import AICoach, ensure_models_ready

# ---------- App Config ----------
st.set_page_config(
    page_title="AI Pomodoro LeetCode Coach",
    page_icon="⏱️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ASSETS = Path(__file__).parent
DATA_PATH = ASSETS / "data" / "blind75.json"
TIPS_PATH = ASSETS / "data" / "tips.json"


# ---------- Data Loaders ----------
@st.cache_resource
def load_blind75() -> List[Dict[str, Any]]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        items = json.load(f)
    for i, it in enumerate(items):
        it["id"] = i
    return items


@st.cache_resource
def load_tips() -> List[Dict[str, Any]]:
    with open(TIPS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_resource
def boot_ai(tips, problems):
    ensure_models_ready()
    return AICoach(tips=tips, problems=problems)


problems = load_blind75()
tips = load_tips()
ai = boot_ai(tips=tips, problems=problems)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    default_focus = st.number_input(
        "Study (min)", min_value=5, max_value=120, value=30, step=5
    )
    default_break = st.number_input(
        "Break (min)", min_value=5, max_value=60, value=10, step=5
    )
    autostart = st.toggle("Auto-start timer when opening a problem", value=True)
    sound = st.toggle("Play chime at phase change", value=True)
    st.divider()
    st.caption("Sessions saved locally in `data/sessions.json`.")

# ---------- Session State ----------
if "timer" not in st.session_state:
    init_timer_state(focus_minutes=default_focus, break_minutes=default_break)

st.session_state.timer["config_focus"] = int(default_focus)
st.session_state.timer["config_break"] = int(default_break)
st.session_state.timer["sound"] = sound
st.session_state.timer["autostart"] = autostart

# ---------- Header ----------
colL, colR = st.columns([0.62, 0.38])
with colL:
    st.title("⏱️ AI Pomodoro LeetCode Coach")
    st.caption(
        "Stay on track: 30 minutes focus, 10 minutes break. Blind 75 + AI coaching."
    )
with colR:
    sessions_df = load_sessions()
    total_done = (sessions_df["phase"] == "focus").sum() if not sessions_df.empty else 0
    st.metric("Total Focus Sessions", value=total_done)
    st.metric(
        "Problems Attempted",
        value=sessions_df["problem_title"].nunique() if not sessions_df.empty else 0,
    )

# ---------- Problem Picker ----------
with st.container(border=True):
    st.subheader("🎯 Pick a Blind 75 Problem")
    colA, colB, colC = st.columns([0.45, 0.25, 0.30])

    with colA:
        tag = st.selectbox(
            "Filter by tag",
            options=["All"] + sorted({t for p in problems for t in p["tags"]}),
            index=0,
        )
    with colB:
        diff = st.selectbox(
            "Difficulty", options=["All", "Easy", "Medium", "Hard"], index=0
        )
    with colC:
        st.write("")
        randomize = st.button("🔀 Random Problem")

    filtered = problems
    if tag != "All":
        filtered = [p for p in filtered if tag in p["tags"]]
    if diff != "All":
        filtered = [p for p in filtered if p["difficulty"] == diff]

    if not filtered:
        st.warning("No problems match the filters.")
        st.stop()

    if "current_problem_id" not in st.session_state or randomize:
        st.session_state.current_problem_id = int(
            np.random.choice([p["id"] for p in filtered])
        )
    current = next(
        p for p in problems if p["id"] == st.session_state.current_problem_id
    )

    st.markdown(
        f"**Selected:** [{current['title']}]({current['url']})  •  `{current['difficulty']}`"
    )
    st.caption("Tags: " + ", ".join(current["tags"]))

    cols = st.columns([0.28, 0.28, 0.44])
    with cols[0]:
        open_now = st.button("📖 Open Problem", use_container_width=True)
    with cols[1]:
        if st.button("♻️ New Random", use_container_width=True):
            st.session_state.current_problem_id = int(
                np.random.choice([p["id"] for p in filtered])
            )
            st.rerun()  # ← updated

    if open_now:
        try:
            webbrowser.open_new_tab(current["url"])
        except:
            pass
        if st.session_state.timer["autostart"]:
            st.session_state.timer["running"] = True
            st.session_state.timer["phase"] = "focus"
            st.session_state.timer["remaining_s"] = (
                st.session_state.timer["config_focus"] * 60
            )
            st.session_state.timer["problem"] = current
            st.toast("Timer started. Good luck! 💪", icon="⏱️")
            st.rerun()  # ← updated

# ---------- Timer ----------
with st.container(border=True):
    st.subheader("⏳ Pomodoro Timer")
    t = st.session_state.timer

    # Determine phase color
    phase_color = "#34d399" if t["phase"] == "focus" else "#60a5fa"

    # Big centered timer display
    st.markdown(
        f"""
        <div style="
            display:flex;
            flex-direction:column;
            align-items:center;
            justify-content:center;
            height:25vh;
            background-color:{phase_color}22;
            border-radius:20px;
            margin-top:10px;
            margin-bottom:10px;
        ">
            <span style="font-size:6rem;font-weight:700;color:{phase_color};">
                {fmt_mmss(t['remaining_s'])}
            </span>
            <span style="font-size:1.5rem;color:#e5e7eb;">
                {t['phase'].title()} Phase
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Progress bar
    total_s = (
        t["config_focus"] * 60 if t["phase"] == "focus" else t["config_break"] * 60
    )
    prog = 1.0 - (t["remaining_s"] / total_s if total_s > 0 else 0)
    st.progress(min(max(prog, 0.0), 1.0))

    # Controls
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("▶️ Start"):
            if t["phase"] == "idle":
                t["phase"] = "focus"
                t["remaining_s"] = t["config_focus"] * 60
            t["running"] = True
            st.rerun()
    with c2:
        if st.button("⏸️ Pause"):
            t["running"] = False
            st.rerun()
    with c3:
        if st.button("⏮️ Reset"):
            init_timer_state(t["config_focus"], t["config_break"])
            st.rerun()
    with c4:
        if st.button("⏭️ Skip Phase"):
            t["remaining_s"] = 0
            st.rerun()

    # Tick loop
    if t["running"]:
        time.sleep(1)
        tick_timer()
        st.rerun()

    # Play chime if needed
    if t["play_chime"] and t["sound"]:
        chime_path = ASSETS / "assets" / "chime.mp3"
        if chime_path.exists():
            st.audio(str(chime_path.as_posix()))
        t["play_chime"] = False


# ---------- Reflection & AI Coach ----------
with st.container(border=True):
    st.subheader("🧠 Post-Attempt Reflection & AI Coach")
    st.caption(
        "After a focus block, jot a reflection to get tailored tips and next-problem suggestions."
    )
    col1, col2 = st.columns([0.6, 0.4])

    with col1:
        reflection = st.text_area(
            "What went well? Where did you get stuck?",
            key="reflection",
            height=160,
            placeholder="Example: I froze on 3Sum. I knew two pointers might help but missed duplicate handling.",
        )
        colA, colB = st.columns([0.4, 0.6])
        with colA:
            rating = st.select_slider(
                "Difficulty felt like",
                options=["Too Easy", "Just Right", "Challenging"],
                value="Challenging",
            )
        with colB:
            learned = st.text_input(
                "One key takeaway",
                placeholder="e.g., Sort + two pointers for 3Sum; skip duplicates with while loops",
            )

        if st.button("Save Reflection & Get Coaching", type="primary"):
            # safer problem fallback
            prob = st.session_state.timer.get("problem") or current
            if "id" not in prob:
                prob["id"] = 0

            append_session(
                timestamp=int(time.time()),
                phase="focus",
                problem_title=prob["title"],
                problem_url=prob["url"],
                difficulty=prob["difficulty"],
                tags=",".join(prob["tags"]),
                rating=rating,
                takeaway=learned,
                reflection=reflection.strip(),
            )
            st.success("Saved! Generating coaching…")

            with st.spinner("Retrieving the most relevant tips…"):
                tips_out = ai.get_tips(reflection or learned or prob["title"], k=3)
                recs = ai.recommend_next(problems, current_problem_id=prob["id"], k=3)

            st.markdown("#### 🎯 Suggested Tips")
            for t0 in tips_out:
                st.markdown(f"- **{t0['title']}** — {t0['tip']}")

            st.markdown("#### 🔮 Recommended Next Problems")
            for r in recs:
                st.markdown(
                    f"- [{r['title']}]({r['url']}) — `{r['difficulty']}` • _{', '.join(r['tags'])}_"
                )

    with col2:
        st.markdown("#### 📈 Progress Snapshot")
        df = load_sessions()
        if df.empty:
            st.info(
                "No sessions yet. Finish a focus block and save a reflection to see stats."
            )
        else:
            last5 = df.tail(5)[
                ["timestamp_dt", "problem_title", "difficulty", "rating", "takeaway"]
            ]
            st.dataframe(last5, hide_index=True, use_container_width=True)
            by_diff = df.groupby("difficulty").size().reset_index(name="count")
            st.bar_chart(by_diff, x="difficulty", y="count", use_container_width=True)

# ---------- Footer ----------
st.markdown("---")
st.caption("Made with ❤️ for your interview grind.")
