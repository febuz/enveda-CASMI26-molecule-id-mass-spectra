# Eerste eigen post-GLACIER-pilots

Vijf uitvoerbare eigen prototypes. Volledige reproductie van de oorspronkelijke
architecturen, nieuwe officiële score en GPU-validatie zijn nog niet bereikt.
De paper v74 bevat hoofdstuk 132 en de eerste meting op pagina 754–755.

## Kaggle CPU versie 1

De gehele notebook stopte bij V41. Vier afzonderlijke modelarmen schreven wel een
volledig meetrapport en checkpoint. Daardoor zijn de vier onderstaande beperkte
modelmetingen beschikbaar, terwijl de volledige pijplijn niet is geslaagd.

| Arm | DEV MRR@25 | HOLD MRR@25 | DEV verschil met FPNet, 95%-interval |
|---|---:|---:|---|
| FPNet shortlist | 0.16249 | 0.09155 | Referentie |
| V37 | 0.01245 | 0.01253 | −0.15004 [−0.26226, −0.06021] |
| V38 | 0.00873 | 0.05276 | −0.15376 [−0.26607, −0.06386] |
| V39 | 0.00873 | 0.05276 | −0.15376 [−0.26607, −0.06386] |
| V40 zonder simulator | 0.00573 | 0.04933 | −0.15676 [−0.26747, −0.06820] |
| V41 | Geen meting | Geen meting | RDKit fragment-sanitization fout |

88 TRAIN-, 21 DEV- en 25 HOLD-identiteiten. Aanvullende set 64 aparte
competitie-TRAIN-structuren, nog niet gebruikt in deze eerste uitvoering.
Voorwaardelijke labelvrije FPNet-shortlist van hoogstens 64 kandidaten per panel.
Dezelfde inputhash en seed voor alle armen. R3 is eerder onderzocht.
Dit is geen vergelijking met de volledige V26e-pijplijn of een officiële score.

V38 en V39 deden ieder 230 generatiepogingen. Er waren respectievelijk drie en
twee geldige producten, geen producten binnen het massavenster en geen nieuwe
kandidaten. Geen arm voldoet aan de verbeterpoort.

## Herhaalrun

De V41-code saneert fragmentproducten afzonderlijk en telt onondersteunde producten.
Kaggle CPU notebookversie 2 is gestart met dezelfde data en seed. De volledige
scorecard en GLACIER-simulatieablaties worden pas als geslaagd geregistreerd na
controle van de bijbehorende uitvoer. GPU-push werd geweigerd omdat beide
batch-GPU-sessies bezet waren. Jobs van andere agenten zijn ongemoeid gelaten.

Broncode en bewijs in [PR 26](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/26).
Notebook [CPU-pilots](https://www.kaggle.com/code/develuse/casmi26-post-glacier-five-pilots-cpu).

## Besluit

Geen officiële inzending vanuit deze proef. V37 moet eerst een begrensde correctie
op de sterke beginscore leren. V38/V39 hebben een betere molecuulprior en
zoekbeperkingen nodig. V40 moet maskering, dezelfde-molecuulsimulaties en extra
moleculen afzonderlijk toetsen. V41 moet de chemische proxy valideren en geleerde
acties vergelijken met vaste regels. Zie de concrete vervolgstrategie in
`experiments/post_glacier/README.md`.
