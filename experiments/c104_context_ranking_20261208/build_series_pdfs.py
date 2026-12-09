"""Produce one auditable Dutch PDF per requested example."""

from contextlib import redirect_stdout
from html import escape
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import textwrap

from pypdf import PdfReader
from rdkit import Chem
from rdkit.Chem import Draw
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

from build_case_pdf import GH, HERE, PIN, REPO, RULE, TEAL, WIDTH, f, styles, table


TITLES = {
    "C1-03": "De schimmelmatch houdt rang 1",
    "C2-02": "Een kandidaat met bacterieannotatie",
    "C3-12": "Een plantstructuur stijgt door BIO",
    "C3-06": "Een referentie buiten het massavenster",
}
STAGES = (("mass", "Massa"), ("e5", "E5"), ("e0", "E0 met BIO"), ("e1u", "E1U"))
HARNESS = f"{GH}/blob/{PIN}/archive/2026-12-05/experiments/audit_20261119/harness_t9.py"
R3 = f"{GH}/blob/{PIN}/archive/2026-12-05/experiments/r3_e5_scale_20261129/worker_r3_panels_node2.py"
EXPERIMENT = f"{GH}/tree/main/experiments/c104_context_ranking_20261208"
CLASS_RULE = {
    "class1": "In de R3-replay is een andere meetbibliotheek voor dezelfde identiteit beschikbaar. De "
              "acquisitiebibliotheek van de query wordt uitgesloten. De catalogusconditie is all.",
    "class2": "De exacte referentie wordt in de spectrale bibliotheek gemaskeerd. De catalogusconditie all "
              "laat de chemische structuur als kandidaat toe.",
    "class3": "De exacte referentie wordt in de spectrale bibliotheek gemaskeerd. De variant novel "
              "verwijdert een referentie die uitsluitend in de basiscatalogus staat. Terugkeer via een toegestane "
              "uitbreidingsroute blijft mogelijk in deze replay.",
}
APPLICATION = {
    "C1-03": "Deze score zit ruim boven de grens van 0,70 voor een beschermde koploper. De directe match "
             "koppelt dezelfde identiteit aan een andere meetbibliotheek. Deze route heeft bij batchinference "
             "voorrang boven een kleine verbetering in een berekende feature.",
    "C2-02": "De hoogste directe score van de hele zoekgroep is nul. De combinatie van structuurfeatures, "
             "fingerprint en fragmentovereenkomst draagt het rangbesluit. De bacterieannotatie is een aanvullende prior.",
    "C3-12": "De kandidaatmassa en de plantannotatie delen k389 en k526. De bibliotheekmatch hoort bij k526, "
             "terwijl de gelabelde verbinding k389 is. Een middelmatige match blijft bewijs dat het model "
             "met fragmenten en andere kandidaten moet afwegen.",
    "C3-06": "De referentie valt vóór de rangschikking uit de kandidaatset. Zet voor dit patroon eerst een "
             "tweede zoekvenster in wanneer de invoermetadata en precursorwaarden wijzen op grove kwantisatie. "
             "Laat de daarbij teruggevonden structuren apart door dezelfde filters en rangschikker beoordelen.",
}
CELL = """for k, parts, pop, bio in kandidaten:
    e5 = sum(parts) + 0.15 * pop
    print(k, f"E5 {e5:.6f}", f"E0 {e5+bio:.6f}")
for naam, positie, ppm in stappen:
    rr = 1 / positie if positie is not None and positie <= 25 else 0
    print(naam, positie, f"RR={rr:.6f}", f"ppm²={ppm**2:.6f}")"""


def text_value(value, places=4):
    return "onbeschikbaar" if value is None else f(value, places)


def kingdom_text(graph):
    return ", ".join(graph["catalogue_categories"]) or "Onbepaald"


def source_text(graph):
    sources = []
    if graph.get("catalogue_coconut"):
        sources.append("COCONUT")
    if graph.get("pubchem"):
        sources.append("PubChem")
    if graph.get("expansion"):
        sources.append("T2-expansie" if graph.get("t2_tag") else "Expansie")
    return " + ".join(sources) or "QNP-catalogus"


def footer_for(tag):
    def draw(canvas, doc):
        width, _ = A4
        canvas.setStrokeColor(RULE)
        canvas.line(44, 44, width-44, 44)
        canvas.setFillColor(TEAL)
        canvas.setFont("Body", 8.5)
        canvas.drawString(44, 29, f"CASMI 2026  /  {tag}  /  R3DEV")
        canvas.drawRightString(width-44, 29, str(doc.page))
    return draw


def sample_card(tag, case, replay, candidate_names, tmp, style):
    state = {
        "kandidaten": [(alias, [r["contribution"] for r in replay[alias]["experts"].values()],
                        replay[alias]["pop_e1"], replay[alias]["bio_addition"]) for alias in candidate_names],
        "stappen": [(label, case["stages"][key]["truth_rank"], case["stages"][key]["top"]["abs_error_ppm"])
                    for key, label in STAGES],
    }
    output = StringIO()
    with redirect_stdout(output):
        exec(compile(CELL, f"<{tag} rekencel>", "exec"), state)
    for alias, terms, pop, bio in state["kandidaten"]:
        assert abs(sum(terms) + 0.15 * pop - replay[alias]["e5"]) < 1e-8
        assert abs(sum(terms) + 0.15 * pop + bio - replay[alias]["e0"]) < 1e-8
    block = Table([
        [Paragraph("Uitgevoerd rekenblok", style["kicker"])],
        [Preformatted(CELL, style["mono"])],
        [Paragraph("Werkelijke uitvoer", style["kicker"])],
        [Preformatted(output.getvalue().strip(), style["mono"])],
    ], colWidths=[497])
    block.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F6F5")),
        ("BOX", (0, 0), (-1, -1), .6, RULE), ("LINEABOVE", (0, 2), (-1, 2), .6, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
    ]))
    path = tmp / f"{tag}_cell.pdf"
    SimpleDocTemplate(str(path), pagesize=(535, 245), leftMargin=17,
                      rightMargin=17, topMargin=11, bottomMargin=9).build([block])
    assert len(PdfReader(path).pages) == 1
    prefix = path.with_suffix("")
    subprocess.run(["pdftoppm", "-png", "-r", "200", "-singlefile", str(path), str(prefix)], check=True)
    return Image(str(prefix) + ".png", width=WIDTH, height=WIDTH * 245 / 535)


def document(record, decisions, mass, batch, tmp, style):
    p = lambda text: Paragraph(text, style["body"])
    h = lambda text: Paragraph(text, style["heading"])
    k = lambda text: Paragraph(text, style["kicker"])
    small = lambda text: Paragraph(text, style["small"])
    grid = lambda rows, widths: table(rows, widths, style)
    link = lambda name, url: f'<link href="{url}" color="#155B51"><u>{name}</u></link>'
    case, ref, pool = record["case"], record["reference"], record["candidate_details"]
    tag, alias = case["case"], record["reference_alias"]
    e5 = f"k{case['stages']['e5']['top']['candidate']}"
    alternative = alias if alias and alias != e5 else f"k{case['stages']['mass']['top']['candidate']}"
    replay = record["recomputed_e5_e0"]["candidates"]
    selected = list(dict.fromkeys([e5, alternative]))
    decision = decisions[tag]

    yield k(f"CASMI26 ONDERZOEK  /  {tag}  /  KLASSE {case['class'][-1]}")
    yield Paragraph(TITLES[tag], style["title"])
    yield p(CLASS_RULE[case["class"]])
    yield p(f"De gelabelde structuur heeft formule <b>{ref['formula']}</b>, metrische sleutel "
            f"<b>{ref['metric_key']}</b> en QNP-bronannotatie <b>{kingdom_text(ref)}</b>. "
            "De bronannotatie hoort bij de structuur in de catalogus. De acquisitietabel hieronder legt de meetbron vast.")
    label = alias or "Referentie buiten de pool"
    visual_alias = alternative if alternative != alias and alias == e5 else e5
    mol0 = Chem.MolFromSmiles(ref["smiles"])
    mol1 = Chem.MolFromSmiles(pool[visual_alias]["smiles"])
    drawing = Draw.MolsToGridImage([mol0, mol1], molsPerRow=2, subImgSize=(700, 285),
                                  legends=[label, visual_alias])
    image_data = BytesIO()
    drawing.save(image_data, format="PNG")
    image_data.seek(0)
    yield Image(image_data, width=WIDTH, height=WIDTH * 285 / 1400)
    yield small("Figuur 1. Referentie en relevante vergelijking uit het panel. De weergegeven grafen volgen de gelabelde en de opgeslagen SMILES.")
    yield grid([["Acquisitie", "Meetbron · rij", "Adduct · instrument", "m/z gemeten", "Residu (ppm)"]]
               + [[i, f'{a["library"]} · {a["source_row"]}', f'{a["adduct"]} · {a["instrument"] or "onbekend"}',
                   f(a["precursor_mz"], 6), f(a["signed_ppm"], 3)] for i, a in enumerate(record["acquisitions"], 1)],
               [69, 93, 159, 92, WIDTH-413])
    yield Spacer(1, 8)
    yield p(f"De massa- en bronselectie levert {case['original_panel_candidates']} kandidaten. De E5-voorbereiding "
            f"levert {case['replay_pool_candidates']} kandidaten. Referentiestatus in de E5-pool"
            f" is {'aanwezig als ' + alias if alias else 'afwezig'}.")
    display_rows = []
    if alias is None:
        display_rows.append(["Referentie", str(ref["catalogue_row"]), kingdom_text(ref), ", ".join(ref["graph_tags"]) or "Onbepaald"])
    for name in sorted(pool):
        row = pool[name]
        lookup = (str(row["catalogue_row"]) if row["catalogue_row"] is not None else "Geen QNP-rij")
        display_rows.append([name, f"{lookup} · {source_text(row)}", kingdom_text(row),
                             ", ".join(row["graph_tags"]) or "Geen regelhit"])
    yield grid([["Kandidaat", "Gegevenshit · bron", "Broncategorie", "Molecuulkenmerken"]] + display_rows,
               [87, 136, 97, WIDTH - 320])
    yield Spacer(1, 8)
    yield small(link("R3-bronselectie", R3) + "  ·  " + link("Rijgebonden bron- en structuurgegevens", EXPERIMENT))
    yield PageBreak()

    yield h(f"{tag} · Rangstappen en berekening")
    steps = [["Ordening", "Top-1", "Referentierang", "RR@25", "Top-1 |ppm|", "ppm²"]]
    for key, name in STAGES:
        row = case["stages"][key]
        rank = row["truth_rank"]
        rr = 1 / rank if rank and rank <= 25 else 0.0
        steps.append([name, f"k{row['top']['candidate']}", rank or "Afwezig", f(rr), f(row["top"]["abs_error_ppm"], 4),
                      f(row["top"]["abs_error_ppm"]**2, 6)])
    yield grid(steps, [89, 72, 101, 75, 96, WIDTH - 433])
    yield Spacer(1, 10)
    yield p("De massastap sorteert oplopend op de absolute fout tegenover de neutrale mediaan uit de precursors. "
            "Bij een gelijke fout beslist de oplopende metrische sleutel. E5, E0 en E1U sorteren aflopend op hun "
            "eigen score. RR@25 geeft rang 1–25 de waarde 1/rang. Een afwezige referentie draagt 0 bij.")
    yield grid([["Term", "Gewicht", *selected]]
               + [[expert, f(replay[e5]["experts"][expert]["weight"], 2),
                   *[f(replay[name]["experts"][expert]["contribution"]) for name in selected]]
                  for expert in replay[e5]["experts"]]
               + [["Populariteit", "0,15", *[f(.15 * replay[name]["pop_e1"]) for name in selected]],
                  ["Som E5", "", *[f(replay[name]["e5"]) for name in selected]],
                  ["BIO M1", "", *[f(replay[name]["bio_addition"]) for name in selected]],
                  ["Som E0", "", *[f(replay[name]["e0"]) for name in selected]]],
               [150, 88, *( [(WIDTH-238)/len(selected)]*len(selected) )])
    yield Spacer(1, 10)
    yield sample_card(tag, case, replay, selected, tmp, style)
    yield small("Figuur 2. Lokaal gerenderde Python-uitvoer. De invoer bevat de herberekende bijdragen en de vastgelegde modelvolgordes.")
    yield small(link("E5-reconstructie", GH + f"/blob/{PIN}/experiments/joint_matrix_20261206/prepare_e5_full.py") +
                "  ·  " + link("E1U-score- en evaluatiecode", GH + f"/blob/{PIN}/experiments/joint_matrix_20261206/e_arms.py"))
    yield PageBreak()

    yield h(f"{tag} · Features, hits en beslisregel")
    candidates = [alias or e5, e5 if alias and alias != e5 else alternative]
    candidates = list(dict.fromkeys(candidates))
    observations = [["Feature", *candidates]]
    for name, description in (
        ("dmax", "dmax · hoogste directe score"), ("library", "library · gemiddelde directe score"),
        ("n_hit05", "n_hit05 · aantal acquisities ≥0,50"), ("emax", "emax · entropiekanaal"),
        ("analog", "analog · gewogen vingerafdrukscore"), ("v2_int12w", "v2_int12w · fragmentintensiteit"),
        ("v2_precision", "v2_precision · fragmentprecisie"), ("logp", "logP · berekende lipofiliciteit"),
        ("tpsa", "TPSA · polair oppervlak"),
    ):
        observations.append([description, *[text_value(pool[name0]["raw_features"][name]) for name0 in candidates]])
    observations.append(["fp_mlp · E5-invoer", *[text_value(replay[name]["fp_mlp"]) for name in candidates]])
    yield grid(observations, [285, *([(WIDTH-285)/len(candidates)]*len(candidates))])
    yield Spacer(1, 8)
    witnesses = [(name, witness) for name, item in pool.items() for witness in item["library_witnesses"]]
    if witnesses:
        yield grid([["Kandidaat", "Query", "Bibliotheek · bronrij", "Referentie-adduct · instrument", "Cosinus"]]
                   + [[name, hit["acquisition"], f'{hit["library"]} · {hit["reference_row"]}',
                       f'{hit["adduct"]} · {hit["instrument"]}', f(hit["score_recalculated"], 6)] for name, hit in witnesses],
                   [76, 52, 126, 158, WIDTH-412])
        yield Spacer(1, 8)
    if alias and pool[alias]["exact_reference_masked_for_class"]:
        count = pool[alias]["same_identity_reference_rows_before_class_mask"]
        yield p(f"Gerichte controle van de referentiebibliotheek vond {count} referentierijen na bronselectie "
                "en vóór het klassefilter. In deze klasse wordt dezelfde metrische identiteit gemaskeerd.")
    yield p("Per acquisitie zoekt de directe route in dezelfde polariteit. De analoge route gebruikt de acht "
            "beste verschillende bibliotheekidentiteiten, gewogen met hun spectraalscore tot de derde macht. "
            "Het model voegt kenmerken uit massa, fingerprint, fragmentcuts, neutral losses, structuurbeschrijvers "
            "en groepsmarges samen. De volledige expertkolommen en gemeten invoerwaarden staan in het rekenbewijs.")
    yield p("E0 gebruikt de gewogen taxonomiemix van E5-top-15 voor een BIO-term op kandidaten in de top-150. "
            "E1U voegt UltraMS-score, groeps-z, rang, scoreafstand en beschikbaarheid toe aan de E5-features. "
            "De E1U-ordening is uit de historische casusbon overgenomen. De individuele UltraMS-waarden ontbreken in die kopie.")
    if tag == "C3-06":
        row = next((rec for rec in mass["cases"] if rec["case"] == tag), None)
        if row:
            a, b = row["base_interval_da"], row["integer_interval_da"]
            yield p(f"De drie QQ-acquisities geven 231,000 m/z. De basiszoekruimte is {f(a[0], 5)} tot {f(a[1], 5)} Da. "
                    f"De afzonderlijke afrondingshypothese geeft {f(b[0], 5)} tot {f(b[1], 5)} Da. "
                    f"De QNP-telling gaat van {row['catalogue_candidates_base']} naar {row['catalogue_candidates_integer_window']} treffer(s). "
                    "De referentiemassa ligt in het bredere venster. Dit is een zoekvenstertest vóór klassenfilter en rangschikking.")
    if tag == "C3-12":
        outlier = max(record["acquisitions"], key=lambda a: abs(a["signed_ppm"]))
        yield p(f"De iontrap-acquisitie koppelt {outlier['adduct']} aan {f(outlier['precursor_mz'], 4)} m/z. "
                f"De referentiestructuur voorspelt {f(outlier['theoretical_mz'], 4)} m/z voor dat adduct. "
                "De afwijking maakt deze acquisitie een afzonderlijke controlepost. "
                "De neutrale mediaan beperkt de invloed van de uitschieter op de massaselectie.")
    yield p(APPLICATION[tag])
    r = decision["after_truth_rank"]
    yield p(f"De batchlaag scoort in deze zoekgroep {decision['scored_candidates']} kandidaten opnieuw en kiest "
            f"<b>{decision['new_top']}</b>. De referentie komt op {'rang ' + str(r) if r else 'geen positie in de pool'}. "
            f"Dezelfde beslisregel is uitgevoerd over {batch['groups']:,} zoekgroepen.".replace(",", "."))
    yield small(link("Exacte invoerwaarden, hits en berekeningen", EXPERIMENT) + "  ·  " + link("Spectrale en structurele selecties", HARNESS))


def main():
    style = styles()
    evidence = json.loads((HERE / "series_evidence.json").read_text())
    decisions = json.loads((HERE / "series_batch_cases.json").read_text())
    mass = json.loads((HERE / "mass_context_receipt.json").read_text())
    batch = json.loads((HERE / "batch_receipt.json").read_text())
    output = REPO / "output" / "pdf"
    with tempfile.TemporaryDirectory() as working:
        for record in evidence["cases"]:
            tag = record["case"]["case"]
            if tag not in TITLES:
                continue
            path = output / f"casmi26_{tag.lower()}_rangdiagnose_nl.pdf"
            doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=44, rightMargin=44,
                                    topMargin=42, bottomMargin=57, title=f"CASMI26 {tag} rangdiagnose")
            footer = footer_for(tag)
            doc.build(list(document(record, decisions, mass, batch, Path(working), style)),
                      onFirstPage=footer, onLaterPages=footer)
            reader = PdfReader(path)
            assert len(reader.pages) == 3, (tag, len(reader.pages))
            assert len(reader.pages[0].images) == 1 and len(reader.pages[1].images) == 1
            assert sum(len(page.get("/Annots", [])) for page in reader.pages) >= 5
            print(path)


if __name__ == "__main__":
    main()
