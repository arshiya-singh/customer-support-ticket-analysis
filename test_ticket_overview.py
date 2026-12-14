import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from ticket_overview import filter_tickets, load_tickets, summarize


@pytest.fixture
def tickets():
    return pd.DataFrame(
        {
            "queue": ["Tech", "Tech", "Billing", "Tech"],
            "priority": ["high", "low", "high", "medium"],
            "type": ["Incident", "Request", "Request", "Problem"],
            "language": ["en", "de", "en", "en"],
        }
    )


def test_load_keeps_one_row_per_ticket_with_multiple_tags(tmp_path):
    csv_path = tmp_path / "tickets.csv"
    csv_path.write_text(
        'subject,body,queue,priority,type,language,tag_1,tag_2\n'
        ',"First line\nSecond line",Tech,high,Incident,en,Bug,Performance\n'
        'Billing question,Message,Billing,low,Request,de,Billing,\n',
        encoding="utf-8",
    )

    overview = summarize(load_tickets(csv_path))
    assert (overview.total, overview.high_priority) == (2, 1)
    assert overview.high_priority_share == 0.5


def test_unfiltered_overview(tickets):
    overview = summarize(filter_tickets(tickets, {"queue": []}))
    assert (overview.total, overview.high_priority) == (4, 2)
    assert overview.high_priority_share == 0.5
    assert overview.by_type.to_dict() == {"Request": 2, "Incident": 1, "Problem": 1}
    assert overview.by_language.to_dict() == {"en": 3, "de": 1}


def test_filters_or_within_field_and_across_fields(tickets):
    filtered = filter_tickets(
        tickets, {"queue": ["Tech"], "priority": ["high", "low"], "type": []}
    )
    overview = summarize(filtered)
    assert (overview.total, overview.high_priority) == (2, 1)
    assert overview.high_priority_share == 0.5
    assert overview.by_type.to_dict() == {"Incident": 1, "Request": 1}
    assert overview.by_language.to_dict() == {"en": 1, "de": 1}
    assert len(tickets) == 4


def test_no_matching_tickets(tickets):
    overview = summarize(filter_tickets(tickets, {"queue": ["Missing"]}))
    assert (overview.total, overview.high_priority) == (0, 0)
    assert overview.high_priority_share is None
    assert overview.by_type.empty and overview.by_language.empty


def test_streamlit_overview_filters_and_reset():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["28,587", "11,178", "39.1%"]
    assert len(app.get("plotly_chart")) == 4
    first_queue = app.dataframe[0].value.iloc[0]
    assert first_queue.to_dict() == {
        "Queue": "Technical Support", "Total tickets": 8362,
        "High-priority tickets": 4900, "High-priority share": pytest.approx(4900 / 8362),
    }

    app.multiselect(key="filter_queue").set_value(["Technical Support"]).run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["8,362", "4,900", "58.6%"]
    assert len(app.get("plotly_chart")) == 4

    app.button(key="reset_filters").click().run()
    assert not app.exception
    assert app.multiselect(key="filter_queue").value == []
    assert app.metric[0].value == "28,587"


def test_queue_high_priority_share_sorts_numerically_and_displays_as_percent():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    assert not app.exception
    table = app.dataframe[0]
    share = "High-priority share"
    assert pd.api.types.is_float_dtype(table.value[share])
    assert table.value.sort_values(share)["Queue"].tolist()[:2] == ["Human Resources", "General Inquiry"]
    assert table.value.sort_values(share, ascending=False)["Queue"].iloc[0] == "Service Outages and Maintenance"
    assert json.loads(table.proto.columns)[share]["type_config"]["format"] == "percent"
