# utils.py
import pandas as pd
from datetime import datetime, timedelta
import random

def parse_subjects_text(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(',')]
        subject = parts[0]
        difficulty = int(parts[1]) if len(parts)>1 and parts[1].isdigit() else 3
        priority = int(parts[2]) if len(parts)>2 and parts[2].isdigit() else 3
        exam_date = pd.NaT
        if len(parts)>3 and parts[3]:
            try:
                exam_date = pd.to_datetime(parts[3]).date()
            except Exception:
                exam_date = pd.NaT
        rows.append({'subject':subject,'difficulty':difficulty,'priority':priority,'exam_date':exam_date})
    return pd.DataFrame(rows)

def generate_smart_plan(subjects_df, avail_hours, energy, block_min, prod_score):
    # energy factor
    ef = {'Low':0.7,'Medium':1.0,'High':1.3}.get(energy,1.0)
    # total minutes available adjusted by productivity
    total_minutes = int(avail_hours * 60 * (prod_score/100.0) * ef)
    if total_minutes < block_min:
        total_minutes = avail_hours * 60  # fallback to available time

    # compute weights by priority and difficulty (higher priority & higher difficulty => more time)
    w = subjects_df['priority'] * (1 + (subjects_df['difficulty']-3)*0.1)
    w = w.clip(lower=0.1)
    w = w / w.sum()

    # determine number of blocks roughly: more productive -> more blocks
    blocks = max(1, int((prod_score/20)))
    # block length target
    avg_block = max(block_min, int(total_minutes/blocks))

    # build schedule starting from 09:00
    start = datetime.strptime("09:00","%H:%M")
    rows = []
    remaining = total_minutes
    subjects = subjects_df['subject'].tolist()

    # allocate minutes per subject based on weights
    alloc = (w * total_minutes).round().astype(int)
    # ensure at least block_min for each high priority subject
    for subj, minutes in alloc.items():
        if minutes < block_min:
            alloc[subj] = block_min

    for subj, minutes in alloc.items():
        # split subject minutes into blocks of size ~avg_block
        while minutes > 0 and remaining > 0:
            bl = min(minutes, avg_block, remaining)
            # randomize block slightly
            bl = int(bl * random.uniform(0.85,1.15))
            end = start + timedelta(minutes=bl)
            rows.append({'time':f"{start.strftime('%I:%M %p')} - {end.strftime('%I:%M %p')}", 'subject':subj, 'minutes':bl})
            start = end + timedelta(minutes=random.randint(5,15))  # break
            minutes -= bl
            remaining -= bl
            if remaining <= 0:
                break

    sched = pd.DataFrame(rows)
    return sched

def summarize_plan(plan_df):
    if plan_df is None or plan_df.empty:
        return "No plan generated."
    total = plan_df['minutes'].sum()
    subjects = plan_df['subject'].value_counts().to_dict()
    s = f"Total planned minutes: {total}.\nSubject distribution: " + ", ".join([f"{k}({v} blocks)" for k,v in subjects.items()])
    return s
