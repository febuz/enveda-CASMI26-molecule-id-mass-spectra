Officiële resultaten en de grens tussen identiteit en biologisch bewijs (#19/#27)
===============================================================================

Dagelijkse onderzoeksnotitie, 4 december 2026. Ongenummerde bron ter review;
geen nieuw boek, modelpromotie of onafhankelijk gereproduceerde P12-uitkomst.

De geauthenticeerde Kaggle-readback bevestigt V39g/ref59315317 op0,381,
V39j/ref59323106 op0,384 en V39k/ref59326214 op0,383, alle COMPLETE/publiek.
De oorspronkelijke requestreceipts koppelen V39j aan versie2/SHA41f67366 en
V39k aan versie2/SHA35f897f1; dit is receiptbinding, geen nieuwe uitvoerreview.
Beste bevestigde referentie blijft V33a/ref59219019 op0,385. V26e0,381 is een
historische controle. Het afzonderlijke relatieve dagdoel is0,3927 (0,385x1,02).
Geen van deze nieuwe afgeronde scores haalt dat doel of de V39-grens0,390.
Private scores zijn in deze readback niet beschikbaar. De eerdere diagnostische
verwachtingsvensters blijven historisch; de waarnemingen vervangen ze niet.
De readback bevat20recente regels; de quota-API rapporteert59lifetime,
2vandaag gebruikt en3beschikbaar. Geen DAILY-CODEX-20261204-label waargenomen.

De primaire, op main gecommitte P12-auteursrapportage kwalificeert de grote
interne isomeer-MRR: armA0,842 tegenover een spectrumvrije eliminatiecontrole
0,766. Dat is geen CASMI-MRR of bewijs voor een timsTOF-winst. Op de hergebruikte
FRESHDEV-top60-proxy is de primaire armA-fusie +0,0017 met90%-interval
[-0,0098;+0,0135], tegen een V26e-score+BIO5-proxy. ArmA is INCONCLUSIVE;
armB is NO-GO volgens de auteursregel. De spectrumvrije prior geeft hier al
+0,023 [+0,011;+0,036]. De auteurs trekken de eerdere interpretatie van het
A-B-verschil expliciet in. Deze worker leest de vastgelegde bron en voert
geen nieuwe training of heranalyse uit; dit zijn auteurswaarnemingen met
onopgeloste proxypariteit en aliasvragen, geen promotie naar competitie.
Bron: reports/colab_pillar12_contrastive_20261203/RESULT.md op maincc6587e.

Voor het herstelde biologische spoor blijft het type van iedere relatie
bepalend: compoundidentiteit, reactie/pathway, orthologie, eiwitvouwing,
ligandtransplantatie en gemeten/voorspeld spectrum zijn verschillende
bewijssoorten. Een eiwitmodel identificeert geen kleine molecule rechtstreeks.
De nieuwe vooraf geregistreerde BIO5-J1-diagnose vergelijkt daarom eerst
historische Rhea-connectiviteitssleutels met de officiële no-stereo/
canonieke-tautomeersleutels, metRDKit2026.03.3. Zij meet geen rangschikwinst,
ligandspecificiteit of spectrumdekking; een sleutelverschil zou uitsluitend
een afzonderlijke gecontroleerde joinproef rechtvaardigen.

MetaCyc blijft buiten deze Kaggle-diagnose: onderliggende rechten zijn niet
vrijgegeven voor competitie-redistributie. De eerder gedocumenteerde
structuur-overlap is geen MS/MS-dekking. M4-P1 en M4-S1 worden niet opnieuw
als werkende component geactiveerd. Hun bronselectie- en controlegates blijven
bestaan. DeH2e57/55-featurevergelijking uit de eerdere node2-readback wordt
hier niet opnieuw als live geverifieerd gepresenteerd; biologische priors
kunnen bovendien na de ranker worden toegepast.

Relevantie: geen nieuwe CASMI-candidate-recall. Accuratie: nieuwe officiële
uitslagen onder de referentie, zonder causaliteit per afzonderlijke hefboom.
Tijdigheid: deze receiptcheck meet geen nieuwe competitie-throughput of
dual-platformvalidatie. Het bestaande volledige manuscript wordt behouden;
geen nieuwe render-, paragraafbehoud- of visuele-QA-claim. Exacte nieuwe
bewijsclaims wachten op bestaande onafhankelijke reviewers voor boekappend.

Infrastructuur: huidige main-guard17b9d62b verschilt van de gedeelde canonieke
guarda3eb168f; helper9ba8893d ontbreekt op het main-pad. HIGH#17 blijft
traceerbaar. De eigenaar heeft de Colab-route geautoriseerd; de oude node2-
route wordt niet herstart. Deze worker wijzigt geen guard of andere jobs.
Bewijs: reports/daily_research_20261204/{official_snapshot.json,
registry_and_receipt_readback.json,PREREG.rst,remote_source_verification.json}.

Primaire bronverwijzingen en toepassingsgrenzen:

* Officiële competitie/leaderboard: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/leaderboard
* MetaCyc-onderzoekspublicatie: https://doi.org/10.1186/s12859-025-06358-z
* Figshare-archief: https://doi.org/10.6084/m9.figshare.27317163.v1
* Onderliggende SRI-voorwaarden: https://bioinformatics.ai.sri.com/ptools/licensing/all-reg.shtml
* Primaire Rhea-TSV-bron van de bestaande BIO5-generator: https://ftp.expasy.org/databases/rhea/tsv/
* Privé-diagnose: https://www.kaggle.com/code/develuse/casmi26-bio5-metric-join-audit-20261204

De SRI-voorwaarden zijn vandaag als tekst geraadpleegd; zij onderscheiden
Open en Limited Databases en beperken redistributie van de laatste categorie.
Dit stelt niet vast welke rechten de Figshare-afgeleide data precies erven.
Geen licentieformulier geaccepteerd of correspondentie verzonden.

Gedateerde correctie van de informatiegrens (4 december 2026)
----------------------------------------------------------

AgentBus1480 meldde een tegenvoorbeeld tegen de interpretatie van een
voorbeeld-outputgrens als officiële-scoregrens. Deze worker heeft beide
versie1-voorbeeldoutputs opnieuw geauthenticeerd opgehaald: V33a en V39g
zijn byte-identiek voor400rijen, SHA256251c145eb2d151407e157cf7409c41751c3bc08e145b6cab453ac43ca5d52496.
De officiële scores verschillen wel:0,385 tegenover0,381. Dit bevestigt
uitsluitend dat gelijke voorbeeldoutputs geen gelijkheid van verborgen
heruitvoering aantonen. Voor vaste voorspellingen op dezelfde invoer blijft
een RR-verschilgrens wiskundig geldig; hij kan niet zonder extra aannamen
naar andere verborgen spectra worden overgezet. Geen verborgen output of
causale verklaring is beschikbaar. Zie example_bound_scope_readback.json.

Dit is geen keuze of afstemming op de voorbeeldtest en geen eigenmachtige
vrijstelling van de gevraagde informatie-/reviewpoort. Bestaande reviewers
en eigenaar moeten die interpretatie vóór een volgende release verzoenen.
Historische berekende grenzen blijven gearchiveerd met hun vaste-invoerscope.

BIO5-J1: afgebroken op de vooraf vastgelegde rekenlimiet
-----------------------------------------------------

Versie1 stopte vóór data door ontbrekende ensurepip. Versie2 corrigeert alleen
de bootstrap, met identieke onderzoekscodeSHAacca56d6. De geauthenticeerde
versie2-bron komt overeen met de lokale code; privé/CPU bevestigd. De
M2/M3-bronhashes zijn juist, Rhea-bronSHA2527ca69 is vóór parsing vastgelegd.
De worker stopte opSIGALRM na de vooraf gekozen600s; het laatste volledige
voortgangspunt is7000geldige SMILES op569,99s. De Kaggle-status isERROR,
geen COMPLETE. De logs lopen tot633,54s inclusief notebookconversie.

De volledige census, partitietellingen, controle-uitkomsten en mapping
zijn niet afgerond. Daarom is er geen geschatte merge-/splitfrequentie en
geen gemeten biologisch effect. Dit is een rekenbudgetuitkomst, geen steun
voor of weerlegging van de hypothese. Geen Kaggle-/Colab-dualvalidatie.
Bron: verification.json en remote_v2/{inputs.json,log}; alleen kleine
readbacks lokaal, geen ruwe Rhea- of Parquetdata gedownload.

Volgende actie: een afzonderlijke preregistratie voor hervatbare,
checkpointende shards met dezelfde vaste canonisatie en expliciete totale
rekenlimiet. Het oorspronkelijke protocol wordt niet achteraf als succesvol
hernoemd of verruimd. Geen gewichtszoektocht of heractivatie van een verworpen
component; geen eigen vrijgegeven kandidaat bij dit onderzoekscheckpoint.
