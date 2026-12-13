import json
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from business_areas import build_area_index, filter_by_areas, summarize_areas


def test_area_counts_dedupe_subgroups_and_allow_cross_area_membership():
    tickets = pd.DataFrame(index=[10, 11, 12, 13, 14])
    tags = pd.DataFrame(
        [
            (10, "billing"), (10, "invoice"), (10, "outage"),
            (11, "hr"), (11, "business process"),
            (12, "security"), (12, "data privacy"),
            (13, "account"), (13, "incident"), (13, "systemausfall"),
        ],
        columns=["ticket_id", "tag"],
    )
    index = build_area_index(tags)
    areas, subgroups, unclassified = summarize_areas(tickets, index)
    assert areas.to_dict() == {
        "Business Operations": 2,
        "Service Reliability": 1,
        "Security & Privacy": 1,
        "Growth & Strategy": 0,
        "Product & Customer Experience": 0,
    }
    assert subgroups["Business Operations"].to_dict() == {
        "Billing & payments": 1, "Internal processes": 1, "People & HR": 1,
    }
    assert unclassified == 2
    assert filter_by_areas(tickets, index, ["Service Reliability", "Business Operations"]).index.tolist() == [10, 11]
    assert filter_by_areas(tickets.loc[[11, 12]], index, ["Business Operations"]).index.tolist() == [11]
    assert summarize_areas(tickets.loc[[13, 14]], index)[2] == 2


def test_dashboard_ranks_business_areas_and_can_switch_back_to_tags():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
    assert not app.exception
    assert app.radio[0].value == "Business areas"
    assert any("5,034 unclassified" in item.value for item in app.caption)
    ranking = json.loads(app.get("plotly_chart")[-1].proto.spec)["data"][0]["y"]
    assert ranking == [
        "Product & Customer Experience", "Security & Privacy", "Service Reliability",
        "Growth & Strategy", "Business Operations",
    ]

    app.radio[0].set_value("Tags").run()
    assert not app.exception
    assert any("Top 15 tags" in item.value for item in app.caption)
    ranked_tags = json.loads(app.get("plotly_chart")[-1].proto.spec)["data"][0]["y"]
    assert len(ranked_tags) == 15

    app.radio[0].set_value("Business areas").run()
    app.multiselect(key="filter_queue").set_value(["Technical Support"]).run()
    assert not app.exception
    assert any("of 8,362 tickets match a business area" in item.value for item in app.caption)
