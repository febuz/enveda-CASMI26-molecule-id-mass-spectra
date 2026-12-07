Gecontroleerde leerloop voor CASMI: integratieplan voor Claude
============================================================

Status: ontwerp en werkvolgorde, 6 december 2026. Eigenaar vroeg deze
leerloop op te nemen in het integratieplan. Geen nieuw getraind systeem,
geen automatische promotie en geen toezegging van wedstrijdwinst.
MassSpecGym is de benchmark/frameworklaag; LambdaRank is de rangschikker.
Het doel blijft de officiële CASMI MRR@25, met kandidaatrecall en rekentijd
als afzonderlijke grootheden. Alle implementatiecode blijft privé tot de
actuele publicatieregel dit toestaat; geen nieuwe GPU-campagne vanuit dit plan.

1. Aansluiten op bestaande onderdelen
------------------------------------

* Eigen engine2: single- en merged-FP zijn getraind; zes features in
  experiments/own_engine2_recovery_20261205/runtime_contract.py zijn bevroren.
  ranker.py leert een LambdaRank-model met rolgescheiden gegevens. De
  Kaggle CPU-ranker is COMPLETE volgens API-readback op 6 december 09:54 UTC;
  dat is uitvoeringsstatus, nog geen vastgestelde kwaliteitswinst.
* PR93 is geïntegreerd: checkpoint-, voorbereidings- en bronhashes worden
  gecontroleerd vóór evaluatie. Dit contract behouden, geen stille retraining.
* M8 en CatNet: hoofdstuk131 beschrijft bestaande routing en abstentie.
  De eerdere audit stuurde alle 506 queries naar de brede route; er is
  geen bewezen goedkope molecuul-exit of gemeten GPU-besparing.
* UltraMS kent aparte routes: bevroren embeddingbrug, getrainde head en
  gedeeltelijke backbone-finetuning. Deze zijn één familie, geen drie
  onafhankelijke stemmen. PR94 bevat een ongunstige kleine echte-paarproef;
  dat verwerpt alleen die configuratie. De head-resultaten zijn andere proeven.
* Inventariseer alle werkelijk aangesloten modellen. 'DreamMS', DreaMS,
  UltraMS en eigen aanpassingen krijgen alleen aparte registry-IDs wanneer
  code, checkpoint en trainingsexposure daadwerkelijk verschillen. Het
  genoemde aantal elf is geen bewijs dat elf modellen elke query scoren.

2. Eén gedeeld datacontract vóór verdere stapeling
-------------------------------------------------

Gebruik onveranderlijke Arrow/Parquet-bestanden met Polars, zonder pandas.
Bewaar labels apart van de labelvrije featurematerialisatie. Tabellen:

queries
  query_id, spectrum_ids, peak_hash, precursor_mz, adduct, polarity,
  instrument_family, collision_energy plus eenheid, preprocessing_hash,
  metadata_missing_flags, query_weight. Meerdere meetcontexten van dezelfde
  identiteit blijven samen in dezelfde splits; één query_id betekent niet
  dat spectra uit verschillende contexten uitwisselbaar zijn.

candidates
  query_id, metric_key, original_smiles, full_inchikey, candidate_set_hash,
  generator_ids, generator_ranks, exact_mass, formula, valid_structure.
  Dedupliceer met RDKit2026.03.3: stereo verwijderen vóór tautomeercanonicalisatie.
  Bewaar de volledige oorspronkelijke identiteit voor chemische interpretatie.

scores_long
  query_id, metric_key, model_id, model_family, checkpoint_sha256,
  source_sha256, feature_schema_sha256, context_hash, score_name, score,
  availability, missing_reason, run_id, runtime_ms, train_exposure_status.
  Uniek op query/kandidaat/modelversie/score/context. Weiger botsende bronnen.
  Een model geladen hebben telt niet als een scorebijdrage.

labels_roles
  query_id, truth_metric_key, role, outer_fold, inner_fold, split_manifest_hash,
  upstream_exposure_audit. Deze tabel is alleen toegankelijk voor training
  en evaluatie, nooit voor score-adapters of de inferentierouter.

embeddings
  query_id of candidate_prediction_id, modelrevision, context_hash, vector_ref,
  vector_hash, dimension. Bewaar vectors één keer naast de tabellen; kopieer
  1024-dimensionale vectors niet voor iedere kandidaat naar LightGBM.

Materialiseer vervolgens één brede kandidaatmatrix op een labelblind
vastgelegde kandidaat-unie. Gebruik left joins: geen complete-case filtering
op het hebben van alle modelscores. Ontbrekend is null/NaN met een reden en
beschikbaarheidsvlag, geen kunstmatig slechte nulscore. Schaal, normalisatie,
featureselectie en priors uitsluitend op de passende trainingsrol fitten.
Elke view houdt de originele query- en kandidaatnoemers zichtbaar.

3. Kandidaatgeneratie en chemische controles apart testen
-------------------------------------------------------

Bewaar de ruwe unie, massafilter, shortlist, top60 en top25 als afzonderlijke
stadia met hun hashes en recall. Meet elke generator op unieke extra waarheden,
extra kandidaten en kosten. Vergelijk rankers eerst op exact dezelfde pool;
meet daarna een afzonderlijke end-to-end-uitbreiding met een andere pool.

Harde afwijzing alleen voor bewijsbare ongeldigheid of een vooraf gevalideerd
fysisch onmogelijk geval. Isotoopfit alleen als de meting dat ondersteunt;
onbekende formule, adduct of herkomst is geen reden de juiste structuur te
verwijderen. Ontbrekende isotopen/energievelden blijven ontbrekend. Controleer
filter-false-negatives op TRAIN/DEV; querymass komt uit de meetmetadata,
nooit uit de ware doelstructuur. Bij twijfel een zichtbare brede fallback.

4. OOF-meta-ranker en officiële labels
-------------------------------------

Train de wedstrijd-ranker met y=1 voor exacte officiële metricidentiteit,
y=0 voor andere kandidaten. Verwante structuren zijn hard negatives,
geen gedeeltelijk juiste wedstrijddoelen. Eventuele klasse-/Tanimoto-hulptaken
blijven apart met eigen targets en ablaties. Alle kandidaten van één query
vormen één aaneengesloten LambdaRank-groep. Identiteiten, canonieke aliassen
en hun spectra blijven in één rol/fold. Weeg identiteiten zodat veel gemeten
spectra niet automatisch veel meer leersignaal krijgen.

OOF betekent ook upstream-veilig: een head, fingerprintmodel of calibrator
mag voor een meta-trainrij niet op die doelidentiteit geleerd hebben. Voor
fine-tuning is cross-fitting of een apart ongezien ranker-traincohort nodig.
Een stack met alleen OOF-LightGBM boven in-sample encoderscores is niet OOF.
Leg onbekende blootstelling van externe pretraining vast en rapporteer een
stratum met beperkte claim. Maak geen grote GPU-cross-fitcampagne zonder
vooraf budget/versieclaim; hergebruik geschikte bestaande rolgescheiden outputs.

Inner-DEV kiest boostingrondes en een klein vooraf vastgelegd configuratiegrid.
Outer folds meten generalisatie. Scaffold-disjuncte en instrument/adduct-
domeinproeven zijn aparte stressmetingen, geen achteraf gunstig gekozen subset.
Gebruik NDCG voor de optimizer waar nodig, maar selecteer/rapporteer de echte
MRR@25 afzonderlijk. Querygroepen zonder ware kandidaat blijven in recall en
end-to-end MRR; rapporteer hoeveel geen positieve pairwise gradiënt leveren.
Singleton-pools apart tonen: eenvoudige pools mogen kwaliteit niet verhullen.

5. Features, interacties en hogere momenten
-------------------------------------------

Begin met bestaande spectral/library/analog, FP, ICE/GL en UltraMS-scores,
massafout, neutrale verliezen en meetkwaliteit. Voeg hoogstens een vooraf
gekozen blok tegelijk toe. Concrete voorgestelde interacties:

* FP-overeenkomst x fragmentatieovereenkomst;
* UltraMS-overeenkomst x instrument/polariteit/energie-beschikbaarheid;
* librarymarge x aantal onafhankelijke modelfamilies dat dezelfde kandidaat steunt;
* neutraalverliesmatch x kandidaat-substructuur; massafout x adductzekerheid;
* familiespreiding x aantal kandidaten en dekking van de zware modellen.

Score-agreement wordt binnen een familie samengevat voordat families worden
gecombineerd. Geen elf keer gewicht voor elf sterk gecorreleerde afgeleiden.
LightGBM kan interacties leren; expliciete producten zijn een toetsbaar extra
blok, geen verplichte verbetering. Geen onbeperkte combinatorische uitbreiding.

Meet spectrale entropie en intensiteitsgewogen centrale momenten van relatieve
m/z en neutraal verlies: variantie, scheefheid, kurtosis. Leg normalisatie,
minimaal piekaantal, winsorisatie uit TRAIN en missing gedrag bij nulvariantie
vast. Modelscoremomenten gebruiken gekalibreerde familiebijdragen plus n_valid;
een grotere ruwe scoreschaal mag geen kunstmatige onzekerheid veroorzaken.

M6 is optioneel: adduct-/lading-/conformerensemble en bijvoorbeeld reactie-
energetische descriptors vereisen passende berekeningen en aparte provenance.
Een lage neutrale conformerenergie is geen direct bewijs van gasfase-MS/MS-
intensiteit. Begin met goedkope aantoonbaar beschikbare descriptors; activeer
3D/energie alleen na afzonderlijke vergelijking en gemeten kosten.
Taxonomie blijft een zachte prior met herkomst/exposure; geen aangenomen
plant- of schimmelbron uitsluitend omdat één model die kandidaat voorstelt.

6. Foutenbank, disagreement en hard-negative mining
--------------------------------------------------

Registreer na TRAIN/OOF-evaluatie per identiteit de foutsoort:
A ware structuur ontbreekt in raw union;
B aanwezig maar verloren bij filter/shortlist;
C aanwezig maar onder25;
D in top25 maar verkeerde winnaar;
E context-/canonicalisatie-/bronfout;
F model ontbreekt of runtimebudget overschreden.
Bewaar het originele bewijs, de verschillen per model en de kosten van herstel.
Een hoog disagreement toont onzekerheid, geen bewijs dat de meerderheid klopt.

Mine moeilijke foutkandidaten uitsluitend in TRAIN-folds: dezelfde formule,
isomeren, nabije massa, sterke spectrale analogie, model-onenigheid. Sluit
canonieke aliassen van de ware structuur uit als negatives. Behoud willekeurige
negatives zodat training de echte kandidaatdistributie niet geheel verliest;
leg samplingverhouding en eventuele gewichten vooraf vast. DEV bepaalt geen
nieuwe trainingslabels. Voeg nooit achteraf de ware structuur alleen aan de
pool van een nieuwe arm toe: dat maakt de recallvergelijking ongeldig.

Iedere iteratie heeft immutable ouderrun, miner-versie, trainingsmanifest,
vooraf vastgelegde wijziging en maximaal budget. Geen pseudo-labelfeedback
als ground truth en geen verspreiding van aangepaste voorspellingen als bewijs.

7. Confidence en keuze van extra rekentijd
-----------------------------------------

Leer apart P(waarheid in kandidaatpool) en P(top1 correct | huidige informatie).
Calibreer op afgescheiden identiteiten en meet Brier, logloss, ECE en vooral
risk-coverage/abstentie. Een hoge rankingmarge alleen certificeert niets.
Klassevoorspelling is niet molecuulcorrectheid. Lipide/suiker is chemische
klasse; plant/schimmel is herkomst en kan overlappen. Maak aparte multi-label-
taken met unknown in plaats van één geforceerd exclusief label.

Acties zijn: goedkope route behouden, extra scorer uitvoeren of kandidaatpool
uitbreiden. Leer hun verwachte MRR-winst en kosten uit TRAIN/OOF-cases waarop
alle betrokken routes zijn uitgevoerd; anders ontstaat selectiebias.
Gebruik geen features van een zwaar model om vóór dat model te beslissen.
Meet routerkosten, transfer, end-to-end walltime en GPU-seconden naast MRR.
Kies bijvoorbeeld maximale verwachte delta-MRR per extra seconde onder een
vast budget. Drempels worden op aparte calibratie vastgelegd en daarna getoetst.
CPU-exit blijft uit totdat de onafhankelijke risico-eis echt gehaald is.

8. Proeven en beheerste zelfverbetering
---------------------------------------

E0 exacte productie/baseline-uitvoer en vaste kandidaatmatrix reconstrueren.
E1 baseline + één beschikbaar kanaal, family-aware OOF-ranker.
E2 E1 + vooraf vastgelegde interacties/momenten.
E3 E1 + TRAIN-hard-negatives (dus geen cumulatieve vermenging met E2).
E4 gezamenlijke bestudeerde blokken; leave-one-family-out-ablaties.
E5 aparte uncertainty/routing-proef: vaste cheap, vaste full, router.
E6 optionele nieuwe kandidaatgenerator; ranking en dekking apart.

Leg vóór iedere proef primaire metric, minimale relevante verbetering,
on-inferioritymarge voor routing, bootstrap op identiteit/scaffold, controles,
maximaal aantal configuraties en stopregel vast. Niet na uitslagen aanpassen.
Meerdere DEV-proeven blijven exploratie. Een eerder geopende BLIND/holdout
kan niet opnieuw als verse onafhankelijke bevestiging worden aangevoerd.
Een nieuwe bevestigingscohort mag alleen aantoonbaar ongezien zijn; ontbreekt
die, rapporteer dat en verlaag de claim. COMPETITIE-testlabels worden nooit
teruggevoerd in mining/training; leaderboardwaarden zijn geen trainingslabels.

De controller mag voorstellen, TRAIN-mining, geplande jobs en rapporten
coördineren. Hij promoot niet autonoom via dezelfde DEV-score. Promotie vergt
frozen artefacts, onafhankelijke bronreview en bestaande releasegates. Houd
een champion en een rollbackbare challenger; geen ensemble-updates tijdens
één Kaggle-inferentierun. Versiegrenzen blijven gelden: geen V40 zonder een
geauthenticeerde COMPLETE V39-score van ten minste0.390.

9. Opslag en uitvoervolgorde voor Claude-integratie
--------------------------------------------------

P0 Inventariseer daadwerkelijke scores/embeddings, exposure en contexts per
model. Lever joint_matrix_inventory.json: aantallen queries, kandidaten,
missings, joinbotsingen en bronbinding. Geen gecertificeerde gezamenlijke
matrix veronderstellen omdat losse JSONs/embeddings bestaan.
P1 Implementeer adapters en labelvrije Parquet-matrix met remote CPU-contracten:
orderinvariantie, duplicate rejection, identiteitsroles, missingness, gelijk-
blijvende pools en querynoemers. Wijzig bestaande symbols pas na GitNexusimpact.
P2 Gebruik eerst het reeds afgeronde engine2-rankerrapport als nulmeting;
voeg nieuwe heads uitsluitend via het upstream-veilige OOF/rolecontract toe.
P3 Bouw foutenbank/miner en één vaste hard-negative-proef; parallel alleen
onafhankelijke CPU-voorbereiding, geen duplicaat-GPUtraining.
P4 Calibratie en router na echte identificatiemetrics; meet volledige keten.
P5 Freeze, onafhankelijke review, offline Kaggle-rerun, canonieke guard,
bouwer/indiener en live slotclaim. Geen dagelijkse byte-identieke fillers.

Gebruik de bestaande tracking.py/VERSIONS.json/CSV en receiptregistry als
bron van waarheid. MLflow mag later als optionele index erbij, geen tweede
strijdige registry en geen infrastructuurblokkade vóór de eerste vergelijking.
Log datasethashes, splits, exposure, models/weights, feature-schema, code,
configuratie, random seeds, kandidaatnoemers, metrics/CI, CPU/GPUtijd,
falende stappen en officiële receipt/status apart. Registratie van een
proefplan is geen training en een COMPLETE kernel is geen kwaliteits-GO.
Werk het paper bij met elk gunstig én ongunstig resultaat; volledige PDF-
validatie alleen claimen na daadwerkelijk renderen.

Active learning is een latere optionele onderzoeksstap: alleen verifieerbare,
publiek toegestane TRAIN-data/experimentele bevestiging kan labels toevoegen.
Menselijk akkoord met een modelvoorspelling is geen nieuwe meting. Geen
competitiespectra of privétestgegevens naar externe expert/API versturen.

10. Eerste echte feedback op de afgeronde engine2-ranker
------------------------------------------------------

Het opgehaalde ranker_report.json is TRAINED_UNPROMOTED, 810s CPU,32 bomen.
DEV-all MRR0.92459; holdout-all0.94305, conditional0.98358. Dit zijn géén
CASMI-leaderboardcijfers: de gemiddelde holdoutpool is1.19 kandidaten met
184 informatieve queries op995. Rapport en review staan onder
experiments/closed_learning_loop_20261206. Geen nieuwe holdoutrun gestart.

De rapportaudit levert meteen twee concrete eisen voor de leerloop op:
random_expectation0.93189 is conditioneel en mag niet met DEV-all0.92459
worden vergeleken; de passende DEV-conditional is0.98367. De boolean
beats_all_controls vergelijkt echter alleen massa/FP/shuffle en heeft geen
gepaard random-interval. De geschreven all-controls-gate is dus niet volledig
aangetoond. Daarnaast resamplet paired_bootstrap queryrijen, geen canonieke
identiteitsclusters. De herhaalde views moeten in toekomstige intervallen
samenblijven. Audit de bevroren outputs waar mogelijk; verricht geen nieuwe
modelselectie op de inmiddels geopende holdout. Eerst deze bewijsgaten en
echte inferencepariteit oplossen vóór enig voorstel tot competitiepromotie.
