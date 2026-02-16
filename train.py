# train.py: this will train ML model for house price prediction (Iteration 3)


import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
import joblib
import json
import os

# -------------------------
# CONFIG
# -------------------------
#this is the path to the CSV (in project data folder)
CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "UK_House_Price_Prediction_dataset_2015_to_2024.csv")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "ml_config.json")

# Target column - the price we want to predict
TARGET_COL = "price"

# Feature columns we use (dataset has no bedrooms/bathrooms - we use what's available)
# Picked: property_type, new_build, freehold, county, year
# - property_type: D=Detached, T=Terraced, S=Semi-detached, F=Flat, O=Other
# - new_build: Y/N
# - freehold: F=Freehold, L=Leasehold
# - county: location (e.g. KENT, ESSEX)
# - year: extracted from date, affects price over time
FEATURE_COLS = ["property_type", "new_build", "freehold", "county", "year"]


def load_and_prepare_data():
    """Load CSV, handle missing values, add year column."""
    print(f"Loading data from {CSV_PATH}...")
    df = pd.read_csv(CSV_PATH)

    # Extract year from date column (format: 2017-08-07)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = df["date"].dt.year
    df["year"] = df["year"].fillna(df["year"].median()).astype(int)

    # Drop rows where target is missing
    df = df.dropna(subset=[TARGET_COL])
    df = df[df[TARGET_COL] > 0]  # Remove invalid prices

    # Fill missing categoricals with a placeholder (pipeline will handle)
    for col in ["property_type", "new_build", "freehold", "county"]:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown").astype(str)

    return df


def build_pipeline():
    """Build sklearn Pipeline with ColumnTransformer."""
    # Numeric: just year - impute with median
    numeric_features = ["year"]
    numeric_transformer = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
    ])

    # Categorical: property_type, new_build, freehold, county - impute + one-hot
    categorical_features = ["property_type", "new_build", "freehold", "county"]
    categorical_transformer = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])

    preprocessor = ColumnTransformer([
        ("num", numeric_transformer, numeric_features),
        ("cat", categorical_transformer, categorical_features),
    ])

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", RandomForestRegressor(n_estimators=100, random_state=42)),
    ])

    return model


def save_config(df, model):
    """Save counties list and feature info for Flask form dropdowns."""
    counties = sorted(df["county"].dropna().unique().tolist())
    property_types = ["D", "S", "T", "F", "O"]
    new_build_options = ["Y", "N"]
    freehold_options = ["F", "L"]

    config = {
        "feature_columns": FEATURE_COLS,
        "target_column": TARGET_COL,
        "counties": counties,
        "property_type_map": {
            "D": "Detached",
            "S": "Semi-detached",
            "T": "Terraced",
            "F": "Flat",
            "O": "Other",
        },
        "new_build_map": {"Y": "Yes", "N": "No"},
        "freehold_map": {"F": "Freehold", "L": "Leasehold"},
    }
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)
    print(f"Saved config to {CONFIG_PATH}")


def main():
    df = load_and_prepare_data()

    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    print("Training model...")
    model = build_pipeline()
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    print(f"MAE on test set: £{mae:,.0f}")

    joblib.dump(model, MODEL_PATH)
    print(f"Saved model to {MODEL_PATH}")

    save_config(df, model)
    print("Done! Run the Flask app to use the model.")


if __name__ == "__main__":
    main()
