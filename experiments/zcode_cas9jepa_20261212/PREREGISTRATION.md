# PREREGISTRATION: draagt cas9_jepa bij aan de rangschikking? (zcode, 12 december 2026, 15:00 UTC)

Eigenaarsopdracht (12-12): "feature cas9_jepa moet nog gedesigned en aangedragen worden naar mijn weten, je mag
hier een experiment opzetten en bewijs leveren of het wel of niet bijdraagt." Vastgelegd vóór enige kenmerk- of
uitslagberekening op set U. Alle data en modellen zijn eigen, op de wedstrijdtrain getraind, NIST-vrij.

## Feature-ontwerp (wat "cas9_jepa" is)

Eigen CAS9 bi-encoder + JEPA-conditievoorspeller (`BiEncJEPA`, bron `cas9_pilot_ddp_lr1e4.py`, sha256
`7a65681794600500…`, geverifieerd bij extractie; checkpoint `cas9_best_partial.pt`, epoch 18,
dev_sel_mrr25 0,6990, sha256-prefix 71307e786efc9135 (op node2 vastgelegd vóór de eerste run)). Voor kandidaat m met mol-embedding z_m en
queriespectrum s met conditie meta_s (prec/1000, polariteit, CE/100, CE-ontbrekend, one-hot adduct; 17 dim):

* `z_s   = normalize(spec_enc(x_s))`
* `z_m   = normalize(mol_out(mol_res(mol_in(feat(m)))))`, feat = concat[Morgan-r2 4096, Morgan-r3 2048, MACCS 167,
  12 genormaliseerde descriptors] = 6323 (exact de trainingsreceptuur)
* `cas9_bi(q,m)   = gemiddelde over s van dot(z_m, z_s)`
* `cas9_jepa(q,m) = gemiddelde over s van dot(normalize(z_m + 0,5·jepa_pred(z_m, meta_s)), z_s)` — de
  conditie-bewuste (adduct/CE) JEPA-voorspelling tegen het echte spectrum. w_s = 1 (gelijke weging; de historische
  gewichten w_s zijn niet overgeleverd en worden niet gevonden).

De strikte `load_state_dict` op het checkpoint is de pariteitscontrole: als de geëxtraheerde klassen niet exact
kloppen, laadt hij niet.

## Panel en protocol

* **Primair**: set U, restklasse 0 (h64(ik14+'fpval') % 100 == 0, functie uit `build_unseen_set.py`), alleen de
  moleculen van shards 00-34 die ook in de vrijgegeven manuscript-set zitten: **1.163 moleculen**. De 66
  vrijgegeven moleculen met hash-klasse > 2 en alle klasse 1-2 worden NIET gebruikt; shards 35-44 en set V blijven
  dicht; R3DEV wordt niet gelezen (te zware herberekening vóór de deadline; dit is een beperking, geen keuze).
* **Kandidaten**: de E5-top-100 per query (`rank_e5 <= 100` uit de z4-shardmetas). RuwerePool laat ik bewust weg:
  de vraag is of de feature rangscheidt binnen de bestaande pool, niet of hij retrieval verbreedt.
* **Basiskenmerken**: alle 77 e5_dump-kolommen minus id-/lek-kolommen (molecule_id, ci, cand_key, cand_smiles,
  output_smiles, rk, baseline, prod, _e5) plus rank_e5. Identiek in alle armen.
* **Folds**: de bestaande molecule-groepsvoudige 5-fold indeling uit de z4-metas (identiteitsgescheiden).

## Armen en beslisregel (bevroren)

| arm | kenmerken |
|---|---|
| A0 | basis |
| A1 | basis + cas9_bi |
| A2 | basis + cas9_jepa |
| A3 | basis + beide |

Per arm: LightGBM lambdarank (vaste hyperparameters: 600 bomen, lr 0,05, leaves 63, min_child 40, ff 0,8, bf 0,8,
freq 1; early stopping op een innerlijke 10%-molecule-split van de 4 trainfolds, geduld 50). Uitkomst: OOF-score per
molecuul (de waarheidsrang na herschikking van de top-100), MRR@25 over alle 1.163 moleculen, inclusief moleculen
waar de waarheid niet in de top-100 zit (die kunnen niet winnen; zowel A0 als A_i verliezen ze niet).

**Beslisregel**: cas9_jepa draagt bij ⇔ A2 − A0 (of A3 − A0) een positief puntschatter heeft EN de ondergrens van
een identiteits-bootstrap (2.000×, seed 20261212) > 0. Los daarvan: verschil per formule-band (waarheid en leider
zelfde formule ja/nee) als lekbewaking; een arm die op de andere band meer dan 0,003 verliest wordt niet aangedragen.

**Aandraagregel**: alleen een arm die de regel haalt komt als featurepakket (module + checkpoint-manifest) naar de
notebookbouwers, met als verwacht gebruik de herordening van de E5-top-100 vóór de top-25-export. Faalt de regel:
NO-GO-notitie, geen notebookmutatie.

## Status en beperkingen

* Checkpoint is **halverwege de training** (epoch 18 van de s2_lr1e4-run, die nog loopt op node2-GPU1). Het bewijs
  geldt voor dát checkpoint; een beter getraind CAS9 kan beter scoren. Dat staat in het rapport.
* U lijkt sterk op de trainingsbibliotheek; cijfers op U zijn onderling vergelijkbaar (bus #2651) en geen
  leaderboardbelofte.
* Moleculen waar de waarheid buiten de E5-top-100 zit kunnen niet verbeteren; hun aandeel wordt gerapporteerd.
* Geen derde-partijbronnen, geen pandas, geen leaderboard- of hidden-testcontact.

## Amendement 1 (13-12, 01:40 UTC, vóór enige kenmerk- of uitslagberekening op U; de chain is nooit verder gekomen dan een laadfout)

1. **Checkpoint-upgrade.** De CAS9-training is 12-12 17:39 UTC afgerond met eindoordeel
   (`cas9_verdict.json`: tri-modal CAS9 − locked +0,0240 [0,0201; 0,0279], solo CAS9 0,8311 tegen BiEnc 0,7609).
   Primair checkpoint wordt daarmee **`cas9.pt` (sha256-prefix 4b8ca9ebe6aaba03)**; het eerder gepinde
   `cas9_best_partial.pt` (epoch 18) is niet gebruikt (geen features geproduceerd) en vervalt.
2. **Forward-voorspelhoofd als arm.** Het separately getrainde forward-MS2-hoofd `forward_ms2.pt`
   (sha256-prefix 7b603120cd5569d7; solo dev_sel MRR@25 0,603) wordt als kenmerk toegevoegd:
   `cas9_fwd(q,m) = gemiddelde over s van dot(normalize(ForwardMS2Net(feat(m), meta_s)), bin_spec(x_s))`
   met binning exact als in de trainingsbron (heel-tal m/z-bins 0-1499, verliesbins 1500-1999, amax, L2).
   Nieuwe armen: **A4 = basis + cas9_fwd**, **A5 = basis + cas9_bi + cas9_jepa + cas9_fwd**.
3. **Hoofd-vraag (eigenaar 13-12).** "Is een specifiek voorspelhoofd nodig?" wordt uit deze meting beantwoord:
   * JEPA-hoofd draagt bij ⇔ A2 of A3 de regel haalt (lo90 > 0) en meer toevoegt dan A1;
   * Forward-hoofd draagt bij ⇔ A4 of A5 de regel haalt en meer toevoegt dan de beste van A1-A3.
   "Toevoegt" = hoger puntschatter met overlappende bootstrap; bij gelijke puntschatters is het kleinere model
   (minder hoofden) de voorkeur.
4. Alle andere regels (paneel, folds, hyperparameters, band-lekbewaking) ongewijzigd.

## Amendement 2 (13-12, 01:50 UTC, nog steeds vóór enige kenmerk- of uitslagberekening)

De /dev/shm-z4-shardmetas zijn in de nacht gewist door een ander proces. Vervangers, beide deterministisch en
in de code bevroren: (1) de E5-top-100 per query komt uit het e5_dump van de shard (rang door `_e5` aflopend,
gelijkspel op `ci`, dichtheid); (2) de 5 identiteitsfolds worden h64(metric_key + 'cas9jepa-fold') % 5
(metric_key = identiteit, dus molecuul-gescheiden; zelfde scheme als de klasse-hash van de set). Inhoud en regels
van het experiment veranderen niet; alleen de herkomst van rang en folds.

## Amendement 3 (13-12, 02:21 UTC, vóór enige uitslaglezing)

De eerste kenmerkrun met het eindcheckpoint week op twee punten af van de trainingsroute en is daarmee ongeldig.

1. **Attention-fastpath.** De MultiheadAttention-fastpath van PyTorch 2.6 staat op CPU standaard aan. Hoofdstuk 124
   eist voor elke CAS9-CPU-route dat die uit staat; de trainer evalueert onder autocast, waar dat pad niet wordt
   genomen.
2. **Stappen-botsingsenergie.** De trainer neemt van een lijst eerst het gemiddelde (r. 137-138;
   `train.parquet` heeft `List(Float64)`). Mijn script codeerde die spectra als "onbekende energie". Dat gold voor
   alle spectra in de pariteitsteek.

Bewijs (`parity_k1.py`, geen labels gelezen): tegen de onafhankelijke implementatie van Claude (`cas9_rerank.py`,
zelfde ep18-checkpoint, 6 U0-moleculen, 600 kandidaat-structuren) wijkt mijn route met fastpath uit en
lijstgemiddelde maximaal 3,0·10⁻⁷ af in `cas9_bi` en `cas9_jepa`. Met de fastpath aan is dat 0,58 tot 0,62, met
"onbekende energie" 0,07 tot 0,23.

* **Gevolg**: de kenmerken van die run zijn verwijderd. De ablatie had nog geen regel geschreven; er is geen enkel
  ablatiecijfer gelezen.
* **Wijziging**: gedeelde module `cas9jepa_common.py` (fastpath uit met assertie, lijstgemiddelde), gebruikt door
  zowel de kenmerkrun als de pariteitstoets. De caches van de molecuulkenmerken blijven (de molecuultoren is niet
  aangedaan; 8 rijen per shard tegen de receptuur gecontroleerd).
* Paneel, armen, folds, hyperparameters en beslisregel ongewijzigd.
