"""Generate a review-only grouping of ticket tags without changing the dashboard."""

import argparse
from collections import Counter
from itertools import combinations
from math import log
from pathlib import Path
import re

import pandas as pd

from ticket_analysis import build_tag_index, canonicalize_tags, load_reviewed_aliases
from ticket_overview import load_tickets


BROAD_TAGS = {"it", "support", "tech support", "technical support"}
MIN_SHARED = 8


def pair_score(a: str, b: str, shared: int, counts: pd.Series, total: int) -> float:
    """Frequency-adjusted co-occurrence, with a small boost for shared words."""
    if shared < MIN_SHARED or shared == total:
        return 0.0
    npmi = log(shared * total / (counts[a] * counts[b])) / log(total / shared)
    words_a, words_b = (set(re.findall(r"\w+", tag)) for tag in (a, b))
    lexical = len(words_a & words_b) / len(words_a | words_b) if words_a | words_b else 0.0
    return 0.85 * max(0.0, npmi) + 0.15 * lexical


def average_linkage(
    tags: list[str], scores: dict[tuple[str, str], float], threshold: float
) -> list[tuple[str, ...]]:
    """Merge the closest groups while their mean cross-group score clears the threshold."""
    groups = {i: (tag,) for i, tag in enumerate(tags)}
    similarities = {
        (i, j): scores.get((tags[i], tags[j]), 0.0)
        for i, j in combinations(groups, 2)
    }
    next_id = len(groups)
    while similarities:
        a, b = max(similarities, key=similarities.__getitem__)
        if similarities[a, b] < threshold:
            break
        left, right = groups.pop(a), groups.pop(b)
        merged_scores = {}
        for other in groups:
            left_score = similarities.pop(tuple(sorted((a, other))))
            right_score = similarities.pop(tuple(sorted((b, other))))
            merged_scores[other, next_id] = (
                left_score * len(left) + right_score * len(right)
            ) / (len(left) + len(right))
        del similarities[a, b]
        similarities.update(merged_scores)
        groups[next_id] = tuple(sorted(left + right))
        next_id += 1
    return list(groups.values())


def propose_groups(
    tag_index: pd.DataFrame, total: int, min_tickets: int, threshold: float
) -> tuple[pd.DataFrame, pd.DataFrame]:
    counts = tag_index["tag"].value_counts().sort_index()
    eligible = sorted(set(counts[counts >= min_tickets].index) - BROAD_TAGS)
    subset = tag_index[tag_index["tag"].isin(eligible)]
    shared_counts = Counter(
        pair
        for _, tags in subset.groupby("ticket_id")["tag"]
        for pair in combinations(sorted(tags), 2)
    )
    scores = {pair: pair_score(*pair, shared, counts, total) for pair, shared in shared_counts.items()}
    groups = [tags for tags in average_linkage(eligible, scores, threshold) if len(tags) > 1]
    rows = []
    for tags in groups:
        coverage = subset.loc[subset["tag"].isin(tags), "ticket_id"].nunique()
        strongest = max(combinations(tags, 2), key=lambda pair: scores.get(pair, 0.0))
        rows.append((coverage, tags, strongest, shared_counts[strongest]))
    grouped = {}
    review = []
    for number, (coverage, tags, pair, shared) in enumerate(sorted(rows, key=lambda row: (-row[0], row[1])), 1):
        group_id = f"G{number:02}"
        grouped.update(dict.fromkeys(tags, group_id))
        review.append((group_id, coverage, tags, pair, shared))
    assignments = counts.rename("tickets").reset_index()
    assignments["group"] = assignments["tag"].map(grouped).fillna("")
    assignments["status"] = assignments["tag"].map(
        lambda tag: "broad" if tag in BROAD_TAGS else "rare" if counts[tag] < min_tickets
        else "proposed" if tag in grouped else "unmatched"
    )
    return pd.DataFrame(review, columns=["group", "tickets", "tags", "strongest_pair", "shared"]), assignments


def write_report(
    groups: pd.DataFrame, assignments: pd.DataFrame, output: Path, total: int,
    min_tickets: int, threshold: float, alias_count: int = 0,
) -> None:
    def cell(text: str) -> str:
        return text.replace("|", r"\|").replace("\n", " ")

    status = assignments["status"].value_counts()
    lines = [
        "# Proposed tag groups" + (" (canonical labels)" if alias_count else ""), "",
        *([f"Applied {alias_count} reviewed aliases before clustering. Raw labels are unchanged; "
          "each canonical tag is counted at most once per ticket.", ""] if alias_count else []),
        "Review draft, not a dashboard taxonomy. Co-occurrence can reflect tags applied together rather than synonyms.", "",
        f"Analyzed {total:,} tickets with {len(assignments):,} distinct tags. The pass proposed {len(groups)} groups containing "
        f"{status.get('proposed', 0)} tags. Left out: {status.get('broad', 0)} broad, "
        f"{status.get('rare', 0)} below the frequency cutoff, and {status.get('unmatched', 0)} unmatched eligible tags.", "",
        f"Method: require at least {min_tickets} tickets per candidate tag and {MIN_SHARED} shared tickets per scored pair. "
        f"Use normalized pointwise mutual information plus a small shared-word bonus, then merge by average linkage at {threshold:g}.", "",
        "Ticket counts are distinct within each group; a ticket can appear in several groups. The last column shows the strongest pair and its shared-ticket count.", "",
        "| Group | Tickets | Member tags | Strongest pair |", "| --- | ---: | --- | --- |",
    ]
    for row in groups.itertuples(index=False):
        tags = cell(", ".join(row.tags))
        pair = cell(" + ".join(row.strongest_pair))
        lines.append(f"| {row.group} | {row.tickets:,} | {tags} | {pair} ({row.shared:,}) |")
    unmatched = assignments[assignments["status"].eq("unmatched")].nlargest(15, "tickets")
    lines += ["", "## Most-used unmatched tags", "", ", ".join(f"{row.tag} ({row.tickets:,})" for row in unmatched.itertuples(index=False)), ""]
    output.mkdir(parents=True, exist_ok=True)
    (output / "tag-clusters.md").write_text("\n".join(lines), encoding="utf-8")
    assignments.sort_values(["status", "group", "tickets"], ascending=[True, True, False]).to_csv(
        output / "tag-cluster-assignments.csv", index=False
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, help="Defaults to analysis/ or analysis/canonical/ with --aliases.")
    parser.add_argument("--aliases", type=Path, help="Apply clear mappings from this alias review CSV.")
    parser.add_argument("--min-tickets", type=int, default=25)
    parser.add_argument("--threshold", type=float, default=0.26)
    args = parser.parse_args()
    if args.min_tickets < 1 or not 0 < args.threshold <= 1:
        parser.error("--min-tickets must be positive and --threshold must be in (0, 1]")
    tickets = load_tickets(args.csv)
    index = build_tag_index(tickets)
    aliases = load_reviewed_aliases(args.aliases) if args.aliases else {}
    if aliases:
        index = canonicalize_tags(index, aliases)
    output = args.output or (Path("analysis/canonical") if args.aliases else Path("analysis"))
    groups, assignments = propose_groups(index, len(tickets), args.min_tickets, args.threshold)
    write_report(groups, assignments, output, len(tickets), args.min_tickets, args.threshold, len(aliases))


if __name__ == "__main__":
    main()
