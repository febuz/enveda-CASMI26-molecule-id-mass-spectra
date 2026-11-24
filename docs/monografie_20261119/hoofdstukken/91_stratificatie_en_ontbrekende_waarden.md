# Stratificatie van evaluatieresultaten en ontbrekende waarden

## Doel

Een totaalscore kan tegengestelde effecten verbergen. Een uitbreiding kan bijvoorbeeld helpen bij positieve-ionen met een bibliotheekmatch en tegelijk schaden bij negatieve-ionen zonder match. Daarom rapporteren we voor elke modelvariant dezelfde kernmaten per vooraf gedefinieerde groep. Dit hoofdstuk specificeert de indeling en de betekenis van ontbrekende cellen.

## Vaste uitsplitsingen

Iedere rapportagetabel gebruikt dezelfde metriekdefinities en dezelfde validatie-identiteiten. De resultaten worden waar de metadata beschikbaar zijn uitgesplitst naar:

1. polariteit: positief, negatief, gemengd/onbekend;
2. adduct: afzonderlijk per ondersteund adduct en een expliciete categorie voor onparseerbare of niet-ondersteunde adducten;
3. precursor-massa: vaste intervallen die vóór de uitkomst worden bepaald en in alle modelversies gelijk blijven;
4. bron: spectrale bibliotheek of meetbron, met bronversie en herkomst vastgelegd;
5. bibliotheekoverlap: bekende bibliotheekoverlap versus geen bekende bibliotheekoverlap;
6. aantal concurrerende isomeren: aantallen kandidaatidentiteiten binnen dezelfde relevante formule- of massaquery, in vooraf vastgelegde banden.

Bij elke groep rapporteren we ten minste het aantal molecuulidentiteiten en spectra, MRR@25, top-1, recall@25 en de gepaarde verandering ten opzichte van de bevroren baseline. Robuustheids-MRR krijgt een aparte kolom. Fingerprint-RMSE en Brier-score worden alleen gerapporteerd waar het model werkelijk probabilistische fingerprintuitvoer heeft en de labels op dezelfde identiteiten beschikbaar zijn. Latency en piekgeheugen zijn systeemprestaties, geen nauwkeurigheidsmaten.

## Groepsdefinities en noemers

De analyseeenheid voor rangschikkingsmaten is de molecuulidentiteit. Meerdere spectra van dezelfde stof worden niet als onafhankelijke identiteiten geteld. Als spectrumgemiddelden aanvullend worden getoond, worden zij gelabeld als spectrumniveau en mogen zij de identiteitsstatistiek niet vervangen. Train, ontwikkeling en confirmatie krijgen afzonderlijke tabellen. De verborgen test wordt alleen gerapporteerd met officiële inzendingsscore en de informatie die door het platform openbaar wordt gemaakt.

Polariteit en adduct komen uit de oorspronkelijke spectrumannotatie of een reproduceerbare parser. Massa-banden worden voor alle varianten gelijk gehouden, bijvoorbeeld op vooraf vastgelegde quantielen van de ontwikkelset. Bron wordt bepaald op basis van het oorspronkelijke spectrumrecord, niet op basis van de kandidaatdatabase. Bibliotheekoverlap betekent exact dezelfde gevalideerde molecuulidentiteit onder de gebruikte canonicalisatie en wordt bovendien gekoppeld aan de concrete bibliotheekversie. De isomeerconcurrentieband gebruikt het aantal unieke geldige kandidaatstructuren voor dezelfde query, na deduplicatie op de wedstrijd-identiteitssleutel.

Als een dimensie in een subset niet kan worden vastgesteld, wordt zij niet stilzwijgend ingevuld met een afgeleide waarde. De groep wordt als onbekend weergegeven of de uitsplitsing wordt als niet beschikbaar verklaard. Kleine groepen behouden hun ruwe n en worden niet samengevoegd nadat de resultaten zijn bekeken. Als onzekerheidsintervallen worden berekend, resamplen we op identiteit en waar nodig op scaffoldcluster.

## Redenen voor ontbrekende waarden

Lege tabelcellen zijn verboden. Een ontbrekende waarde krijgt een tekstuele reden met vaste code en korte toelichting. Te gebruiken redenen zijn:

| Code | Weergave in tabel | Gebruik |
|---|---|---|
| `NO_SUPPORTED_ADDUCT` | Geen ondersteund adduct | Het record heeft een adduct dat de parser of huidige modelroute niet ondersteunt. |
| `ADDUCT_UNPARSEABLE` | Adduct niet parseerbaar | De bronannotatie is aanwezig maar kan niet eenduidig worden geïnterpreteerd. |
| `MISSING_CATALOG_VERSION` | Catalogusversie ontbreekt | Bron- of bibliotheekversie is nodig om overlap vast te stellen, maar ontbreekt. |
| `NO_LIBRARY_MATCH` | Geen bekende bibliotheekoverlap | Dit is een geldige categorie, geen ontbrekende meting. |
| `MISSING_SOURCE_METADATA` | Bronmetadata ontbreekt | De spectrumbron kan niet worden geïdentificeerd. |
| `MISSING_PRECURSOR_MASS` | Precursor-massa ontbreekt | Geen valide precursor-m/z beschikbaar om de massagroep vast te stellen. |
| `MISSING_CANDIDATE_SET` | Kandidaatset ontbreekt | Geen reproduceerbare kandidaatset om isomeerconcurrentie te tellen. |
| `INSUFFICIENT_N` | Te weinig waarnemingen (n=...) | De metriek wordt wegens vooraf ingestelde minimumomvang niet berekend. |
| `METRIC_NOT_APPLICABLE` | Niet van toepassing | De maat hoort niet bij de voorspelling, zoals fingerprint-RMSE voor een rank-only variant. |
| `LABEL_UNAVAILABLE` | Waarheidslabel ontbreekt | Geen geldige labelidentiteit voor de betreffende validatiemeting. |

Een null in machineleesbare uitvoer moet vergezeld gaan van `missing_reason` met een van deze codes en `missing_detail`. Een numerieke nul wordt alleen gebruikt wanneer de werkelijk berekende metriek nul is. `NO_LIBRARY_MATCH` is een waargenomen nul-overlapgroep en mag nooit als ontbrekende waarde worden gecodeerd.

## Tabelcontract

Elke gepubliceerde resultatenmatrix bevat ten minste de velden `split`, `variant`, `group_dimension`, `group_value`, `n_identities`, `n_spectra`, `mrr_at_25`, `top1_accuracy`, `recall_at_25`, `stress_mrr`, `fingerprint_rmse`, `brier_score`, `baseline_delta`, `ci95_low`, `ci95_high`, `catalog_version`, `source_manifest_sha256`, `metric_status` en `missing_reason`. Niet-toepasselijke maten gebruiken een expliciete reden en geen nul. De ongeronde cijfers blijven in machineleesbare CSV of Parquet; de paper toont afgeronde waarden plus noemers.

De strata worden eerst op de bevroren referentie-identiteiten opgebouwd. Alle modelvarianten worden op exact dezelfde groepslidmaatschappen vergeleken. Als een model een subset niet kan verwerken, wordt de uitval afzonderlijk geteld en blijft de noemer van de baseline gelijk. Complete-case analyse alleen kan gunstige resultaten creëren door moeilijke spectra te laten vallen.

## Interpretatie

De totaalscore blijft nodig voor vergelijking met de competitie, maar zij is geen diagnose. Een verbetering die beperkt blijft tot bekende bibliotheekmatches kan niet worden beschreven als vooruitgang op ongeziene moleculen. Een winst in positieve ionmodus zegt niets over negatieve ionmodus zonder bewijs. Een daling in een kleine isomeerarme groep is niet equivalent aan een even grote daling bij sterk concurrerende isomeren. Daarom benoemen conclusies de groep, steekproefomvang, metriek en onzekerheid.

De literatuurstudie in hoofdstuk 81 bespreekt waarom kandidaatdekking, retrieval en rangschikking afzonderlijk moeten worden gemeten. Het spelersveld-addendum in hoofdstuk 82 levert context over gerapporteerde architecturen, maar verandert de vaste groepsdefinities niet. Deze stratificatie maakt toekomstige modelversies vergelijkbaar en voorkomt dat groepsgrenzen na inzage in leaderboard- of validatieresultaten worden aangepast.

## Huidige beschikbaarheid van groepsmetingen

De gegroepeerde meetrun `casmi26-paper-stratification` berekent de actuele klasse-, top-1-, recall- en stressuitkomsten uit de vaste NP DEV-panelen. De ruwe uitvoer bewaart de werkelijk aanwezige kolommen. Querygebonden metadata mogen alleen worden gekoppeld via het originele queryrecord en de bronversie. Als die koppeling ontbreekt, wordt een categorie als `MISSING_QUERY_METADATA` vastgelegd. Een adduct of polariteit van een ander trainingsspectrum van dezelfde stof zou anders een onjuiste stratificatie suggereren.

Het aanvullende bronbewijs van de actieve scorer staat in `reports/paper_revision_20261123/source_evidence.json`. Dit bevat exacte hashes van vijf actieve code- en beleidsbestanden plus de publicatiereceipts. De declaratieve bronverwijzingen vragen nog koppeling aan de volledige remote assetbestanden voordat een uitputtende herkomstclaim mogelijk is.

## Uitgevoerde klassemetingen

De volgende tabel betreft de bevroren R+fp-rangschikker met eigen prior op hergebruikte NP DEV-panelen. De klassen zijn gecontroleerde experimentele maskers. De juiste structuur kan hier door de panelconstructie in de catalogus aanwezig zijn. Deze waarden voorspellen dus geen officiële score voor werkelijk nieuwe structuren. Verschillende klassen kunnen dezelfde moleculen bevatten; de groepsaantallen mogen niet worden opgeteld als onafhankelijke steekproef.

| Klasse | Conditie | Identiteiten | MRR@25 | Top-1 | Recall@25 |
|---|---|---|---|---|---|
| class1 | clean | 150 | 0,69348 | 0,62667 | 0,84000 |
| class1 | perturbed | 150 | 0,66645 | 0,58667 | 0,84000 |
| class2 | clean | 300 | 0,60777 | 0,51000 | 0,87333 |
| class2 | perturbed | 300 | 0,58021 | 0,47000 | 0,88667 |
| class3 | clean | 300 | 0,59516 | 0,49000 | 0,86667 |
| class3 | perturbed | 300 | 0,56832 | 0,45667 | 0,88333 |

Bron: `reports/paper_revision_20261123/strata/out/stratification.json`, uitgevoerd op Kaggle-CPU. Fingerprint-RMSE is voor deze rangschikkingsmeting niet van toepassing omdat bitwaarschijnlijkheden ontbreken. De structuurkandidaten en ontwikkelkeuzes zijn eerder gebruikt; dit is een beschrijvende herberekening.

| Gewenste uitsplitsing | Meetstatus en reden |
|---|---|
| polarity | Niet beschikbaar — `MISSING_QUERY_METADATA` |
| adduct | Niet beschikbaar — `MISSING_QUERY_METADATA` |
| precursor_mass | Niet beschikbaar — `MISSING_QUERY_METADATA` |
| source | Niet beschikbaar — `MISSING_QUERY_METADATA` |
| library_overlap | Niet beschikbaar — `MISSING_CATALOG_VERSION_AND_QUERY_LINK` |
| isomer_count | Niet beschikbaar — `MISSING_FORMULA_ANNOTATED_CANDIDATE_SET` |
