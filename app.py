import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from model import predict_productivity_score, train_model_if_needed
from utils import parse_subjects_text, generate_smart_plan, summarize_plan
import matplotlib.pyplot as plt

st.set_page_config(page_title="Smart Student Time Planner", layout="wide")

# Header
st.title("🕒 Smart Student Time Planner — AI Scheduler (Dark)")
st.markdown("Enter subjects and get a smart day plan tailored to your energy and available time.")

# Sidebar inputs
st.sidebar.header("Profile & Day")

day_option = st.sidebar.selectbox("Which day", ["Today", "Tomorrow", "Choose Date"])
if day_option == "Choose Date":
    chosen_date = st.sidebar.date_input("Select date", datetime.now().date())
elif day_option == "Today":
    chosen_date = datetime.now().date()
else:
    chosen_date = datetime.now().date() + timedelta(days=1)

st.sidebar.header("Availability & Energy")
avail_hours = st.sidebar.slider("Free study hours for the selected day", 1, 12, 4)
energy = st.sidebar.radio("Energy level for the day", ["Low", "Medium", "High"])
st.sidebar.markdown("---")
st.sidebar.header("Focus Settings")
block_min = st.sidebar.selectbox("Preferred focus block (minutes)", [25,30,45,60])

st.sidebar.markdown("---")
st.sidebar.header("Subjects Input")
st.sidebar.write("Enter one subject per line: Subject, difficulty(1-5), priority(1-5)")
subjects_text = st.sidebar.text_area("Subjects (one per line)", value="Math,4,5\nPhysics,3,4\nEnglish,2,3")

if st.sidebar.button("Load example"):
    subjects_text = "Math,4,5\nComputer Science,3,5\nHistory,2,2"

# Tabs: Planner and Insights
tab1, tab2 = st.tabs(["📅 Planner","📊 Insights"])

# Prepare subjects dataframe
subjects_df = parse_subjects_text(subjects_text)

# Ensure model ready (trivial training handled inside)
train_model_if_needed()

with tab1:
    st.header(f"Personalized Plan for {chosen_date}")
    st.subheader("Subjects overview")
    if subjects_df.empty:
        st.info("No subjects provided. Enter subjects in the sidebar to generate a plan.")
    else:
        st.dataframe(subjects_df)

    if st.button("Generate Smart Day Plan"):
        # predict productivity score (0-100)
        prod_score = predict_productivity_score(avail_hours, len(subjects_df), energy)
        st.write(f"**Predicted productivity score:** {prod_score} (used to size the plan)")

        plan_df = generate_smart_plan(subjects_df, avail_hours, energy, block_min, prod_score)
        st.write("### Generated Plan (time slots)")
        st.table(plan_df)

        st.write("### Short Summary")
        st.markdown(summarize_plan(plan_df))

with tab2:
    st.header("Insights & Visuals")
    if subjects_df.empty:
        st.info("No data to show. Add subjects and generate a plan first.")
    else:
        # if a plan exists in session state show visuals, otherwise show potential allocation
        try:
            plan_df  # check if exists
        except NameError:
            plan_df = None

        # show pie chart of minutes per subject based on current weights
        weights = subjects_df.set_index('subject')['priority']
        alloc = (weights / weights.sum()) * (avail_hours*60)
        alloc_df = alloc.reset_index().rename(columns={0:'minutes'})
        fig1, ax1 = plt.subplots(figsize=(6,4))
        ax1.pie(alloc, labels=alloc.index, autopct='%1.0f%%', startangle=90)
        ax1.set_title('Proportional Time Allocation by Priority')
        st.pyplot(fig1)

        st.markdown("### Tips ")
        # Simple tips based on energy & upcoming exams
        if energy == 'Low':
            st.write("- Today your energy is low: prefer short focused blocks (25–30 min) and more breaks.")
        else:
            st.write("- Good energy: use longer deep-focus blocks and minimize distractions.")

        soonest = subjects_df[subjects_df['exam_date'].notna()].sort_values('exam_date').head(1)
        if not soonest.empty:
            d = soonest.iloc[0]
            days_left = (pd.to_datetime(d['exam_date']) - pd.Timestamp(datetime.now().date())).days
            st.write(f"- Soonest exam: **{d['subject']}** in {days_left} days. Prioritize revision for this subject.")


