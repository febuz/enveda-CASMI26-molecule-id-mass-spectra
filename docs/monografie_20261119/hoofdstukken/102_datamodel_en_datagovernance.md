# Datamodel en datagovernance van het onderzoeksprogramma

## Doel en implementatiestatus

Het datamodel verbindt een chemische identiteit met spectra, kandidaatsets, modelversies, experimenten en officiële inzendingen. Het maakt zichtbaar welke bron een voorspelling heeft beïnvloed en op welke populatie een conclusie berust. De huidige implementatie gebruikt Parquet, JSON, JSONL, CSV, notebookmetadata en Git. Het onderstaande relationele model is een logisch integratieontwerp boven die bestaande bestanden. Een centrale relationele database en alle hieronder genoemde referentiële controles zijn nog niet geïmplementeerd.

De directe bronartefacten zijn `tracking.py`, `experiments/registry/model_registry.py`, `experiments/fresh_np_manifest/select.py`, `experiments/registry/paired_scorecard.py`, `experiments/final_notebook/source_registry.json` en de uitgevoerde rapporten. Het ontwerp voegt samenhang toe zonder te suggereren dat historische bestanden elk veld reeds bevatten. De business glossary in hoofdstuk 103 definieert de termen die tabellen en conclusies gebruiken.

## Chemische identiteit en meting

De entiteit MolecularIdentity vertegenwoordigt de voor de wedstrijd relevante connectiviteit. De primaire sleutel is een interne `identity_id`; de combinatie van `metric_key` en `canonicalization_version` vormt een unieke business key. Een InChIKey14 zonder canonicalisatieversie is voor versieoverschrijdende vergelijking onvoldoende. De canonicalisatieversie legt RDKit-versie, stereobehandeling en tautomeerregels vast. De aangeleverde SMILES blijft als afzonderlijk StructureRepresentation-record behouden, met bron, ruwe tekst en afgeleide identiteit. Een nieuwe canonicalisatie kan een nieuwe koppeling opleveren; zij overschrijft de oorspronkelijke representatie niet.

Spectrum is een waargenomen acquisitie en heeft een eigen `spectrum_id`. Eén identiteit kan nul of meer gelabelde spectra hebben. Een onbekende query heeft een nullable identiteitsverwijzing totdat een toegestane referentie beschikbaar is. De ontbrekende waarheid van een competitietest wordt niet uit voorspellingen ingevuld. Spectrum bewaart precursor-m/z, adductannotatie, polariteit, botsingsenergie, intensiteitsdefinitie en bronrecord-ID. Een lijst botsingsenergieën blijft een lijst. Een gemiddelde energie is een afgeleid veld met eigen transformversie.

De pieken staan in een gekoppelde PeakArray of een verwijzing naar een Parquet-array. Het contract vereist gelijke lengte van m/z en intensiteit, geldige numerieke waarden en een expliciete eenheid. Een lege array krijgt een status. Bronintensiteiten en afgeleide genormaliseerde intensiteiten blijven onderscheidbaar. SpectrumQuality legt parserstatus, waarschuwingen en gekozen fallback vast.

Query groepeert meerdere spectra die tot één identificatievraag behoren. `query_id` is binnen een datasetversie uniek. QuerySpectrum legt de veel-op-veelkoppeling vast, inclusief de selectieregel. Een onbekende stof met positieve en negatieve spectra blijft één query wanneer het datasetcontract die spectra als één molecuul groepeert. Het evaluatiegemiddelde weegt de vastgelegde molecuuleenheid, niet automatisch het aantal spectrumrijen.

## Bronnen, bestanden en afleidingen

Source beschrijft de oorspronkelijke uitgever en toegangslocatie. SourceVersion bevat een concrete release of snapshot, verkrijgingsdatum en oorspronkelijke gebruiksvoorwaarden. Een DatasetVersion bundelt bestanden voor een bepaald onderzoeksdoel. Asset is een concreet bestand met SHA-256, bytes, formaat en opslaglocatie. Een Kaggle-slug is een locatieaanduiding; zonder versienummer en inhoudshash is hij geen onveranderlijke identificatie.

ArtifactDependency is een gerichte relatie van afgeleid asset naar inputasset. De relatie bevat de transformcodehash, parameters en Run-verwijzing. Op bestandsniveau behoort het afleidingsnetwerk acyclisch te zijn. Een feedbacktraining bestaat uit opeenvolgende versies en vormt zo geen cyclus tussen dezelfde onveranderlijke assets. SourceReview bewaart de beoordeling van NIST-herkomst, licentie, toegangsvoorwaarden en bewijsstukken afzonderlijk van het bestand.

Een status `excluded_by_documented_lineage` betekent dat de gedocumenteerde herkomst een NIST-afhankelijkheid uitsluit. Het is geen onafhankelijke certificering van iedere byte of van onbekende historische pretraining. Bronclaims, cryptografische integriteit en toegangsrechten zijn daarom afzonderlijke velden. Een ondertekening van een claim bewijst dat de ondertekenaar die inhoud heeft vastgelegd; zij verifieert niet de chemische waarheid.

## Experimentele populaties en modelblootstelling

PanelVersion bevat doelpopulatie, selectiecodehash, manifesthash en het toegestane gebruik. PanelMembership koppelt identiteit en eventueel scaffold aan TRAIN, DEV of CONFIRM. De unieke sleutel is `panel_version_id` plus `identity_id`. Een aparte ExposureEvent registreert dat een label, score, identiteit of scaffold bij training, checkpointselectie, analyse of modelkeuze is gebruikt.

Deelname aan CONFIRM betekent niet vanzelf dat het panel onaangeroerd is. EligibilityAssessment beoordeelt een kandidaatmodel tegenover een panelversie op basis van alle relevante blootstelling. Een panel dat eenmaal voor selectie is geopend, kan niet door een nieuwe naam weer een onafhankelijke bevestiging worden. De huidige metadata laten sommige historische blootstelling onbeslist; die onzekerheid krijgt een expliciete status.

ModelVersion verwijst naar architectuur, featureschema, codehash, seed, trainingsdata, uitsluitingen en checkpointassets. Een productiecheckpoint mag meer gelabelde data gebruiken, maar kan daardoor ongeschikt worden voor een effectmeting op eerder uitgesloten ontwikkelgroepen. EnsembleMember legt lidmodel, gewicht, scoringsniveau en fitpanel vast. Dezelfde code met andere gewichten is een andere modelversie. Een andere notebooknaam met dezelfde inputs en gewichten bewijst geen onafhankelijke voorspeller.

## Kandidaten, features en ranglijsten

CandidateSetVersion hoort bij een Query en een generatorconfiguratie. CandidateMembership koppelt een identiteit aan die set. CandidateOrigin is een aparte brugtabel, omdat één kandidaat tegelijk in meerdere bronnen kan voorkomen. Het wegdedupliceren van dubbele kandidaten mag hun bronrelaties niet verwijderen.

GeneratedCandidate bewaart ouderidentiteit, reactie, generatieafstand en ouderprior. Voor meerdere geldige ouders zijn meerdere afleidingsrelaties nodig. Een latere keuze van de beste ouder is een beschreven aggregatiestap. De modelscore mag die keuze niet achteraf gebruiken om naar een bekende waarheid toe te werken.

CandidateFeature heeft als sleutel run, query, kandidaat en featureschemaversie. ScoreComponent bevat de ruwe componentscore en eventuele normalisatiegroep. RankedPrediction bevat rank, geëxporteerde SMILES, opnieuw berekende wedstrijdidentiteit en de volledige/fallback-status. Uniciteit geldt per run en query zowel voor rank als voor uiteindelijke metric-identiteit.

## Evaluatie en inzending

Run registreert starttijd, einde, platform, hardware, environment, codehash en status. Evaluatie verwijst naar Run, PanelVersion, modelvariant, conditie en noemer. MetricDefinition bewaart formule, versie en aggregatie-eenheid. MetricValue bevat waarde, n, intervalmethode en onzekerheidsgrenzen. Een interval dat ontbreekt, is geen interval van nul.

StratumDefinition specificeert de vaste groepsindeling. StratumMembership koppelt de query of identiteit aan de werkelijk gemeten groep. Polarity en adduct zijn querygebonden. Bron is de oorspronkelijke meetbron; cataloguslidmaatschap is een ander gegeven. Als originele querymetadata ontbreken, wordt een andere acquisitie van dezelfde stof niet gebruikt als stilzwijgende vervanging.

Submission bindt een officiële Kaggle-referentie aan een onveranderlijke kernelversie, kandidaatmodel en outputhash. SubmissionScore bewaart public/private, door het platform gerapporteerde waarde, status en ophaaltijd. De status PENDING heeft een null-waarde met reden en wordt nooit nul MRR. Een actuele hoogste publieke score en een door alle onderzoeksvoorwaarden gekomen kandidaat krijgen verschillende beslisvelden.

Claim koppelt een tekstuele conclusie aan MetricValue, bronpassage, notebook, codeasset of theoretische afleiding. ClaimEvidence is een veel-op-veelrelatie met bewijsrol. Een theoretische motivatie en een eigen effectmeting ondersteunen verschillende delen van een uitspraak. Het claimrecord bevat daarom bereik, beperkingen, auteur en reviewstatus.

![Figuur 102.1. Logische relaties tussen bronnen, chemische metingen, modellen, voorspellingen en bewijs. Niet iedere voorgestelde tabel bestaat al als centrale opslag.](figuren/model102_entities.png)

## Governance en verantwoordelijkheden

Edwin is projecteigenaar en besluit over externe publicatie en inzet van middelen. Een data steward controleert bronvoorwaarden, manifesten, terminologie en kwaliteitsmeldingen. Deze stewardrol kan door een expliciet toegewezen persoon worden ingevuld; het bestaan van een rolbeschrijving betekent geen reeds bemande functie. De modelverantwoordelijke beheert training, uitsluitingen en reproduceerbare uitvoer. De reviewer controleert bewijs en onafhankelijkheid. Automatische agents kunnen controles uitvoeren, maar hun eigen verklaringen vormen geen onafhankelijke audit.

| Governanceobject | Vast te leggen beslissing | Controleerbaar bewijs |
|---|---|---|
| Nieuwe bron | Toegang en toegestaan gebruik | Voorwaarden, release-ID, bronreview |
| Trainingsdataset | Toegelaten identiteiten en uitsluitingen | Gehasht manifest en overlaprapport |
| Nieuw checkpoint | Trainings- en selectieblootstelling | Run, configuratie en uitsluitlijst |
| Ontwikkelproef | Vooraf vastgelegde varianten en drempels | Gedateerd protocol en codehash |
| Bevestiging | Eenmalige opening met bevroren keuze | Freeze-record en ExposureEvent |
| Publicatie | Herdistributie en gevoelige inhoud | Licentiereview en remote readback |
| Officiële inzending | Gereed artifact en beschikbaar slot | Uitvoeraudit en Kaggle-receipt |
| Bronincident | Blokkeren, impact bepalen en herstellen | Incidentlog en afleidingsrelaties |

## Kwaliteitsregels en ontbrekende gegevens

Een ontbrekende metriek krijgt een null met reden, bereik en meetstatus. Het numerieke type blijft numeriek in Parquet; tekstuele verklaringen staan in afzonderlijke velden. De documentweergave combineert beide. Minimaal onderscheiden we ontbrekende waarheid, ontbrekende querymetadata, niet-ondersteund adduct, ontbrekende bronversie, niet-toepasselijke metriek en onvoldoende steekproefomvang.

Referentiële integriteit vraagt dat iedere voorspelling naar bestaande query, kandidaat en run verwijst. Iedere code- of databestandshash moet passen bij het daadwerkelijk gebruikte bestand. Een statusovergang naar bevestigd vraagt de vooraf vastgelegde gates en een toelaatbaar panel. Een status naar openbaar vraagt controle van herdistributie en geheimen. De huidige bestandsimplementatie controleert een deel hiervan; de volledige relationele handhaving is nog ontwerpwerk.

NIST-data en onopgeloste NIST-afleidingen krijgen een blokkadestatus volgens hoofdstuk 95. Bij ontdekking van een afhankelijke bron worden via ArtifactDependency de afgeleide datasets, checkpoints, claims en inzendingen onderzocht. Historische resultaten blijven in het auditarchief met hun gewijzigde toelaatbaarheid. Correctie verwijdert de incidentgeschiedenis niet.

## Een begrijpelijk herkomstvoorbeeld

Een spectrum komt uit bronrelease B. Transform T maakt piekfeatures en selecteert kandidaten uit catalogus C. Model M genereert scores in run R. Kaggle beoordeelt kernelversie K en geeft inzendingsreferentie S. De paper gebruikt de score als bewijs voor claim P. Met de relaties in dit model kan een reviewer vanaf P teruglopen naar S, K, R, M, T, C en B. Als B later een licentieprobleem heeft, is dezelfde route in omgekeerde richting de impactanalyse.

## LightRAG en de business glossary

LightRAG en Chemfield dienen als zoek- en relatielaag boven de bewijsobjecten. Iedere graafclaim verwijst naar de onveranderlijke bronasset en bewijsstatus. Automatisch gevonden overeenkomst tussen twee notebooks blijft een kandidaatrelatie totdat de onderbouwing is gecontroleerd. De graaf mag een ontbrekend experiment niet vervangen door een overtuigend tekstpad.

De business glossary geeft ieder begrip een stabiele term-ID, definitie en gebruiksregel. Synoniemen verwijzen naar dezelfde term, terwijl wezenlijk verschillende betekenissen zoals kandidaatrecall en recall@25 gescheiden blijven. Termwijzigingen krijgen een versie en verwijzing naar getroffen claims. Zo blijven tabellen, code en paper vergelijkbaar terwijl het onderzoek groeit.
