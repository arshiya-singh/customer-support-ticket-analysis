"""Data and metrics for the ticket overview."""

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Sequence

import pandas as pd


FILTER_COLUMNS = ("queue", "priority", "type", "language")
TAG_COLUMNS = tuple(f"tag_{number}" for number in range(1, 9))
TEXT_COLUMNS = ("subject", "body", "answer")


@dataclass(frozen=True)
class Overview:
    total: int
    high_priority: int
    high_priority_share: float | None
    by_type: pd.Series
    by_language: pd.Series


def load_tickets(path: str | Path) -> pd.DataFrame:
    """Load one row per CSV record, with a stable row index for joins."""
    return pd.read_csv(path, dtype="string")


def filter_tickets(
    tickets: pd.DataFrame, selections: dict[str, Sequence[str]]
) -> pd.DataFrame:
    """Match any selected value within a field and all active fields."""
    matches = pd.Series(True, index=tickets.index)
    for field, values in selections.items():
        if values:
            matches &= tickets[field].isin(values)
    return tickets.loc[matches]


def summarize(tickets: pd.DataFrame) -> Overview:
    total = len(tickets)
    high_priority = int(tickets["priority"].eq("high").sum())
    return Overview(
        total=total,
        high_priority=high_priority,
        high_priority_share=high_priority / total if total else None,
        by_type=tickets["type"].fillna("Unknown").value_counts(),
        by_language=tickets["language"].fillna("Unknown").value_counts(),
    )
