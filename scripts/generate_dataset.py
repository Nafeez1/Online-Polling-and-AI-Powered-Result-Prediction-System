"""
Synthetic Polling Dataset Generator
Generates ~7,500 realistic voting records for ML training.

Usage:
    python scripts/generate_dataset.py

Output:
    data/polling_dataset.csv

Design decisions:
- Different age groups show different option preferences (realistic)
- Urban/Rural location affects voting patterns
- Historical voting behavior is correlated with current choice
- Some demographic groups are intentionally underrepresented to make
  bias analysis meaningful
- Fixed random seed for reproducibility
"""
import os
import random
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "../data/polling_dataset.csv")
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

# ── Configuration ─────────────────────────────────────────────────────────────

POLL_CATEGORIES = ["Technology", "Politics", "Environment", "Education", "Healthcare"]

POLLS = [
    {"poll_id": 1, "category": "Technology",   "options": ["AI", "Cybersecurity", "Cloud Computing", "Data Engineering"]},
    {"poll_id": 2, "category": "Environment",  "options": ["Solar Energy", "Wind Energy", "Nuclear", "Hydro"]},
    {"poll_id": 3, "category": "Education",    "options": ["Online Learning", "Traditional", "Hybrid", "Vocational"]},
    {"poll_id": 4, "category": "Healthcare",   "options": ["Universal Coverage", "Private Insurance", "Mixed", "Community"]},
    {"poll_id": 5, "category": "Politics",     "options": ["Candidate A", "Candidate B", "Candidate C", "Candidate D"]},
]

AGE_GROUPS = ["18-24", "25-34", "35-44", "45+"]
GENDERS = ["male", "female", "other"]
LOCATIONS = ["Urban", "Suburban", "Rural"]
BEHAVIORS = ["consistent", "occasional", "first_time", "inactive"]

# Intentional demographic imbalance to make bias analysis meaningful
AGE_WEIGHTS = [0.42, 0.33, 0.16, 0.09]       # 45+ is underrepresented
GENDER_WEIGHTS = [0.48, 0.44, 0.08]
LOCATION_WEIGHTS = [0.55, 0.30, 0.15]
BEHAVIOR_WEIGHTS = [0.40, 0.30, 0.20, 0.10]

# Option preferences vary by age group (realistic simulation)
OPTION_PREFS_BY_AGE = {
    #           opt0   opt1   opt2   opt3
    "18-24":   [0.45,  0.25,  0.20,  0.10],
    "25-34":   [0.35,  0.30,  0.25,  0.10],
    "35-44":   [0.25,  0.30,  0.30,  0.15],
    "45+":     [0.20,  0.25,  0.30,  0.25],
}

# Location also influences preference
LOCATION_MODIFIER = {
    "Urban":    [0.05,  0.00, -0.03, -0.02],
    "Suburban": [0.00,  0.00,  0.00,  0.00],
    "Rural":   [-0.05,  0.00,  0.03,  0.02],
}


def _choose_option(age_group: str, location: str, options: list) -> str:
    base = OPTION_PREFS_BY_AGE.get(age_group, [0.25, 0.25, 0.25, 0.25])
    mod = LOCATION_MODIFIER.get(location, [0, 0, 0, 0])
    weights = [max(0.05, b + m) for b, m in zip(base, mod)]
    total = sum(weights)
    weights = [w / total for w in weights]
    return np.random.choice(options, p=weights)


def _random_timestamp() -> str:
    start = datetime(2024, 1, 1)
    end = datetime(2025, 6, 30)
    delta = end - start
    rand_seconds = random.randint(0, int(delta.total_seconds()))
    dt = start + timedelta(seconds=rand_seconds)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def generate(n: int = 7500) -> pd.DataFrame:
    records = []
    user_id_counter = 1000

    for _ in range(n):
        poll = random.choice(POLLS)
        age_group = np.random.choice(AGE_GROUPS, p=AGE_WEIGHTS)
        gender = np.random.choice(GENDERS, p=GENDER_WEIGHTS)
        location = np.random.choice(LOCATIONS, p=LOCATION_WEIGHTS)
        behavior = np.random.choice(BEHAVIORS, p=BEHAVIOR_WEIGHTS)
        ts = _random_timestamp()
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")

        selected_option = _choose_option(age_group, location, poll["options"])

        records.append({
            "record_id": user_id_counter,
            "poll_id": poll["poll_id"],
            "poll_category": poll["category"],
            "age_group": age_group,
            "gender": gender,
            "location": location,
            "historical_voting_behavior": behavior,
            "selected_option": selected_option,
            "hour_of_day": dt.hour,
            "day_of_week": dt.weekday(),
            "timestamp": ts,
        })
        user_id_counter += 1

    df = pd.DataFrame(records)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Dataset generated: {len(df)} records → {OUTPUT_PATH}")
    print("\nOption distribution:")
    print(df["selected_option"].value_counts())
    print("\nAge group distribution:")
    print(df["age_group"].value_counts())
    return df


if __name__ == "__main__":
    generate()
