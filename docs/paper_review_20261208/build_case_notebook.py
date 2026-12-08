"""Build the standalone review notebook from the fixed DEV evidence receipt."""

import argparse
import hashlib
import json
from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient


ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra"
PAPER = f"{REPO}/tree/main/docs/paper_review_20261208"
MODEL = f"{REPO}/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst"


METRICS = '''from math import isclose, sqrt
from statistics import mean
from IPython.display import Markdown, display

STAGES = {
    "mass": "Massa",
    "e5": "E5",
    "e0": "E0 met BIO",
    "e1u": "E1U",
}

def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0

def rmse(errors):
    values = [value for value in errors if value is not None]
    return sqrt(mean(value ** 2 for value in values)) if values else None

def measure(records, stage):
    snapshots = [record["stages"][stage] for record in records]
    ranks = [snapshot["truth_rank"] for snapshot in snapshots]
    errors = [snapshot["top"]["abs_error_ppm"] if snapshot["top"] else None
              for snapshot in snapshots]
    hits = [rr_at_25(rank) for rank in ranks if rank is not None and rank <= 25]
    result = {
        "n": len(records),
        "top1": sum(rank == 1 for rank in ranks),
        "recall25": sum(rank is not None and rank <= 25 for rank in ranks) / len(records),
        "recall100": sum(rank is not None and rank <= 100 for rank in ranks) / len(records),
        "mrr25": mean(rr_at_25(rank) for rank in ranks),
        "conditional_rr25": mean(hits) if hits else None,
        "rmse_ppm": rmse(errors),
        "rmse_n": sum(error is not None for error in errors),
    }
    if hits:
        assert isclose(result["mrr25"], result["recall25"] * result["conditional_rr25"])
    return result

def fmt(value, digits=4):
    return "onbekend" if value is None else f"{value:.{digits}f}".replace(".", ",")

def yes(value):
    return "ja" if value else "nee"

CASES = RECEIPT["cases"]
CLASSES = {number: [case for case in CASES if case["class"] == f"class{number}"]
           for number in (1, 2, 3)}
assert len({case["case"] for case in CASES}) == RECEIPT["selection"]["metric_identities"] == 45
assert all(len(records) == 15 for records in CLASSES.values())
assert rr_at_25(None) == rr_at_25(26) == 0 and rr_at_25(4) == .25
assert rmse([None]) is None and isclose(rmse([3, -4]), sqrt(12.5))
for case in CASES:
    ranks = [stage["truth_rank"] for stage in case["stages"].values()]
    assert case["replay_pool_hit"] == all(rank is not None for rank in ranks)
    assert all(stage["scored"] == case["replay_pool_candidates"]
               for stage in case["stages"].values())
    assert not case["replay_pool_hit"] or case["original_panel_hit"]
'''


SUMMARY = r'''lines = [
    "| Klasse | Ordening | MRR@25 | Top-1 | Recall@25 | Recall@100 | RMSE top-1 (ppm) | RMSE n |",
    "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
]
for number, records in CLASSES.items():
    for stage, name in STAGES.items():
        m = measure(records, stage)
        lines.append(
            f"| {number} | {name} | {fmt(m['mrr25'])} | {m['top1']}/{m['n']} | "
            f"{fmt(100 * m['recall25'], 1)}% | {fmt(100 * m['recall100'], 1)}% | "
            f"{fmt(m['rmse_ppm'], 3)} | {m['rmse_n']} |"
        )
display(Markdown("\n".join(lines)))

steps = [
    "| Klasse | Gelezen voorbeelden | E0 MRR@25 | E1U MRR@25 | E0 RMSE (ppm) | E1U RMSE (ppm) |",
    "| --- | ---: | ---: | ---: | ---: | ---: |",
]
for number, records in CLASSES.items():
    for n in (1, 5, 10, 15):
        baseline = measure(records[:n], "e0")
        contender = measure(records[:n], "e1u")
        steps.append(
            f"| {number} | {n} | {fmt(baseline['mrr25'])} | {fmt(contender['mrr25'])} | "
            f"{fmt(baseline['rmse_ppm'], 3)} | {fmt(contender['rmse_ppm'], 3)} |"
        )
display(Markdown("### Tussentijdse metingen\n\n" + "\n".join(steps)))
'''


EXPLAIN = r'''def explain_case(case):
    acquisition = case["acquisition_summary"]
    errors = acquisition["precursor_residuals_ppm"]
    adducts = ", ".join(f"{key} × {count}" for key, count in acquisition["adduct_counts"].items())
    instruments = ", ".join(f"{key} × {count}" for key, count in acquisition["instrument_counts"].items())
    tags = ", ".join(case["original_reference_tags"]) or "geen gevonden referentierij"
    residual_text = ", ".join(fmt(value, 3) for value in errors) or "geen bruikbare residuen"
    if errors:
        precursor = (
            f"Getekende residuen in ppm zijn {residual_text}. "
            f"RMSE = √({fmt(sum(value ** 2 for value in errors), 3)} / {len(errors)}) "
            f"= **{fmt(rmse(errors), 3)} ppm**, met {len(errors)} bruikbare acquisities."
        )
    else:
        precursor = "Voor deze acquisities is geen referentiemassa-RMSE beschikbaar."

    text = [
        f"### {case['case']}",
        "",
        f"**Meetcontext.** {acquisition['acquisitions']} acquisitie(s). Adducten {adducts}. Instrumentlabels {instruments}.",
        "",
        f"**Kandidaatpad.** Catalogusconditie `{case['catalogue_variant']}`. "
        f"Vóór E5 staan {case['original_panel_candidates']} metrische sleutels in het opgeslagen panel. "
        f"Referentie aanwezig {yes(case['original_panel_hit'])}. Geregistreerde brontags {tags}. "
        f"Na voorbereiding blijven {case['replay_pool_candidates']} kandidaten over. "
        f"Referentie aanwezig {yes(case['replay_pool_hit'])}.",
        "",
        f"**Referentiemassa.** {precursor} Dit is afwijking tegenover de gelabelde theoretische ionmassa.",
        "",
        "| Ordening | Top-1 | Juist? | Rang waarheid | RR@25 | Top-1 ∣ppm∣ | Bijdrage ppm² |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for stage, name in STAGES.items():
        result = case["stages"][stage]
        top = result["top"]
        rank = result["truth_rank"]
        number = f"k{top['candidate']}" if top else "—"
        ppm = top["abs_error_ppm"] if top else None
        square = ppm ** 2 if ppm is not None else None
        text.append(
            f"| {name} | {number} | {yes(top and top['is_reference'])} | {rank or 'afwezig'} | "
            f"{fmt(rr_at_25(rank))} | {fmt(ppm, 3)} | {fmt(square, 3)} |"
        )
    first, last = (case["stages"][stage] for stage in ("e0", "e1u"))
    diff = rr_at_25(last["truth_rank"]) - rr_at_25(first["truth_rank"])
    if not case["original_panel_hit"]:
        diagnosis = "De opgeslagen pool bevat de referentie al vóór E5 niet. Herordening van deze pool blijft op nul."
    elif not case["replay_pool_hit"]:
        diagnosis = "De referentie valt tussen het opgeslagen panel en de voorbereide pool weg."
    elif last["truth_rank"] > 25:
        diagnosis = "De referentie is bereikbaar en eindigt buiten de top 25."
    elif last["truth_rank"] > 1:
        diagnosis = "De referentie telt mee in MRR@25 met een bijdrage van 1 gedeeld door haar rang."
    else:
        diagnosis = "E1U zet de juiste metrische identiteit op rang 1."
    text.extend(["", f"**Rangdiagnose.** {diagnosis} E1U − E0 geeft ΔRR = {fmt(diff)}.", ""])
    for label, result in (("E0-top", first), ("E1U-top", last)):
        if result["top"]:
            top = result["top"]
            text.append(
                f"**{label} k{top['candidate']}.** dmax {fmt(top['dmax'], 3)}, "
                f"emax {fmt(top['emax'], 3)}, fp_mlp {fmt(top['fp_mlp'], 3)}, "
                f"v2_int12w {fmt(top['v2_int12w'], 3)}. "
                f"Ruwe marge tot rang 2 {fmt(result['margin'], 4)} in de eigen scoreschaal."
            )
            text.append("")
    if last["truth"]:
        ref = last["truth"]
        text.extend([
            f"**Referentiekandidaat k{ref['candidate']}.** Massa-afwijking {fmt(ref['abs_error_ppm'], 3)} ppm, "
            f"dmax {fmt(ref['dmax'], 3)}, emax {fmt(ref['emax'], 3)}, "
            f"fp_mlp {fmt(ref['fp_mlp'], 3)} en v2_int12w {fmt(ref['v2_int12w'], 3)}.",
            "",
        ])
    return "\n".join(text)
'''


def build():
    evidence_path = ROOT / "case_evidence.json"
    evidence = json.loads(evidence_path.read_text())
    assert hashlib.sha256((ROOT / "collect_cases.py").read_bytes()).hexdigest() == evidence["collector_sha256"]
    assert evidence["rdkit"] == "2026.03.3" and evidence["pandas_imported"] is False
    doc = nb.v4.new_notebook(metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
        "case_evidence_sha256": hashlib.sha256(evidence_path.read_bytes()).hexdigest(),
    })
    md, code = nb.v4.new_markdown_cell, nb.v4.new_code_cell
    doc.cells = [
        md(f"""# CASMI26 code- en bewijsreview

Dit notebook volgt de tien hoofdstukken van de paper en werkt 45 gelabelde DEV-voorbeelden uit. De berekeningen gebruiken ingesloten, geanonimiseerde uitkomsten. De cellen draaien in volgorde in Python 3 met IPython.

De metrische waarheid is een gecanonicaliseerde InChIKey14. Volledige isomerische structuur en onzekerheid over stereo blijven aparte beweringen. De cases bevatten kandidaatnummers per query en afgeleide residuen. De versiegebonden hashes binden deze aan het opgeslagen panel. [Nederlandse en Engelse paper]({PAPER}) · [Fysiek datamodel]({MODEL}) · [Bewijs per case]({REPO}/blob/main/docs/paper_review_20261208/case_evidence.json)

## Selectie en vier ordeningen

Uit 750 bestaande schone R3DEV-views selecteren we 15 identiteiten per klasse. Een vaste hash bepaalt de volgorde vóór de scorebestanden worden geopend. Klasse 1 heeft voor dit protocol een directe referentieroute. Klasse 2 maskeert directe referenties en klasse 3 maskeert bovendien nabije trainingsreferenties. Voor klasse 3 verandert ook de catalogusconditie. De tags bij de referentierij beschrijven wat in het opgeslagen panel is bewaard. Ze geven geen volledige toerekening van alle bronnen.

Massa sorteert dezelfde voorbereide lijst op toenemende absolute neutrale massa-afwijking. E5 gebruikt het opgeslagen ensemble vóór de biologische M1-bijdrage. E0 gebruikt de opgeslagen baseline inclusief die bijdrage. E1U leest de opgeslagen meta-rangschikker met de UltraMS U-kop. Elke ordening gebruikt dezelfde kandidaatidentiteiten, met de metrische sleutel als vaste tie-break. Verschillen tussen E0 en E1U omvatten de wijziging van de rangschikker. [Panelprotocol]({REPO}/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/PREREG_P1_P3.md) · [E1U-experimentrapport]({REPO}/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/results/e_arms_report_E1U.json)

De ontwikkelingstoets gebruikt bestaande R3DEV-cases. Vijftien per klasse is een gekozen onderwijsbalans. De uitkomsten zijn gevoelig voor die selectie en voor eerder gebruik van de bestaande panels. [Splits en blootstelling in v1]({MODEL}#L610-L715)
"""),
        md("""## Uitvoering en bronbinding

Onderstaande cel laadt de vastgelegde casusgegevens. Kandidaatnummers zijn alleen binnen één case vergelijkbaar. Voor iedere rangschikking koppelde de collector de opgeslagen scores op groepssleutel en kandidaatidentiteit. Een ontbrekende score in deze gepaarde replay beëindigt de extractie. De cel gebruikt alleen het gecontroleerde resultaat van die extractie."""),
        code("import json\n\nRECEIPT = json.loads(r'''\n" + json.dumps(evidence, ensure_ascii=False, indent=1) + "\n''')",
             metadata={"jupyter": {"source_hidden": True}}),
        md(f"""## MRR en RMSE stap voor stap

MRR@25 is het gemiddelde van de reciproke rangen over alle voorbeelden. Een ontbrekende referentie en een rang boven 25 dragen nul bij. Recall@25 en Recall@100 tellen welke referenties binnen de aangegeven grens staan. De voorwaardelijke reciproke rang middelt uitsluitend de treffers in de top 25.

De tabel gebruikt de RMSE van de absolute `mass_error_ppm` van de gekozen top-1-kandidaat per view. De vierkantswortel volgt ná het middelen van de kwadraten. De keuze op massa minimaliseert dit residu binnen dezelfde lijst. Een verkeerde isomeer kan vrijwel dezelfde massa hebben. Per case tonen we daarnaast de RMSE van getekende precursorresiduen tegen de theoretische ionmassa van de bekende referentie. Dat is een andere meeteenheid in de berekening, per acquisitie in plaats van per query. [Kandidaatmatrix]({MODEL}#L2449-L2511) · [Experimentmetrics]({MODEL}#L806-L850)
"""),
        code(METRICS),
        md("""## Eerste controle per klasse

Iedere ordening levert één top-1-residu per bruikbare view. De tabel meldt de noemer expliciet. De tussentijdse waarden na 1, 5, 10 en 15 voorbeelden laten zien hoeveel één geval kan veranderen. De volgorde komt uit de voor de scores vastgelegde hash."""),
        code(SUMMARY),
        md("""## Uitwerking per voorbeeld

De fasekolommen laten zien op welke plaats de waarheid staat en welke kandidaat bovenaan eindigt. De gekwadrateerde ppm-afwijking is de bijdrage van die fase aan de RMSE-noemer. De precursorreferentie gebruikt de monoisotopische massa van de gelabelde structuur en de adductcorrectie. De gemelde instrument- en adductvelden beschrijven de gebruikte acquisities.

dmax is de maximale directe spectrale overeenkomst, emax de maximale entropie-overeenkomst, fp_mlp de fingerprintcompatibiliteit van dit panel en v2_int12w een fragmentfeature voor verklaarde intensiteit. Deze observaties helpen lokaliseren waar een rang verandert. Een causale toerekening vergt een gecontroleerde ablatierun met dezelfde kandidaten."""),
        code(EXPLAIN),
    ]
    for number, name in ((1, "directe referentie toegestaan"),
                         (2, "directe referentie gemaskeerd"),
                         (3, "nabije referenties en catalogusconditie beperkt")):
        doc.cells.extend([
            md(f"## Klasse {number} · {name}\n\nDe uitwerking hieronder omvat alle 15 vooraf gekozen cases."),
            code(f"for case in CLASSES[{number}]:\n    display(Markdown(explain_case(case)))"),
        ])
    doc.cells.append(md((ROOT / "notebook_logic_review.md").read_text()))
    return doc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="Render calculated tables and all examples")
    args = parser.parse_args()
    notebook = build()
    if args.execute:
        NotebookClient(notebook, timeout=60, kernel_name="python3").execute(cwd=str(ROOT))
    nb.validate(notebook)
    nb.write(notebook, ROOT / "CASMI26_code_review.ipynb")
