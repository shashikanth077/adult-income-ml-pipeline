"""Data loading, cleaning, splitting and the feature-engineering pipeline.

Every transformation lives inside one scikit-learn ColumnTransformer so that it
is fitted on the training data only (no test-set leakage) and can be saved
together with the model.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "adult.csv"
DATA_URL = "https://raw.githubusercontent.com/jbrownlee/Datasets/master/adult-all.csv"
RANDOM_STATE = 42
TEST_SIZE = 0.20

COLUMNS = [
    "age", "workclass", "fnlwgt", "education", "education-num", "marital-status",
    "occupation", "relationship", "race", "sex", "capital-gain", "capital-loss",
    "hours-per-week", "native-country", "income",
]
TARGET = "income"

# Feature groups (see the Feature Documentation Table in the report)
SCALE_NUM = ["age", "education-num"]
SKEWED_NUM = ["capital-gain", "capital-loss"]
HOURS = ["hours-per-week"]
CAT_MISSING = ["workclass", "occupation"]
CAT_PLAIN = ["marital-status", "relationship", "race", "sex"]
CAT_HIGH_CARD = ["native-country"]
DROPPED = ["education", "fnlwgt"]
FEATURES = SCALE_NUM + SKEWED_NUM + HOURS + CAT_MISSING + CAT_PLAIN + CAT_HIGH_CARD

PART_TIME_HOURS = 35          # hours-per-week below this -> part-time flag
RARE_COUNTRY_MIN_FREQ = 0.01  # countries under 1 % of training rows -> "Other"


# --------------------------------------------------------------------------- #
# Loading and cleaning
# --------------------------------------------------------------------------- #
def sha256(path: Path = RAW_PATH) -> str:
    """Hash of the raw file: the data version used in the experiment log."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_raw(path: Path = RAW_PATH) -> pd.DataFrame:
    """Read the header-less CSV, turn '?' into NaN and trim spaces."""
    return pd.read_csv(path, header=None, names=COLUMNS,
                       na_values="?", skipinitialspace=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Label cleaning + exact-duplicate removal (done before the split)."""
    df = df.copy()
    # The original adult.test file writes labels as '<=50K.' - strip the dot.
    df[TARGET] = df[TARGET].str.strip().str.rstrip(".")
    df[TARGET] = df[TARGET].map({"<=50K": 0, ">50K": 1}).astype(int)
    # Identical rows could land in both train and test; drop them first.
    df = df.drop_duplicates().reset_index(drop=True)
    return df


def load_clean(path: Path = RAW_PATH) -> pd.DataFrame:
    return clean(load_raw(path))


def split(df: pd.DataFrame):
    """Stratified 80/20 split with a fixed seed. The test part is not touched
    until the final evaluation."""
    X, y = df[FEATURES], df[TARGET]
    return train_test_split(X, y, test_size=TEST_SIZE, stratify=y,
                            random_state=RANDOM_STATE)


# --------------------------------------------------------------------------- #
# Custom, stateless feature functions
# --------------------------------------------------------------------------- #
def skew_features(X):
    """capital-gain / capital-loss -> [has_gain, has_loss, log1p(gain), log1p(loss)]."""
    X = np.asarray(X, dtype=float)
    return np.hstack([(X > 0).astype(float), np.log1p(X)])


def skew_names(_, names_in):
    names_in = list(names_in)
    return np.array([f"has_{n.split('-')[1]}" for n in names_in]
                    + [f"log1p_{n}" for n in names_in], dtype=object)


def hours_features(X):
    """hours-per-week -> [hours, part_time flag]."""
    X = np.asarray(X, dtype=float)
    return np.hstack([X, (X < PART_TIME_HOURS).astype(float)])


def hours_names(_, names_in):
    return np.array(list(names_in) + ["part_time"], dtype=object)


def build_preprocessor() -> ColumnTransformer:
    """One ColumnTransformer that implements the whole FDT."""
    numeric = Pipeline([("scale", StandardScaler())])
    skewed = Pipeline([
        ("flag_log", FunctionTransformer(skew_features, feature_names_out=skew_names)),
        ("scale", StandardScaler()),
    ])
    hours = Pipeline([
        ("part_time", FunctionTransformer(hours_features, feature_names_out=hours_names)),
        ("scale", StandardScaler()),
    ])
    cat_missing = Pipeline([
        ("unknown", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    cat_plain = Pipeline([
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    country = Pipeline([
        ("unknown", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("onehot", OneHotEncoder(min_frequency=RARE_COUNTRY_MIN_FREQ,
                                 handle_unknown="infrequent_if_exist",
                                 sparse_output=False)),
    ])
    return ColumnTransformer(
        [
            ("num", numeric, SCALE_NUM),
            ("skew", skewed, SKEWED_NUM),
            ("hours", hours, HOURS),
            ("cat_missing", cat_missing, CAT_MISSING),
            ("cat", cat_plain, CAT_PLAIN),
            ("country", country, CAT_HIGH_CARD),
        ],
        remainder="drop",  # education and fnlwgt are dropped
        verbose_feature_names_out=True,
    )


def make_pipeline(model) -> Pipeline:
    return Pipeline([("prep", build_preprocessor()), ("model", model)])


def feature_names(fitted_pipeline: Pipeline) -> list[str]:
    names = fitted_pipeline.named_steps["prep"].get_feature_names_out()
    return [n.replace("infrequent_sklearn", "Other") for n in names]
