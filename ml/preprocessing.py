"""
Data preprocessing pipeline for the polling ML module.

Handles:
- Loading the dataset from CSV
- Missing value imputation
- Duplicate removal
- Categorical encoding
- Feature scaling
- Train/validation/test split

No data leakage: the scaler and encoder are fit on training data only.
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "../data/polling_dataset.csv")

# Features used for prediction
CATEGORICAL_FEATURES = ["age_group", "gender", "location", "poll_category", "historical_voting_behavior"]
NUMERICAL_FEATURES = ["hour_of_day", "day_of_week"]
TARGET = "selected_option"


def load_and_clean(path: str = DATA_PATH) -> pd.DataFrame:
    """Load dataset, remove duplicates and handle missing values."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found at {path}. Run: python scripts/generate_dataset.py")

    df = pd.read_csv(path)

    # Drop exact duplicates
    initial_len = len(df)
    df = df.drop_duplicates()

    # Fill missing categorical values with 'Unknown'
    for col in CATEGORICAL_FEATURES:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")

    # Fill missing numerical values with median
    for col in NUMERICAL_FEATURES:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())

    # Ensure target column exists
    if TARGET not in df.columns:
        raise ValueError(f"Target column '{TARGET}' not found in dataset")

    print(f"Loaded {initial_len} records → {len(df)} after cleaning")
    return df


def build_preprocessor():
    """Build a sklearn ColumnTransformer for feature preprocessing."""
    categorical_transformer = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    numerical_transformer = StandardScaler()

    preprocessor = ColumnTransformer(transformers=[
        ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ("num", numerical_transformer, NUMERICAL_FEATURES),
    ])
    return preprocessor


def prepare_data(df: pd.DataFrame):
    """
    Split features and target, then split into train/val/test sets.
    Returns: X_train, X_val, X_test, y_train, y_val, y_test, label_encoder
    """
    # Encode target labels
    le = LabelEncoder()
    y = le.fit_transform(df[TARGET])

    # Select only the feature columns that exist in the dataframe
    available_cat = [c for c in CATEGORICAL_FEATURES if c in df.columns]
    available_num = [c for c in NUMERICAL_FEATURES if c in df.columns]
    feature_cols = available_cat + available_num

    X = df[feature_cols]

    # 70% train, 15% val, 15% test
    X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.30, random_state=42, stratify=y)
    X_val, X_test, y_val, y_test = train_test_split(X_temp, y_temp, test_size=0.50, random_state=42, stratify=y_temp)

    print(f"Split: train={len(X_train)}, val={len(X_val)}, test={len(X_test)}")
    return X_train, X_val, X_test, y_train, y_val, y_test, le
