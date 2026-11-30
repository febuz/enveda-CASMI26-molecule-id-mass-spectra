"""Update measured tables in chapter 124 from one completed ablation."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
folder = root / "reports/v30_isomeren"
results = folder / "v30_results.json"
if not results.exists():
    results = folder / "v30_summary.json"
r = json.loads(results.read_text())
sets = r["sets"]
chapter = next((root / "docs/monografie_20261119/hoofdstukken").glob("124_*.md"))


def f(x):
    return f"{x:.4f}".replace(".", ",")


def pct(a, b):
    return ("%.1f" % (100 * a / b)).replace(".", ",") + "%" if b else "n.v.t."


lines = [
    "## Foutverdeling en bovengrens",
    "",
    f"De proef gebruikt {r['refs']} trainingsreferenties, {r['singles']} afzonderlijke spectrale kenmerken en {r['pairs']} terugkerende paren. Op FRESHDEV omvat de evaluatie {sets['FRESHDEV']['ids']} molecuulidentiteiten. Op R3EVAL zijn het er {sets['R3EVAL']['ids']}. De kolom ‘zelfde formule’ geeft de teller en de noemer onder foutieve rang-éénkeuzes met twee berekenbare formules. De laatste kolom telt de fouten waarin de juiste kandidaat binnen de verwisselbare posities ligt.",
    "",
    "| Set en klasse | Queries | Afwezig uit pool | Rang >25 in pool | Zelfde formule bij fout | Bereikbaar |",
    "|---|---:|---:|---:|---:|---:|",
]
for name, info in sets.items():
    for c, v in info["classes"].items():
        lines.append(
            f"| {name} {c.removeprefix('class')} | {v['groups']} | {v['absent']} | {v['below25']} | {v['same']}/{v['known']} ({pct(v['same'],v['known'])}) | {v['reachable']} |"
        )
lines += [
    "",
    "Voor BLIND geldt de voorselectie van L350-F als pool. Het panel heeft een andere basisrangschikker dan FRESHDEV en R3EVAL. Een identiteit kan in meerdere gesimuleerde klassen voorkomen. De tabel telt de resulterende query-klassecombinaties.",
    "",
    "| Set en klasse | Ideaal bij verwisselbare posities | Ideaal bij onderscheidend A-signaal | Ideaal bij onderscheidend B-signaal | Referentie gevonden | Plaats onderscheidt |",
    "|---|---:|---:|---:|---:|---:|",
]
for name, info in sets.items():
    for c, v in info["classes"].items():
        lines.append(
            f"| {name} {c.removeprefix('class')} | {f(v['ceiling'])} | {f(v['ceiling_a_active'])} | {f(v['ceiling_b_active'])} | {v['reference']} | {v['site']} |"
        )
lines += [
    "",
    "De bovengrenzen zijn de gemiddelde maximaal herstelbare MRR-punten per klasse bij perfecte keuze voor de bereikbare fouten. Ze veronderstellen dat elke bestaande juiste winnaar behouden blijft.",
    "",
    "## Gepaard resultaat",
    "",
    "| Set | Variant | MRR@25 | Fractie top 1¹ | Verschil | 90%-interval verschil |",
    "|---|---|---:|---:|---:|---|",
]
names = {
    "base": "Basis",
    "single": "Losse pieken",
    "shuffle": "Verwisselde koppeling",
    "analog": "Analoog",
    "AB": "A+B",
}
for name, info in sets.items():
    for arm, v in info["arms"].items():
        lines.append(
            f"| {name} | {names.get(arm,arm)} | {f(v['mrr'])} | {f(v['top1'])} | {f(v['d'])} | {f(v['interval'][0])} tot {f(v['interval'][1])} |"
        )
lines += [
    "",
    "¹ De eerste twee sets gebruiken wedstrijdgewichten voor zowel top 1 als MRR. Het maximum op FRESHDEV is daarom 0,75. BLIND rapporteert ongewogen waarden. Kandidaatdekking blijft voor alle varianten gelijk door het vaste panel.",
    "",
    "| Set en klasse | A vooruit / achteruit | B vooruit / achteruit | A+B vooruit / achteruit |",
    "|---|---:|---:|---:|",
]
for name, info in sets.items():
    for c, v in info["classes"].items():
        lines.append(
            "| "
            + name
            + " "
            + c.removeprefix("class")
            + " | "
            + " | ".join(
                f"{v['arms'][a]['wins']} / {v['arms'][a]['losses']}"
                for a in ("A", "B", "AB")
            )
            + " |"
        )
lines += [
    "",
    "De gemeten extra berekening voor alle onderzoeksarmen samen bedroeg "
    + ", ".join(
        n + " " + f(d["seconds_group"]) + " s per query-klassecombinatie"
        for n, d in sets.items()
    )
    + ". Dit meet de binnenste evaluatielus inclusief structuurkenmerken en gedeelde caches. De volledige verborgen wedstrijdlooptijd vereist een aparte meting.",
    "",
    "## Twee spectrale voorbeelden",
    "",
]
for kind, label in [
    ("win", "Gewonnen rangposities"),
    ("loss", "Verloren rangposities"),
]:
    case = sets["R3EVAL"]["cases"].get("A_" + kind)
    if case:
        e = case["A_example"]
        from ast import literal_eval

        def term_name(term):
            return " + ".join(
                ("piek " if kind == "p" else "verlies ") + str(mass)
                for kind, mass in literal_eval(term)
            )

        terms = ", ".join(term_name(t) for val, t in e["terms"] if val)
        lines += [
            f"**{label}.** Bij {case['key']} ({case['cls']}) verschoof de juiste structuur van rang {case['base']} naar {case['A']}. De precursor bedroeg {e['precursor']:.4f} m/z. De paren met het grootste verschil in bijdrage tussen de twee afgebeelde structuren waren {terms or 'niet onderscheidbaar op de geregistreerde paren'}. Massa’s in de paren zijn afgerond op hele daltons.",
            "",
            f"![{label} bij {case['key']}. Het spectrum is geschaald op de sterkste piek.](figuren/v30_{kind}.png)",
            "",
        ]
lines += ["## Besluit voor het model", ""]
chosen = r["selected"]
lines += [
    "FRESHDEV selecteerde "
    + chosen
    + ". De ondergrens op R3EVAL is "
    + f(sets["R3EVAL"]["arms"][chosen]["interval"][0])
    + "."
    if chosen
    else "Geen van de drie kandidaatvarianten behaalde op FRESHDEV een positieve gewogen verbetering. De vooraf bepaalde selectieregel stopt hier. De R3EVAL-waarden dienen dan als beschrijvende controle.",
    "",
]
lines += [
    "De gemeten bevestiging geeft aanleiding tot een volledige looptijdproef."
    if r["confirmed"]
    else "De proef geeft geen grond voor promotie van V30 naar een wedstrijdinzending.",
    "",
]
with (folder / "kaggle_snapshot.csv").open() as stream:
    official = list(csv.DictReader(stream))


def item(prefix):
    return next(v for v in official if v["description"].startswith(prefix))


b = item("V26e-")
v = item("V29-")
lines += [
    f"De officiële V26e-referentie {b['ref']} scoorde {b['publicScore']}. Een relatieve winst van 2% vergt ten minste {float(b['publicScore'])*1.02:.5f}. Bij de bijgevoegde Kaggle-uitlezing stond V29 (referentie {v['ref']}) op {v['status'].split('.')[-1]}"
    + (
        f" met publieke score {v['publicScore']}."
        if v["publicScore"]
        else " zonder gepubliceerde score."
    )
    + " Voor V30 is geen officiële score beschikbaar.",
    "",
]
lines.extend(
    [
        "## Aanvullende strategie voor klasse 3",
        "",
        "Op R3EVAL deelt de verkeerde winnaar in 735 van 902 foutieve rang-éénkeuzes de formule met de juiste structuur (81,5%). De verhoudingen lopen van 62,6% in klasse 1 tot 85,5% in klasse 3. Dat maakt isomeren een reëel probleem. De 270 geleerde fragmentparen leveren echter onvoldoende bewijs voor een brede herschikking. In klasse 2 gaan bij A 23 rangposities vooruit en 71 achteruit, geteld per query. Ook op de 1.340 timsTOF-identiteiten daalt A. De lokale plaatsinformatie in B verandert de geaggregeerde MRR ten opzichte van de analoogcontrole op geen van de drie sets.",
        "",
        "De klassegewogen bovengrens voor B op R3EVAL is circa 0,0029 punt, zelfs als alle bereikbare fouten met onderscheidend B-signaal perfect worden hersteld en elke juiste winnaar behouden blijft. Een verbetering van 2% op de officiële referentie 0,381 komt overeen met 0,00762 punt. Het verschil in meetomgeving verhindert een directe voorspelling, maar de geringe dekking verklaart waarom verdere afstelling van deze smalle B-variant weinig prioriteit krijgt.",
        "",
        "De eerste vervolgproef richt zich op kandidaatdekking. Bij klasse 3 ontbreekt de juiste structuur in 108 van 600 panelen. Traceer voor deze identiteiten achtereenvolgens de aanwezigheid in de structuurindex, het massavenster, de top-300-toelating en de uiteindelijke pool. Meet per stap hoeveel unieke waarheden uitvallen. Vergelijk op ontwikkeldata de huidige toelating met een tweede, even groot panel dat ook kandidaten toelaat via zeldzame, diagnostische fragmenten. Rapporteer per extra teruggevonden waarheid hoeveel bestaande waarheden verdwijnen en wat de verwijderde kandidaten oorspronkelijk scoorden.",
        "",
        "Een tweede proef kan de 90 klasse-3-queries onderzoeken waarin de waarheid al aanwezig is maar onder rang 25 eindigt. Leer op andere trainingsidentiteiten welke voorspelde fragmentionen twee concrete kandidaatstructuren onderscheiden. Laat een rangwisseling alleen toe als een gemeten piek zo’n verschil ondersteunt. Bevries die regel en toets hem op nieuwe identiteiten met dezelfde decoys en kandidatenbudgetten. R3EVAL is na deze analyse geschikt als regressiecontrole. Voor een nieuwe bevestigingsclaim is een nog ongezien panel nodig.",
        "",
    ]
)
base = chapter.read_text().split("## Foutverdeling en bovengrens")[0].rstrip()
chapter.write_text(base + "\n\n" + "\n".join(lines))
