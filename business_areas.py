"""Curated business areas derived from canonical ticket tags."""

from collections.abc import Sequence

import pandas as pd


BUSINESS_AREAS = {
    "Service Reliability": {
        "Interruptions & recovery": ("disruption", "outage", "recovery"),
    },
    "Security & Privacy": {
        "Security threats & vulnerabilities": (
            "security", "virus", "malware", "phishing", "vulnerability", "unauthorized access",
        ),
        "Data privacy & protection": ("data privacy", "data protection", "privacy", "data breach"),
    },
    "Growth & Strategy": {
        "Sales & leads": ("sales", "lead"),
        "Brand & campaigns": (
            "brand", "brand development", "brand growth", "brand visibility", "branding",
            "campaign", "content creation", "marketing",
        ),
        "Digital marketing & strategy": (
            "digital", "digital marketing", "digital strategy", "engagement", "growth",
            "online presence", "seo", "social media", "strategy",
        ),
    },
    "Product & Customer Experience": {
        "Product & features": ("product", "feature", "product improvement", "functionality"),
        "Customer feedback & experience": ("customer feedback", "customer experience", "customer satisfaction"),
        "Documentation & guides": ("documentation", "user guide", "user manual", "knowledge base"),
        "Returns & exchanges": ("return", "exchange", "replacement"),
    },
    "Business Operations": {
        "Billing & payments": ("billing", "invoice", "payment", "refund"),
        "People & HR": ("employee", "hr"),
        "Internal processes": (
            "business operation", "business operations", "business process",
            "process automation", "process improvement",
        ),
    },
}


def build_area_index(tag_index: pd.DataFrame) -> pd.DataFrame:
    """Create one membership per ticket and matching subgroup."""
    rules = pd.DataFrame(
        [(tag, area, subgroup)
         for area, subgroups in BUSINESS_AREAS.items()
         for subgroup, tags in subgroups.items()
         for tag in tags],
        columns=["tag", "area", "subgroup"],
    )
    matches = tag_index[["ticket_id", "tag"]].merge(rules, on="tag", how="inner")
    return matches[["ticket_id", "area", "subgroup"]].drop_duplicates(ignore_index=True)


def summarize_areas(
    tickets: pd.DataFrame, area_index: pd.DataFrame
) -> tuple[pd.Series, pd.Series, int]:
    """Return area counts, subgroup counts, and unmatched ticket count."""
    visible = area_index.loc[area_index["ticket_id"].isin(tickets.index)]
    areas = (
        visible.groupby("area")["ticket_id"].nunique()
        .reindex(BUSINESS_AREAS, fill_value=0)
        .sort_values(ascending=False, kind="stable")
    )
    subgroups = visible.groupby(["area", "subgroup"])["ticket_id"].nunique()
    return areas, subgroups, len(tickets) - visible["ticket_id"].nunique()


def filter_by_areas(
    tickets: pd.DataFrame, area_index: pd.DataFrame, areas: Sequence[str]
) -> pd.DataFrame:
    """Match any selected area without duplicating tickets."""
    if not areas:
        return tickets
    ids = area_index.loc[area_index["area"].isin(areas), "ticket_id"]
    return tickets.loc[tickets.index.isin(ids)]
