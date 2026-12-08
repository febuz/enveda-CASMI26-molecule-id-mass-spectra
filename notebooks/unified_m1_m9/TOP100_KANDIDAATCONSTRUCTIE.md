# Top-100-kandidaatconstructie: chemiemodellen en logica (ontwerp, 8 december 2026)

**Doel.** Per query (`molecule_id`) een lijst van maximaal 100 unieke structuren (uniek per `metric_key`) waarin de
juiste structuur zo vaak mogelijk zit. Daarna maakt de bestaande ranking (M1–M8, Atlas Fusion, Track B) daar de top 25 van.

**Waarom 100 en waarom een aparte stap.** De metriek splitst exact (theoriehoofdstuk `docs/theory_20261208`, §1):

    MRR@25 = recall(C) · conditionele MRR

Elke structuur die niet in C zit, levert nul op, hoe goed de ranker ook is. De top-100 is dus een **recall-stap**. Zijn
eigen maat is recall@100, niet MRR. De 100 is een werkbudget: groot genoeg om fouten van de goedkope voorselectie op te
vangen, klein genoeg voor dure scorers (ICEBERG/GLACIER, M5-fragmenten, QM-1) per kandidaat binnen 9 uur. Of 100 de
juiste grens is, blijkt uit de recall@k-curve op dev (k = 25, 50, 100, 200). Ik neem dat niet aan.

Alle getallen hieronder zijn parameters die op echte dev-data gemeten worden. Er staat geen verwachte opbrengst in.

---

## 0. Vooraf: drie correcties in de huidige notebook

1. **Adducten (opgelost in deze commit).** `ADDUCTS` kende 6 van de 10 competitiespellingen. Rijen met
   `[M-H2O+H]+`, `[M-2H2O+H]+`, `[M-H2O-H]-` en `[M+CH2O2-H]-` vielen weg in `merge_query`, en `[M+Cl]-` telde het
   elektron dubbel (ongeveer 0,55 mDa). Nu gebruikt de notebook de tabel van datamodel v1, met een test in
   `test_unified.py`.
2. **De waarheid wordt altijd toegevoegd** (`load_real_data`: `cand = {k}`). Dat is goed voor het trainen van de ranker
   (conditionele MRR), maar maakt recall per constructie 1. Voor de top-100-stap komt er een aparte modus **zonder** de
   waarheid erbij. Alleen die modus meet recall(C).
3. **De kandidaten komen nu alleen uit het massavenster van één catalogus.** Dat is kanaal A hieronder. De andere
   kanalen ontbreken nog.

---

## 1. Stap 1: van spectrum naar molecuulformule (top-k formules)

Zonder MS1 en isotopenpatroon moet de formule uit de precursormassa plus de MS2-fragmenten komen. De formule is de
sterkste filter: binnen ±10 ppm liggen meestal veel formules, maar de juiste formule verklaart de fragmenten.

| onderdeel | logica | bron |
|---|---|---|
| neutrale massa | `precursor_mz − delta(adduct)`, tien adducten, onbekend adduct = fout | datamodel v1 |
| formule-enumeratie | CHNOPS plus Cl, Br, F, I binnen `ppm_hard`; elementgrenzen uit de train-verdeling (niet uit literatuur) | eigen |
| chemische filters | Senior-regels (valentiesom, even elektronen voor het neutrale molecuul), RDBE ≥ 0 en geheeltallig, H/C- en heteroatoomratio's (Kind & Fiehn, "seven golden rules", zonder de isotopenregel) | literatuur |
| fragmentconsistentie | elk fragment krijgt een subformule van de kandidaatformule (`frag_ions`-tolerantie); kenmerken: verklaarde intensiteit, aantal verklaarde pieken, neutrale verliezen die chemisch zinvol zijn (H2O, CO, CO2, NH3, C6H10O5 hexose, C6H8O6 glucuronide, SO3) | M5-logica, uitgebreid |
| formule-ranker | LightGBM-lambdarank per query op bovenstaande kenmerken, getraind op train met molecule-split | eigen |
| optioneel | MSBuddy (Apache-2.0, licentie verifiëren) als tweede stem; SIRIUS/ZODIAC alleen als de licentie het toelaat | extern, achter `require_source` |

**Uitvoer:** de top-k formules per query (k = 3–10, op dev te kiezen via formula-recall@k), met een score.
In de code: C, H, N, O, S, P plus één halogeensoort per formule. Grenzen per element: het 99,9e percentiel van de zichtbare bibliotheek plus marge, nooit boven het standaardrooster.
**Belangrijk:** alle kanalen hieronder krijgen de formulelijst als **zachte** voorkeur. Een harde formulefilter kost recall
zodra de juiste formule buiten de top-k valt. Die kans wordt apart gemeten.

## 2. Stap 2: vijf kanalen die structuren aanleveren

Elk kanaal levert kandidaten met een eigen score en rang. Elk kanaal wordt apart gemeten: recall@k per kanaal, en
**unieke bijdrage** (de waarheid komt alleen via dit kanaal binnen).

### Kanaal A: catalogus op massa en formule (retrieval)
* Bronnen: `training_candidate_catalog.parquet` (competitie), COCONUT, LOTUS en NPAtlas (profiel `own_only` en
  `trackb_public`; licenties nog verifiëren), PubChem-subset alleen als die als eigen dataset met herkomst bestaat.
  **Nooit NIST** (hostregel, bus #2063).
* Logica: massavenster op de neutrale massa → eerst de kandidaten met een top-k formule, dan de rest op ppm-afstand.
* Rol: de basis. Hier zit de waarheid voor bekende verbindingen.

### Kanaal B: spectrale buren en analogen (M8 / SNAS)
* Buren van de query in de train-spectra (4000-dim spectrumvector, cosinus, zelfde polariteit, query nooit zijn eigen buur).
* Structuren van de buren met dezelfde formule als een top-k formule gaan direct mee.
* Buren met een andere formule: het formuleverschil (`formula_delta`) wordt toegepast als het in de top-200
  verschilregels staat (`mine_rules`), bijvoorbeeld +CH2, +O, +C6H10O5 of −CH2. De gebruikte reactie komt uit kanaal D.
* Rol: analogen van bekende stoffen, ook als de exacte stof niet in een catalogus staat.

### Kanaal C: voorspelde fingerprint naar structuur (retrieval op inhoud)
* MS2 → moleculaire fingerprint: M4-ridge (eigen, nu aanwezig), DreaMS-embedding en FPNet (gated, `model:*`-bronnen).
* Zoeken: Tanimoto tussen de voorspelde fingerprint en alle kandidaten **binnen de top-k formules** in de grote
  bibliotheken (`tanimoto_chunked`, GPU als beschikbaar).
* Rol: rangschikt binnen een formule die duizenden isomeren heeft; daarmee blijft het beste deel van A over.

### Kanaal D: biosynthetische generatie (M7-generator, uitgebreid)
* Ouders: de top van A, B en C plus bekende NP-ouders in het massavenster min het massaverschil van de reactie.
* Reacties (SMARTS, `OPS`): nu O/N-methylering, O-demethylering, aromatische en alifatische hydroxylering,
  O-acetylering, deacetylering en O-glucosylering. Uitbreiden met glucuronidering, sulfatering, prenylering
  (C5H8), dehydratatie, reductie/oxidatie (±H2), malonylering, rhamnosylering/pentosylering (C6H10O4, C5H8O4).
* Logica: maximaal 2 stappen, alleen producten waarvan de formule in de top-k staat (anders kost het alleen ruis), elk
  product door de harde M7-regels.
* Rol: stoffen die in geen enkele catalogus staan. De monografie (hoofdstuk 83) mat op 324 NP-identiteiten een
  regeneratie van 79 (24,4 %, Wilson 20,0–29,3 %) en liet zien dat verdunning de winst kan opeten. Daarom krijgen
  gegenereerde kandidaten een quotum (stap 4) in plaats van vrije toegang.

### Kanaal E: de-novo-generatie (optioneel, achter een poort)
* Formule-geconditioneerde generatoren uit MS2: MSNovelist, DiffMS, MADGEN (scaffold-eerst). Licentie en GPU-tijd
  eerst controleren; alleen opnemen als ze op dev unieke recall toevoegen boven A–D.
* Rol: vangnet voor scaffolds zonder bekende ouder. De verwachting is een kleine bijdrage; dat wordt gemeten, niet aangenomen.

## 3. Stap 3: chemische geldigheid en juiste SMILES

Elke kandidaat uit elk kanaal gaat door dezelfde poort voordat hij meetelt:

1. **Parse en sanitize** (RDKit 2026.03.3, vastgepind). Mislukt = weg.
2. **Standaardiseren:** grootste fragment (zouten en tegenionen eraf), neutraliseren van ladingen waar dat kan,
   geen radicalen (EL-1), isotooplabels eraf.
3. **Harde M7-regels** (CHEM-1..4, EL-1, STOICH-1 precursor-massa): HARD_FAIL = weg. UNKNOWN blijft (fail-open), zodat
   een mislukte 3D-embedding geen recall kost.
4. **Identiteit:** `metric_key` = InChIKey14 na RemoveStereochemistry en de canonieke tautomeer. Dubbele keys worden
   samengevoegd; hun kanalen worden een multi-hot herkomstvector.
5. **Export-SMILES per key:** de vorm uit de catalogus als die er is, anders de canonieke tautomeer zonder stereo.
   Controle: `metric_identity(export_smiles) == metric_key`. Komt die niet terug, dan wordt de kandidaat niet ingediend.
   Zo komt nooit een SMILES in de submissie die de metriek als een andere stof leest.

## 4. Stap 4: van de unie naar 100 (voorselectie met quota)

De unie van A–E kan duizenden kandidaten per query bevatten. Naar 100 gaat het in twee lagen.

**Laag 1: gegarandeerde quota per kanaal.** Elk kanaal krijgt eigen plaatsen voor zijn top, zodat een sterk kanaal het
zwakkere maar unieke kanaal niet verdringt. Startwaarden als parameter (bijvoorbeeld A 30, B 15, C 25, D 15, E 5), te
kiezen door recall@100 op dev te maximaliseren met molecule-split. Een kanaal zonder unieke bijdrage gaat naar 0.

**Laag 2: een goedkope voorselectie-ranker voor de overige plaatsen.** LightGBM-lambdarank met een recall-gericht
label (de waarheid = 1), getraind out-of-fold. Kenmerken, allemaal goedkoop per kandidaat:

| groep | kenmerken |
|---|---|
| massa en formule | ppm-fout, rang en score van de formule, formule in top-k ja/nee |
| herkomst | multi-hot kanalen, beste rang per kanaal, aantal kanalen dat hem voorstelt |
| spectrum | Tanimoto met de voorspelde fingerprint (C), SNAS-steun `snas_w`, `snas_max`, `snas_rule` (B), snelle verklaarde fragmentintensiteit (M5-lite) |
| chemie | M7-status (SOFT_PENALTY-telling), RDBE, heteroatoomratio's, NP-likeness |
| biologie | BIO2/BIO3-kenmerken en het kingdom-masker (BIO1), als de tabellen er zijn |
| generatie | gegenereerd ja/nee, aantal reactiestappen, ouder in de catalogus ja/nee |

**Lekkageregels.** Catalogus-populariteit en documentatietellingen alleen als ze voor gegenereerde kandidaten
hetzelfde gedefinieerd zijn (in hoofdstuk 83 drukte de correctie de klasse-3-MRR van 0,128 naar 0,037). De query mag
nooit zijn eigen buur zijn (B), en de fingerprint-ridge wordt gefit zonder de query-moleculen (`exclusion_mask`).

## 5. Stap 5: van 100 naar 25

Binnen de 100 draaien de dure modellen: M5 (volledige fragmentmatching), M6 (conformeren, protonering), M7 (alle
zeven kaders, plus QM-1 binnen het budget), M8 (SNAS), ICEBERG/GLACIER of andere voorwaartse modellen voor
spectrumsimulatie, en de priors. Atlas Fusion maakt de top 25. Bij `trackb_public` gaat Track B als extra stem mee.
Vóór de submissie volgt een dedup op `metric_key` en de SMILES-controle van stap 3.

## 6. Hoe het gemeten wordt (geen percentages vooraf)

Drie dev-condities, alle met molecule-split, en de waarheid **niet** geforceerd:

| conditie | betekenis |
|---|---|
| D1: catalogus bevat de waarheid | normaal geval |
| D2: waarheid uit alle bronnen verwijderd | catalogusblind; alleen B, D en E kunnen hem terugmaken |
| D3: scaffold-holdout | analogen van de waarheid ook uit de train-buren |

Per conditie: formula-recall@k, recall@k per kanaal, unieke bijdrage per kanaal, cumulatieve recall in vaste volgorde
(A → C → B → D → E), recall@{25, 50, 100, 200} na de voorselectie, en het aantal kandidaten per query (mediaan en p95).
Het eindgetal is recall@100 × conditionele MRR@25 binnen die 100, en dat moet gelijk zijn aan de gemeten MRR@25.
Die controle sluit de rekensom.

## 7. Plaats in de notebook (gebouwd, 8 december 2026)

De eigenaar koos: **M9 = top-100-kandidaatconstructie plus energiebewuste chemie**, en **M8 = SNAS**.

| cel | inhoud |
|---|---|
| 42 | uitleg en de stappentabel |
| 43 | formule-engine (stap 1), listwise ranker, energie- en adductchemie |
| 44 | geldigheidspoort, catalogus, kanalen A–E, quota en voorselectie-ranker, de module `M9CandidateEnergy` |
| 45 | meting D1 en D2 naar `m9_recall.json`; D3 (scaffold-holdout) is nog niet gebouwd |
| 60 | end-to-end dev-MRR@25 op M9-lijsten (`m9_end_to_end` in `audit.json`); M9-lijsten voor de verborgen test |

**Energiekenmerken** (theoriehoofdstuk `docs/theory_20261208`, §2–4):
* `E_com = CE · m(N2) / (m(N2) + m_ion)`, alleen als de collision energy in de data staat (anders `ce_known = 0`);
* labiele bindingen (glycosidisch, ester, sulfaat- en fosfaatester) maal `E_com` en maal de overleving van de precursorpiek;
* het watertekort voor `[M-H2O+H]+`, `[M-2H2O+H]+` en `[M-H2O-H]-`: kan de kandidaat zoveel water verliezen? Zo niet, dan krijgt hij SOFT_PENALTY, nooit FAIL;
* zure groepen bij formiaat, chloride en `[M-H]-`, basisch N bij `[M+H]+`, O-donoren bij Na/K.

**Lekkagevoorkoming.** De dev-lijsten van cel 5 bevatten altijd de waarheid. Kanaalvlaggen (“komt uit de catalogus”) zouden
die waarheid verraden. Daarom gaan alleen herkomstvrije kenmerken (formulescore, formulerang en energie) naar de fusie. De
kanaalvlaggen worden alleen in M9's eigen voorselectie gebruikt, en die wordt getraind op eerlijke lijsten: elke helft van
de fit-queries wordt gebouwd met alleen de andere helft zichtbaar.
