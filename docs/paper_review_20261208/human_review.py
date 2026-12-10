"""Case filtering and reviewer-owned notes, shared by both review notebooks."""

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4


RUBRICS = {
    "kandidaatdekking": "Waar was de referentie aanwezig en welke selectie is werkelijk gemeten?",
    "rangschikking": "Kloppen de referentierang en de verandering in reciproke rang?",
    "massaresidu": "Kloppen de ppm-eenheid, het adduct en de interpretatie van RMSE?",
    "structuuridentiteit": "Welke identiteit ondersteunt het label en welke stereo-informatie is onzeker?",
    "bronbewijs": "Welke bron, modelscore en bewijsstatus ondersteunen de conclusie?",
}
VERDICTS = ("akkoord", "correctie", "onzeker")
REVIEW_FIELDS = (
    "reviewer", "case_id", "class", "rubric", "verdict", "note", "proposed_change",
    "recorded_utc", "evidence_sha256", "event_id",
)


def cases_for_review(cases, class_name, rubric):
    if rubric not in RUBRICS:
        raise ValueError(f"Onbekende rubriek {rubric!r}")
    if class_name not in ("alle", "class1", "class2", "class3"):
        raise ValueError(f"Onbekende klasse {class_name!r}")
    return [case for case in cases if class_name == "alle" or case["class"] == class_name]


def rubric_observation(case, rubric):
    if rubric == "kandidaatdekking":
        return (
            f"Vóór voorbereiding {case['original_panel_candidates']} kandidaten, referentie "
            f"{'aanwezig' if case['original_panel_hit'] else 'afwezig'}. Na voorbereiding "
            f"{case['replay_pool_candidates']} kandidaten, referentie "
            f"{'aanwezig' if case['replay_pool_hit'] else 'afwezig'}."
        )
    if rubric == "rangschikking":
        before, after = (case["stages"][stage]["truth_rank"] for stage in ("e0", "e1u"))
        return f"Referentierang E0 {before or 'afwezig'}, E1U {after or 'afwezig'}. Zie de uitgewerkte RR@25."
    if rubric == "massaresidu":
        errors = [(case["stages"][stage]["top"] or {}).get("abs_error_ppm") for stage in ("e0", "e1u")]
        shown = ["onbekend" if value is None else f"{value:.3f}" for value in errors]
        n = len(case["acquisition_summary"]["precursor_residuals_ppm"])
        return f"Top-1-massaresidu E0 {shown[0]}, E1U {shown[1]} ppm. Referentieresiduen voor {n} acquisities."
    if rubric == "structuuridentiteit":
        return "Deze casus gebruikt metrische InChIKey14. Volledige structuur en stereo vragen apart bronbewijs."
    if rubric == "bronbewijs":
        tags = ", ".join(case["original_reference_tags"]) or "geen gevonden referentierij"
        return f"R3DEV, catalogusconditie {case['catalogue_variant']}, geregistreerde brontags {tags}."
    raise ValueError(f"Onbekende rubriek {rubric!r}")


def write_review_event(directory, cases, evidence_sha256, reviewer, case_id, rubric,
                       verdict, note="", proposed_change=""):
    reviewer, note, proposed_change = (value.strip() for value in (reviewer, note, proposed_change))
    if not reviewer or verdict not in VERDICTS:
        raise ValueError("Vul een revieweralias en een geldige beoordeling in.")
    if verdict in ("correctie", "onzeker") and not note:
        raise ValueError("Vul een toelichting in bij correctie of onzekerheid.")
    matches = [case for case in cases_for_review(cases, "alle", rubric) if case["case"] == case_id]
    if len(matches) != 1:
        raise ValueError(f"Onbekende of dubbele casus {case_id!r}")
    event = {
        "reviewer": reviewer, "case_id": case_id, "class": matches[0]["class"], "rubric": rubric,
        "verdict": verdict, "note": note, "proposed_change": proposed_change,
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "evidence_sha256": evidence_sha256, "event_id": uuid4().hex,
    }
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=directory, encoding="utf-8", delete=False) as handle:
        json.dump(event, handle, ensure_ascii=False)
    Path(handle.name).replace(directory / f"{event['event_id']}.json")
    return event


def read_review_events(directory, cases, evidence_sha256):
    expected_classes = {case["case"]: case["class"] for case in cases}
    events = []
    for path in sorted(Path(directory).glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if (set(row) != set(REVIEW_FIELDS) or row["event_id"] != path.stem
                or row["evidence_sha256"] != evidence_sha256
                or expected_classes.get(row["case_id"]) != row["class"]
                or row["rubric"] not in RUBRICS or row["verdict"] not in VERDICTS):
            raise ValueError(f"Reviewrecord hoort niet bij deze casusbundel: {path.name}")
        events.append(row)
    return sorted(events, key=lambda row: (row["recorded_utc"], row["event_id"]))


def review_csv_value(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export_reviews(output, events, evidence_sha256):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    json_path, csv_path = output / "CASMI26_reviews.json", output / "CASMI26_reviews.csv"
    latest = {(row["reviewer"], row["case_id"], row["rubric"]): row for row in events}
    with NamedTemporaryFile("w", dir=output, encoding="utf-8", delete=False) as handle:
        json.dump({"evidence_sha256": evidence_sha256, "events": events}, handle, ensure_ascii=False, indent=2)
    Path(handle.name).replace(json_path)
    with NamedTemporaryFile("w", dir=output, encoding="utf-8-sig", newline="", delete=False) as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows({key: review_csv_value(value) for key, value in row.items()} for row in latest.values())
    Path(handle.name).replace(csv_path)
    return json_path, csv_path


def review_fixture(cases, evidence_sha256):
    """Verify coverage and the note/export workflow without writing a live review."""
    from tempfile import TemporaryDirectory

    slots = {
        group: {rubric: len(cases_for_review(cases, group, rubric)) for rubric in RUBRICS}
        for group in ("class1", "class2", "class3")
    }
    assert all(n == 15 for result in slots.values() for n in result.values())
    assert len({case["case"] for case in cases}) == 45
    with TemporaryDirectory() as temp:
        journal = Path(temp) / "events"
        case_id = cases[0]["case"]
        event = write_review_event(journal, cases, evidence_sha256, "fixture", case_id,
                                   "rangschikking", "correctie", "Controleer de bronrang.")
        reread = read_review_events(journal, cases, evidence_sha256)
        assert reread == [event]
        jpath, cpath = export_reviews(temp, reread, evidence_sha256)
        assert json.loads(jpath.read_text())["events"] == reread
        with cpath.open(encoding="utf-8-sig") as file:
            assert list(csv.DictReader(file))[0]["case_id"] == case_id
    return slots
