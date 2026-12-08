# Klasse 2/3: dertig brongebonden casusrapporten

De eigenaar vroeg soortgelijke rangdiagnose-PDFs voor klasse 2 en klasse 3,
met schimmel-, plant- en onduidelijke categorieën. De ruime interpretatie
levert vijf per categorie **per klasse**: dertig verschillende metrische
referentie-identiteiten en negentig casuspagina's, plus een overzicht van
drie pagina's. De oorspronkelijke vijf PDF-bestanden blijven behouden.

## Bronnen en selectie

`inventory.py` leest de R3DEV/clean-universe en de bestaande QNP-catalogus.
Schimmel en plant vereisen uitsluitend die categorie in de vier getoetste
shards. Onduidelijk betekent geen annotatie of overlappende annotaties;
alle tien geselecteerde onduidelijke gevallen missen een annotatie.
Dit is catalogusbewijs bij de structuur, geen geverifieerd specimenorganisme.
De biologische primaire publicatie achter de catalogusannotatie is hier niet
opnieuw geverifieerd.

`extract.py` leest op node2 de gezonde pmem1-snapshots en de oorspronkelijke
TRAIN-rijen. Het controleert bronstructuren met RDKit 2026.03.3 tegen de
vastgelegde metrische identiteit. Daarbij zijn 58 views / 29 identiteiten
uitgesloten wegens een verschil tussen bronstructuur en benchmarkidentiteit.
Deze bronconflicten zijn vastgelegd, niet gerepareerd of omgelabeld.

Selectie gebruikt vijf per stratum, verschillende identiteiten over alle
strata, een vaste hashvolgorde en voorrang voor gevallen met een bestaande
historische rangbon. De eerdere vijf detailgevallen worden niet herhaald.
Rang of succes is geen selectiecriterium. Bronidentiteitscontrole gebeurt
vóór deze selectie. De oorspronkelijke inventarisaantallen in de bewijs-JSON
gaan aan die controle vooraf.

Massa en E0 worden uit opgeslagen kandidaatrijen uitgelezen en opnieuw
geordend. Voor 18/30 gevallen bestaan historische E5- en E1U-rangbonnen.
De overige twaalf krijgen een expliciete ontbrekende-metingstatus.
Er wordt geen nieuwe ranker of UltraMS-run uitgevoerd. De individuele
UltraMS-kanaalwaarden zijn niet beschikbaar. Raw-panel-features worden als
zodanig getoond; ze zijn geen nagebouwde E5-expertbijdragen.

## Uitvoer

`output/pdf/taxonomie_klasse2_klasse3_20261208/` bevat:

- `00_overzicht_en_performancematrix.pdf`: inhoud en historische E0-matrix;
- `01_alle_30_casusrapporten.pdf`: alle negentig casuspagina's;
- `klasse_2/` en `klasse_3/`, elk met schimmel, plant en onduidelijk;
- bewijs-JSON, SHA-256-manifest en QA-bon.

De ZIP staat direct in `output/pdf/`. Rapporten bevatten structuren,
bronrijen, acquisities, kandidaatdekking, beschikbare referentierangen,
gerelateerde features, gerichte vervolgcontroles en governancedefinities.
Resultaten betreffen deze geselecteerde historische DEV-gevallen, niet het
nieuwste submissionmodel en niet het publieke leaderboard.

## Reproductie en controle

Bronextractie: node2, CPU met vier toegestane cores, lage prioriteit;
geen GPU. Remote locatie:
`/mnt/pmem1/casmi26/runs/c104_context_20261208/`.
Helpercode staat daar in `src/`, afkomstig uit de bestaande C104-revisie.
Het extractiescript verifieert de volledige TRAIN-hash en chemieversie.
Alle gebruikte bronbestandhashes staan in `taxonomy_case_evidence.json`.

De kleine bewijs-JSON en code komen lokaal; de grote bronbestanden blijven
op node2. Render lokaal met ReportLab, RDKit 2026.03.3, Pillow en pypdf:

```bash
uv run --no-project --with reportlab --with pypdf --with pillow \
  --with rdkit==2026.3.3 python experiments/taxonomy_case_pdfs_20261208/build.py
```

`build.py` gebruikt uitsluitend de kleine bewijs-JSON. Het controleert
drie pagina's per casus, een bundel van negentig pagina's en een overzicht
van drie pagina's. De uitgevoerde QA controleerde tevens unieke identiteiten,
de zes quota, taxonomie, hashes en ZIP-integriteit. Alle negentig pagina's
zijn gerenderd en in zes contactbladen bekeken; het overzicht en geselecteerde
detailpagina's zijn ook op hogere resolutie nagezien.

Dit voegt een rapportagelaag toe; bestaande model-, selectie- en
submissionfuncties worden niet gewijzigd.
