# V31 spectrale router

V31 gebruikt de vijf R3-A2-rangschikkers van V27g en de vijf oorspronkelijke V27f-rangschikkers. De broncontrole omvat iedere dataset uit de notebookmetadata, met de nieuwe A2-dataset.

Hypothese. V27g verbetert klasse 3 en verliest tegenover V27f in klasse 2. Het sterkste bibliotheeksignaal per query kan de betrouwbaarheid van de oorspronkelijke rangschikkers helpen aangeven. Het klasse-etiket is tijdens inferentie onbekend. We mengen beide volledige kandidaatscores na de M1-term. Alpha is het aandeel van V27g, clip((0,7-max(dmax))/0,4,0,1). Bij ontbrekende of ongeldige dmax is alpha 1. De router ziet geen labels en berekent de score op de werkelijke query.

Eerste screen. Vergelijk met V27g op FRESHDEV. Alleen een positieve gewogen MRR-delta geeft aanleiding tot R3-uitlezing. R3EVAL is reeds onderzocht, dus deze lezing draagt het label regressiecontrole. Voor een promotieadvies vereisen we positieve delta en een positieve ondergrens van een gepaarde 90%-interval over identiteit, met minder verlies in klasse 2 dan V27g. Bij een negatieve screen volgen geen gewichtsaanpassingen binnen deze kandidaat.

Een kandidaat met geslaagde screen krijgt een private Kaggle CPU-run met volledige inferentie op de beschikbare uitvoeringsinput. Vergelijk de CSV met de detailuitvoer, valideer IDs, 25 unieke metric-sleutels, fallbacktellers, bronregistratie en tijdslimiet. Een officiële winst blijft onbekend tot een wedstrijdscore beschikbaar is.
