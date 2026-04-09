# train.py: this will train MY ML model for house price prediction (iteration 3)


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


#this is the path to the CSV (in project data folder)
CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "UK_House_Price_Prediction_dataset_2015_to_2024.csv")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.joblib")
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "ml_config.json")

#this is the target column which is the price we want to predict
TARGET_COL = "price"

# the feature columns i am using are:
#property_type includes detached, terraced, semi detached, flat and other
#new_build: yes or no
# freehold: freehold or leasehold
# county
#year
FEATURE_COLS = ["property_type", "new_build", "freehold", "county", "year"]


def load_and_prepare_data(): #this function loads the dataset and prepares it for the model to use
    print(f"Loading data from {CSV_PATH}...") #a print message is shown to show the data is being loaded
    df = pd.read_csv(CSV_PATH) #this will read the csv file into a pandas dataframe

    #this will extract year from date column
    df["date"] = pd.to_datetime(df["date"], errors="coerce") #convert the date column into a datset format
    df["year"] = df["date"].dt.year #extract the year from the date column
    df["year"] = df["year"].fillna(df["year"].median()).astype(int) #this will fill any missing year values using the median year

    #this will drop rows where target is missing
    df = df.dropna(subset=[TARGET_COL])
    df = df[df[TARGET_COL] > 0]  #will remove any invalid prices

    #this will fill missing categoricals with a placeholder
    for col in ["property_type", "new_build", "freehold", "county"]:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown").astype(str)

    return df #return the cleaned and prepared dataset


def build_pipeline(): #this function builds a preprocessing pipeline for the ML model, it prepares both numeric and categorical data so it can be used for training

    #imputing with median as it is numeric
    numeric_features = ["year"] #defining the numeric fetaures - in this case it is years
    numeric_transformer = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
    ])

    #this is categorical
    categorical_features = ["property_type", "new_build", "freehold", "county"]
    categorical_transformer = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")), #replace missing values with the most common value
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])


    #the columntransformer allows different transformations to be applied to different columns
    preprocessor = ColumnTransformer([
        ("num", numeric_transformer, numeric_features), #apply the numeric transformer
        ("cat", categorical_transformer, categorical_features), #apply the categorical transformer
    ])

    model = Pipeline([
        ("preprocessor", preprocessor),#this runs the columntransformer which prepares the data by handling missing values and encoding categorical features
        ("regressor", RandomForestRegressor(n_estimators=100, random_state=42)), #this train the machine learning model and RandomForestRegressor is used to predict the house price
    ])     #n_estimators=100 means the model builds 100 decision trees

    return model


def save_config(df, model): #this function saves and creates a configuration file, this stores mappings and settings used by the ML model and the application

    counties = sorted(df["county"].dropna().unique().tolist()) #this gets a sorted list of all the unique counties from the dataset and removes any missing values
    property_types = ["D", "S", "T", "F", "O"] # this defines the possible options for categorical features which are used later for the input and encoding
    new_build_options = ["Y", "N"]
    freehold_options = ["F", "L"]

    config = { #this creates a configuartion dictionary which stores important settings for the system
        "feature_columns": FEATURE_COLS, #list of input features
        "target_column": TARGET_COL, #coloumn the model predicts
        "counties": counties, #all available counties
        "property_type_map": { #this maps short property codes to full names
            "D": "Detached",
            "S": "Semi-detached",
            "T": "Terraced",
            "F": "Flat",
            "O": "Other",
        },
        "new_build_map": {"Y": "Yes", "N": "No"}, #this maps new build values
        "freehold_map": {"F": "Freehold", "L": "Leasehold"}, #this maps freehold/leasehold values
    }
    with open(CONFIG_PATH, "w") as f: #this opens the config file and writes the dictionary in JSON
        json.dump(config, f, indent=2)
    print(f"Saved config to {CONFIG_PATH}") #this prints a confirmation message


def main(): #this is the main function for trainign the ML model
    df = load_and_prepare_data() #loads and cleans the datset before using it

    X = df[FEATURE_COLS] #this separates the input features and the target coloumn, x stores the values used to make predictions
    y = df[TARGET_COL] #y stores the actual house prices

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    #this splits the input features and the target coloumn, 80% is used to train the model and 20% is used to to test it
    #random_state+=42 makes sure that the split is the same each time

    print("Training model...") #this prints a message so the user knows training has started
    model = build_pipeline() #this builds the ML pipeline and train it using the training data
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test) #uses the trained model to make predictions on the test data
    mae = mean_absolute_error(y_test, y_pred) #this works out the mean absolute error and shows the average diff between the predicted price and the real price so it helps measure accuracy
    print(f"MAE on test set: £{mae:,.0f}")

    joblib.dump(model, MODEL_PATH) #saves the trained model so it can be used later in the flask app
    print(f"Saved model to {MODEL_PATH}")

    save_config(df, model) #saves the config file for use in the application
    print("Done! run the flask app to use the model.") #prints a final message when everything is complete


if __name__ == "__main__":
    main()
