"""Splits agrupados para evitar fuga de informacion entre entrevistas."""

from __future__ import annotations

from typing import Iterator, Tuple

import pandas as pd

from .. import config


def grouped_split(
    df: pd.DataFrame,
    group_col: str = "split_group",
    test_size: float | None = None,
    seed: int | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Divide por grupo (fuente) para que una entrevista no caiga en train y test."""
    from sklearn.model_selection import GroupShuffleSplit

    settings = config.project().get("splits", {})
    test_size = float(test_size if test_size is not None else settings.get("test_size", 0.2))
    seed = int(seed if seed is not None else settings.get("seed", config.seed()))

    if group_col not in df.columns:
        raise ValueError(f"Falta la columna de grupo: {group_col}")
    if df[group_col].nunique() < 2:
        raise ValueError("Se necesitan al menos dos grupos (fuentes) para dividir.")

    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    train_index, test_index = next(splitter.split(df, groups=df[group_col]))
    return df.iloc[train_index].copy(), df.iloc[test_index].copy()


def leave_one_president_out(
    df: pd.DataFrame,
    president_col: str = "president",
) -> Iterator[Tuple[str, pd.DataFrame, pd.DataFrame]]:
    """Genera ``(presidente, train, test)`` dejando un gobierno fuera."""
    if president_col not in df.columns:
        raise ValueError(f"Falta la columna {president_col}")

    for president in sorted(df[president_col].dropna().unique()):
        test = df[df[president_col] == president].copy()
        train = df[df[president_col] != president].copy()
        if test.empty or train.empty:
            continue
        yield str(president), train, test
