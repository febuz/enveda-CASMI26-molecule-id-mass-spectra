"""Render a Dutch presentation only from completed production + readback reports."""
import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def presentation_build(args):
    root = Path(args.reports)
    report = json.loads((root / 'production_report.json').read_text())
    node = json.loads((root / 'validation_report_node2.json').read_text())
    kaggle = json.loads((root / 'dataset_readback_kaggle.json').read_text())
    if not node['passed'] or not kaggle['passed'] or node['manifest_sha256'] != kaggle['manifest_sha256']:
        raise ValueError('Production/readback gates have not passed for the same release')
    if report['unique_structures'] != node['table_counts']['chemical_structure'] or report['unique_structures'] < 1100000:
        raise ValueError('Production count mismatch')
    n = lambda v: f'{v:,}'.replace(',', '.')
    recovery = report['published_structure_recovery_records']
    complete = recovery.get('restored_from_same_cid', 0)
    partial = recovery.get('partially_restored', 0)
    relative = recovery.get('restored_relative', 0)
    states = report['unique_structure_stereo_status']
    unknown = states.get('partial', 0) + states.get('unspecified', 0) + states.get('unknown', 0)
    rejected = report['all_recovery_records'].get('source_mismatch', 0)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    navy, blue, pale = colors.HexColor('#122C44'), colors.HexColor('#136B77'), colors.HexColor('#EFF5F7')
    styles = {
        'eyebrow': ParagraphStyle('eyebrow', fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=blue, spaceAfter=8),
        'title': ParagraphStyle('title', fontName='Helvetica-Bold', fontSize=22, leading=25, textColor=navy, spaceAfter=6),
        'sub': ParagraphStyle('sub', fontName='Helvetica', fontSize=9.5, leading=12, textColor=colors.HexColor('#506173'), spaceAfter=11),
        'body': ParagraphStyle('body', fontName='Helvetica', fontSize=9.2, leading=12, textColor=navy, spaceAfter=6),
        'head': ParagraphStyle('head', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=blue, spaceBefore=5, spaceAfter=3),
        'small': ParagraphStyle('small', fontName='Helvetica', fontSize=8, leading=10, textColor=navy, spaceAfter=2),
        'hash': ParagraphStyle('hash', fontName='Courier', fontSize=7, leading=10, textColor=navy, spaceAfter=4)}
    P = lambda text, style='body': Paragraph(text, styles[style])
    story = [P('CASMI2026 / PRODUCTIERAPPORT', 'eyebrow'),
             P('Stereochemie hersteld uit<br/>oorspronkelijke bronrecords', 'title'),
             P('8 december 2026 | Productiedata en private Kaggle-readback gecontroleerd', 'sub')]
    metrics = [
        ['Resultaat', 'Aantal', 'Eenheid / afbakening'],
        ['Unieke structuren', n(report['unique_structures']), 'Exacte graafrepresentaties'],
        ['Stereoherstel uit dezelfde CID', n(complete), 'Gepubliceerde PubChem-bronrecords'],
        ['Gedeeltelijk stereoherstel', n(partial), 'Gepubliceerde PubChem-bronrecords'],
        ['Chirale + niet-chirale fingerprints', n(report['fingerprint_rows']), 'Twee per unieke structuur']]
    rows = [[P(escape(str(v)), 'small') for v in row] for row in metrics]
    table = Table(rows, colWidths=[180, 90, 225], hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), pale), ('LINEBELOW', (0, 0), (-1, 0), .8, blue),
        ('LINEBELOW', (0, 1), (-1, -1), .3, colors.HexColor('#CFDAE0')), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    story.extend([table, Spacer(1, 10), P('Wat is aantoonbaar hersteld?', 'head'),
        P('De oude PubChem-pool verwijderde stereochemische tekens. De oorspronkelijke isomere SMILES zijn opnieuw '
          'opgehaald en aan <b>dezelfde PubChem CID</b> gekoppeld. Herstel telt alleen bij gelijke stereovrije graaf, '
          'molecuulformule en exacte massa. COCONUT-bronstereo blijft eveneens behouden. Bronrecords en unieke '
          'structuren zijn afzonderlijke tellingen.'),
        P('Wat blijft expliciet onzeker?', 'head'),
        P(f'Bij {n(unknown)} unieke structuren is stereochemie nog gedeeltelijk of niet gespecificeerd. '
          f'{n(rejected)} PubChem-bronverschillen zijn apart gezet. Relatief stereoherstel: {n(relative)} bronrecords. '
          'Ontbrekende broninformatie is niet vervangen door willekeurige R/S- of E/Z-keuzes. Herstel uit een '
          'databasebron is geen experimenteel bewijs voor de volledige identiteit van een competitie-query.'),
        P('Gecontroleerde productielevering', 'head'),
        P(f'M2: structuren en bronkoppelingen. M3: chirale en niet-chirale fingerprints. M4: brongebonden chemische '
          f'taxonomie. Plus controlebestanden en herstel-audit. Alle bestands-hashes, primaire en vreemde sleutels '
          f'en fingerprint-payloads zijn gecontroleerd. De chemische roundtrip is aanvullend op '
          f'{n(node["chemical_roundtrips_checked"])} structuren getoetst; iedere structuur is tijdens productie '
          'geparseerd. De private Kaggle-inputbestanden hebben dezelfde gecontroleerde release-hash.'),
        P('Gebruik en grenzen', 'head'),
        P('Behoud volledige isomere SMILES tijdens kandidaatgeneratie en ranking. Pas de officiële stereovrije '
          'metric alleen op een kopie toe en dedupliceer bij de uiteindelijke uitvoer. Dit rapport claimt geen '
          'leaderboardwinst, thermodynamische stabiliteitsgarantie of afgeronde M1/M5/M6-migratie.'),
        P('Bronnen en reproduceerbaarheid', 'head'),
        P('<link href="https://ftp.ncbi.nlm.nih.gov/pubchem/Compound/Extras/CID-SMILES.gz" color="#136B77">'
          'NCBI PubChem CID-SMILES</link> en <link href="https://coconut.s3.uni-jena.de/prod/downloads/2026-11/coconut_csv_lite-11-2026.zip" '
          'color="#136B77">COCONUT november 2026</link>. RDKit 2026.03.3. Hersteldataset: versie 1, '
          'private M2/M3/M4/control-pakketten; alle bron- en bestandshashes staan in de release-manifesten.', 'small'),
        P('Release SHA-256:', 'small'), P(node['manifest_sha256'], 'hash')])
    SimpleDocTemplate(str(out), pagesize=A4, rightMargin=17*mm, leftMargin=17*mm,
        topMargin=17*mm, bottomMargin=15*mm, title='CASMI2026 - Brongebonden herstel van stereochemie',
        author='CASMI2026 project').build(story)
    print(out)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--reports', required=True)
    p.add_argument('--output', required=True)
    presentation_build(p.parse_args())
