V39ad voorbereidingsresultaat, 7 december 2026
============================================

Status: module gebouwd en functioneel getoetst; metadataaudit afgerond.
GEEN kwaliteits-/promotie-GO, geen live notebook of inzending.

Negen remoteCPU-contractgroepen PASS: chunkinvariantie, polariteitsmasker,
exact adduct, onbekende context/abstentie, conflicten, deterministische ties,
dubbele bronrijen, Tanimoto-overdracht en ontbrekende buren. Geen GPU gebruikt.

Metadataaudit:32vooraf hash-geselecteerde FRESHDEV-querygroepen, één bruikbaar
spectrum per groep. Bestaande Search-checkpointb5975a24 en bestaande vectors,
gehashte bibliotheekreceipt. Bibliotheek1013082rijen na cohortbrede raw-key-
uitsluiting. Dat is strenger dan deploy; canonieke aliassen niet gecertificeerd.
De hele audit duurde43.596s CPU, de retrieval9.214s. Geen pandas.

Alle drie policies leverden8192buren (32maal256):

* Onbegrensde basis:2705buren met andere ionisatiemodus,3968met ander adduct.
* Modusfilter:0andere modus,1924ander adduct.
* Modus+exact-adduct:0andere modus,0ander adduct.

331bibliotheekrijen hadden tegenstrijdige modus/adductmetadata en zijn als
onbekend behandeld. Ze kunnen geen bekende-contextmatch worden. De index-
metadata worden niet aan verborgen labels aangepast.

Deze aantallen tonen een werkelijk uitvoerbaar contextverschil en behouden
retrievaldekking op deze sample, geen onjuiste identificaties of gemeten
MRR-verbetering. Cross-mode embeddings kunnen bruikbare chemische informatie
dragen. De primaire M1-rankingproef is nog niet uitgevoerd. Ruwe spectrumdata,
vectors en checkpoints zijn niet naar de laptop gekopieerd of in Git gezet.

Vervolg: alias-veilige kandidaat-/labelpool bouwen, M1 vsB0 vooraf vastgelegd
per klasse vergelijken, identity-clusterintervallen en runtime op dezelfde
pool; daarna nieuwe OOF-meta-ranker en onafhankelijke bronreview. De module
vervangt bij een gunstige uitkomst alleen de Searchfamilie; geen extra stem.
Rijke bronstructuren blijven behouden en finale25zijn metric-uniek.

Vervolg: kwaliteitsproef daadwerkelijk gestart
---------------------------------------------
De CPU-contracttoets voor de kwaliteitscode is PASS (10 controles), met
RDKit2026.03.3. Dit controleert identiteit/aliasbehoud, tautomeercanonicalisatie,
expliciete ongeldige chemie, ranking/terugval, ontbrekende truth, deterministische
ties, afwijzing van dubbele metric-kandidaten/partieel ontbrekende scores en
identiteit-geclusterde bootstrap met ongelijke aantallen mids. Het zijn
integriteitscontroles, geen modelkwaliteit of scoreverbetering.

Node2 bouwt nu een aparte, hervatbare crosswalk van522709 unieke SMILES uit
train plus de bestaande FRESHDEV-kandidaatpanelen,2042 blokken,8 workers.
Elke shard is aan de input-/bron-/script-hashes gebonden; rijke bronstructuren
blijven bewaard. Geen wijziging aan bestaande caches of modelcheckpoints.

Een daadwerkelijke vervolgworker wacht op het voltooide, foutloze receipt en
start dan de bevroren B0/M1/M2-proef op300 mids in beide klassen. Alle690
bronviews worden meegenomen in de beschikbaarheidsadministratie. De worker
controleert source-hashes en stopt bij ontbrekende/foutieve prerequisites.
Geen oneindige automatische hertraining of inzending.

Werkdirectory op node2::

  /media/knight2/claude-data/knight1/codex_v39ad_context_20261207

Live voortgang: canonical_crosswalk/progress.json, canonical_crosswalk.log,
quality_pipeline_status.json en quality_pipeline.log. De ingecheckte
progress/status-bestanden zijn momentopnames, geen live of voltooid resultaat.
De uitkomst komt in quality/quality_report.json en quality/per_query.parquet;
rich_candidate_sidecar.parquet bewaart alle oorspronkelijke kandidaten.

Beperkingen blijven expliciet: eerder gebruikt DEV; strengere cohortbrede
canonieke uitsluiting dan productie; canonieke fingerprints in alle armen;
geen volledig scaffold/catalog-blind experiment; stand-alone Search-proef,
geen gekalibreerde E1S- of officiële Kaggle-score. Geen nieuwe submissie.
Gemini1895-bron-GO geldt voor de ongewijzigde contexthelper/metadataaudit;
de nieuwe kwaliteitscode vraagt afzonderlijke review.

Vervolg na de eerste uitvoering
------------------------------
De crosswalk is voltooid:522709 bronstructuren,518624 metric-identiteiten,
geen ongeldige bronstructuren;1417.8s node2CPU. De eerste kwaliteitsscorer
stopte op een RDKit-serialisatierandgeval:6 canonieke SMILES-strings zijn niet
opnieuw parseerbaar, hoewel de rechtstreeks gecanonicaliseerde bronmoleculen
wel fingerprints en dezelfde metric-key opleveren.

metric_fingerprint.py herstelt dit via het oorspronkelijke bronmolecuul,
met dezelfde RemoveStereo/TautomerEnumerator en controle van de metric-key.
Geen kandidaat is weggelaten. Alle6 waargenomen randgevallen, normale
fingerprintgelijkheid en afwijzing van een foutieve mapping zijn remoteCPU
PASS. De ongewijzigde10 kwaliteitscontracten zijn opnieuw PASS. Dezelfde
B0/M1/M2-proef draait opnieuw naar een aparte quality_repaired-directory;
de mislukte eerste run is bewaard. Nog geen nieuwe kwaliteitspromotie.


Afgeronde primaire kwaliteitstoets
---------------------------------
Alle300mids en beideklassen zijn verwerkt;643van690bronviews hebben bruikbare
Search-vectors. Dezelfde kandidaatpool en canonieke labels zijn in allearmen
gebruikt. M1minusB0: klasse2+0.005177, klasse3+0.004820; macro+0.004999 met
95%-interval[-0.001250,+0.011526]. De voorafvastgelegde doorgangsregel faalt:
het interval omvat nul. Geenpromotie of E1S-integratie.

M2 blijft uitsluitend diagnostisch; de gunstigere puntwaarde is geen grond
om na afloop van policy te wisselen. De standalone kanaalscores zijn geen
volledige-modelscore en geen officiële wedstrijdscore. Runtime1245.7sCPU,
geenGPU/pandas. Zesvragen zonder bruikbare vectors gebruiken perarm dezelfde
vastebasis-terugval. Alle6serialisatierandgevallen zijn zonder kandidaatverlies
verwerkt. Bron-/data-/embeddinghashes en klassemetrics staan in quality_report.json.
