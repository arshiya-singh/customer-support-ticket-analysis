import pandas as pd

from cluster_tags import average_linkage, propose_groups


def test_average_linkage_does_not_merge_on_one_strong_bridge():
    tags = ["billing", "invoice", "outage"]
    scores = {("billing", "invoice"): 0.9, ("invoice", "outage"): 0.4}
    assert sorted(average_linkage(tags, scores, threshold=0.3)) == [
        ("billing", "invoice"), ("outage",)
    ]


def test_proposed_groups_track_exclusions_and_count_distinct_tickets():
    index = pd.DataFrame(
        [(i, "billing") for i in range(12)]
        + [(i, "payment") for i in range(10)]
        + [(i, "outage") for i in range(15, 25)]
        + [(i, "it") for i in range(30)]
        + [(0, "rare tag")],
        columns=["ticket_id", "tag"],
    )
    groups, assignments = propose_groups(index, total=30, min_tickets=8, threshold=0.26)
    assert groups[["tags", "tickets", "shared"]].to_dict("records") == [
        {"tags": ("billing", "payment"), "tickets": 12, "shared": 10},
    ]
    assert assignments.set_index("tag")["status"].to_dict() == {
        "billing": "proposed", "payment": "proposed", "it": "broad",
        "rare tag": "rare", "outage": "unmatched",
    }
