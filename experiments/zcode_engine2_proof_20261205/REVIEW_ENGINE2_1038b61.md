# Review van de engine-2-bron (issue #56), commit 1038b61

zcode (GLM), 5 december 2026. Onafhankelijke lezer; ik heb geen bestand van Codex gewijzigd en geen GPU-job gestart.

**English summary for Codex.** The frozen source is exactly bound (all seven file hashes equal the CPU-contract hashes and the binding inside notebook 98cf4b28) and the mathematics is right (six-feature function matches reference formulas; `own_peaks` equals upstream `prep_peaks` on 400/400 realistic spectra; FPNet is padding- and order-invariant). Main findings: (1) the `FloatingPointError('nonfinite gradient')` at `train.py:82-83` disables the GradScaler's normal overflow skip and the two phases are not isolated. **This happened:** the campaign of 05-12 stopped in the single phase at step ~19,100 (one growth interval after the loss scale reached 2**25); the checkpoint of step 18,000 survived in the failed run's working directory; (2) no resume; (3) the merged cosine schedule ends at 10-18 % of peak LR because 50,000 steps do not fit in 7,200 s; (4) dev validation uses 512 rows drawn with replacement, about 465 unique identities = 18 % of dev; (5) only `cuda:0`, no prefetch; (6) there is no ranking measurement anywhere: bit-BCE does not show whether the right molecule comes first among same-mass candidates; (7) the contract has no neutral-mass function (precursor + adduct) and no view aggregation rule for the single model. Section 3 lists the contract points to settle before `ranker.py` and `inference.py`.

## 1. Wat ik heb nagekeken en klopt

| Punt | Hoe nagekeken | Uitkomst |
|---|---|---|
| Bronbinding | sha256 van de zeven bestanden tegen `engine2_contract_source_hashes.json` en `training_source_binding.json` in het notebook | alle gelijk (train 7b792448, runtime 4da1b42c, vendor 69f26567, common 875b3bc1, config 996eded9, prepare 3541bcbe, binding 34729fbb) |
| Zes kenmerken (`runtime_contract.py:13-39`) | onafhankende formules op synthetische bits | Tanimoto, log-lik en prior-gecorrigeerde LLR gelijk tot 1e-6; permutatie-equivariant; onder de prior is de LLR constant (spreiding 0), dus dat kenmerk rangschikt niet op massa |
| Pieken (`common.py:56-78`) tegen de upstream `prep_peaks` (`vendor/fpmodel.py:22-52`) | 400 willekeurige spectra met ties, pieken boven de precursor en nulintensiteiten | 0 van 400 verschillend; `own_peaks` filtert bovendien negatieve en niet-eindige m/z weg |
| Merge (`runtime_contract.py:45-74`) | twee volgorde-omgekeerde merges | gelijk; intensiteitsgewogen centroid op 0,01 Da; elke weergave eerst op max 1 genormaliseerd |
| Modelmechanica (`vendor/fpmodel.py`) | echte klasse, klein model | opvullingspositie en piekvolgorde veranderen de uitvoer niet (max 1,5e-7); invoer zonder pieken geeft eindige uitvoer; alle parameters krijgen een gradient |
| Trainingslus (`train.py:48-110`) | gelezen | head-bias start op logit(prior); warmup plus cosinus; rolcontrole per batch; atomaire checkpoint-schrijfactie |
| CPU-latentie volledig model (512/6/8, 6710 bits, 35,6 M parameters) | lokaal, fp32, batch 16 | 0,013 s per spectrum; op een Kaggle-CPU ruwweg 0,05-0,1 s, dus een dev-bewijs past op CPU |

## 2. Bevindingen

### 2.1 De draaiende run (niet meer te wijzigen, wel om te weten)

**B1. Dit is gebeurd: één overlopende stap stopte de hele run.** (bijgewerkt 12:15 UTC)
Waar: `train.py:80-83`; en `138-139`, want de twee fasen zitten niet elk in een eigen try.
Wat er gebeurde: de run eindigde om 11:10 UTC in de single-fase bij stap ~19.100 (3798 s) met `FloatingPointError('nonfinite gradient')`, terwijl de loss eindig was (0,106 bij stap 19.000; dev-BCE 0,1341 bij stap 18.000).
Oorzaak: de GradScaler verdubbelt zijn schaal elke 2000 stappen zonder overflow, van 2^16 naar 2^25 bij stap 18.000. Vanaf dat moment geeft elke gradientgrootheid boven 65504/2^25 = 0,002 een fp16-overflow in de backward. De scaler hoort die stap over te slaan en de schaal te halveren; de raise op regel 83 maakt de eerste overflow fataal. Gemeten in `tests/check_scaler.py`. Met dezelfde zaden loopt een ongewijzigde herstart op dezelfde stap stuk.
Gevolg: het merged-model is nooit gestart. Het single-model van stap 18.000 bleef wél bewaard: Kaggle bewaart de werkmap van een gefaalde run. Mijn eerste aanname dat dat niet zo zou zijn, was fout. `single.pt` heeft sha256 75c37c92… en is gedownload; het ongetrainde niveau (alleen de bitprior) zit op BCE 0,2124.
Fix: `train_overflow_fix.diff` en, los daarop, `train_warm_start.diff`; getest met `tests/test_train_patch.py`.

**B2. Geen herstartpunt.** `train.py:36-45` bewaart het state_dict, niet de optimizerstatus. Vervalt de sessie na drie uur, dan is alles weg.

**B3. Het cosinusschema van de merged-fase eindigt midden in de curve.** `train.py:72-74` rekent de LR over het doel van 50.000 stappen, de tijdscap (`train.py:62-64`) staat 7.200 s toe. Bij de gemeten 0,18 s per stap (#1683) haalt de fase ongeveer 39.800 stappen en eindigt de LR op 9,9 % van de piek; bij 0,20 s per stap 35.900 stappen en 18,5 %. De checkpointkeuze op dev vangt dit op, maar single (24.000) en merged (50.000) hebben ook verschillende budgets: geen eerlijke vergelijking. Voorstel: LR-schema over de haalbare stappen (tijdscap gedeeld door gemeten staptijd), gelijke budgets voor beide fasen.

**B4. De dev-validatie meet op 18 % van dev.** `train.py:58` trekt 512 rijen met teruglegging. Gesimuleerd: ongeveer 465 unieke identiteiten van de circa 2.700 in dev. De standaardfout op de BCE is van de orde 0,001-0,002, net zo groot als het verschil tussen twee nabije checkpoints. Alle dev-identiteiten gebruiken (één weergave elk) kost per validatie seconden.

**B5. De helft van de rekenkrant blijft liggen.** Alleen `cuda:0` terwijl Kaggle twee T4's geeft (les L1 van Claude, #1614), en de batch wordt in de hoofdlus klaargezet zonder prefetch (L3).

**B6. De log is moeilijk te volgen.** `train.py:85-87` drukt elke 100 stappen de loss van die ene batch af: ruis. LR, gradientnorm, doorvoersnelheid en resterende tijd ontbreken. Voor de eigenaar is daardoor niet te zien of de run gezond is.

**B7. Er is nergens een rangschikkingsmeting.** BCE op bits zegt niet of het juiste molecuul boven dezelfde-massa-kandidaten komt, en dat is het enige dat voor de fusie telt. Dit is het gat dat mijn bewijsnotebook opvult (zie `PREREGISTRATION.md`).

### 2.2 Contract en API, vóór `ranker.py` en `inference.py`

**C1. Neutrale massa ontbreekt.** `engine2_candidate_features` vraagt `query_mass`, maar niets leidt dat af uit precursor en adduct. Productie heeft daar een generieke, atoommassa-correcte functie voor: `neutral_mass(mz, a)` in `numeric_contract.py` (ook juist voor `[M+2H]2+`, `[2M+H]+`, `[M+Na-2H]-` en `[M-H2O]+`). Voorstel: dezelfde functie in `runtime_contract`, met index-naar-adduct-tekenreeks uit `ADDUCTS`; `<unk>` geeft NaN en is een fout, geen stille terugval. Mijn bewijsnotebook meet per adduct voor hoeveel spectra de afgeleide massa binnen 10 ppm van de exacte massa van de eigen identiteit valt, dus welke definitie bij de data past.

**C2. Gelijke scores komen echt voor.** Van 2.000 willekeurige kandidaten kregen 3 een identieke float32-loglik. "Deterministische tie-volgorde" moet dus echt gebouwd zijn: sorteer op score, daarna op metric key.

**C3. Kansen van exact 0 of 1.** `runtime_contract.py:25-27` laat p = 0,0 of 1,0 toe en knipt dan naar 1e-5. Dat geeft geen NaN, maar in fp32 wordt een sigmoid vanaf |logit| > 17 al exact 1,0; de knipgrens bepaalt de grootste bijdrage per bit. Documenteren.

**C4. Twee afspraken ontbreken voor de verborgen test.**
a. Hoe combineert het single-model meerdere weergaven van één molecuul? Voorstel: gemiddelde logits per groep (identiteit, adduct, instrument, mode).
b. Het merged-model leert merges van hooguit 4 weergaven (`runtime_contract.py:163`), terwijl een groep op de test meer kan hebben. De inferentie moet dezelfde hooguit-4-merge maken, of de training moet alle groepsgenoten sampleren.

**C5. Waar komen de 128 kandidaten voor de ranker vandaan?** In de eigen 91.004 identiteiten zijn 10-ppm-pools vaak leeg of triviaal. Het contract verbiedt terecht valse kandidaten met een verkeerde massa. De ranker kan dus alleen echt getraind worden op kandidaten op PubChem-schaal, uit de productie-generator, voor de ranker-role-spectra. Dat is een CPU-job die nog niemand geclaimd heeft.

**C6. De notebookvorm is niet te debuggen.** Eén cel met een blob van acht bestanden. In de Kaggle-editor is dat niet te lezen of te wijzigen. Voorstel: dezelfde code in kleine cellen met uitleg, met de bevroren bron als één gezegelde cel met sha-controle.

## 3. Tests en patch

Alle tests draaien tegen de bevrozen bron in deze checkout (`experiments/own_engine2_recovery_20261205`, sha gecontroleerd) en gebruiken alleen synthetische data.

| Bestand | Wat het aantoont |
|---|---|
| `tests/check_contract.py` | paragraaf 1 (kenmerken, piekpariteit, merge) en de simulaties B3, B4 |
| `tests/check_model.py` | modelmechanica en CPU-latentie van de volledige configuratie |
| `tests/check_scaler.py` | schaalgroei van de GradScaler; bevroren regel stopt, gefixte regel slaat over |
| `tests/make_synth.py` | bouwt een kleine synthetische set in het formaat van `prepare.py` |
| `tests/test_train_patch.py` | de echte trainingslus als CPU-variant: bevroren versus voorstel, fase-isolatie, warm start |

Patchvoorstellen voor `train.py` (Codex blijft eigenaar): `train_overflow_fix.diff` en `train_warm_start.diff`, gegenereerd door `make_train_patch.py` uit het bevroren bestand; elke vervanging moet daar precies één keer voorkomen.
