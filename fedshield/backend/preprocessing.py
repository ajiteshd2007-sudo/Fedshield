"""Preprocessing pipeline shared by local, centralized and federated training.

Cleaning -> missing/infinite values -> feature selection -> encoding -> scaling -> split.
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from data.generate_dataset import FEATURES, LABELS

BINARY_MAP = {"NORMAL": 0, **{a: 1 for a in LABELS if a != "NORMAL"}}
MULTI_MAP = {l: i for i, l in enumerate(LABELS)}


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df[FEATURES] = df[FEATURES].replace([np.inf, -np.inf], np.nan)
    medians = df[FEATURES].median(numeric_only=True)
    df[FEATURES] = df[FEATURES].fillna(medians)
    df[FEATURES] = df[FEATURES].fillna(0.0)
    return df


def encode_labels(df: pd.DataFrame, mode: str) -> np.ndarray:
    mapping = BINARY_MAP if mode == "binary" else MULTI_MAP
    return df["Label"].map(mapping).values.astype(np.int64)


def fit_scaler(df: pd.DataFrame) -> StandardScaler:
    df = clean(df)
    scaler = StandardScaler()
    scaler.fit(df[FEATURES].values)
    return scaler


def transform(df: pd.DataFrame, scaler: StandardScaler, mode: str = "binary"):
    df = clean(df)
    X = scaler.transform(df[FEATURES].values).astype(np.float32)
    y = encode_labels(df, mode)
    return X, y


def split(df: pd.DataFrame, test_size=0.2, seed=42):
    return train_test_split(df, test_size=test_size, random_state=seed, stratify=df["Label"])


def num_classes(mode: str) -> int:
    return 2 if mode == "binary" else len(LABELS)


def class_names(mode: str):
    return ["NORMAL", "ATTACK"] if mode == "binary" else LABELS
