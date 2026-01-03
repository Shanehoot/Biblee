import streamlit as st
import json
from datetime import date
import os
import firebase_admin
from firebase_admin import credentials, firestore

# -------------------------
# Firebase Setup
# -------------------------
# Read Firebase JSON from Streamlit Secrets
cred_dict = json.loads(os.environ["FIREBASE_CREDENTIALS"])
cred = credentials.Certificate(cred_dict)
firebase_admin.initialize_app(cred)
db = firestore.client()

# -------------------------
# Utilities
# -------------------------
def get_today_reading(reading_plan):
    today = str(date.today())
    return reading_plan.get(today, [])

def calculate_streak(progress):
    streak = 0
    for day in sorted(progress.keys(), reverse=True):
        if progress[day]:
            streak += 1
        else:
            break
    return streak

def assign_badges(progress):
    badges = []
    if len(progress) >= 7:
        badges.append("1-week streak")
    if len(progress) >= 30:
        badges.append("1-month streak")
    return badges

# -------------------------
# Load Bible Data
# -------------------------
# Example stub; expand later with full Bible JSON
bible_text = {
    "Genesis": {
        "1": "In the beginning God created the heaven and the earth.",
        "2": "And the earth was without form, and void..."
    },
    "Exodus": {
        "1": "Now these are the names of the children of Israel..."
    }
}

# -------------------------
# Main App
# -------------------------
st.title("Bible Reading Tracker")

# --- Login / Signup ---
if "email" not in st.session_state:
    st.session_state["email"] = ""

email = st.text_input("Email")
password = st.text_input("Password", type="password")

if st.button("Login / Sign Up"):
    if email:
        user_ref = db.collection("users").document(email)
        if not user_ref.get().exists:
            # Create new user
            user_ref.set({
                "badges": [],
                "streak": 0,
                "progress": {}
            })
        st.session_state["email"] = email
        st.success(f"Logged in as {email}")
    else:
        st.warning("Please enter your email.")

if st.session_state["email"]:
    st.sidebar.header("Navigation")
    page = st.sidebar.selectbox("Go to page", ["Dashboard", "Readings", "Badges", "Leaderboard"])

    # -------------------------
    # Dashboard
    # -------------------------
    if page == "Dashboard":
        st.header("Today's Reading")
        user_email = st.session_state["email"]

        # Example reading plan for today
        reading_plan = {str(date.today()): [("Genesis", 1), ("Genesis", 2)]}
        today_chapters = get_today_reading(reading_plan)

        # Get user progress
        user_ref = db.collection("users").document(user_email)
        user_data = user_ref.get().to_dict()
        progress = user_data.get("progress", {})

        # Display checkboxes
        for book, chapter in today_chapters:
            key = f"{book}_{chapter}"
            completed = progress.get(key, False)
            checked = st.checkbox(f"{book} {chapter}", value=completed)
            if checked != completed:
                progress[key] = checked
                user_ref.update({"progress": progress})

        # Show streak & badges
        st.write("Current streak:", calculate_streak(progress))
        st.write("Badges:", assign_badges(progress))

    # -------------------------
    # Full Bible Reading
    # -------------------------
    elif page == "Readings":
        st.header("Read the Bible")
        book = st.selectbox("Select Book", list(bible_text.keys()))
        chapter = st.number_input("Chapter", 1, len(bible_text[book]), step=1)
        st.subheader(f"{book} {chapter}")
        st.write(bible_text[book][str(chapter)])

    # -------------------------
    # Badges
    # -------------------------
    elif page == "Badges":
        st.header("Your Badges")
        user_email = st.session_state["email"]
        user_doc = db.collection("users").document(user_email).get()
        badges = user_doc.to_dict().get("badges", [])
        if badges:
            for badge in badges:
                st.write(f"🏆 {badge}")
        else:
            st.write("No badges yet. Keep reading!")

    # -------------------------
    # Leaderboard
    # -------------------------
    elif page == "Leaderboard":
        st.header("Leaderboard")
        users = db.collection("users").stream()
        leaderboard = []
        for user in users:
            data = user.to_dict()
            streak = data.get("streak", 0)
            leaderboard.append((user.id, streak))
        leaderboard.sort(key=lambda x: x[1], reverse=True)
        for i, (user, streak) in enumerate(leaderboard, 1):
            st.write(f"{i}. {user} — {streak} days streak")
