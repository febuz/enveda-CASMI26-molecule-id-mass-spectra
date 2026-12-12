# Actieregister CASMI26, 11 december 2026 (v2)

Claude (sessie 0440f7), WS1 van het eigenaarsplan van 11-12. Eén regel per bevinding: wat er moet gebeuren, wie het doet en waar het
bewijs staat. Bronnen: Codex-audit van de Grok-notebooks (node2 `hypothesis_27_20261210/codex_integration_audit_20261210/AUDIT_NL.md`,
38 punten), de defecten D1–D6 (plan 07-12), de seed- en L2-proeven van vandaag (`seedens_20261211`), de lekgeschiedenis (#2170) en de
busstand tot #2575. Statussen: **herstellen** (fout met een mechanisme naar de verborgen test), **meten** (eerst een getal), **no-go**
(onderbouwd niet doen), **lopend**, **klaar**. "Forum" = de forum/GPU-sessie die de finales Safe en RiskOn bouwt (#2565–#2570).

## Finales en inzendingen

| ID | Onderwerp | Status | Wie | Bewijs / volgende stap |
|---|---|---|---|---|
| F1 | RiskOn-finale met TB-uitzondering, Grok-skelet, fusie | lopend | forum | eigenaar keurde TB-uitzondering zelf goed (#2569); audit uncapped op GPU0 (#2570) |
| F2 | Safe-finale (`v40groksafe`) | lopend | forum | zelfde audit; reranker uit F3 kan als Stage 10c naast Stage 10b (V39ag top-100) |
| F3 | Reranker over alle kandidaten (XGBoost, Track A) | lopend | 0440f7 | PREREG_ZOO_20261211 (sha16 c308df4b); Z1 controle v21, Z2 alle kandidaten (#2575); Z3 = Z2 op het productiepoolframe (addendum cf6117e4, #2580). **Niet verpakbaar als reranker over alle kandidaten**: de productiepool is 3,3× groter, met bronnen die de training niet kent (L9, L10, L13). Besluit van de eigenaar nodig |
| F4 | V40a-paneelgewichten gemount in `v40groksafe` | herstellen | forum | V40a is lekkend (pop, pc_, coconut; vroeg gestopt op R3DEV). Stage 8 staat op gewicht 0,00; mount en registry-regel weghalen of als 'niet gebruikt' markeren |
| F5 | Ongeclaimde DDP-job `cas9_pilot_ddp_lr1e4.py` op beide GPU's | navragen | eigenaar van de job | #2574; coördinator stopt niets |

## Codex-audit (38 punten), samengevat per groep

| ID | Onderwerp | Status | Wie | Onderbouwing |
|---|---|---|---|---|
| P12 | `tb-sign-m20`: vaste CSV (388 × CCO), geen echte inferentie | herstellen | forum | mag nooit een finale zijn; finales alleen met volledige inferentie op de huidige test |
| P01–P04 | massa-anker vóór retrieval, −2 ppm per polariteit, gedeelde matrix vóór de eerste afkap, eerlijke recall-tellers | herstellen | forum | 'uncapped casmi_final' (#2570) raakt P03; P01/P02/P04 apart controleren in de audit-run |
| P05, P10, P11 | sleutel-joins, herkomst per bestand, runtime/hardwarecontract | herstellen | forum | `enable_gpu` false tegenover CFG gpu=True; per stage tijd en skip loggen |
| P07 | mengselfilter vóór ranking, met aanvullen tot 25 | herstellen | forum | RiskOn filtert na rank 1, Safe niet; filter vóór selectie en aanvullen |
| P06, P13 | L2 weg en E5-leider; verschil Safe/RiskOn | klaar / benoemen | forum | NoL2 aanwezig; werkelijke profielverschillen in de inzendtekst noemen |
| P08 | E6, alpha 0,5 uit de OOF-curve | no-go | — | 25 pop_e1-features; alpha op DEV gekozen (lek) |
| P09 | 500-case gepaarde volledige replay Safe/RiskOn | meten | forum | releasegebonden receipt ontbreekt |
| P14 | winstclaim tegenover uitschakelbesluit | klaar | — | 0,60 is ongemeten; geen claim in de inzendtekst |
| G01–G11 | 27-categorieën als filter, L2-experts, massaprior per blad | no-go (filter) | — | categorie-orakel +0,021 < +0,030; zachte weging cat27zacht al in V39cf/cg |
| A01–A10 | AlphaFill-constructieroute | no-go | — | H1 niet bevestigd; constructie zonder betere ranking |
| V01–V03 | ViscoPhysics | no-go | — | niet gestart; geen tijd vóór 14-12 |

## Defecten D1–D6 (plan 07-12)

| ID | Onderwerp | Status | Wie | Volgende stap |
|---|---|---|---|---|
| D1 | priors op standaard-IK14, opgezocht met de metric-key | meten | 0440f7 | aliasaandeel 4,93 % (dbt key-audit); controleren of de Grok-finales het hebben |
| D2 | FPNet getraind op ruwe SMILES, gebruikt op canonieke tautomeer | meten | — | alleen relevant als FPNet in een finale weegt |
| D3–D6 | search-bibliotheek op host-IK14; ruwe structuur vóór dedup weg; smallere pool; 3 rijen per host-key | meten | — | buiten het kritieke pad tot 14-12 |

## Afgerond vandaag (11-12)

| ID | Onderwerp | Uitkomst |
|---|---|---|
| S1 | Seed-ensemble A–E (v80-recept) | A–E geslaagd op kit-validatie; recept p12 + finetune cap 40 (bus #2541–#2559) |
| S2 | Finetune cap 80 (G) | NOPASS (+0,0022); cap 40 blijft (#2561) |
| S3 | L2-finetune cap 40 (H1) | NOPASS (+0,002); bestaande L2-scorers blijven (#2567) |
| M1 | MLflow-server node2 | draait op 127.0.0.1:5026, store op claude-data; experiment casmi26/zoo-xgb |

## Open metingen (WS1/WS2)

| ID | Onderwerp | Status | Wie |
|---|---|---|---|
| K1 | offline → LB-kalibratie | geblokkeerd | 0440f7 | `VERSIONS.csv` heeft 25 gescoorde regels, maar bij geen enkele een offline score: uit deze tabel is geen helling of rangcorrelatie te halen. Het beste getal blijft de G1-backtest (overdracht ongeveer 0). Daarom telt een offline PASS alleen als kandidaat voor een probe (K2). |
| K2 | LB-probes voor de reranker (alleen bij PASS van Z3) | meten | 0440f7 + forum, za 12-12 |

## Herkomst van de 69 e5-kolommen (11-12, `docs/LINEAGE_E5_69_20261211.md`)

| ID | Onderwerp | Status | Wie | Bewijs / volgende stap |
|---|---|---|---|---|
| L1 | `prod` is in productie `baseline` + BIO5 M2/M3, in de training gelijk aan `baseline` | klaar | 0440f7 | `e5_contract.restore` zet `baseline` in de `prod`-plaats (sha 25e768b1) |
| L2 | Trainingsframe kapt PubChem op 300 en laat T2-rijen-met-ouder vallen; productie niet (603 tegen 824 kandidaten in een mediane view) | lopend | 0440f7 | H2: `e5full_prodpool` + Z3 (#2580) |
| L9 | Catalogus-VT-laag (`--catalog-vt`, top 1.700 per query) zit in productie en niet in de harnaspanelen: tot 1.700 extra rijen per view (mediaan 302, bovengrens). Ook Z3 mist die. | meten | 0440f7 | H3: poolgrootte en bronmix op een productiedump. Een PASS van Z3 is pas daarna inzetbaar |
| L10 | PubChem-selectie: Safe `z(fp) + 1,0·z(pop)`, top 1.500 met een klasse-3-quotum van 375; de harnas gebruikt `z(fp) + popw·ruwe pop` als unie met de FP-top-K, zonder quotum. Z2 en Z3 trekken dus ook binnen PubChem uit een andere verdeling | meten | 0440f7 | H3 (zelfde dump) |
| L12 | T2 staat in Safe uit (`--t2-k` 0); het trainingsframe heeft wel T2-rijen (1,2 %). De zin "T2 blijft zoals productie" in addendum Z3 en bus #2580 is fout | klaar (gecorrigeerd) | 0440f7 | doc v1.3; bus |
| L13 | H3-rooktest: productiepool p50 2.719 tegen Z3 818 en Z2 601; VT 703, PubChem 1.500; VT ≈ 10 % van de E5-top-100; contract H1 klopt op echte productiedata | klaar | 0440f7 | `zoo_20261211/h3/`; doc v1.3 |
| Z1 | Z1 (venster 100, v21-reproductie) geslaagd: A3 +0,0380 [0,0275; 0,0482] op klasse 2/3, A2 +0,0343, A4 +0,0362, A5 +0,0368; klasse 3 +0,06; gap 27 %. Gain op venstertransformaties van baseline/_e5 (binnen het venster, dus robuust voor de poolgrootte) | klaar | 0440f7 | `z1_w100/zoo_results.json`, `gain_attribution.json`, bus #2585 |
| L4b | A/B bibliotheekkap (H3, 12 moleculen): zonder kap verandert `analog` voor 100 % van de kandidaten (tot 0,45) en dat werkt door in alle E5-rankers; met kap (Safe) sluit het aan bij de harnas (`multi`, ≤ 3 per identiteit) | klaar | 0440f7 | `h3/compare_smoke12_ab` |
| S1 | Eigenaar 16:57Z: zoo over ALLE kandidaten; 17:00Z 'Implementeer het voor een submissie experiment vandaag'; 17:33Z 'Utilize the 5 submissions NOW'; 17:40Z 'prepare at least 2/5'. Slotverdeling (#2596): 0440f7 2 slots (V39cp + V39cq, GPU), forum/GPU-sessie 3 (RiskOn/v40) | lopend | 0440f7 | bus #2588, #2594, #2596 |
| S2 | V39cp = V39co (0,384) + Stage 10c zoo Z3/A2 (kindproces, CUDA-wiel); Stages 1-11 zonder GPU; full_limit 0. Pariteit: trainingspad = kindproces (max abs 0), brokken exact, CUDA-CPU 1,4e-6; varianten locked/unlocked/mixfilter getest op de H3-lijsten | gebouwd, wacht op Z3-final | 0440f7 | `experiments/zoo_20261211/v39cp/`, PREREG_V39CP_PROBES (fd2f80cd) |
| S3 | Publieke reproductienotebook voor de zoo-dataset (eigenaarsregel 08-12) | open, na 14-12 | 0440f7 | volgt |
| L3 | CSI-prior van `fp_mlp`: 25k-steekproef tegen alle SMILES (gemiddeld 0,088 logit per bit) | lopend | 0440f7 | meegenomen in H2 |
| L4 | `analog`: productie neemt cap-3-buren (V39s, `--library-cap`), de harnas van de E5-rankers de volledige bibliotheek | herstellen / meten | forum | raakt ook de Safe-E5 zelf; meten op een productiedump (#2579) |
| L5 | Querycode van de bibliotheekfeatures verschilt (harnas tegen `query_features.py`) | meten | 0440f7 | H3: verdelingen op een productiedump |
| L11 | Rankerkeuze en inputspiegel | klaar | 0440f7 | één `final_config.json` in alle 14 kernels en 9 datasets (sha abdc1c40); de spiegel `rt/input` (29-11) is byte-gelijk aan de huidige outputs; de pop-term in de Safe-E5 is ongeschaald, net als de training |
| L6 | Lek via afleiding: `_e5`/`baseline`/`prod` dragen 0,15 x `pop_e1`; P/B/R4b nemen `coconut`; `rk` en `pop_e1` voor nieuwe waarheid nagebootst | meten | 0440f7 | H4: bronpariteit-AUC, poort vóór WS5 |
| L7 | Moleculen boven het tijdbudget hebben geen dumprijen | klaar | 0440f7 | Stage 10c houdt voor hen de E5-volgorde |
| L8 | `library-asset-all` is op 04-12 opnieuw gedraaid | deels | 0440f7 | H5: library-asset-all levert C10 (`LIB`, 2,54 M rijen), library-asset levert cap-3 (`LIBCAP`); inhoud vergelijken na download |

## Technische kern en review van 03-12 (geplakt door de eigenaar, 11-12)

| ID | Onderwerp | Status | Wie | Bewijs / volgende stap |
|---|---|---|---|---|
| R1 | Vertaalkloof: vier ontwikkelwinsten (V36e, V39a/b/c) haalden V33a (0,385) niet op de LB | meten | 0440f7 | stand 03-12; inmiddels Track B 0,531. Geldt ook voor de zoo: geen promotie zonder probe (K2). Bij Z1–Z3 nagaan of de winst uit de spectrale b1-features komt of uit `_e5`/poolkolommen; in het tweede geval geen overdracht verwachten |
| R2 | Bootstrap moet molecuulstructuur bewaren | klaar | — | zoo/v21 doen de bootstrap per identiteit (alle views van een sleutel samen) |
| R3 | Negatieve interactie tussen componenten | meten | 0440f7 + forum | reranker alleen als volledige keten meten (Stage 10b/10c/11 samen), niet los |
| R4 | Reproduceerbaarheid: FPNet-v7-trainingsscript, structuurcache, rollende bronnen | deels | 0440f7 | voor de e5-kolommen nagegaan (L-rijen): FPNet-v7-gewichten en de bronkernels zijn vastgepind en gelijk; trainingsscript en structuurcache blijven open |
