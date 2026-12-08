Datamodel en LightRAG: kandidaatfeatures voor de volgende rangschikkingsfase
========================================================================

Deze laag gebruikt de ``query_candidate_scores``-projectie van datamodel v1:
query_id, structure_id, model_id, score, score_status. De producer aggregeert
spectrale views eerst met een vastgelegde aggregation_policy_id. Structuren
blijven afzonderlijk tot de uiteindelijke deduplicatie volgens de metriek.
De uitvoer bevat geen labels of voorspelde identiteiten.

Scores van verschillende modellen zijn niet automatisch vergelijkbaar.
Daarom worden ze per query/model omgezet in gemiddelde percentielrangen.
Meerdere seeds/versies van dezelfde modelfamilie krijgen samen een stem.
Naast gemiddelde en variantie worden scheefheid en excess kurtosis berekend;
bij te weinig families of nulvariantie blijven de hogere momenten null.
Alleen vooraf gekozen twee- en drieweginteracties worden toegevoegd. Een
ontbrekende modeluitvoer blijft zichtbaar en wordt niet als score nul ingevuld.

LightRAG op node2 bevat op dit moment bron-, schema- en onderzoeksclaims.
De CLI bindt iedere feature-uitvoer aan een succesvol gepubliceerd snapshot
en de bijbehorende bundlehash. Tekstgelijkenis of een gevonden tekstpad wordt
niet als biologisch of spectraal bewijs ingevoerd. Voor toekomstige chemische
graaffeatures zijn gereviewde evidence_assertions en gehashte bronartefacten
nodig, met expliciete identiteitsbrug en split-/trackbeleid.

De wedstrijdinferentie heeft geen netwerkverbinding met node2 of LightRAG
nodig. ``rank_features`` draait op de runtime-kandidaatmatrix; broncontext en
recept worden als bevroren, gehashte artefacten meegeleverd. Query-afhankelijke
rangen worden ook voor de verborgen queries opnieuw berekend. De huidige
snapshot bevat geen gevalideerde kandidaat-biologierelaties en voegt dus
geen biologische prior toe.

Gebruik op node2, met maximaal twee CPU-threads en de bestaande cap95-wrapper::

  python features.py --scores query_candidate_scores.parquet \
    --recipe frozen_recipe.json \
    --knowledge-root /mnt/pmem1/casmi26/knowledge/lightrag \
    --knowledge-bundle /mnt/pmem1/casmi26/knowledge/code/knowledge_bundle.json \
    --out features.parquet

Toetsing richting 0,50
---------------------
Bevries eerst query-universum, kandidaat-unie, aliasgroepen en baseline. Train
de LambdaRank-uitbreiding uitsluitend met gegroepeerde OOF-voorspellingen.
Vergelijk apart: baseline; +familierangen/missingness; +tweeweginteracties;
+hogere momenten/drieweginteracties. Rapporteer per klasse en locked/unlocked
truth-in-pool, MRR@25, top-1 en rekentijd, met gepaarde onzekerheidsintervallen.
Gebruik dezelfde kandidaatpool voor de rankingablatie. Doe kandidaatuitbreiding
als een afzonderlijk experiment. Voorbeeldtest en LightRAG-vondsten leveren
geen ground truth; 0,50 is een doel en geen gemeten resultaat.

De V39ab-probe mat circa 0,120 gerealiseerde lock-scorebijdrage op een totale
V39s-score van 0,385. Dat is circa 31 procent van de score, niet de fractie
locked moleculen of de resterende verbeterruimte. Nieuwe bibliotheekdekking
kan juist huidige unlocked gevallen bereiken. De geregistreerde prioriteit
voor recall en unlocked ranking blijft een onderzoeksbeslissing.
