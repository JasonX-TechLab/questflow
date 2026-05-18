import streamlit as st
import json
from datetime import datetime
from pathlib import Path

# Path to the JSON file that stores all quest data
DATA_FILE = Path(__file__).parent / "data.json"

# Default structure used when data.json is missing, empty, or broken
DEFAULT_DATA = {
    "main_quests": [],
    "side_quests": [],
    "daily_reviews": [],
}


def load_data():
    """Read quest data from data.json. Return DEFAULT_DATA if the file is empty or invalid."""
    try:
        if not DATA_FILE.exists() or DATA_FILE.stat().st_size == 0:
            data = DEFAULT_DATA.copy()
            save_data(data)
            return data

        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Make sure all expected keys exist
        for key in DEFAULT_DATA:
            if key not in data:
                data[key] = []

        return data

    except (json.JSONDecodeError, OSError):
        data = DEFAULT_DATA.copy()
        save_data(data)
        return data


def save_data(data):
    """Write quest data to data.json."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_active_main_quest(data):
    """Return the one active main quest, or None if there isn't one."""
    for quest in data["main_quests"]:
        if quest.get("status") == "active":
            return quest
    return None


def get_side_quests_by_status(data, status):
    """Return side quests that match the given status ('active' or 'completed')."""
    return [q for q in data["side_quests"] if q.get("status") == status]


def next_side_quest_id(data):
    """Give each side quest a simple numeric id for button keys."""
    if not data["side_quests"]:
        return 1
    return max(q.get("id", 0) for q in data["side_quests"]) + 1


# -----------------------------
# Page Configuration
# -----------------------------
st.set_page_config(
    page_title="QuestFlow",
    page_icon="🎯",
    layout="wide",
)

# Load saved data at the start of every run
data = load_data()

# -----------------------------
# App Title
# -----------------------------
st.title("🎯 QuestFlow")

# =============================================================================
# MAIN QUEST
# =============================================================================
st.subheader("Main Quest Tracker")

active_main = get_active_main_quest(data)

# --- Show the active main quest from data.json ---
if active_main:
    start = datetime.strptime(active_main["start_date"], "%Y-%m-%d").date()
    days_running = (datetime.today().date() - start).days

    st.success(
        f"**Active Main Quest:** {active_main['title']}\n\n"
        f"Running for: {days_running} day(s)"
    )

    if st.button("End Main Quest", type="primary"):
        active_main["status"] = "ended"
        active_main["end_date"] = datetime.today().strftime("%Y-%m-%d")
        save_data(data)
        st.rerun()

else:
    # Only show the form when there is no active main quest
    main_quest_title = st.text_input(
        "What is your current Main Quest?",
        placeholder="Example: Study BGP fundamentals",
        key="main_quest_input",
    )

    start_date = st.date_input(
        "Quest Start Date",
        value=datetime.today(),
        key="main_quest_start",
    )

    if st.button("Save Main Quest"):
        if not main_quest_title.strip():
            st.warning("Please enter a Main Quest before saving.")
        else:
            data["main_quests"].append(
                {
                    "title": main_quest_title.strip(),
                    "start_date": start_date.strftime("%Y-%m-%d"),
                    "status": "active",
                }
            )
            save_data(data)
            st.success("Main Quest saved!")
            st.rerun()

# =============================================================================
# SIDE QUESTS
# =============================================================================
st.divider()
st.subheader("📝 Side Quests")

side_quest_title = st.text_input(
    "Add a Side Quest",
    placeholder="Example: Finish enrolment documents",
    key="side_quest_input",
)

if st.button("Save Side Quest"):
    if not side_quest_title.strip():
        st.warning("Please enter a Side Quest before saving.")
    else:
        data["side_quests"].append(
            {
                "id": next_side_quest_id(data),
                "title": side_quest_title.strip(),
                "status": "active",
                "created_at": datetime.today().strftime("%Y-%m-%d"),
            }
        )
        save_data(data)
        st.success("Side Quest saved!")
        st.rerun()

# --- Active side quests as cards ---
active_side_quests = get_side_quests_by_status(data, "active")

if active_side_quests:
    st.markdown("#### Active Side Quests")

    for quest in active_side_quests:
        with st.container(border=True):
            st.markdown(f"**{quest['title']}**")
            st.caption(f"Added: {quest.get('created_at', '—')}")

            if st.button("Complete", key=f"complete_side_{quest['id']}"):
                quest["status"] = "completed"
                quest["completed_at"] = datetime.today().strftime("%Y-%m-%d")
                save_data(data)
                st.rerun()

# --- Completed side quests in a separate section ---
completed_side_quests = get_side_quests_by_status(data, "completed")

if completed_side_quests:
    st.markdown("#### Completed Side Quests")

    for quest in completed_side_quests:
        with st.container(border=True):
            st.markdown(f"~~{quest['title']}~~")
            st.caption(
                f"Completed: {quest.get('completed_at', '—')}"
            )

# =============================================================================
# DAILY REFLECTION
# =============================================================================
st.divider()
st.subheader("📖 Daily Reflection")

today_str = datetime.today().strftime("%Y-%m-%d")

# If we already saved a reflection today, pre-fill the text area
existing_today = next(
    (r for r in data["daily_reviews"] if r.get("date") == today_str),
    None,
)
default_reflection = existing_today["reflection"] if existing_today else ""

reflection = st.text_area(
    "What are you focusing on today?",
    value=default_reflection,
    placeholder="Write today's thoughts...",
    key="daily_reflection_input",
)

if st.button("Save Daily Reflection"):
    if not reflection.strip():
        st.warning("Please write something before saving.")
    else:
        if existing_today:
            existing_today["reflection"] = reflection.strip()
        else:
            data["daily_reviews"].append(
                {
                    "date": today_str,
                    "reflection": reflection.strip(),
                }
            )
        save_data(data)
        st.success(f"Reflection saved for {today_str}!")
