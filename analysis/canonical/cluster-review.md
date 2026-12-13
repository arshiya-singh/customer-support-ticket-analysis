# Canonical cluster review

This is a review of the 32 [proposed clusters](tag-clusters.md). Ambiguous translations and `abrechnungssystem` remain unchanged. These decisions organize tags; they do not infer a diagnosis from a tag.

## Dashboard taxonomy

The dashboard ranks five curated areas by distinct ticket count: **Service Reliability**, **Security & Privacy**, **Growth & Strategy**, **Product & Customer Experience**, and **Business Operations**. The first two describe issues or concerns; the others describe affected business functions. A ticket can match more than one area, and each area counts it at most once. Tickets with no matching tag remain unclassified.

Billing & Payments and People & HR are subgroups of Business Operations, alongside Internal Processes. A ticket needs a tag from one of those subgroups; Business Operations is not a catch-all. See [the dashboard rules](../../business_areas.py) for all subgroup memberships. The earlier cluster decisions below document how we arrived at this taxonomy.

## Initial cluster shortlist

| Group | Dimension | Candidate member tags | Reason |
| --- | --- | --- | --- |
| Service reliability (G04) | Issue type | `disruption`, `outage`, `recovery` | Related stages of a service interruption. Keep the member tags available so an outage can still be distinguished from recovery. |
| Growth & strategy (G06 + G09 + G22 + G25) | Affected area | `brand`, `brand development`, `brand growth`, `brand visibility`, `branding`, `campaign`, `content creation`, `digital`, `digital marketing`, `digital strategy`, `engagement`, `growth`, `lead`, `marketing`, `online presence`, `sales`, `seo`, `social media`, `strategy` | Replaces Sales & leads. Combines sales pipeline, brand and campaigns, and digital growth into one group: 19 tags across 3,518 distinct tickets. Keep sales and leads individually filterable. |
| Billing & payments (G07, trimmed) | Affected area | `billing`, `invoice`, `payment`, `refund` | The core tags identify billing clearly. Hold `account` and `discrepancy` as standalone qualifiers; either can refer to other domains. |
| HR & employees (G12, trimmed) | Affected area | `employee`, `hr` | The pair shares 52 tickets, 46 of which are in Human Resources. `alert`, `notification`, and `training` can apply outside HR. |
| Security (G03) | Issue type | `security`, `virus` | These cover 7,060 distinct tickets; 804 of 826 `virus` tickets also have `security`. Keep the member tags visible so a general security concern isn't mistaken for a confirmed virus issue. |

For Growth & strategy, 67 tickets match only through the broad labels `digital`, `engagement`, `growth`, or `strategy`. The full merge keeps them in the proposed count, but this slice is worth spot-checking before rollout so, for example, a non-marketing `strategy` ticket doesn't inflate the group.

Review specific labels from G19, G24, and G26 (for example `vulnerability`, `phishing`, and `unauthorized access`) as possible additions to Security rather than creating overlapping groups. Generic labels such as `risk`, `investigation`, and `incident` should not qualify on their own.

## Decisions on the remaining clusters

| Cluster | Decision | Rationale / next step |
| --- | --- | --- |
| G01 · bug, performance | Split | Keep defects and slowdowns separately filterable; 6,305 tickets have both, but neither tag implies the other. |
| G02 · documentation, feature, feedback | Split | Documentation, functionality, and customer feedback answer different questions. Don't infer a feature request from the `feature` tag alone. |
| G05 · product, return | Split | All 49 tickets with both tags are in Returns and Exchanges, but only 49 of 2,503 `product` tickets have `return`. Use `return`, not `product`, as evidence for a returns group. |
| G08 · connectivity, firmware, hardware | Split | Connectivity describes a network concern; firmware and hardware identify components. Don't put all connectivity issues under hardware. |
| G10 · compatibility, software, system, update | Split | Compatibility is an issue type; software and system are affected areas, while an update is an action. |
| G11 · api, integration | Hold | `integration` is broader than API integration. Consider the more explicit `api integration` tag before defining a group. |
| G13 · access control, availability, compliance, confidentiality, data protection, encryption, integrity, medical data, privacy | Split | Security/privacy, availability, and healthcare are different concepts; `medical data` is not itself an issue type. |
| G14 · customer support, discount, pricing, promotion, subscription | Split | Pricing and offers may form a useful group, but generic customer support should not place a ticket in it. Keep subscriptions separate until reviewed. |
| G15 · analytics, data, financial | Hold | Terms are too broad to infer financial analytics from any single tag. Review with G21/G32. |
| G16 · project management, saas, scalability, user experience | Hold | Mixes delivery process, software category, and quality attributes. |
| G17 · error, issue, system integration | Split | `error` and `issue` do not identify the affected area. Keep integration separate; nine of the ten `error` + `system integration` tickets are in Billing and Payments. |
| G18 · data privacy, healthcare, patient data, sensitive data | Split by dimension | Healthcare/patient data identify an area; data privacy identifies a concern that also occurs outside healthcare. A ticket can belong to both. |
| G19 · data breach, firewall, risk, vulnerability | Refine | Separate breach and vulnerability concepts; a firewall is a component, and `risk` alone is too broad for a security incident. |
| G20 · configuration, troubleshooting | Hold | Both describe support work, but troubleshooting does not always involve configuration. |
| G21 · data analysis, finance, investment, optimization | Split | Finance/investment are domains; data analysis and optimization apply across domains. |
| G23 · cache, database, server | Keep as a candidate | These can sit under an infrastructure area. Keep components visible and don't infer downtime from them. |
| G24 · investigation, malware, phishing | Refine | Malware and phishing are security concerns but should remain distinguishable; `investigation` alone is nonspecific. |
| G26 · breach, incident, unauthorized access | Refine | `breach` and `unauthorized access` fit a security review; generic `incident` alone doesn't establish a security incident. |
| G27 · hospital, infrastructure | Hold | Only nine tickets share these tags; infrastructure should not qualify as healthcare on its own. `hospital infrastructure` is already a more specific tag. |
| G28 · guidance, information | Hold | Generic labels with limited value as a dashboard group. |
| G29 · automation, workflow | Hold | Related but not equivalent; use explicit combinations such as `process automation` when needed. |
| G30 · cost, service | Hold | Co-occurrence does not make `service` a cost issue. |
| G31 · algorithm, content | Hold | Only nine tickets share the tags, and the concepts are not a clear dashboard category. |
| G32 · data analytics, decision making | Hold | Analytics can support decisions, but a decision-making tag doesn't imply analytics. Review related analytics labels together first. |
