"""Run with: uv run streamlit run app.py."""

from math import ceil
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from business_areas import BUSINESS_AREAS, build_area_index, filter_by_areas, summarize_areas
from ticket_analysis import (
    build_tag_index,
    canonicalize_tags,
    filter_by_tags,
    format_ticket_text,
    load_reviewed_aliases,
    queue_workload,
    search_tickets,
    top_tags,
)
from ticket_overview import (
    FILTER_COLUMNS,
    TAG_COLUMNS,
    TEXT_COLUMNS,
    filter_tickets,
    load_tickets,
    summarize,
)


DATA_PATH = Path(__file__).with_name("aa_dataset-tickets-multi-lang-5-2-50-version.csv")
ALIAS_PATH = DATA_PATH.parent / "analysis" / "tag-alias-review.csv"
FILTERS = {
    "queue": "Queue",
    "priority": "Priority",
    "type": "Ticket type",
    "language": "Language",
}
LANGUAGES = {"en": "English", "de": "German"}
GRAPE = "#7736BA"
TEAL = "#087F75"
BLUEBERRY = "#3C62BA"
PRIORITY_COLORS = {"low": TEAL, "medium": "#A75D00", "high": "#C12D62"}
PAGE_SIZE = 25


@st.cache_data
def cached_data(
    path: Path, modified_at: int, alias_path: Path, aliases_modified_at: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Modification times invalidate the cache when either input changes.
    tickets = load_tickets(path)
    missing = set(FILTER_COLUMNS + TAG_COLUMNS + TEXT_COLUMNS) - set(tickets.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    aliases = load_reviewed_aliases(alias_path)
    return tickets, canonicalize_tags(build_tag_index(tickets), aliases)


def set_explorer_page(page: int) -> None:
    st.session_state["explorer_page"] = page


def reset_page() -> None:
    set_explorer_page(1)


def clear_chart_selections() -> None:
    st.session_state["chart_generation"] = st.session_state.get("chart_generation", 0) + 1
    reset_page()


def reset_filters() -> None:
    for field in (*FILTERS, "tag"):
        st.session_state[f"filter_{field}"] = []
    clear_chart_selections()


def render_breakdown(counts: pd.Series, label: str, color: str) -> None:
    chart_data = counts.rename_axis(label).reset_index(name="Tickets")
    figure = px.bar(chart_data, x=label, y="Tickets", text_auto=True, color_discrete_sequence=[color])
    figure.update_yaxes(rangemode="tozero")
    st.plotly_chart(figure)


def selected_bars(figure, chart: str) -> list[str]:
    generation = st.session_state.get("chart_generation", 0)
    event = st.plotly_chart(
        figure,
        key=f"{chart}_{generation}",
        on_select=reset_page,
        selection_mode="points",
    )
    return list(dict.fromkeys(point["customdata"][0] for point in event.selection.points))


def render_queue_workload(tickets: pd.DataFrame) -> list[str]:
    st.header("Queue workload")
    st.caption("Compare ticket counts by priority. Select a bar to narrow the ticket explorer.")
    stats = queue_workload(tickets)
    breakdown = stats.drop(columns=["total", "high_share"]).reset_index().melt(
        id_vars="queue", var_name="Priority", value_name="Tickets"
    )
    figure = px.bar(
        breakdown, x="Tickets", y="queue", color="Priority", orientation="h",
        custom_data=["queue"], color_discrete_map=PRIORITY_COLORS,
        labels={"queue": "Queue"},
    )
    figure.update_yaxes(categoryorder="array", categoryarray=stats.index[::-1].tolist())
    selected = selected_bars(figure, "queues")
    table = stats.reset_index()[["queue", "total", "high", "high_share"]]
    table.columns = ["Queue", "Total tickets", "High-priority tickets", "High-priority share"]
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={"High-priority share": st.column_config.NumberColumn(format="percent")},
    )
    return selected


def render_business_areas(tickets: pd.DataFrame, area_index: pd.DataFrame) -> list[str]:
    areas, subgroups, unclassified = summarize_areas(tickets, area_index)
    st.caption(
        f"{len(tickets) - unclassified:,} of {len(tickets):,} tickets match a business area. "
        f"{unclassified:,} unclassified. A ticket counts once per area and can match more than one. "
        "Select a bar to narrow the ticket explorer."
    )
    chart_data = areas.rename_axis("Business area").reset_index(name="Tickets")
    chart_data["Share"] = chart_data["Tickets"] / len(tickets)
    figure = px.bar(
        chart_data, x="Tickets", y="Business area", orientation="h", custom_data=["Business area"],
        text_auto=True, hover_data={"Share": ":.1%"}, color_discrete_sequence=[BLUEBERRY],
    )
    figure.update_yaxes(categoryorder="array", categoryarray=areas.index[::-1].tolist())
    selected = selected_bars(figure, "business_areas")
    with st.expander("See subgroup counts and matching tags"):
        st.caption("A ticket can match several subgroups, so their counts may not add up to the area total.")
        for area, count in areas.items():
            st.markdown(f"**{area}** · {count:,} tickets")
            for subgroup, tags in BUSINESS_AREAS[area].items():
                size = subgroups.get((area, subgroup), 0)
                members = ", ".join(f"`{tag}`" for tag in tags)
                st.markdown(f"- **{subgroup}** · {size:,} — {members}")
    return selected


def render_common_topics(
    tickets: pd.DataFrame, tag_index: pd.DataFrame, tag_labels: dict[str, str]
) -> list[str]:
    st.caption(
        "Top 15 tags by distinct ticket count, with reviewed aliases combined. Tickets can carry several tags, "
        "so shares can add up to more than 100%. Select a bar to narrow the ticket explorer."
    )
    topics = top_tags(tickets, tag_index)
    if topics.empty:
        st.info("No tags are available for these tickets.")
        return []
    topics["Topic"] = topics["tag"].map(tag_labels)
    figure = px.bar(
        topics, x="tickets", y="Topic", orientation="h", custom_data=["tag"],
        hover_data={"share": ":.1%"}, labels={"tickets": "Tickets", "share": "Share"},
        color_discrete_sequence=[BLUEBERRY],
    )
    figure.update_yaxes(categoryorder="array", categoryarray=topics["Topic"][::-1].tolist())
    return selected_bars(figure, "topics")


def render_pagination(page: int, pages: int) -> None:
    if pages <= 1:
        return

    # Show the endpoints and a small window around the current page.
    start = max(1, min(page - 1, pages - 2))
    visible_pages = sorted({1, pages, *range(start, min(start + 3, pages + 1))})
    with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
        st.button(
            "‹", key="explorer_prev", help="Previous page", disabled=page == 1,
            on_click=set_explorer_page, args=(page - 1,),
        )
        previous = 0
        for number in visible_pages:
            if number - previous > 1:
                st.text("…")
            st.button(
                str(number), key=f"explorer_go_{number}",
                type="primary" if number == page else "secondary",
                help=f"Current page: {number}" if number == page else f"Go to page {number}",
                on_click=set_explorer_page, args=(number,),
            )
            previous = number
        st.button(
            "›", key="explorer_next", help="Next page", disabled=page == pages,
            on_click=set_explorer_page, args=(page + 1,),
        )


def render_explorer(
    tickets: pd.DataFrame, tag_index: pd.DataFrame, area_index: pd.DataFrame
) -> None:
    query = st.text_input("Search subjects and messages", key="ticket_search", on_change=reset_page)
    matches = search_tickets(tickets, query)
    if matches.empty:
        st.info("No tickets match this explorer view. Try a different search or filter.")
        return

    pages = ceil(len(matches) / PAGE_SIZE)
    page = st.session_state.get("explorer_page", 1)
    if not 1 <= page <= pages:
        reset_page()
        page = 1
    start = (page - 1) * PAGE_SIZE
    visible = matches.iloc[start:start + PAGE_SIZE]
    st.caption(f"Showing {start + 1:,}–{start + len(visible):,} of {len(matches):,} tickets")

    listing = visible[["subject", "queue", "priority", "type", "language"]].copy()
    listing["subject"] = listing["subject"].fillna("").str.strip().replace("", "(No subject)")
    listing["language"] = listing["language"].replace(LANGUAGES)
    listing.insert(0, "Ticket #", listing.index + 1)
    listing.columns = ["Ticket #", "Subject", "Queue", "Priority", "Type", "Language"]
    st.caption("Select a row to open its ticket below.")
    # A selection is a row position, so give a different set of results a new key.
    row_key = "explorer_rows_" + ",".join(map(str, listing.index))
    selection = st.dataframe(
        listing, hide_index=True, width="stretch", key=row_key,
        on_select="rerun", selection_mode="single-row",
    )
    render_pagination(page, pages)

    if selection.selection.rows:
        # Streamlit reports the position in the original table, even when sorted.
        position = selection.selection.rows[0]
        ticket = visible.iloc[position]
        ticket_id = ticket.name
        st.subheader(f"Ticket #{ticket_id + 1:,}")
        st.text(format_ticket_text(listing.at[ticket_id, "Subject"]))
        areas = area_index.loc[area_index["ticket_id"].eq(ticket_id), "area"].unique()
        st.text("Business areas: " + (", ".join(sorted(areas)) if len(areas) else "Unclassified"))
        raw_labels = [ticket[field] for field in TAG_COLUMNS if pd.notna(ticket[field]) and ticket[field].strip()]
        canonical_labels = tag_index.loc[tag_index["ticket_id"].eq(ticket_id), "label"].tolist()
        if raw_labels:
            st.text("Original tags: " + ", ".join(raw_labels))
        if canonical_labels and {label.strip().casefold() for label in raw_labels} != {
            label.casefold() for label in canonical_labels
        }:
            st.text("Canonical tags: " + ", ".join(canonical_labels))
        st.markdown("**Customer message**")
        st.text(
            format_ticket_text(ticket["body"])
            if pd.notna(ticket["body"]) else "No message in the CSV."
        )
        st.markdown("**Support reply**")
        st.text(
            format_ticket_text(ticket["answer"])
            if pd.notna(ticket["answer"]) else "No reply in the CSV."
        )


def main() -> None:
    st.set_page_config(page_title="Customer Support Tickets", layout="wide")
    st.title("Customer Support Tickets")
    st.header("Overview")

    try:
        tickets, tag_index = cached_data(
            DATA_PATH, DATA_PATH.stat().st_mtime_ns, ALIAS_PATH, ALIAS_PATH.stat().st_mtime_ns
        )
    except (OSError, ValueError) as error:
        st.error(f"Could not load the ticket data or alias review: {error}")
        return

    tag_labels = tag_index.drop_duplicates("tag").set_index("tag")["label"].to_dict()

    with st.sidebar:
        st.header("Filters")
        st.caption("Leave a filter empty to include all values.")
        st.button("Reset filters", key="reset_filters", on_click=reset_filters)
        selections = {}
        for field, label in FILTERS.items():
            options = sorted(tickets[field].dropna().unique().tolist())
            selections[field] = st.multiselect(
                label,
                options,
                key=f"filter_{field}",
                format_func=(lambda value: LANGUAGES.get(value, value))
                if field == "language" else str,
                on_change=clear_chart_selections,
            )
        tags = st.multiselect(
            "Tag", sorted(tag_labels), key="filter_tag", format_func=tag_labels.__getitem__,
            on_change=clear_chart_selections,
        )

    filtered = filter_by_tags(filter_tickets(tickets, selections), tag_index, tags)
    overview = summarize(filtered)
    total, high, share = st.columns(3)
    total.metric("Total tickets", f"{overview.total:,}")
    high.metric("High-priority tickets", f"{overview.high_priority:,}")
    share.metric(
        "High-priority share",
        f"{overview.high_priority_share:.1%}"
        if overview.high_priority_share is not None else "N/A",
    )

    if not overview.total:
        st.info("No tickets match these filters. Try removing or resetting a filter.")
        return

    type_chart, language_chart = st.columns(2)
    with type_chart:
        st.subheader("Tickets by type")
        render_breakdown(overview.by_type, "Ticket type", GRAPE)
    with language_chart:
        st.subheader("Tickets by language")
        render_breakdown(overview.by_language.rename(index=LANGUAGES), "Language", TEAL)

    selected_queues = render_queue_workload(filtered)
    area_index = build_area_index(tag_index)
    st.header("Common topics")
    mode = st.radio("View topics by", ["Business areas", "Tags"], horizontal=True, on_change=reset_page)
    selected_areas, selected_tags = [], []
    if mode == "Business areas":
        selected_areas = render_business_areas(filtered, area_index)
    else:
        selected_tags = render_common_topics(filtered, tag_index, tag_labels)

    st.header("Ticket explorer")
    if selected_queues or selected_areas or selected_tags:
        focus = [*selected_queues, *selected_areas, *(tag_labels[tag] for tag in selected_tags)]
        st.text("Chart selections: " + ", ".join(focus))
        st.button("Clear chart selections", on_click=clear_chart_selections)
    if selected_queues:
        filtered = filtered.loc[filtered["queue"].fillna("Unknown queue").isin(selected_queues)]
    explorer_tickets = filter_by_areas(filtered, area_index, selected_areas)
    explorer_tickets = filter_by_tags(explorer_tickets, tag_index, selected_tags)
    render_explorer(explorer_tickets, tag_index, area_index)


if __name__ == "__main__":
    main()
