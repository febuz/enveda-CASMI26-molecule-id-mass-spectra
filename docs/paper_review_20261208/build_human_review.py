"""Package the review edition, its data snapshot, and the regeneration notebook."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

import nbformat as nb
from nbclient import NotebookClient


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
GH = "https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra"
EVIDENCE_COMMIT = "944ff799b7da97cc4dd0b456d811dc171e1eee85"
PAPER_PATH = "docs/paper_review_20261208"
REBUILD = f"{GH}/blob/main/{PAPER_PATH}/CASMI26_review_hergeneratie.ipynb"
DATASET = "develuse/casmi26-review-bronnen"
KERNEL = "develuse/casmi26-menselijke-review-45-casussen"
ARCHIVE_NAME = "CASMI26_review_sources.zip"
NOTEBOOK_NAME = "CASMI26_human_review.ipynb"

ASSETS = (
    ("case_evidence.json", f"{PAPER_PATH}/case_evidence.json", "45 R3DEV-casussen"),
    ("metrology_result.json", "experiments/timstof_metrology_20261208/metrology_result.json", "timsTOF-meetaudit"),
    ("schema.json", "experiments/data_model_v1_20261207/schema.json", "Fysiek datamodel v1"),
    ("alexander_review_20261208.json", f"{PAPER_PATH}/alexander_review_20261208.json", "Alexander-review en verificatie"),
    ("validation.json", f"{PAPER_PATH}/validation.json", "Validatie van de paper en casusuitvoer"),
)


LOAD = r'''from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from zipfile import ZipFile

embedded_archive = b64decode(EMBEDDED_ARCHIVE)
assert sha256(embedded_archive).hexdigest() == BUNDLE_SHA256
with ZipFile(BytesIO(embedded_archive)) as embedded_file:
    source_manifest = json.loads(embedded_file.read("review_manifest.json"))

data_roots = [Path("/kaggle/input/datasets/develuse/casmi26-review-bronnen"),
              Path("/kaggle/input/casmi26-review-bronnen"),
              Path("/content/drive/MyDrive/CASMI26_review_sources.zip")]
custom_source = os.environ.get("CASMI_REVIEW_BUNDLE")
explicit_source = Path(custom_source).expanduser() if custom_source else None
if explicit_source is not None and not explicit_source.exists():
    raise FileNotFoundError(f"De opgegeven bron ontbreekt: {explicit_source}")
source_root = explicit_source or next((p for p in data_roots if p.exists()), None)
source_origin = ("ingesloten" if source_root is None else
                 "Kaggle Dataset" if str(source_root).startswith("/kaggle/input/") else
                 "Drive of lokaal archief")

def load_review_bytes(name):
    expected = source_manifest["files"][name]
    if source_root is None:
        with ZipFile(BytesIO(embedded_archive)) as archive:
            data = archive.read(name)
    elif source_root.is_dir():
        data = (source_root / name).read_bytes()
    else:
        with ZipFile(source_root) as archive:
            data = archive.read(name)
    if len(data) != expected["bytes"] or sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError(f"{name} hoort niet bij deze reviewversie.")
    return data

def load_review_json(name):
    return json.loads(load_review_bytes(name))

for name in source_manifest["files"]:
    load_review_bytes(name)
EVIDENCE_SHA256 = source_manifest["files"]["case_evidence.json"]["sha256"]
print(f"Bron: {source_origin}. Alle {len(source_manifest['files'])} bronbestanden gecontroleerd.")
'''


FORM = r'''# @title Kies klasse, rubriek en casus { display-mode: "form" }
klasse = "class1" # @param ["alle", "class1", "class2", "class3"]
rubriek = "kandidaatdekking" # @param ["kandidaatdekking", "rangschikking", "massaresidu", "structuuridentiteit", "bronbewijs"]
casus = "" # @param {type:"string"}

selected = cases_for_review(CASES, klasse, rubriek)
display(Markdown(f"**{RUBRICS[rubriek]}** · {len(selected)} casussen"))
if casus:
    result = next((case for case in selected if case["case"] == casus), None)
    if result is None:
        raise ValueError("Kies een casus uit de gekozen klasse.")
    display(Markdown(rubric_observation(result, rubriek)))
    display(Markdown(explain_case(result)))
else:
    lines = ["| Casus | Observatie voor deze rubriek |", "| --- | --- |"]
    lines.extend(f"| {case['case']} | {rubric_observation(case, rubriek)} |" for case in selected)
    display(Markdown("\n".join(lines)))
'''


NOTES = r'''# @title Beoordeling opslaan of exporteren { display-mode: "form" }
actie = "bekijken" # @param ["bekijken", "opslaan", "exporteren"]
reviewer = "" # @param {type:"string"}
beoordeling = "onzeker" # @param ["akkoord", "correctie", "onzeker"]
toelichting = "" # @param {type:"string"}
verbeteractie = "" # @param {type:"string"}

from IPython.display import FileLink

review_dir = Path.cwd() / "CASMI26_review"
journal_dir = review_dir / "events"
if actie == "opslaan":
    if casus not in {case["case"] for case in cases_for_review(CASES, klasse, rubriek)}:
        raise ValueError("Kies eerst een geldige casus in het vorige blok.")
    entry = write_review_event(journal_dir, CASES, EVIDENCE_SHA256, reviewer, casus,
                               rubriek, beoordeling, toelichting, verbeteractie)
    print(f"Opgeslagen: {entry['case_id']} · {entry['rubric']} · {entry['verdict']}")
events = read_review_events(journal_dir, CASES, EVIDENCE_SHA256)
reviewed = {(event["reviewer"], event["case_id"], event["rubric"]) for event in events}
print(f"{len(reviewed)} beoordeelde combinaties en {len(events)} opgeslagen invoermomenten in deze sessie.")
if actie == "exporteren":
    if not events:
        print("Er zijn nog geen beoordelingen om te exporteren.")
    else:
        outputs = export_reviews(review_dir, events, EVIDENCE_SHA256)
        for path in outputs:
            display(FileLink(str(path.relative_to(Path.cwd()))))
'''


RECEIPT = r'''from datetime import datetime, timezone
from urllib.request import urlopen

platform = ("kaggle" if Path("/kaggle/working").is_dir() else
            "colab" if os.environ.get("COLAB_RELEASE_TAG") or os.environ.get("CASMI_REVIEW_COLAB_SMOKE") else "local")
network = {"status": "niet_gemeten"}
if platform != "local":
    try:
        with urlopen("https://example.com/", timeout=8) as response:
            network = {"status": "bereikbaar", "http_status": response.status}
    except OSError as error:
        network = {"status": "niet_bereikbaar", "error_type": type(error).__name__}

verified_slots = review_fixture(CASES, EVIDENCE_SHA256)
platform_receipt = {
    "platform": platform, "source_origin": source_origin,
    "bundle_sha256": BUNDLE_SHA256, "case_evidence_sha256": EVIDENCE_SHA256,
    "files_verified": len(source_manifest["files"]), "cases": len(CASES),
    "cases_by_class_and_rubric": verified_slots,
    "review_slots": sum(sum(group.values()) for group in verified_slots.values()),
    "review_save_and_exports": "PASS", "outbound_https": network,
    "checked_utc": datetime.now(timezone.utc).isoformat(),
}
Path("CASMI26_review_platform_receipt.json").write_text(json.dumps(platform_receipt, indent=2) + "\n")
print(json.dumps(platform_receipt, ensure_ascii=False))
'''


def data_bundle(stage):
    directory = stage / "dataset"
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {"evidence_commit": EVIDENCE_COMMIT, "scope": "human review of 45 anonymized DEV cases", "files": {}}
    entries = []
    for name, path, title in ASSETS:
        data = (REPO / path).read_bytes()
        (directory / name).write_bytes(data)
        link = f"{GH}/blob/{EVIDENCE_COMMIT}/{path}"
        manifest["files"][name] = {
            "title": title, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            "source": link, "regeneration_notebook": REBUILD,
        }
        entries.append(f"- [{title}]({link}) · [Hergeneratienotebook]({REBUILD})")
    (directory / "review_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    (directory / "README.md").write_text(
        "# CASMI26 reviewbronnen\n\n"
        "Vastgelegd pakket voor menselijke review van pseudonieme R3DEV-casussen. "
        "Bronvoorwaarden blijven van toepassing.\n\n" + "\n".join(entries) + "\n", encoding="utf-8"
    )
    (directory / "dataset-metadata.json").write_text(json.dumps({
        "id": DATASET, "title": "CASMI26 review bronnen",
        "description": "Privé reviewbundel met afgeleide DEV-casussen, meetbewijs en schema. Bronvoorwaarden blijven gelden.",
        "licenses": [{"name": "other"}],
    }, indent=2) + "\n")
    archive_path = stage / ARCHIVE_NAME
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted([*manifest["files"], "review_manifest.json", "README.md"]):
            entry = zipfile.ZipInfo(name, (2026, 12, 8, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, (directory / name).read_bytes())
    return archive_path, manifest


def review_notebook(archive_path, manifest, drive_bundle_url):
    doc = nb.read(ROOT / "CASMI26_code_review.ipynb", as_version=4)
    md, code = nb.v4.new_markdown_cell, nb.v4.new_code_cell
    archive = archive_path.read_bytes()
    bundle_sha = hashlib.sha256(archive).hexdigest()

    def sources(*names):
        return " · ".join(f"[{manifest['files'][name]['title']}]({manifest['files'][name]['source']})" for name in names) + f" · [Hergeneratienotebook]({REBUILD})"

    doc.cells[0].source = f"""# CASMI26 menselijke review

Beoordeel 15 R3DEV-casussen per klasse op vijf rubrieken. Dat geeft 225 combinaties per reviewer. Voer de cellen eerst uit en gebruik daarna **Kies klasse, rubriek en casus**. Een leeg casusveld toont alle gevallen in de gekozen klasse. Vul een alias en beoordeling in bij **Beoordeling opslaan of exporteren**.

Exporteer aan het eind van je sessie. De JSON bevat de afzonderlijke invoermomenten. De CSV bevat de laatste beoordeling per reviewer, casus en rubriek. De beoordelingen blijven gebonden aan de SHA-256 van het casusbestand.

De cijfers komen uit de bevroren, bestaande R3DEV-replay. Een reviewopmerking is een voorstel tot controle of verbetering en verandert de referentielabels en scores in dit notebook niet.

[Code- en bewijsreview]({GH}/blob/{EVIDENCE_COMMIT}/{PAPER_PATH}/CASMI26_code_review.ipynb) · [Kaggle-bronbundel](https://www.kaggle.com/datasets/{DATASET}){f" · [Drive-bronbundel]({drive_bundle_url})" if drive_bundle_url else ""}
"""
    data_index = next(i for i, cell in enumerate(doc.cells) if cell.cell_type == "code" and "RECEIPT = json.loads" in cell.source)
    doc.cells[data_index-1].source = (
        "## Bronbestanden en versie\n\n"
        "Kaggle leest de gekoppelde dataset. Colab kan de ZIP uit Drive gebruiken zodra die op het runtimebestandssysteem "
        "beschikbaar is. Zet `CASMI_REVIEW_BUNDLE` op het pad van de ZIP of de uitgepakte map om die expliciet te kiezen. "
        "Dezelfde bestanden zijn ingesloten voor directe toegang.\n\n" + sources("case_evidence.json", "validation.json")
    )
    doc.cells[data_index].source = (
        f"BUNDLE_SHA256 = {bundle_sha!r}\nEMBEDDED_ARCHIVE = {base64.b64encode(archive).decode()!r}\n"
        + LOAD + "\nRECEIPT = load_review_json('case_evidence.json')\n"
    )
    doc.cells[data_index].metadata["jupyter"] = {"source_hidden": True}
    first_class = next(i for i, cell in enumerate(doc.cells) if cell.cell_type == "markdown" and cell.source.startswith("## Klasse 1"))
    doc.cells[first_class:first_class] = [
        md("## Menselijke beoordeling\n\nSelecteer een van de vijf vragen en controleer de berekening of het bewijs per casus.\n\n" +
           sources("case_evidence.json", "schema.json", "alexander_review_20261208.json")),
        code((ROOT / "human_review.py").read_text()),
        code(FORM),
        md("Vul je alias in en kies **opslaan**. Een correctie of onzekerheid vraagt een korte toelichting. "
           "Kies **exporteren** en voer het blok opnieuw uit om de CSV en JSON op te halen. "
           "In Kaggle vind je de bestanden ook in de uitvoermap.\n\n" + sources("case_evidence.json", "schema.json")),
        code(NOTES),
        md("## Bronnen voor de rubricatie\n\nDe timsTOF-audit geeft meetcontext voor **massaresidu**. "
           "De v1-tabellen verduidelijken structuuridentiteit, lineage en bewijskoppelingen. Alexander levert "
           "een tweede beoordeling van dezelfde 45 casussen. De timsTOF-audit gebruikt een eigen populatie.\n\n" +
           sources("metrology_result.json", "schema.json", "alexander_review_20261208.json")),
        code("""metrology = load_review_json("metrology_result.json")
physical_model = load_review_json("schema.json")
secondary_review = load_review_json("alexander_review_20261208.json")
print("timsTOF-diagnosespectra:", metrology["diagnostic_rows"])
print("v1-tabellen:", len(physical_model["tables"]))
print("Alexander, afwezige referenties:", ", ".join(secondary_review["verified_case_facts"]["absent_from_original_stored_panel"]))"""),
        md("## Uitvoeringscontrole\n\nDit blok toetst alle klasse-rubriekcombinaties, het opslaan en exporteren van "
           "een tijdelijke beoordeling en uitgaand HTTPS op Colab of Kaggle.\n\n" + sources("case_evidence.json")),
        code(RECEIPT),
    ]
    for cell in doc.cells:
        if cell.cell_type == "markdown" and (cell.source.startswith("## Klasse ") or cell.source.startswith("## Eerste controle per klasse")):
            cell.source += "\n\n" + sources("case_evidence.json")
    doc.metadata["review_bundle_sha256"] = bundle_sha
    doc.metadata["colab"] = {"name": NOTEBOOK_NAME, "provenance": []}
    return doc


def regen_notebook():
    md, code = nb.v4.new_markdown_cell, nb.v4.new_code_cell
    return nb.v4.new_notebook(cells=[
        md(f"""# CASMI26 reviewbronnen hergenereren

Gebruik het uitgecheckte project in een omgeving die toegang heeft tot de vastgelegde bronbestanden.
De casecollector en metrologie-audit draaien op CPU. De afgeleide reviewbundel kan direct uit de bestaande bewijsbestanden worden herbouwd.

[Reviewnotebook]({GH}/blob/main/{PAPER_PATH}/{NOTEBOOK_NAME}) · [Geversioneerde bronbundel](https://www.kaggle.com/datasets/{DATASET})
"""),
        code("""from pathlib import Path
import subprocess
import sys

repo = Path.cwd() # Wijzig dit naar de root van de CASMI26-checkout.
uitvoer = Path.cwd() / "casmi26_review_rebuild"
uitvoer.mkdir(exist_ok=True)
paper = repo / "docs" / "paper_review_20261208"
"""),
        md(f"""## Reviewbundel samenstellen

Dit kopieert de vastgelegde geanonimiseerde cases, meetaudit, het schema, het reviewbewijs en de papercontrole. De manifesthashes binden de bytes. Alexander's review wordt uit de vastgelegde ontvangstbewijzen overgenomen.
[Bundelbouwer]({GH}/blob/main/{PAPER_PATH}/build_human_review.py)
"""),
        code("""bundel_samenstellen = False # @param {type:"boolean"}
if bundel_samenstellen:
    subprocess.run([sys.executable, str(paper / "build_human_review.py"), "--stage", str(uitvoer), "--data-only"], check=True)
"""),
        md(f"""## 45 R3DEV-casussen opnieuw berekenen

Gebruik dezelfde private opgeslagen R3-panels, E5-preparatie, E1U-scores en de vastgelegde trainingssnapshot. De inhoudshashes staan in de casusbon. Reviewlabels blijven bij de evaluatie.
[Casuscollector]({GH}/blob/{EVIDENCE_COMMIT}/{PAPER_PATH}/collect_cases.py) · [T9-expansienotebook]({GH}/blob/{EVIDENCE_COMMIT}/experiments/replication_lineage_20261205/notebooks/casmi26-t9-expansion/casmi26-t9-expansion.ipynb) · [E1U-protocol]({GH}/blob/{EVIDENCE_COMMIT}/experiments/joint_matrix_20261206/PREREG_P1_P3.md)
"""),
        code("""cases_berekenen = False # @param {type:"boolean"}
joint_dir = "" # @param {type:"string"}
r3_dir = "" # @param {type:"string"}
train_parquet = "" # @param {type:"string"}
if cases_berekenen:
    assert all((joint_dir, r3_dir, train_parquet)), "Vul de drie bronpaden in."
    subprocess.run([sys.executable, str(paper / "collect_cases.py"), "--joint", joint_dir,
                    "--r3", r3_dir, "--train", train_parquet,
                    "--output", str(uitvoer / "case_evidence.json")], check=True)
"""),
        md(f"""## timsTOF-meetaudit opnieuw uitvoeren

Gebruik de opgenomen trainingshash met RDKit 2026.03.3, Polars en beide vastgelegde uitsluitlijsten.
[Meetprotocol]({GH}/blob/{EVIDENCE_COMMIT}/experiments/timstof_metrology_20261208/PROTOCOL.md) · [Auditcode]({GH}/blob/{EVIDENCE_COMMIT}/experiments/timstof_metrology_20261208/audit.py)
"""),
        code("""metrologie_berekenen = False # @param {type:"boolean"}
uitsluitingen_fpnet = "" # @param {type:"string"}
uitsluitingen_timstof = "" # @param {type:"string"}
if metrologie_berekenen:
    import os
    assert all((train_parquet, uitsluitingen_fpnet, uitsluitingen_timstof)), "Vul de drie invoerpaden in."
    env = dict(os.environ, PYTHONPATH=str(repo / "experiments" / "campaign_20261117"))
    subprocess.run([sys.executable, str(repo / "experiments" / "timstof_metrology_20261208" / "audit.py"),
                    "--train", train_parquet, "--excluded", uitsluitingen_fpnet, "--excluded", uitsluitingen_timstof,
                    "--output", str(uitvoer / "metrology_result.json")], env=env, check=True)
"""),
        md(f"""## Datamodel en validatie

Het schema wordt door de v1-specificatie gegenereerd. Het gekoppelde Kaggle-notebook bouwt het contracttestpakket en controleert de fysieke tabellen. De paperbouwer valideert getallen en bewijsreferenties in beide talen.
[Schema-generator]({GH}/blob/{EVIDENCE_COMMIT}/experiments/data_model_v1_20261207/build_spec.py) · [CPU-contractnotebook]({GH}/blob/{EVIDENCE_COMMIT}/experiments/data_model_v1_20261207/kaggle/notebook.ipynb) · [Paperbouwer]({GH}/blob/{EVIDENCE_COMMIT}/{PAPER_PATH}/build_review.py)
"""),
    ], metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--drive-bundle-url", default="")
    parser.add_argument("--data-only", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    archive, manifest = data_bundle(args.stage.resolve())
    if not args.data_only:
        notebook = review_notebook(archive, manifest, args.drive_bundle_url)
        if args.execute:
            scratch = args.stage.resolve() / "validation_runner"
            scratch.mkdir(parents=True, exist_ok=True)
            NotebookClient(notebook, timeout=60, kernel_name="python3",
                           resources={"metadata": {"path": str(scratch)}}).execute()
        nb.validate(notebook)
        nb.write(notebook, ROOT / NOTEBOOK_NAME)
        nb.write(regen_notebook(), ROOT / "CASMI26_review_hergeneratie.ipynb")
        kernel = args.stage / "kernel"
        kernel.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / NOTEBOOK_NAME, kernel / NOTEBOOK_NAME)
        (kernel / "kernel-metadata.json").write_text(json.dumps({
            "id": KERNEL, "title": "CASMI26 menselijke review 45 casussen", "code_file": NOTEBOOK_NAME,
            "language": "python", "kernel_type": "notebook", "is_private": True,
            "enable_internet": True, "enable_gpu": False, "enable_tpu": False,
            "dataset_sources": [DATASET], "competition_sources": [], "kernel_sources": [],
        }, indent=2) + "\n")
    print(archive)
