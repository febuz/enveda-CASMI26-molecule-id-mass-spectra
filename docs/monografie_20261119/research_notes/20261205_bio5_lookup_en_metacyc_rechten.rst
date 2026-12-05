BIO5: bronidentiteit en featurelookup, bewijsupdate 5 december 2026
================================================================

Ongenummerde manuscriptbron; exacte onafhankelijke bewijsreview nog nodig.
Dit vult de gedateerde eerdere verwachtingen aan. De bestaande v74 DOCX/PDF
blijven bytegelijk; geen nieuwe editie, render- of volledige behoudclaim.

BIO5-J3 resultaat, 5 december 2026 (#19)
======================================

Vooraf geregistreerde KaggleCPU-proef voltooid: private kernel
develuse/casmi26-bio5-j3-production-lookup-diagnostic/1; bron5b64f80a,
notebook70ab9b29, prereg commit36892d5. Runtime180,945534s, twee threads,
RDKit2026.03.3/Polars1.33.1/geen pandas. Geen Colabtest of dual-platformclaim.
De titel normaliseerde de aangevraagde slug bij de eerste push; de werkelijke
slug hierboven is geauthenticeerd teruggelezen. Geen tweede push/rerun.

De1024 J2-bronstrings leveren opnieuw836geldige strings/832unieke ruwe
sleutels. De samplehash is identiek aan J2; dit is gerichte hergebruikdiagnose,
geen onafhankelijke bevestiging. Alle836 official_key/metric-, identity/key-
en coherente-cachecontroles slagen. Beide absentie- en ruwe recoverycontroles
slagen;762ongewijzigde-sleutelcontroles per tabel blijven identiek.

Op832ruwe sleutelprobes: M2 gaat van827naar769hits:58verlies/0winst;
9probes hebben aan beide kanten een andere scalar. M3 gaat van416naar397:
23verlies/4winst,1verschillende scalar bij dubbele hit. Op gewicht0,28
verschilt de scalar voor53M2- en28M3-probes. Het gemiddelde scalarverschil
over alle832probes is respectievelijk-0,00571595 en-0,00385966. Deze waarden
zijn GEEN MRR-delta, gecombineerde candidate-impact of verwachte LB-winst.
Sommige verdwenen M2-hits hadden reeds een nulscalar: hitverlies en niet-nul
scoreverschil hebben daarom verschillende aantallen.

Exacte V33a-codefragmenten voor official_key, identity en M2/M3-laders zijn
uit de geauthenticeerde bron gehaald; alle6celteksten matchen notebook746be0ac.
De productie-SafeEngine herberekent kandidaatkeys uit originele output-SMILES;
die route is statisch gelezen. Hier zijn alleen de sleutel- en laderslices
uitgevoerd, zonder echte massavensterkandidaten, top150-selectie, M1, ranker,
spectra, labels of volledige productiecache. De geteste cache bevat uitsluitend
coherente fixtures. Dit bevestigt een bronfixture-lookupverschil, geen fout-
percentage op de competitie en geen bewijs dat herkeyen de rang verbetert.
Ongecontroleerde samenvoeging van stereospecifieke annotaties is geen reparatie.

Report en inputs zijn apart opgehaald voor versie1; reportinhoud is identiek
aan de versiegebonden log. Codehash, inputpinnen, samplehash,836controles,
aantallen en tijdlimiet zijn nagekeken. Remote fixture-Parquet blijft remote;
zijn hash is door de worker gemeld, niet onafhankelijk hergeteld. Dit zijn
builderchecks; bestaande onafhankelijke reviewer wordt om exacte bewijsreview
gevraagd. J1 blijft COMPUTE_BUDGET_EXHAUSTED; J3 voltooit geen volledige census.

Nieuwe broncontrole: Figshare current en v1 API geven HTTP200, hetzelfde
bestand50042001/587127553bytes/MD50d4655c4, maar alle licentievelden zijn nu
null. De gedateerde3dec-receipt meldde CC BY4.0 en blijft historisch behouden.
Dit is een metadata-afwijking, geen vastgestelde intrekking of juridische
vrijgave. SRI-respons heeft dezelfde hashlijn als3dec en beperkt redistributie
van Limited Databases. Onderliggende MetaCyc-rechten blijven onopgelost;
geen nieuw archief, auteurscode of MetaCyc-data/model geüpload of uitgevoerd.
Node2 bleef onbereikbaar ook buiten sandbox; H2e/archive/guard niet opnieuw
remote geverifieerd. Eerdere M4-P1 NO-GO en M4-S1 INSUFFICIENT_COHORT blijven.

Officieel: V39l/2 ref59358741 is nu COMPLETE/public0,376; bestaande gecommitte
builder-versiesleutel2026-12-04.V39l.VT-RawFP.v2 via tracking.py bijgewerkt,
geen herlabeling of nieuwe submit. BestV33a59219019=0,385, historischV26e
59042373=0,381, relatief2%-doel0,3927. Geen private score ingevuld.
Geen DAILY-CODEX-20261205-inzending; beginquota0/5gebruikt. Leaderboardexport
ververst; score/rank/cutoffs zijn een momentopname, geen finale-medailleclaim.

V39s van Claude kreeg afzonderlijke onafhankelijke STATIC review: exacte
notebook0b50013f en livecelteksten/manifest/snapshot consistent; log meldt
400moleculen,0degraded,5997,86s en sub38f8b8b2. Review blijft HOLD totdat
informatiegrens tegen alle gescoorde outputs en remoteoutput/canonical-gates
zijn geleverd. Geen eigen submit of overname van Claude/#56. Dit staat los
van de onafhankelijke review die onze eigen J3 nodig heeft.

GitNexus shared official_key upstreamimpact is CRITICAL(51elementen); niets
in die functie of productie gewijzigd. Alleen geïsoleerde nieuwe diagnosecode.
FTS404/scopewaarschuwingen begrenzen grafiekdekking; staged detect_changes
wordt vóór commit vastgelegd. HIGH#17 guarddrift niet opgeheven. Geen guard,
job, quota- of schedulerbeleid gewijzigd. Issue19POST401, exacte tekst bewaard.

Relevantie: lookupdekking in vaste bronfixtures, geen CASMI-candidatedekking.
Accuratie: geen rangproef of nieuwe officiële verbetering.
Tijdigheid:180,95s diagnostische CPU, geen competitiedoorvoer.

Vervolg: bestaande reviewer beoordeelt exact J3-bewijs en manuscriptnotitie;
daarna afzonderlijk preregistreren hoeveel echte, bevroren candidatecohorten
vóór/na top150 door deze lookup worden geraakt, met raw/metric-aliasuitsluitingen
en conflictrapport. Geen productieherkeying zonder die proef/negatieve controles.
Releasefase controleert actuele quota/claims/GO/canonicalguard alleen voor een
werkelijk geldige nieuwe eigen kandidaat. Deze diagnose levert die nog niet.

Primaire verwijzingen
--------------------

V33a exact notebook en code: experiments/v33_bio5_m23_20261201/kaggle/
casmi26-v33a-v26e-bio5-m23; code-celvergelijking en SHA in
reports/daily_research_20261205/remote_source_verification.json en
experiments/daily_bio5_lookup_20261205/production_slices.json.

Kaggle diagnose: https://www.kaggle.com/code/develuse/casmi26-bio5-j3-production-lookup-diagnostic
Officiële publieke momentopname: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/leaderboard
MetaCyc-item: https://api.figshare.com/v2/articles/27317163/versions/1
Actueel item: https://api.figshare.com/v2/articles/27317163
SRI-voorwaarden: https://bioinformatics.ai.sri.com/ptools/licensing/all-reg.shtml
Huckvale/Moseley: https://doi.org/10.1186/s12859-025-06358-z

Hun compound/pathway-classificatie en MCC blijven een andere taak dan onze
molecuulrangschikking. Pathwayrepresentaties en splits zijn eerder als code
gelezen, niet met hun pandas/RDKit2023-code gereproduceerd. Compoundidentiteit,
reactie/orthologie, eiwitvouw en ligandcontact blijven aparte bewijstypen.
AlphaFold-metadata is geen gemeten MS/MS en bewijst hier geen ligandbinding.
H2e57/55-namen waren eerder vastgesteld; biologische priors kunnen ná de
ranker worden toegevoegd. Het J3-resultaat onderzoekt precies zo'n lookup,
maar meet geen conditionele rangmeerwaarde boven M1/M2/M3 of M4.

Primaire metadataresponses en report/log/input/codehashes staan in
reports/daily_research_20261205/{rights_refresh,verification,source_hashes}.json.
De oude CC BY-waarneming blijft gedateerd; de nu lege API-velden zijn geen
bewijs van een wijziging in onderliggende contracten. Geen bronrechten
als opgelost voorgesteld.
