"""Export reviewed tag aliases and compound labels without modifying the dashboard."""

import argparse
from pathlib import Path

import pandas as pd

from ticket_analysis import build_tag_index
from ticket_overview import load_tickets


GERMAN = {
    "abrechnungssystem": ("billing system", "new_label", "More specific than billing or payment system."),
    "anleitung": ("instructions", "needs_review", "Guide is also plausible; the ticket concerns platform usage."),
    "datenanalyse": ("data analysis", "propose", "Direct translation."),
    "fehler": ("error", "propose", "General term; bug is narrower."),
    "fehlerbehebung": ("troubleshooting", "needs_review", "Error resolution is also plausible; diagnosis and fixing are not identical."),
    "funktionalität": ("functionality", "propose", "Direct translation."),
    "infrastruktur": ("infrastructure", "propose", "Direct translation."),
    "kunde": ("customer", "propose", "Direct translation."),
    "netzwerk": ("network", "propose", "Direct translation."),
    "neustart": ("restart", "propose", "Do not infer which device or system restarted."),
    "nutzung": ("usage", "propose", "Do not narrow to system usage without stronger evidence."),
    "plattform": ("platform", "propose", "Direct translation."),
    "software fehler": ("software error", "propose", "Keeps the software-specific scope."),
    "software konflikt": ("software conflict", "propose", "Direct translation."),
    "system überlastung": ("system overload", "propose", "Direct translation."),
    "systemausfall": ("system outage", "needs_review", "System failure is also plausible; keep separate until confirmed."),
}

# Curated obvious variants, not a claim that every English alias was found.
ENGLISH = {
    "access management": ("accessmanagement",),
    "brand expansion": ("brandexpansion",),
    "cache clearing": ("cache clear",),
    "cloud-native": ("cloud native",),
    "cyberattack": ("cyber attack",),
    "data leak": ("dataleak",),
    "data loss": ("dataloss",),
    "data pipeline": ("datapipeline",),
    "data processing": ("dataprocessing",),
    "data protection": ("dataprotection",),
    "data synchronization": ("data sync",),
    "decision making": ("decision-making",),
    "documentation": ("documentatio", "documentations", "documentatoin"),
    "feedback": ("feeedback",),
    "health it": ("healthit",),
    "hospital infrastructure": ("hospitalinfrastructure",),
    "hospital system": ("hospitalsystem", "hospital systems"),
    "issue resolution": ("issueresolution",),
    "medical data": ("medicaldata",),
    "medical information": ("medicalinformation",),
    "patient data": ("patientdata",),
    "patient privacy": ("patientprivacy",),
    "platform update": ("platformupdate",),
    "product promotion": ("productpromotion",),
    "project management": ("projectmanagement",),
    "sensitive data": ("sensitivedata",),
    "software conflict": ("softwareconflict",),
    "software error": ("softwareerror",),
    "software integration": ("softwareintegration",),
    "software problem": ("softwareproblem",),
    "software update": ("softwareupdate",),
    "synchronization": ("synchronisation",),
    "system restart": ("systemrestart",),
    "system security": ("systemsecurity",),
    "system slowdown": ("systemslowdown",),
    "system vulnerability": ("systemvulnerability",),
    "technical support": ("tech support", "technicalsupport"),
    "threat prevention": ("threatprevention",),
}


def export_review(tickets: pd.DataFrame, output: Path) -> None:
    labels = build_tag_index(tickets).join(tickets["language"], on="ticket_id")
    counts = labels.groupby(["tag", "language"]).size().unstack(fill_value=0)
    rows = [(tag, target, "translation", status, note) for tag, (target, status, note) in GERMAN.items()]
    rows.extend(
        (alias, canonical, "english_alias", "propose", "Spelling, formatting, or wording variant.")
        for canonical, aliases in ENGLISH.items() for alias in aliases
    )
    rows.extend(
        (tag, "", "compound", "needs_review", "Contains several labels; splitting is a separate cleanup decision.")
        for tag in counts.index if "," in tag
    )
    review = pd.DataFrame(rows, columns=["source_tag", "english_suggestion", "kind", "decision", "notes"])
    assert review["source_tag"].is_unique
    assert set(review["source_tag"]) <= set(counts.index)
    review["de_tickets"] = review["source_tag"].map(counts["de"])
    review["en_tickets"] = review["source_tag"].map(counts["en"])
    review["english_suggestion_exists"] = review["english_suggestion"].isin(counts.index)
    output.parent.mkdir(parents=True, exist_ok=True)
    review.to_csv(output, index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, default=Path("analysis/tag-alias-review.csv"))
    args = parser.parse_args()
    export_review(load_tickets(args.csv), args.output)


if __name__ == "__main__":
    main()
