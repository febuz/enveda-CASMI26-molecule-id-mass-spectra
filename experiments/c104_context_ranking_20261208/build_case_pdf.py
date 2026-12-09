"""Build the Dutch C1-04 worked paper and render its executed calculation cell."""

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
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle,
)


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = REPO / "output" / "pdf" / "casmi26_c1-04_rangdiagnose_nl.pdf"
GH = "https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra"
PIN = "eaa969ebe3b98d7a23873b34f079a45b26e29ff0"
LAB = "https://colab.research.google.com/drive/1auMa9bxJ3_LmfA0cznrBnh_-_PW286Zw#scrollTo=72ae4878"
INK, TEAL, MUTED = map(colors.HexColor, ("#162E3E", "#155B51", "#425D6B"))
PALE, RULE = map(colors.HexColor, ("#ECF4F1", "#CBDBDA"))
FRONT = Path("/System/Library/Fonts/Supplemental")
WIDTH = A4[0] - 88

CELL = """from math import sqrt
from struct import pack, unpack

neutraal = [p - d + z * e for p, d, z, e in ionen]
m_lijst = sum(neutraal) / len(neutraal)
ref_rmse = sqrt(sum(r * r for r in residuen) / len(residuen))
print("Neutrale zoekmassa", f"{m_lijst:.9f} Da")
print("RMSE referentie", f"{ref_rmse:.6f} ppm")
for k, exact in massa.items():
    opgeslagen = unpack("f", pack("f", exact))[0]
    ppm = 1e6 * abs(opgeslagen - m_lijst) / m_lijst
    print(k, f"{ppm:.9f} ppm", f"{ppm**2:.9f} ppm²")
for k, (gewogen, pop, bio) in model.items():
    e5 = sum(gewogen) + 0.15 * pop
    print(k, f"E5 {e5:.9f}", f"E0 {e5 + bio:.9f}")
for naam, rang, ppm in rangen:
    rr = 1 / rang if rang <= 25 else 0
    print(naam, f"rang {rang}", f"RR {rr:.6f}", f"ppm² {ppm**2:.6f}")
print("E1U score rang 2", f"{e1u_top - e1u_marge:.9f}")"""


def styles():
    pdfmetrics.registerFont(TTFont("Body", str(FRONT / "Arial Unicode.ttf")))
    pdfmetrics.registerFont(TTFont("Head", str(FRONT / "Arial Bold.ttf")))
    base = ParagraphStyle("base", fontName="Body", fontSize=10.4, leading=14.6, textColor=INK, spaceAfter=8)
    return {
        "body": base,
        "title": ParagraphStyle("title", parent=base, fontName="Head", fontSize=27, leading=31, spaceAfter=14),
        "heading": ParagraphStyle("heading", parent=base, fontName="Head", fontSize=17, leading=21, spaceAfter=10),
        "kicker": ParagraphStyle("kicker", parent=base, fontName="Head", textColor=TEAL, fontSize=9.6, leading=13, spaceAfter=9),
        "small": ParagraphStyle("small", parent=base, textColor=MUTED, fontSize=8.5, leading=12, spaceAfter=7),
        "table": ParagraphStyle("table", parent=base, fontSize=9, leading=11.8, spaceAfter=0),
        "mono": ParagraphStyle("mono", parent=base, fontName="Courier", fontSize=8.2, leading=11.6, spaceAfter=6),
    }


def f(x, places=6):
    return f"{x:.{places}f}".replace(".", ",")


def footer(canvas, doc):
    w, h = A4
    canvas.setStrokeColor(RULE)
    canvas.line(44, 44, w - 44, 44)
    canvas.setFont("Body", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(44, 29, "CASMI 2026  /  C1-04  /  R3DEV")
    canvas.drawRightString(w - 44, 29, str(doc.page))


def table(rows, widths, style):
    cells = [[Paragraph(escape(str(v)), style["table"]) for v in row] for row in rows]
    grid = Table(cells, colWidths=widths, hAlign="LEFT", repeatRows=1)
    grid.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F9F9")]),
        ("LINEABOVE", (0, 0), (-1, 0), .8, TEAL),
        ("LINEBELOW", (0, 0), (-1, 0), .5, RULE),
        ("LINEBELOW", (0, -1), (-1, -1), .5, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return grid


def cell_capture(trace, rerun, dest, style):
    acq = trace["reference_acquisitions"]
    stage = trace["case"]["stages"]
    ns = {
        "ionen": [(a["precursor_mz"], a["adduct_atomic_delta"], a["charge"], a["electron_mass"]) for a in acq],
        "residuen": [a["signed_ppm"] for a in acq],
        "massa": {k: a["neutral_exact_mass"] for k, a in trace["candidate_details"].items()},
        "model": {k: ([z["contribution"] for z in a["experts"].values()], a["pop_e1"], a["bio_addition"])
                  for k, a in rerun["candidates"].items()},
        "rangen": [(name, d["truth_rank"], d["top"]["abs_error_ppm"]) for name, d in stage.items()],
        "e1u_top": stage["e1u"]["top"]["score"], "e1u_marge": stage["e1u"]["margin"],
    }
    output = StringIO()
    with redirect_stdout(output):
        exec(compile(CELL, "<C1-04 rekencel>", "exec"), ns)
    assert abs(ns["ref_rmse"] - trace["mass_rmse_ppm"]) < 1e-12
    assert min(abs(ns["m_lijst"] - 1088.503527876), 1.0) < 1e-9
    for alias, (parts, pop, bio) in ns["model"].items():
        target = rerun["candidates"][alias]
        assert abs(sum(parts) + .15 * pop - target["e5"]) < 1e-9
        assert abs(sum(parts) + .15 * pop + bio - target["e0"]) < 1e-9
    code_lines = CELL.splitlines()
    result = output.getvalue().strip()
    doc = SimpleDocTemplate(str(dest / "cell.pdf"), pagesize=(535, 515), leftMargin=17,
                            rightMargin=17, topMargin=13, bottomMargin=12)
    panel = Table([[Paragraph("Uitgevoerd rekenblok", style["kicker"])],
                   [Preformatted("\n".join(f"{n:02d}  {line}" for n, line in enumerate(code_lines, 1)), style["mono"])],
                   [Paragraph("Werkelijke uitvoer", style["kicker"])],
                   [Preformatted(result, style["mono"])]], colWidths=[497])
    panel.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F6F5")),
        ("BOX", (0, 0), (-1, -1), 0.7, RULE), ("LINEABOVE", (0, 2), (-1, 2), 0.7, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 11), ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]))
    doc.build([panel])
    assert len(PdfReader(dest / "cell.pdf").pages) == 1
    subprocess.run(["pdftoppm", "-png", "-r", "210", "-singlefile", str(dest / "cell.pdf"),
                    str(dest / "executed_cell")], check=True)
    return dest / "executed_cell.png"


def document(trace, replay, shot, style):
    p = lambda text: Paragraph(text, style["body"])
    h = lambda text: Paragraph(text, style["heading"])
    k = lambda text: Paragraph(text, style["kicker"])
    small = lambda text: Paragraph(text, style["small"])
    link = lambda name, url: f'<link href="{url}" color="#155B51"><u>{name}</u></link>'
    code = lambda text: Preformatted(text, style["mono"])

    cand = trace["candidate_details"]
    acq = trace["reference_acquisitions"]
    case = trace["case"]
    stage = case["stages"]
    molecules = [Chem.MolFromSmiles(cand[alias]["smiles_catalogue"]) for alias in ("k350", "k500")]
    grid = Draw.MolsToGridImage(molecules, molsPerRow=2, subImgSize=(710, 380), legends=["k350", "k500"])
    data = BytesIO()
    grid.save(data, format="PNG")
    data.seek(0)
    structure = Image(data, width=WIDTH, height=WIDTH * 380 / 1420)

    yield k("CASMI26 ONDERZOEK  /  BESTAANDE DEV-CASUS")
    yield Paragraph("Waarom k350 tweede werd", style["title"])
    yield p("C1-04 bevat 522 kandidaatstructuren. De gelabelde verbinding k350 is aanwezig vóór en na E5. "
            "De drie modelrangschikkingen plaatsen k500 bovenaan. De vraag is welk bewijs het verschil verklaart.")
    yield structure
    yield small("Figuur 1. RDKit-weergaven van de oorspronkelijke kandidaatgrafen. De verschillende posities van onder meer "
                "de carboxyl- en hydroxylgroepen en de glycosidische koppelingen geven twee verschillende connectiviteiten.")
    yield table([
        ["Kenmerk", "k350 · referentie", "k500 · modelwinnaar"],
        ["Molecuulformule", cand["k350"]["formula"], cand["k500"]["formula"]],
        ["Exacte neutrale massa (Da)", f(cand["k350"]["neutral_exact_mass"], 9), f(cand["k500"]["neutral_exact_mass"], 9)],
        ["Canonieke metrische InChIKey14", cand["k350"]["metric_key"], cand["k500"]["metric_key"]],
        ["Herkomst in dit panel", "Catalogus en COCONUT", "Expansie · T2-tag both"],
    ], [168, 169, WIDTH - 337], style)
    yield Spacer(1, 9)
    yield p("De k-nummers zijn posities in de alfabetisch gesorteerde metrische sleutels van deze kandidaatset. "
            "k350 en k500 zijn constitutionele isomeren. De twee acquisities dragen dezelfde referentie-SMILES zonder "
            "gespecificeerde stereocentra. De identificatie in deze casus toetst daarom de opgeslagen connectiviteit.")
    yield k("Volledige catalogus-SMILES zoals opgeslagen")
    for alias in ("k350", "k500"):
        yield code(alias + "\n" + "\n".join(textwrap.wrap(cand[alias]["smiles_catalogue"], 88)))
    yield small(link("Oorspronkelijke Colab-casus", LAB) + "  ·  " +
                link("Officiële CASMI-evaluatie", "https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation"))
    yield PageBreak()

    yield h("1. Van ionmassa naar massarang")
    yield p("De referentiemassa is 1088,503953440 Da. De natriumadductmeting en het gedeprotoneerde ion hebben elk "
            "een eigen gemeten precursor-m/z, elektroncorrectie en residu.")
    yield table([["Adduct en instrument", "CE (eV) · pieken", "Gemeten m/z", "Theoretisch m/z", "Residu (ppm)"]]
                + [[f'{a["adduct"]} · {a["instrument"]}', f'{f(a["collision_energy_ev"][0], 1)} · {a["num_peaks"]}',
                    f(a["precursor_mz"], 7), f(a["theoretical_mz"], 9), f(a["signed_ppm"], 9)] for a in acq],
                [130, 77, 95, 106, WIDTH - 408], style)
    yield Spacer(1, 10)
    yield code("Na-ion  (1088.503953440 + 22.989769280 - 0.000548580) / 1\n"
               "        = 1111.493174140\n"
               "H-ion   (1088.503953440 -  1.007825032 + 0.000548580) / 1\n"
               "        = 1087.496676988")
    yield p("Het getekende residu is 10⁶ × (gemeten / theoretisch − 1). De referentie-RMSE gebruikt beide "
            f"residuen en is √[((−0,786455654)² + 0,021160608²) / 2] = {f(trace['mass_rmse_ppm'])} ppm.")
    yield p("Voor de kandidatensortering keert de code de adductcorrectie om. De neutrale oplossingen zijn "
            "1088,503079300 en 1088,503976452 Da. Hun mediaan is 1088,503527876 Da. "
            "De kandidaatdescriptor is als float32 opgeslagen. De sorteerwaarde is "
            "10⁶ × |opgeslagen kandidaatmassa − neutrale mediaan| / neutrale mediaan.")
    yield table([
        ["Kandidaat", "Opgeslagen massa (Da)", "|ppm| in panel", "|ppm|²"],
        ["k346", "1088,503417969", f(stage["mass"]["top"]["abs_error_ppm"], 9),
         f(stage["mass"]["top"]["abs_error_ppm"]**2, 9)],
        ["k350", "1088,503906250", f(stage["mass"]["truth"]["abs_error_ppm"], 9),
         f(stage["mass"]["truth"]["abs_error_ppm"]**2, 9)],
        ["k500", "1088,503906250", f(stage["e5"]["top"]["abs_error_ppm"], 9),
         f(stage["e5"]["top"]["abs_error_ppm"]**2, 9)],
    ], [105, 163, 120, WIDTH - 388], style)
    yield Spacer(1, 10)
    mass_rank = trace["mass_rank_breakdown"]
    yield p("k346 heeft de kleinste residuwaarde in het volledige panel en een andere formule, C65H72N2O13. "
            f"Voor k350 hebben {mass_rank['strictly_lower_ppm']} kandidaten een kleinere |ppm|. "
            f"Bij gelijke waarden gaan {mass_rank['equal_ppm_sorted_earlier']} sleutels alfabetisch voor. "
            f"De rang is 1 + {mass_rank['strictly_lower_ppm']} + {mass_rank['equal_ppm_sorted_earlier']} = {mass_rank['rank']}. "
            "De tabel kwadrateert eerst de ongeronde top-1-afwijking en rondt daarna af. Dat levert 0,010 en 0,121 ppm².")
    yield small(link("Vastgelegde precisie- en adductfuncties", GH + f"/blob/{PIN}/experiments/campaign_20261117/numeric_contract.py"))
    yield PageBreak()

    yield h("2. E5 en de BIO-correctie")
    yield p("Vijf experts voorspellen een score per kandidaat. Per expert worden drie seedvoorspellingen gemiddeld. "
            "Voor dezelfde kandidaten wordt dat gemiddelde gestandaardiseerd tot z = (s − groepsgemiddelde) / "
            "(groepsstandaardafwijking + 10⁻⁹). Het resultaat hier is op node2 voor beide kandidaten opnieuw berekend.")
    k350, k500 = replay["candidates"]["k350"], replay["candidates"]["k500"]
    rows = [["Term", "Gewicht", "k350 z / invoer", "k350 bijdrage", "k500 z / invoer", "k500 bijdrage"]]
    for name in k350["experts"]:
        a, b = k350["experts"][name], k500["experts"][name]
        rows.append([name, f(a["weight"], 2), f(a["z"]), f(a["contribution"]), f(b["z"]), f(b["contribution"])])
    rows.extend([
        ["pop_e1", "0,15", f(k350["pop_e1"]), f(.15*k350["pop_e1"]), f(k500["pop_e1"]), f(.15*k500["pop_e1"])],
        ["Som E5", "", "", f(k350["e5"]), "", f(k500["e5"])],
    ])
    yield table(rows, [63, 53, 93, 96, 93, WIDTH - 398], style)
    yield Spacer(1, 10)
    yield p("k500 heeft in deze casus een hogere z-score bij alle vijf experts. k350 krijgt meer uit de "
            "populariteitscomponent. De som laat k500 0,447365 scorepunten voor op k350. "
            "De experts gebruiken meerdere features tegelijk. Een afzonderlijke FPNet- of fragmentwaarde is "
            "daarom onvoldoende om het verschil aan één feature toe te schrijven.")
    yield table([
        ["Gebruikte herkenningsfeature", "k350", "k500"],
        ["dmax · hoogste directe library-overeenkomst", f(stage["e5"]["truth"]["dmax"]), f(stage["e5"]["top"]["dmax"])],
        ["Aantal directe hits boven 0,50", "1", "0"],
        ["emax · entropiekanaal", "0,000000", "0,000000"],
        ["fp_mlp · input van de E5-reconstructie", f(stage["e5"]["truth"]["fp_mlp"]), f(stage["e5"]["top"]["fp_mlp"])],
        ["v2_int12w · gewogen fragmentintensiteit", f(stage["e5"]["truth"]["v2_int12w"]), f(stage["e5"]["top"]["v2_int12w"])],
    ], [267, 120, WIDTH - 387], style)
    yield Spacer(1, 10)
    yield p("E0 gebruikt de top-15 van E5 om een taxonomieprofiel te vormen met gewichten 1/log₂(rang + 1). "
            "Het past op de top-150 een term 0,28 × r₁ × c₁ toe. Voor k350 levert de opgeslagen maskerwaarde 49 "
            "een verzadigde r₁ van 1 en c₁ van 0,75. Toevoeging = 0,28 × 1 × 0,75 = 0,210000. "
            "Voor k500 is het masker nul en de toevoeging nul. "
            "De E0-voorsprong van k500 wordt 0,237365.")
    yield small(link("E5-broncode", GH + f"/blob/{PIN}/experiments/joint_matrix_20261206/prepare_e5_full.py") + "  ·  " +
                link("BIO M1-formule", GH + f"/blob/{PIN}/archive/2026-12-05/experiments/v24_holdout_proof/score_v24_holdout.py"))
    yield PageBreak()

    yield h("3. E1U en de vier tabelregels")
    yield p("E1U is een LightGBM-LambdaRank-model op de E5-featurematrix met een extra UltraMS-blok. "
            "Dat blok bevat de kandidaat-score, de score gestandaardiseerd binnen de zoekgroep, de rang, "
            "de achterstand op de hoogste UltraMS-score en een aanwezigheidsindicator. De uitvoer krijgt "
            "een eigen scoreschaal.")
    yield table([
        ["Positie", "Kandidaat", "E1U-score", "Berekening of waarneming"],
        [1, "k500", f(stage["e1u"]["top"]["score"], 9), "Opgeslagen hoogste score"],
        [2, "Tussenkandidaat", f(stage["e1u"]["top"]["score"] - stage["e1u"]["margin"], 9),
         "Hoogste score − vastgelegde marge 0,800114284"],
        [3, "k350", f(stage["e1u"]["truth"]["score"], 9), "Opgeslagen referentiescore"],
    ], [60, 106, 115, WIDTH - 281], style)
    yield Spacer(1, 10)
    yield p("De E1U-berekening hierboven volgt uit de oorspronkelijke casusbon. De boomtermen en de identiteit "
            "op rang 2 konden niet worden herlezen doordat de opslaglocatie van de historische E1U-output "
            "een I/O-fout geeft. De scores van k350 en k500 en de marge staan in de eerder vastgelegde bon.")
    rank_rows = [["Ordening", "Top-1", "Juist?", "Rang waarheid", "RR@25", "Top-1 |ppm|", "ppm²"]]
    for name, stage_id in (("Massa", "mass"), ("E5", "e5"), ("E0 met BIO", "e0"), ("E1U", "e1u")):
        row = stage[stage_id]
        rr = 1/row["truth_rank"] if row["truth_rank"] <= 25 else 0
        rank_rows.append([name, f'k{row["top"]["candidate"]}', "nee", row["truth_rank"], f(rr, 4),
                          f(row["top"]["abs_error_ppm"], 3), f(row["top"]["abs_error_ppm"]**2, 3)])
    yield table(rank_rows, [81, 53, 55, 85, 68, 87, WIDTH - 429], style)
    yield Spacer(1, 10)
    yield p("Rang = 1 + het aantal kandidaten vóór de referentie. Voor rang 1–25 is RR = 1/rang. "
            "Bij rang 35 is RR nul door de afkap op 25. De drie modelscores geven 1/2 = 0,5000, "
            "1/2 = 0,5000 en 1/3 = 0,3333. De E1U-verandering ten opzichte van E0 is 1/3 − 1/2 = −1/6.")
    yield p("De k500-regels delen dezelfde ppm² omdat ze dezelfde bovenste kandidaat kiezen. "
            "De referentie-RMSE op pagina 2 is gebaseerd op twee acquisities. Een top-1-ppm² in deze tabel is "
            "één bijdrage aan een RMSE over kandidaten uit meerdere casussen.")
    yield small(link("E1U-ordening en modelinputs", GH + f"/blob/{PIN}/experiments/joint_matrix_20261206/e_arms.py") +
                "  ·  " + link("Oorspronkelijk casusbewijs", GH + f"/blob/{PIN}/docs/paper_review_20261208/case_evidence.json"))
    yield PageBreak()

    yield h("4. Vastlegging van de berekening")
    yield p("De afbeelding toont de lokaal uitgevoerde Python-cel met de meetwaarden, de opnieuw berekende "
            "E5-bijdragen en de opgeslagen rangen als invoer. De rekenuitvoer behoudt extra decimalen.")
    yield Image(str(shot), width=WIDTH, height=WIDTH * 515 / 535)
    yield small("Figuur 2. Gerenderde uitvoer van de rekencel. In het massakanaal kan de laatste decimaal "
                "verschillen door de float32-weergave in het opgeslagen panel.")
    yield p("Voor een nieuwe rangschikker is het onderscheidend bewijs in deze casus de directe "
            "bibliotheekmatch voor k350 naast de sterkere berekende fragment- en fingerprintkenmerken voor k500. "
            "De natrium- en negatieve acquisities leveren elk een eigen aanwijzing en kunnen met aparte features worden getoetst.")
    yield small(link("Reviewnotebook en casus", LAB) + "  ·  " +
                link("Reproduceerbare dossierbestanden", GH + "/tree/main/experiments/c104_context_ranking_20261208"))


def main():
    styleset = styles()
    trace = json.loads((HERE / "case_trace_result.json").read_text())
    replay = json.loads((HERE / "e5_replayed.json").read_text())
    assert trace["recovered_baseline_agrees_on_top2"]
    OUT.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as working:
        shot = cell_capture(trace, replay, Path(working), styleset)
        doc = SimpleDocTemplate(str(OUT), pagesize=A4, rightMargin=44, leftMargin=44,
                                topMargin=43, bottomMargin=56, title="CASMI26 C1-04 · rangdiagnose")
        doc.build(list(document(trace, replay, shot, styleset)), onFirstPage=footer, onLaterPages=footer)
    reader = PdfReader(OUT)
    assert len(reader.pages) == 5, len(reader.pages)
    assert sum(len(page.get("/Annots", [])) for page in reader.pages) >= 7
    assert len(reader.pages[-1].images) == 1
    print(OUT)


if __name__ == "__main__":
    main()
