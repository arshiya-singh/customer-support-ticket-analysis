"""Queue, topic, and ticket search calculations."""

import re
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from ticket_overview import TAG_COLUMNS


PRIORITIES = ("low", "medium", "high")
DISPLAY_ESCAPES = {r"\r\n": "\n", r"\n": "\n", r"\r": "\n", r"\t": "\t"}


def format_ticket_text(text: str) -> str:
    """Render escaped line breaks and tabs without changing other text."""
    return re.sub(r"\\r\\n|\\[nrt]", lambda match: DISPLAY_ESCAPES[match[0]], text)


def build_tag_index(tickets: pd.DataFrame) -> pd.DataFrame:
    """Return one row per distinct ticket and normalized tag."""
    pairs = (
        tickets.loc[:, list(TAG_COLUMNS)]
        .rename_axis("ticket_id")
        .reset_index()
        .melt(id_vars="ticket_id", value_name="label")[["ticket_id", "label"]]
        .dropna(subset=["label"])
    )
    pairs["label"] = pairs["label"].str.strip()
    pairs = pairs.loc[pairs["label"].ne("")].copy()
    pairs["tag"] = pairs["label"].str.casefold()
    return pairs.drop_duplicates(["ticket_id", "tag"], ignore_index=True)


def load_reviewed_aliases(path: str | Path) -> dict[str, str]:
    """Load only clear, reviewed translations and English aliases."""
    review = pd.read_csv(path, dtype="string", keep_default_na=False)
    required = {"source_tag", "english_suggestion", "kind", "decision"}
    if not required.issubset(review.columns):
        raise ValueError("Alias review is missing required columns.")
    approved = review.loc[
        review["decision"].eq("propose") & review["kind"].isin(["translation", "english_alias"])
    ]
    source = approved["source_tag"].str.strip().str.casefold()
    target = approved["english_suggestion"].str.strip().str.casefold()
    if not source.is_unique or source.eq("").any() or target.eq("").any():
        raise ValueError("Alias review must have unique source tags and nonempty labels.")
    if set(source) & set(target):
        raise ValueError("Aliases must point directly to canonical tags, not other aliases.")
    return dict(zip(source, target))


def canonicalize_tags(tag_index: pd.DataFrame, aliases: dict[str, str]) -> pd.DataFrame:
    """Build an analytical index without modifying the raw tag index or tickets."""
    canonical = tag_index.copy()
    targets = tag_index["tag"].map(aliases)
    mapped = targets.notna()
    labels = tag_index.drop_duplicates("tag").set_index("tag")["label"]
    canonical.loc[mapped, "tag"] = targets[mapped]
    canonical.loc[mapped, "label"] = targets[mapped].map(labels).fillna(targets[mapped])
    return canonical.drop_duplicates(["ticket_id", "tag"], ignore_index=True)


def filter_by_tags(
    tickets: pd.DataFrame, tag_index: pd.DataFrame, tags: Sequence[str]
) -> pd.DataFrame:
    if not tags:
        return tickets
    matching_ids = tag_index.loc[tag_index["tag"].isin(tags), "ticket_id"]
    return tickets.loc[tickets.index.isin(matching_ids)]


def queue_workload(tickets: pd.DataFrame) -> pd.DataFrame:
    queues = tickets["queue"].fillna("Unknown queue")
    priorities = tickets["priority"].fillna("unknown")
    counts = pd.crosstab(queues, priorities).rename_axis(index="queue", columns=None)
    order = [*PRIORITIES, *sorted(set(counts.columns) - set(PRIORITIES))]
    counts = counts.reindex(columns=order, fill_value=0)
    counts["total"] = counts.sum(axis=1)
    counts["high_share"] = counts["high"] / counts["total"]
    return counts.sort_values("total", ascending=False, kind="stable")


def top_tags(tickets: pd.DataFrame, tag_index: pd.DataFrame, limit: int = 15) -> pd.DataFrame:
    visible = tag_index.loc[tag_index["ticket_id"].isin(tickets.index)]
    counts = visible.groupby("tag").size().rename("tickets").reset_index()
    counts = counts.sort_values(["tickets", "tag"], ascending=[False, True]).head(limit)
    counts["share"] = counts["tickets"] / len(tickets) if len(tickets) else 0.0
    return counts


def search_tickets(tickets: pd.DataFrame, query: str) -> pd.DataFrame:
    """Search subject and body, treating the query as literal text."""
    query = query.strip()
    if not query:
        return tickets
    matches = pd.Series(False, index=tickets.index)
    for field in ("subject", "body"):
        matches |= tickets[field].str.contains(query, case=False, regex=False, na=False)
    return tickets.loc[matches]
