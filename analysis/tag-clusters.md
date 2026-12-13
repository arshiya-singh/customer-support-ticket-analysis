# Proposed tag groups

Review draft, not a dashboard taxonomy. Co-occurrence can reflect tags applied together rather than synonyms.

Analyzed 28,587 tickets with 1,239 distinct tags. The pass proposed 32 groups containing 110 tags. Left out: 4 broad, 1080 below the frequency cutoff, and 45 unmatched eligible tags.

Method: require at least 25 tickets per candidate tag and 8 shared tickets per scored pair. Use normalized pointwise mutual information plus a small shared-word bonus, then merge by average linkage at 0.26.

Ticket counts are distinct within each group; a ticket can appear in several groups. The last column shows the strongest pair and its shared-ticket count.

| Group | Tickets | Member tags | Strongest pair |
| --- | ---: | --- | --- |
| G01 | 14,560 | bug, performance | bug + performance (6,305) |
| G02 | 12,379 | documentation, feature, feedback | feature + feedback (3,967) |
| G03 | 7,060 | security, virus | security + virus (804) |
| G04 | 6,844 | disruption, outage, recovery | disruption + outage (3,421) |
| G05 | 2,509 | product, return | product + return (49) |
| G06 | 2,438 | lead, sales | lead + sales (355) |
| G07 | 1,793 | account, billing, discrepancy, invoice, payment, refund | billing + payment (1,214) |
| G08 | 1,622 | connectivity, firmware, hardware | connectivity + firmware (12) |
| G09 | 1,360 | brand, brand visibility, branding, campaign, digital, engagement, growth, marketing, strategy | marketing + strategy (535) |
| G10 | 1,360 | compatibility, software, system, update | compatibility + software (99) |
| G11 | 860 | api, integration | api + integration (54) |
| G12 | 835 | alert, employee, hr, notification, training | employee + hr (52) |
| G13 | 799 | access control, availability, compliance, confidentiality, data protection, encryption, integrity, medical data, privacy | availability + integrity (24) |
| G14 | 450 | customer support, discount, pricing, promotion, subscription | discount + pricing (38) |
| G15 | 434 | analytics, data, financial | analytics + data (57) |
| G16 | 433 | project management, saas, scalability, user experience | project management + saas (40) |
| G17 | 432 | error, issue, system integration | error + system integration (10) |
| G18 | 412 | data privacy, healthcare, patient data, sensitive data | data privacy + healthcare (76) |
| G19 | 390 | data breach, firewall, risk, vulnerability | data breach + vulnerability (45) |
| G20 | 376 | configuration, troubleshooting | configuration + troubleshooting (22) |
| G21 | 351 | data analysis, finance, investment, optimization | finance + investment (20) |
| G22 | 347 | brand growth, content creation, digital strategy, online presence, seo, social media | brand growth + digital strategy (46) |
| G23 | 345 | cache, database, server | cache + server (31) |
| G24 | 316 | investigation, malware, phishing | malware + phishing (11) |
| G25 | 279 | brand development, digital marketing | brand development + digital marketing (24) |
| G26 | 247 | breach, incident, unauthorized access | breach + unauthorized access (9) |
| G27 | 179 | hospital, infrastructure | hospital + infrastructure (9) |
| G28 | 172 | guidance, information | guidance + information (10) |
| G29 | 143 | automation, workflow | automation + workflow (9) |
| G30 | 135 | cost, service | cost + service (9) |
| G31 | 119 | algorithm, content | algorithm + content (9) |
| G32 | 109 | data analytics, decision making | data analytics + decision making (8) |

## Most-used unmatched tags

network (3,693), maintenance (1,162), crash (1,044), login (263), backup (249), software update (195), assistance (143), platform (129), customer service (93), improvement (69), software conflict (54), technology (54), data integration (52), efficiency (52), data integrity (50)
