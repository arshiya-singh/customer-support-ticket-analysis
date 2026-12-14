from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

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
from ticket_overview import TAG_COLUMNS


@pytest.fixture
def tickets():
    data = {column: [None, None, None] for column in TAG_COLUMNS}
    data.update(
        queue=["Tech", "Tech", "Billing"],
        priority=["high", "low", None],
        subject=[None, "a+b bill", "Other"],
        body=["Error A+B", "Hello", "aaab"],
        tag_1=[" Bug ", "Performance", " "],
        tag_2=["bug", None, None],
        tag_8=["Performance", None, None],
    )
    return pd.DataFrame(data, index=[4, 7, 9], dtype="string")


def test_queue_workload_uses_ticket_counts(tickets):
    stats = queue_workload(tickets)
    assert stats.index.tolist() == ["Tech", "Billing"]
    assert stats.loc["Tech", ["total", "high", "high_share"]].tolist() == [2, 1, 0.5]
    assert stats.loc["Billing", ["total", "unknown", "high_share"]].tolist() == [1, 1, 0]
    assert stats["total"].sum() == len(tickets)


def test_tag_counts_deduplicate_and_include_tag_eight(tickets):
    index = build_tag_index(tickets)
    assert list(index[["ticket_id", "tag"]].itertuples(index=False, name=None)) == [
        (4, "bug"), (7, "performance"), (4, "performance"),
    ]
    assert top_tags(tickets, index).to_dict("records") == [
        {"tag": "performance", "tickets": 2, "share": 2 / 3},
        {"tag": "bug", "tickets": 1, "share": 1 / 3},
    ]
    assert top_tags(tickets.loc[[4]], index, limit=1).iloc[0]["share"] == 1
    assert top_tags(tickets.loc[[9]], index).empty


def test_review_loads_only_clear_translations_and_aliases():
    review_path = Path(__file__).parent / "analysis" / "tag-alias-review.csv"
    aliases = load_reviewed_aliases(review_path)
    assert len(aliases) == 54
    assert aliases["netzwerk"] == "network"
    assert aliases["tech support"] == "technical support"
    assert {"abrechnungssystem", "anleitung", "fehlerbehebung", "systemausfall"}.isdisjoint(aliases)
    assert all("," not in source for source in aliases)


def test_canonicalization_keeps_raw_tags_and_deduplicates_aliases(tickets):
    raw = build_tag_index(tickets)
    snapshot = raw.copy()
    canonical = canonicalize_tags(raw, {"bug": "performance"})
    pd.testing.assert_frame_equal(raw, snapshot)
    assert canonical.loc[canonical["ticket_id"].eq(4), "label"].tolist() == ["Performance"]
    assert top_tags(tickets, canonical)[["tag", "tickets"]].to_dict("records") == [
        {"tag": "performance", "tickets": 2},
    ]


def test_tag_filter_preserves_one_row_per_ticket(tickets):
    index = build_tag_index(tickets)
    assert filter_by_tags(tickets, index, ["bug", "performance"]).index.tolist() == [4, 7]
    assert filter_by_tags(tickets, index, ["bug"]).index.tolist() == [4]
    assert filter_by_tags(tickets, index, []).index.tolist() == [4, 7, 9]


def test_search_is_literal_and_checks_body_without_subject(tickets):
    assert search_tickets(tickets, "  A+B  ").index.tolist() == [4, 7]
    assert search_tickets(tickets, "Does not match").empty
    assert search_tickets(tickets, " ").index.tolist() == [4, 7, 9]


def test_format_ticket_text_preserves_unicode_and_other_escapes():
    assert format_ticket_text(r"Grüße\r\nItem\t1\nEnd\rDone\u1234") == (
        "Grüße\nItem\t1\nEnd\nDone\\u1234"
    )
    assert format_ticket_text("Existing\nline break") == "Existing\nline break"


def select_ticket_row(app: AppTest, position: int) -> None:
    table = app.dataframe[1]
    app.session_state[table.key] = {"selection": {"rows": [position], "columns": [], "cells": []}}
    app.run()


def test_dashboard_renders_escaped_newline_in_ticket_details():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    select_ticket_row(app, 0)
    assert not app.exception
    assert any("\n" in text.value and r"\n" not in text.value for text in app.text)


def test_dashboard_filters_by_canonical_tag_and_displays_raw_label():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    app.multiselect(key="filter_tag").set_value(["technical support"]).run()
    assert not app.exception
    assert app.metric[0].value == "16,665"
    select_ticket_row(app, 0)
    assert not app.exception
    assert any(item.value.startswith("Original tags:") and "Tech Support" in item.value for item in app.text)
    assert any(item.value.casefold().startswith("canonical tags:") and "technical support" in item.value.casefold() for item in app.text)


def test_dashboard_tag_filter_and_ticket_explorer():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    app.multiselect(key="filter_tag").set_value(["performance"]).run()
    assert not app.exception
    assert app.metric[0].value == "13,374"
    assert app.dataframe[1].value.shape[0] == 25

    app.button(key="explorer_go_2").click().run()
    assert not app.exception
    assert any("Showing 26–50 of 13,374 tickets" in item.value for item in app.caption)
    expected_ticket = int(app.dataframe[1].value.iloc[2]["Ticket #"])
    select_ticket_row(app, 2)
    assert not app.exception
    assert any(item.value == f"Ticket #{expected_ticket:,}" for item in app.subheader)
    assert "**Customer message**" in [element.value for element in app.markdown]
    assert "**Support reply**" in [element.value for element in app.markdown]

    app.button(key="explorer_prev").click().run()
    assert "**Customer message**" not in [element.value for element in app.markdown]

    app.text_input(key="ticket_search").set_value("[impossible search 83095]").run()
    assert not app.exception
    assert any("No tickets match this explorer view" in item.value for item in app.info)
    assert app.metric[0].value == "13,374"

    app.text_input(key="ticket_search").set_value("").run()
    assert not app.exception
    assert app.session_state["explorer_page"] == 1
    assert app.button(key="explorer_prev").proto.disabled


def test_explorer_pagination_arrows_and_last_page():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    assert app.button(key="explorer_prev").proto.disabled
    assert any(element.value == "…" for element in app.text)

    app.button(key="explorer_next").click().run()
    assert any("Showing 26–50" in item.value for item in app.caption)
    app.button(key="explorer_prev").click().run()
    assert any("Showing 1–25" in item.value for item in app.caption)

    app.button(key="explorer_go_1144").click().run()
    assert not app.exception
    assert any("Showing 28,576–28,587" in item.value for item in app.caption)
    assert app.button(key="explorer_next").proto.disabled
