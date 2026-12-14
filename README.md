# Customer Support Ticket Analysis

## Project overview

This Python dashboard helps answer three questions: where do support tickets go, which queues handle the most high-priority tickets, and what issues do customers raise most often? It uses **Streamlit** for the interface, **pandas** for processing the CSV, and **Plotly** for interactive charts.

- **Overview:** View total tickets, high-priority count and share, and breakdowns by ticket type and language.
- **Queue workload:** Compare ticket volume, priority mix, and high-priority share across queues.
- **Common topics:** Switch between individual tags and five business areas: Service Reliability, Security & Privacy, Growth & Strategy, Product & Customer Experience, and Business Operations.
- **Ticket explorer:** Search subjects and messages, narrow results using chart selections, and open a ticket to read its message, support reply, and original tags.

Tickets count once per business area but can appear in multiple areas. Tickets without a matching tag remain unclassified.

### Run locally

With [uv](https://docs.astral.sh/uv/) installed, run from the repository root:

```bash
uv sync --locked
uv run --locked streamlit run app.py
```

Run the tests with `uv run --locked pytest`.

## Dataset used

The dashboard uses Tobi Bueck’s [Customer Support Tickets dataset on Hugging Face](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets), licensed under **CC BY-NC 4.0**. The CSV used here, [`aa_dataset-tickets-multi-lang-5-2-50-version.csv`](aa_dataset-tickets-multi-lang-5-2-50-version.csv), contains **28,587 tickets** across **10 queues** in English and German.

The dashboard uses the subject, message body, support reply, ticket type, queue, priority, language, and eight tag columns (`tag_1` through `tag_8`). The file doesn’t include timestamps or resolution status, so the dashboard doesn’t report trends over time, response times, or SLA performance.

## Prompts used during vibe coding

Selected prompts from the workflow:

1. “I want to build a dashboard for analyzing customer support tickets, but I'm not sure what to analyze.”
2. “I will also write this dashboard in python, what are the best tools out there? I was suggested streamlit as one of the options in combo with plotly and pandas.”
3. “Please start coding the overview and write tests to verify it works”
4. “I see that when I open a ticket to read, I see escape characters like \n for new line. Can you render those as actual characters?”
5. “for tags, what if we used topic modeling to group similar tags together?”
6. “did we also match the German tags to the closest possible English tag as well?”
7. “that makes sense, let's continue with applying the 12 clear translations and 42 English aliases first, preserve the raw labels, and rerun clustering on the canonical labels”
8. “I think there should definitely be a group for growth & strategy which includes sales and leads. You should also join this with G06, G22 and G25”
9. “my goal here is to identify the top 5 groups within a regular business, so even though we have service reliability, Security, and Growth & Strategy here, I feel that billing & payments and HR & employees might be too specific?”

## Iterations tried

1. **Plan around the available data.** Started by inspecting the CSV and choosing questions it could answer. Built the overview and filter tests first, then added queue workload, tag charts, and the ticket explorer.
2. **Improve ticket readability and presentation.** Rendered escaped line breaks and tabs in ticket details without changing the source CSV, and replaced the initial colors with more fun colors. Sol called it Berry Pop.
3. **Cluster the existing tags.** Instead of fitting a topic model to short tag names, grouped tags using ticket-level co-occurrence and a small shared-word bonus. The [first pass](analysis/tag-clusters.md) proposed 32 groups.
4. **Review translations and aliases.** Applied 12 clear German translations and 42 English aliases, kept the raw labels, and left ambiguous matches unresolved. The [canonical rerun](analysis/canonical/tag-clusters.md) reduced the distinct tag count from 1,239 to 1,185 without changing the proposed group memberships.
5. **Turn the clusters into a business view.** Reviewed the proposed groups instead of shipping them as-is. Combined sales and marketing clusters into Growth & Strategy, and moved Billing & Payments and People & HR under Business Operations. The [cluster review](analysis/canonical/cluster-review.md) records the decisions. The dashboard still offers the individual tag view.

## Learnings and observations

* I was surprised that I was able to build a working dashboard in one iteration on Streamlit. Not too long ago, I was used to building in cycles: writing, compile or build failed, fix, failed again, another fix, etc. It was nice to have something that worked the first time and easily iterate or add new steps on top.

* We left some German tags unmapped because they could match multiple English tags that mean slightly different things. For example, `fehlerbehebung` could mean `troubleshooting` (diagnosing a problem) or `error resolution` (fixing it); and `systemausfall` could mean `system outage` (loss of availability) or `system failure` (the system stopped working). I made the decision to leave those as ambiguous because these terms could also apply to different areas of a business, such as the main product, security systems, billing system, etc.

* Most of my prompts were not direct commands but either questions or prompts to explore something. Talking to Sol 6.2 really did feel like talking to a coworker here when we did do the exploring, but it never steered too far away from the main goal.
