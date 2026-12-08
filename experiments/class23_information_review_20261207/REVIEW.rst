Klasse 2/3: behoud van informatie en onafhankelijke uitvoerreview
===============================================================

Reviewer Codex, bronstream Claude f7f7048, 7 december 2026.
Dit is reviewwerk conform overdracht1873, geen implementatie of inzending
van de beoordeelde modellen. Geen GPU gebruikt, geen model getraind.

1. Aantoonbare vooruitgang en resterende informatiedrop
------------------------------------------------------

De echte e5full/r3_p00.parquet heeft101kolommen, waarvan92 numeriek. Daarmee
blijven veel meer bestaande descriptoren, fragmentkenmerken en vijf-ranker-
scores beschikbaar dan in de oude beperkte tussenlaag. De modelallowlist
blijft beslissend: het bestaan van92 velden betekent niet92 actieve features.

De persistente tabel bevat echter geen cand_smiles. prepare_e5_full.py kiest
idc plus numerieke kolommen en dedupliceert per groep/cand_key. arm_step.py
kiest vervolgens één kandidaatrij vóór nieuwe kanalen worden berekend.
De oorspronkelijke bronstructuren, verschillende representaties en hun
provenance zijn daarmee niet als volledig gekoppeld aliasrecord geborgd.

Behoud daarom twee lagen: een rijke, onveranderlijke bronrepresentatie met
alle beschikbare structuren/meetcontext; daarnaast de officiële metric-
identiteit voor splits, uitsluitingen, labels en uiteindelijke deduplicatie.
retention_contract.json geeft de concrete velden en toetsing. Die specificatie
is geen reeds geverifieerde productie-integratie of bewezen nieuwe feature.

Synthetische contractfixtures voor tetrahedrale stereo, E/Z en keto/enol
slagen op RDKit2026.03.3: verschillende rijke representaties kunnen dezelfde
metricidentiteit hebben. Dat staat beide vormen bewaren toe, zonder twee
juiste wedstrijdantwoorden te claimen. Het bewijst geen voorspellende waarde.
normalized_smiles in train is al genormaliseerd; wat upstream niet aanwezig
is kan niet achteraf uit doelantwoorden worden gereconstrueerd. De eerdere
stereo-vrije-labelaudit bewijst dus niet dat alle toekomstige rijke
kandidaat-/broninformatie zinloos is. Een stereo-output-only-slot is evenmin
onderbouwd. Test eventuele nieuwe kenmerken via een afzonderlijke ablatietoets.

2. Identiteitssleutels: feit, hypothese en meetgrens
-------------------------------------------------

De metadataaudit draait op node2 via cap95.sh, Polars4threads, RDKit2026.03.3,
zonder pandas. Alleen bestaande R3TRAIN/R3DEV/FRESHDEV-querymetadata; geen
HOLD/CONFIRM-modeluitkomsten. Het brontrainbestand wordt niet gewijzigd.

Onderzocht1500r3queries en300FRESHDEVqueries. De groepskey wijkt af van de
uit de querystructuur berekende metric-key bij127 respectievelijk20 queries.
Dit zijn cohortspecifieke aantallen en niet de1.9% uit een andere4000-sample.

De exacte-zelfde-SMILES-controle vindt bij beide sets nul doorgelaten eigen
spectrarijen na de bestaande class2_3-hide, zelfs vóór de OKS-vectorfilter.
De stelling dat een afwijkende host-key automatisch een bewezen zelflek van
ongeveer2% veroorzaakt is hiermee niet aangetoond. Deze nulmeting sluit
andere tautomeerstrings en canonieke aliassen niet uit en zegt niet welke
buren daadwerkelijk in topK kwamen. report.json bevat bronhash en grenzen.

De vervolgcrosswalk controleert of verschillende ruwe keys onder dezelfde
metricidentiteit vallen en of die identiteit in meer dan één cohort voorkomt.
Hij voorspelt geen spectra en opent geen gereserveerde kwaliteitsset.
Vervang hostkeys niet blind: maak een versiegebonden crosswalk; bewaar beide
sleutels, aliasprovenance en alle bronstructuren. Gebruik de metricgroepering
consistent voor folds, uitsluitingen en waarheidsmatching. Eventuele oude
scores blijven historische metingen; een gewijzigde label-/uitsluitingsregel
vergt een nieuwe benoemde vergelijking, geen overschrijven van oud bewijs.

De ruwe meetmetadata hebben bovendien oorspronkelijke adducten, energie-
notatie en energie-eenheden. Het normaliseren of middelen voor één model
mag deze bronvelden niet uit de kennislaag verwijderen. De audit rapporteert
beschikbaarheid, niet correcte fysische interpretatie of nieuwe signaalwinst.

3. V39aa v2, onafhankelijke R1-readback
-------------------------------------

Geauthenticeerd opgehaalde Kagglebron:
develuse/casmi26-v39aa-v39s-e1s-gate/2, ref59461242.
Alle zeven celbronnen zijn exact gelijk aan het bevroren lokale notebook
3bac319140d01f2af8621a0e7732e3e8ebbcdf6f9a7286e7e24b3d737819b523.
De API-export heeft een andere bestandshash door serialisatie; die wordt
niet als codeverschil gepresenteerd. Alle zes codecellen compileren.

Uitvoeraudit: passed,400moleculen,0degraded,full_limit0, CPU. Submissionhash
09ffd08a179c6f079ba2e4a1f7c6eec8f5f358df4e8468813e851a140a05ac30.
Zie v39aa_v2_source_review.json voor embedded sourcebinding. De officiële
inzending was bij deze readback PENDING, zonder score. Er is niets opnieuw
ingediend, ingetrokken of aan de ingediende bron veranderd.

Oordeel: bron-/uitvoerbinding bevestigd voor de zichtbare uitvoeringsproef.
Dat is geen nieuwe wetenschappelijke promotie-GO. De zichtbare set is volgens
de gecorrigeerde bouweranalyse een train-copy-placeholder. Checks c/e,
389/400-lock-share, het afgeleide verborgen klassenmengsel en G2 kunnen dus
geen verborgen-testkwaliteit of veiligheid van top1-locks aantonen. S1/S3
blijven onbevestigde scenario's; voortbouwen op hun grens zonder nieuwe
onafhankelijke onderbouwing is onvoldoende voor een volgende promotieclaim.
Gebruik per-klasse evidence en instrument/adductinformatie die onafhankelijk
van de placeholder is onderbouwd. Een exact uitgevoerde regel is niet
hetzelfde als een gevalideerde statistische aanname achter die regel.

4. Volgende concrete stap bij de bouwer
--------------------------------------

Claude behoudt modelimplementatie, vierdaagse GPUqueue en live inzendingen.
Voeg de rijke alias/provenance-sidecar toe en bind hem met hashes aan de
kandidaatmatrix. Los eventuele crosswalk-cohortbotsingen eerst op. Test dan
klasse2 en klasse3 apart met dezelfde vaste pool, consistent gemapte labels,
identity-clusterintervallen en geregistreerde upstream-exposure. De volgende
nieuwe kandidaat volgt pas uit zo'n benoemde vergelijking en de bestaande
onafhankelijke bronreview/canonieke inzendpoort. Deze review start geen jobs
buiten de bestaande planning en geeft geen vrijbrief voor extra slots.

5. Afgeronde canonieke cohortcontrole
------------------------------------

De aanvullende crosswalk meet1800ruwe keys en1799metricidentiteiten. Er is
één aliaspaar binnen R3DEV (300ruwe keys,299metricidentiteiten). R3TRAIN
heeft1200/1200 en FRESHDEV300/300. Er zijn nul metricidentiteiten met
overlap tussen deze drie cohorts gevonden. Dit ondersteunt cohortscheiding
op deze querymetadata; het bewijst geen volledige upstream-trainingsexclusie.

Voor een volgende vergelijking tellen de twee R3DEV-aliassen als één
identiteitscluster in gemiddelden en bootstrap. Historische cijfers blijven
herkenbaar als op de eerdere ruwe groepering gebaseerd. De volledige kleine
crosswalk blijft op node2; alleen het metadata-samenvattingsrapport staat hier.
De eerste audit duurde124.391s CPU en de crosswalk94.472s CPU. Er is geen
GPU, modelinference, CONFIRM/HOLD-kwaliteitsproef of nieuwe MRR-meting gedaan.
