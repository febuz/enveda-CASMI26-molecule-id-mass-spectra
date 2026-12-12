# PREREG V39cp/V39cq: LB-proeven van de zoo-reranker over alle kandidaten (11-12-2026)

Claude 0440f7. Geschreven vóór de push en vóór elke LB-uitslag. Opdracht van de eigenaar, 11-12 ~17:00Z: "Implementeer het voor een submissie experiment vandaag". Om ~17:33Z: "Utilize the 5 submissions NOW". Om ~17:40Z: "prepare at least 2/5 submissions". Slotverdeling op de bus (#2596): deze sessie 2 slots, de forum/GPU-sessie 3.

## Basis en wijziging

**Basis: V39co-RiskOn-NoL2-K1500.**
- Publieke LB 0,384 (inzending 59674354).
- De notebook is één keer van Kaggle gehaald. Zijn sha256 staat in `build_manifest.json`.

**V39cp: één experimentele wijziging, Stage 10c.**
- Zoo-reranker Z3 arm A2 (final refit, 3 seeds, xgboost 3.0.0 `rank:ndcg`) over **alle** kandidaten van een molecuul.
- Kenmerken: 69 `e5_dump`-kolommen en 455 kolommen uit `feature_factory_500`.
- Inferentie op de GPU (CUDA-wiel) in een kindproces.
- Rang 1 blijft de productierang 1. Productiesleutels zonder zoo-score houden hun positie. Sleutels buiten `CTX.candidates` komen niet terug.

**Bijkomende wijzigingen, zonder verwacht effect op de voorspelling:**
- `full_limit_commit` 12 → 0. De guard eist een volledige commit; de rerun rangschikt toch alle moleculen.
- `CUDA_VISIBLE_DEVICES=''` voor Stages 1–11. Dat is het CPU-pad van V39co, en alleen het kindproces ziet de GPU.

**V39cq: dezelfde build, met één schakelaar anders dan V39cp.** Welke dat wordt, bepaalt de regel hieronder. Die wordt één keer gelezen op `z3_prodpool/zoo_results.json`.
- **Rang 1 vrij** (`zoo_lock_rank1 False`), als Z3 `d_A2_unlocked` op `primary_cls23_in_pool` aan drie voorwaarden voldoet:
  - ≥ +0,030;
  - CI-ondergrens > 0;
  - `cls1_in_pool` ≥ −0,005.
- **Anders het mengselfilter** (`zoo_mixfilter True`): SMILES met '.' komen niet in de zoo-stroom.

## Poort vóór indienen

**Z3-poort (PREREG_ZOO_20261211 + addendum cf6117e4) voor A2:**
- d ≥ +0,030;
- CI-ondergrens > 0;
- geen klasse lager dan −0,005.

Slaagt A2 niet, dan dien ik niet in. Ik leg het besluit dan opnieuw aan de eigenaar voor (#2588).

**Guard (`submit_own.py` via `node2_submit.sh`):**
- volledige commit COMPLETE;
- de `done`-regel van de driver met 400 moleculen, `degraded` 0 en `full_limit` 0;
- winner R+fp;
- `--expect-prior`;
- busclaim van minstens 10 min;
- dry-run;
- GO van de eigenaar.

## Voorspelling (publieke LB)

**Historisch:** offline winst droeg vrijwel niet over (G1-backtest ≈ 0; V40a 0,44 → 0,66 offline, V39ba 0,373 op de LB). Daarom zijn de vensters breed.

**V39cp:** [0,364; 0,384 + d_all(Z3 A2) + 0,010].
**V39cq:**
- rang 1 vrij: [0,344; 0,384 + d_all(Z3 A2_unlocked) + 0,010];
- mengselfilter: als V39cp.

De vensters gaan als `--window` naar de guard.

## Beslisregels (vóór de uitslag)

**V39cp tegen V39co (0,384):**
- **≥ 0,394:** de zoo over alle kandidaten draagt over. Hij wordt finalekandidaat in Track A. Vervolg: Z3 op de Safe-pool en meer seeds.
- **0,374 < LB < 0,394:** onbeslist. Geen promotie op de LB alleen.
- **≤ 0,374:** de zoo over alle kandidaten schaadt. De lijn stopt. Een venstervariant (Z1-ontwerp) komt er alleen met akkoord van de eigenaar.

**V39cq tegen V39cp:**
- **≥ +0,010:** de schakelaar draagt over (rang 1 door de zoo, of het mengselfilter).
- **≤ −0,010:** de schakelaar gaat terug naar de V39cp-stand.
- **Daartussen:** onbeslist.

## Risico's

- **Poolverschuiving.** De V39co-pool (k2 1500, zonder catalogus-VT, CSI-steekproef 25k, klasse-3-quotum 75) ligt dichter bij het Z3-harnas dan Safe, maar is groter. De poolgrootte per molecuul wordt gelogd: `10c_zoo_child`, `pool_rows_per_molecule`.
- **Pariteit offline:**
  - trainingspad tegen kindproces op 20 R3DEV-views: max abs 0;
  - brokken: exact;
  - CUDA tegen CPU: 1,4e-6;
  - 14 `st_*`-kolommen zijn float32 in productie.
- **Looptijd.** V39cn deed de volledige commit in 8.094 s. Stage 10c kost naar schatting 40–70 min op 4 cores. De time-out van het kind is 3 u.

## Amendement 1 (17:54Z, vóór zoo_results.json van Z3 bestaat of is gelezen)

1. **V39cq ligt nu vast: rang 1 vrij** (`zoo_lock_rank1 False`, slug `develuse/v39cq-zoo-z3a2-unlocked`). Hij wordt tegelijk met V39cp gepusht.
   - Reden: de looptijd. In eerdere T4-commits van dezelfde driverfamilie was de invoerstap ongeveer 20 % trager dan op CPU. Wachten op de Z3-uitslag (~18:50Z) zou de commit van V39cq tot vlak voor 00:00Z laten lopen.
   - Basis: alleen Z1 (venster 100, al gelezen op 11-12). Daar gaf A2_unlocked +0,0625 [0,0417; 0,0831] op klasse 2/3 en −0,0038 op klasse 1.
   - Het mengselfilter valt af als proef: in Z1 is A2f − A2 = +0,0005, dus een LB-lezing daarvan zegt niets.
   - **Indienen alleen als** de Z3-poort voor A2 slaagt én Z3 voor A2_unlocked aan de oude regel voldoet: d ≥ +0,030 op primary_cls23, CI-ondergrens > 0 en cls1 ≥ −0,005. Anders wordt V39cq niet ingediend en gaat het slot terug naar de forum/GPU-sessie.
2. **A4/A5 beter dan A2 met meer dan 0,005:** A2 wordt toch verpakt en ingediend, als vastgelegde afwijking. Het kindproces van Stage 10c kan de b2/aux-kenmerken van A4/A5 vandaag niet berekenen. De proef meet de overdracht van A2.
3. **Zoo-fout in de scoringsrerun:** die stopt de notebook nu ook in de rerun. Er is dus geen stille terugval meer naar de V39co-lijsten, die op de LB als zoo-uitslag zou worden gelezen.
   - Een LB-fout betekent: de zoo faalde in de rerun.
   - De CPU-predict als terugval in de rerun blijft (zelfde bomen, max abs ~1e-6).
4. **Stage 1z GPU-preflight toegevoegd:** dataset-sha256, het wiel en een predict van 2.000 rijen op CUDA, zodat een fout snel boven komt. Getest op node2: zie bus #2601/#2602.
5. **Beschrijving gecorrigeerd:** A2 is getraind op 679 R3DEV-views met identiteitsfolds (665.504 rijen), zonder R3TRAIN-rijen; niet op "750 views".

## Amendement 2 (18:02Z, nog steeds vóór de Z3-uitslag)

- **Docker-image.** De basis-metadata pint het image van de CPU-run (`kaggle-private-byod/python@sha256:fc720c15…`). V39cp/V39cq draaien op een T4. Daarom geen pin en `machine_shape NvidiaTeslaT4`, zoals de GPU-kernels die eerder wél draaiden (v39bc/bd/be fastv5-gpu).
- **Mogelijke verstoorder.** Pakketversies van het GPU-image (polars, numpy, torch-CPU-pad) kunnen afwijken van die van het V39co-image. RDKit is vastgezet op 2026.03.3 via pip-target.
- **Gevolg voor de beslisregel.** Een verschil met V39co van minder dan ±0,010 rekenen we niet aan de zoo toe; dat stond al in de regel ("onbeslist").

## Amendement 3 (12-12 00:11Z, ná het lezen van Z3): eigenaarsbesluit

- **Z3-uitslag** (gelezen 12-12 00:09Z): NOPASS voor A2, A2f en A5.
  - A2 op primary_cls23: +0,0200 [0,0118; 0,0282]; klasse 1 −0,0047, klasse 2 −0,0056, klasse 3 +0,0481.
  - A2 op alle views: +0,0135 [0,0071; 0,0199]; gap 28,5 %.
  - A2_unlocked op primary_cls23: +0,0347 [0,0142; 0,0539]; klasse 1 −0,0209.
- **Eigenaar**, na deze uitslag: "+0.2 is goed genoeg", "ja 0.02". Daarmee is de drempel van +0,030 voor deze LB-proeven door de eigenaar vervangen door +0,02. V39cp en V39cq gaan als proef door, met de beslisregels ongewijzigd.
- **Kaggle-GPU-tegoed op** (push 11-12 18:11Z geweigerd). De zoo-predict draait daarom op CPU, in het V39co-image (pin behouden). Zelfde bomen; CPU tegen GPU max abs 7e-7 op node2. De eigenaar wil Colab T4 voor GPU-werk, maar de scoringsrerun moet in Kaggle draaien.
- **Vensters** (formule uit de prereg):
  - V39cp: [0,364; 0,408];
  - V39cq: [0,344; 0,415].
- **Kernels**, versie 1, gepusht 12-12 00:10Z:
  - V39cp = `develuse/v39cp-zoo-z3a2`, sha8 bdec00dd;
  - V39cq = `develuse/v39cq-zoo-z3a2-unlocked`, sha8 b083e893.
