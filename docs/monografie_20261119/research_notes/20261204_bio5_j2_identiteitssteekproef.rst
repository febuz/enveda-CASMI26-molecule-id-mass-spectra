Ongenummerde onderzoeksnotitie — BIO5-J2, review aangevraagd
=========================================================

BIO5-J2 resultaat, 4 december 2026 (#19)
======================================

Nieuwe vaste steekproefdiagnose voltooid op private KaggleCPU:
develuse/casmi26-bio5-j2-fixed-sample-diagnostic/1. Preregistratie en
exacte code b8b3a2d vóór push gepubliceerd. Worker7e1bbc18 en notebook9b978444
teruggelezen; bronpinnen Rhea2527ca69/M2a898a78c/M376b8e632 kloppen.
RDKit2026.03.3,Polars1.33.1,geen pandas; runtime65,421872s.
Geen Colabvalidatie, training, spectra, labels of nieuwe data-upload.

37.338reactieregels bevatten14.234unieke componentstrings. De vooraf gekozen
1.024hoogste SMILES-SHA256-hashes leveren836geldige strings;180leeg/wildcard
en8parse/klein vallen volgens vaste criteria af. 832unieke ruwe sleutels en
832metric-sleutels;70strings en70ruwe sleutels veranderen door de canonisatie.
Binnen dit sample:0raw-naar-meerdere-metric-splits en0metric-naar-meerdere-raw-
merges. Stereo-only-prefixcontrole836/836 en idempotentie128/128 slagen.

M2:827sample-gematchte metricgroepen;70ruwe sleutels wijzigen. M3:416groepen;
25ruwe sleutels wijzigen. Binnen deze mapping geen M2-conflicten voor
primary_ec_class/is_secondary_metab_ec. De9.492M2- en4.830M3-sleutels die niet
in de samplemapping voorkomen zijn niet bewezen onkoppelbaar. Geen volledige
census, populatiepercentage, biologische afwezigheid of ligandidentiteit
vastgesteld. Een gewijzigde sleutel is geen aangetoonde fout in productie:
daarvoor moet de daadwerkelijke featurelookup en candidate-keyroute worden
getoetst. BIO5-J1 blijft COMPUTE_BUDGET_EXHAUSTED; dit sample voltooit J1 niet.

Bewijsreadback: officiële notebookstatus COMPLETE, exact-version log9851bytes.
De twee JSON-rapportvermeldingen in die log zijn gelijk; aantallen, bronhash,
controleaantallen en vaste tijdlimiet gecontroleerd in verification.json.
report_extracted_from_log.json is uit die geauthenticeerde log geëxtraheerd,
geen apart gedownload outputbestand. De remote mappinghash7c3bcc51 is door de
worker gemeld, niet onafhankelijk hergeteld; ruwe mapping blijft remote.
Kaggle-outputlisting bevat duizenden venv-bestanden en raakte429; één pagina
leverde de volledige versie1-log, zonder rerun. Dit zijn builderchecks,
geen onafhankelijke wetenschappelijke review. Review gevraagd aan bestaande
Claude/Gemini op AgentBus; geen nieuwe agent of eigen GO.

Relevantie: een mogelijke identiteitslookup-mismatch is gemeten, geen nieuwe
CASMI-candidatedekking. Accuratie: geen MRR/rangproef. Tijdigheid:65,42s voor
deze audit, geen competitie-throughput. Live bestV33a0,385; relatief2%-doel
0,3927. Geen eigen competitie-request of submissionreceipt uit deze run.
HIGH#17 main/shared guarddivergentie blijft; niets overschreven. Voorbeeld-
outputgrenzen blijven beperkt tot dezelfde vaste invoer, geen verborgen-
scoregarantie. Bestaande rechtenbeperkingen MetaCyc blijven onopgelost.

Volgende stap: onafhankelijke exacte bewijsreview, daarna preregistreerde
volledige checkpointende mapping en audit van de echte BIO5-featurelookup
op bevroren candidatecohorten met alle raw/metric-aliasuitsluitingen. Geen
productieaanpassing of promotie op grond van dit sample. Paperbron is een
ongereviewde ongenummerde notitie; geen nieuwe DOCX/PDF of renderclaim.

Bronnen en scope
---------------

Exacte notebook: https://www.kaggle.com/code/develuse/casmi26-bio5-j2-fixed-sample-diagnostic/1
Private bronbranch: codex/daily-bio5-j2-20261204; reports/daily_bio5_j2_20261204/.
Rhea-primair: https://www.rhea-db.org/ — inputhash in prereg/rapport.
AlphaFold-primair: https://alphafold.ebi.ac.uk/ — geen nieuwe literatuur- of rechtenaudit.
Deze notitie rapporteert uitsluitend de nieuwe eigen diagnose, geen reproductie
van Huckvale/Moseley en geen CASMI-score uit een pathwayclassificatie-MCC.
