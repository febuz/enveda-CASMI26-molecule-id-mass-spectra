# 124. R3-cohortmetadata en de grenzen van timsTOF-validatie

**Peildatum: 30 november 2026, 10:31 UTC.** Dit hoofdstuk legt nieuwe controles vast van cohortindeling, instrumentmetadata, modelblootstelling en CAS9-inferentiepariteit. Het rapporteert geen modelwinst: de end-to-end R3-panelen waren op de peildatum nog niet compleet en er was geen R3-score berekend. De uitkomst is een scherpere validatieopzet, een implementatiefout die een eerdere CAS9-meting ongeldig maakt en een expliciete grens aan wat de bestaande panelen kunnen aantonen.

## 1. Waarom metadata onderdeel is van de meting

Een rangschikscore is alleen interpreteerbaar als we weten **welke moleculen** zijn getoetst, **uit welke bron** de query komt, **welk instrument** het spectrum heeft gemeten en of die identiteit in de training van het model voorkwam. Een verkeerd toegekende split kan een holdout veranderen in een ontwikkelset. Een instrumentlabel afleiden uit een bibliotheeknaam kan een overdrachtsclaim creëren die de meetgegevens niet ondersteunen.

Een eenvoudig voorbeeld: stel dat acht Parquet-bestanden elk een deel van de queries bevatten. Die bestanden zijn werkscherven; zij zijn niet noodzakelijk acht verschillende cohorten. Als één bestand queries uit training, ontwikkeling en holdout bevat, is “bestand 3 = holdout” een ongeldige aanname. De split moet per identiteit uit het gezaghebbende cohortmanifest worden opgehaald.

## 2. Reconstructie van de R3-strata

De R3-groepbestanden bevatten stabiele rij-indexen (`rows`) naar één specifieke `train.parquet`. De controle bouwt de metadata daarom terug uit precies die snapshot, na verificatie van de volledige bestandshash. De bronvelden zijn `ingest_lib` en `instrument_type`; het gezaghebbende R3-manifest levert `key`, `cohort` en `query_lib`. De identiteitssleutel uit het groepsbestand wordt aan het cohortmanifest gekoppeld. De groepsbestandsnaam wordt niet als split gebruikt en de bibliotheeknaam wordt niet gebruikt om het instrument te raden.

| Controleveld | Gecontroleerde bron | Vastgelegde waarde |
|---|---|---|
| Train-snapshot | `inputs.json` en volledige SHA-256 | `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98` |
| Afgeleid groepsmanifest | Manifest dat op node2 uit de exacte snapshot en alle acht groepbestanden is gebouwd | SHA-256 `cf2498eff66e6c76fc8bfd9efae465f292b9b7aeaa2cc23d2af92ddcb09a0769` |
| Omvang | Unieke R3-groepen/identiteiten in het manifest | 1.800 |
| Split | Per identiteit uit het R3-cohortmanifest | 1.200 R3TRAIN; 300 R3DEV; 300 R3HOLD |

De acht `groups_train*.parquet`-partities bevatten dus samen alle drie de cohorten. De code weigert onder meer ontbrekende of dubbele sleutels, identiteiten die in verschillende splits voorkomen, rij-indexen buiten de snapshot, onbekende cohort- of bronlabels en dubbele rijen. Dat maakt de join controleerbaar in plaats van impliciet.

### 2.1 Wat deze panelen over het instrument zeggen

In de huidige 1.800 R3-groepen zijn **nul queries als timsTOF geregistreerd**. Voor 193 groepen is de instrumentmetadata exact `unknown`. Waar een query meerdere geregistreerde instrumenten of bronnen heeft, blijft dat een expliciete gemengde categorie. De code vult een onbekend instrument niet aan op basis van `query_lib` of een vermoedelijke herkomst.

Daarom kan een R3-resultaat op deze panelen iets zeggen over de gekozen bron- en chemiecohorten, maar niet zelfstandig aantonen dat het model naar Bruker timsTOF overdraagt. Een hoge R3-score mag niet als instrumentspecifieke validatie worden beschreven. Dit concretiseert het eerder vastgestelde onderscheid tussen chemische nabijheid en instrumentnabijheid uit hoofdstuk 61 en 123.

## 3. Het end-to-end meetcontract

De fase-2-evaluator vergelijkt een bevroren baseline met een kandidaat op dezelfde query-identiteiten. Per query worden drie zaken apart geregistreerd:

1. **Relevantie/dekking:** bevat de kandidatenlijst de ware structuur?
2. **Rangschikaccuratesse:** waar staat de waarheid, gemeten met MRR@25 en hit-rate op rang 1, 5 en 25?
3. **Robuustheid en overdracht:** verschillen de gepaarde veranderingen per klasse, bron, split en werkelijk geregistreerd instrument?

Als de waarheid ontbreekt, is MRR@25 nul. Als zij binnen de eerste 25 kandidaten staat op rang $r$, is de bijdrage $1/r$. Een end-to-end-delta omvat dus zowel een verandering in kandidaatdekking als een verandering in rangschikking. De evaluator toont die twee componenten afzonderlijk; wanneer de kandidaatverzamelingen gelijk zijn, wordt dat expliciet als vaste-poolcontrole gerapporteerd.

De baseline en kandidaat moeten dezelfde query-ID's omvatten. Per arm wordt gecontroleerd op unieke paren `(mid, cand_key)`, binaire labels, hoogstens één ware kandidaat per query, overeenkomst tussen manifest- en paneelidentiteit en deterministische tie-breaking. De onzekerheid wordt berekend met gepaarde bootstrap op queryniveau; per-klasse-uitkomsten blijven zichtbaar. Een officiële klasseweging wordt alleen toegepast als die expliciet is meegegeven. Runtime komt uit gemeten workerlogs, niet uit de tijd die de evaluatorscript zelf nodig heeft.

RMSE is voor deze rangschikking geen primaire maat: de ruwe LambdaRank- en FPNet-scores zijn geen gekalibreerde numerieke doelwaarden. RMSE op die arbitraire scores zou geen fout in molecuulidentificatie meten. MRR, top-k, kandidaatdekking, paired intervals en doorvoer beantwoorden hier de relevante vragen.

## 4. CAS9-inferentiepariteit: een implementatiefout kan een modelresultaat nabootsen

Een aanvullende controle van de CAS9-featureprovider vond een implementatieverschil tussen de trainingsroute en de CPU-overlay die voor inferentie in V28 werd gebruikt. In PyTorch 2.6 staat het MultiheadAttention-fastpath standaard aan. Bij CPU-inferentie zonder CUDA-autocast werd dit pad genomen terwijl CAS9 een per-head **float-attentionmasker** gebruikt. De audit vond dat dit pad de aandachtsscores verkeerd verwerkte.

De diagnostiek scheidde de fout af van verschillen in model en invoer: de modelklassen en checkpoint waren identiek; de molecuulvectoren kwamen overeen; de rij-uitlijning was exact en de numerieke precisie verklaarde de afwijking niet. Op 300 BLIND-queries bedroeg de pool-MRR van CAS9 via de overlay 0,109 tegenover 0,476 via de trainingsroute; de ruwe v7-score was 0,429. Na `torch.backends.mha.set_fastpath_enabled(False)` gaf een K1-pariteitscontrole op 120 queries 0,4465 tegenover 0,4435 en Spearman $\rho=0{,}99997$ tussen de twee paden. Dit is sterke rangordepariteit op die 120-querycontrole, geen bewijs dat alle volledige test- of leaderboarduitkomsten nu veranderen.

De fout raakt routes die CAS9 met dit float-masker op CPU uitvoeren. Pad57 en FPNet gebruiken alleen een booleaanse padding-masker en zijn volgens de audit niet geraakt; ook de CAS9-molecuultoren (MLP) is niet geraakt. Daarom zijn de V28-CAS9-resultaten op BLIND/timsTOF en de 37-query-FRESHDEV-smoke via de overlay **ongeldig voor CAS9**. Dit verklaart op zichzelf niet de resultaten van V26f/V26g en geeft geen basis om hun uitkomsten te corrigeren.

De operationele regel is nu expliciet: elke CAS9-CPU- of inferentieroute schakelt de PyTorch-MHA-fastpath uit en slaagt voor een K1-pariteitscontrole tegen de trainingsroute voordat CAS9-scores in een evaluatie worden gebruikt. De R3-featureprovider bevat deze instelling. Dit is een geldigheidsfix, geen aangetoonde MRR-winst; de CAS9-featurekolommen uit de eerdere overlay mogen niet als geldige modelattributie worden gebruikt. Een volledige V28-herberekening met de gecorrigeerde CPU-route is op de peildatum niet gerapporteerd, zodat er geen gecorrigeerd V28-resultaat wordt ingevuld.

## 5. Afzonderlijke timsTOF-cohort: bruikbare kandidaat, nog geen geldige toets

Naast R3 bestaat een kandidaatcohort in `ensemble_assets/validation_manifest.parquet`. De hash van dit bestand is `178ac4383d636dafc1b63ae2b16cab66bceed3b5fb456d884ef6a30202917798`. Een exacte join op de train-rijen geeft 414 spectraregels en 156 unieke identiteiten; alle 156 zijn als timsTOF geregistreerd.

| Cohort | DEV-identiteiten | DEV-spectraregels | HOLD-identiteiten | HOLD-spectraregels |
|---|---:|---:|---:|---:|
| Natuurproducten | 46 | 107 | 34 | 86 |
| Synthetisch | 39 | 112 | 37 | 109 |
| **Totaal** | **85** | **219** | **71** | **195** |

De 156 sleutels zijn disjunct van de 1.800 R3-sleutels; binnen dit timsTOF-manifest kruist geen identiteit de DEV/HOLD-grens. Dat is noodzakelijke, maar niet voldoende, onafhankelijkheid. De modelblootstelling moet ook worden gecontroleerd.

De zes beschikbare `fpnet_excluded_identities.json`-lijsten op node2 bevatten elk 3.110 expliciet uitgesloten identiteiten en **geen van de 156 timsTOF-identiteiten**. Volgens het uitsluitingscontract betekent afwezigheid uit zo’n lijst dat de identiteit niet van die FPNet-training is uitgesloten. De huidige FPNet-checkpoints zijn daarom niet onafhankelijk van deze kandidaatcohort. Een MRR hierop zou geen geldige holdoutscore voor die checkpoints zijn; het feit dat de querysleutels zelf nieuw lijken of onderling gescheiden zijn, repareert trainingsblootstelling niet.

De cohortmanifest is dus alleen een **kandidaatbron voor een nieuwe lekveilige retrain**. Voor een geldige toets moeten alle 156 identiteiten uit FPNet-training worden geweerd, en moet ook voor de rangschikker worden aangetoond dat holdout-identiteiten niet in training of featurekeuze zijn gebruikt. DEV mag worden benut volgens het vooraf vastgelegde protocol; de 71 HOLD-identiteiten blijven verzegeld tot model, features, kandidaatpool en beslisregel zijn bevroren. Dit werk staat als geblokkeerde afhankelijkheid in issue #11; de R3-evaluator zelf blijft in issue #4.

## 6. Wat we nu wel en niet mogen concluderen

| Bewering | Bewijsstatus op 30-11-2026 |
|---|---|
| De R3-splits kunnen per identiteit uit de gezaghebbende cohortmetadata worden hersteld | Bevestigd voor de 1.800 gemapte groepen; train- en manifesthashes vastgelegd |
| De R3-panelen meten timsTOF-overdracht | Niet ondersteund: nul timsTOF-groepen en 193 onbekende instrumentlabels |
| De 156 identiteiten vormen een al onafhankelijke FPNet-holdout | Niet ondersteund: geen van de identiteiten staat in de huidige FPNet-uitsluitingslijsten |
| De eerdere CAS9 CPU-overlay-meting is een geldige CAS9-score | Nee: MHA-fastpath veroorzaakte een implementatieverschil; de betrokken V28-CAS9-metingen zijn ongeldig |
| De fase-2-evaluator berekent een modelwinst | Nog niet: fixturetests valideren de implementatie; echte R3-score-uitvoer ontbreekt |
| Er is een nieuwe leaderboardverbetering aangetoond | Nee; er is voor deze analyse geen officiële Kaggle-score |

Dit onderscheid voorkomt dat een technisch correcte metadata-audit of een geslaagde fixturesuite als modelwinst wordt gepresenteerd. Op de peildatum waren de acht R3-panelworkers nog actief. De logs lieten per worker ongeveer 125–175 van 225 groepen zien; volledige eindmarkeringen, paired panels, scoreverschillen en gemeten runtimes ontbraken. De volgende empirische stap is daarom niet het aanpassen van modelgewichten, maar het voltooien van dezelfde vooraf vastgelegde paired evaluatie met hash-gecontroleerde inputs en instrumentstrata zichtbaar in het rapport.

## 7. Reproduceerbaarheid en interne verwijzingen

De implementatie en controles staan in `experiments/r3_e2e_20261130/`: `build_strata_manifest.py` construeert de herkomstmetadata, `stratified_eval.py` berekent de query- en stratascores, `test_stratified_eval.py` test de randgevallen en `VALIDATION.md` bewaart de uitgevoerde controles. De deterministische testsuite bevat 14 geslaagde tests; die testresultaten gelden uitsluitend voor fixtures en metadata-integriteit, niet voor biologische generalisatie of leaderboardprestatie.

Het werk is gekoppeld aan GitHub-issues [#4](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/4) en [#11](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/11), en aan pull request [#9](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/9). De CAS9-pariteitsfix staat in `experiments/r3_features_20261130/r3_feature_provider.py`; de bevinding en afbakening zijn vastgelegd in `docs/AUDIT_2026-11-19.rst` onder de CAS9 CPU-fastpath-audit van 30 november. De panelen en volledige datasets blijven op node2; hashes en cohortaantallen zijn in dit hoofdstuk opgenomen zodat de conclusie controleerbaar blijft zonder ruwe wedstrijd- of modeldata in Git te publiceren.

**Evidentieregister.** `R3-MAP-20261130` — scope: development/metadata; noemer: 1.800 groepen; uitkomst: split- en bronjoin gevalideerd; bron: `VALIDATION.md`, train-SHA en strata-manifest-SHA; status: bevestigd binnen deze scope. `R3-INSTRUMENT-20261130` — scope: development/transfer; noemer: 1.800 groepen; uitkomst: 0 timsTOF, 193 `unknown`; bron: hetzelfde manifest; status: bevestigd binnen deze scope. `TTOF-EXPOSURE-20261130` — scope: modelvaliditeit; noemer: 156 identiteiten × zes uitsluitingslijsten; uitkomst: 0 identiteitssleutels uitgesloten in de beschikbare FPNet-folds; bron: `VALIDATION.md`; status: holdout niet valide voor de huidige checkpoints. `CAS9-CPU-PARITY-20261130` — scope: implementatie/runtime; noemer: 120 K1-queries na fastpath-uit; uitkomst: pool-MRR 0,4465 versus 0,4435 en Spearman 0,99997; bron: audit van 30-11 en featureprovider; status: parity bevestigd binnen de gerapporteerde subset. `R3-MODEL-DELTA-20261130` — scope: development score; waarde: ontbreekt omdat panelruns niet compleet waren; status: niet gemeten, geen nulscore.

### Bronnen en bestanden

- `experiments/r3_e2e_20261130/README.md` — meetdefinities, inputcontract en uitvoercommando's.
- `experiments/r3_e2e_20261130/VALIDATION.md` — fixture-uitkomsten en metadata-audit.
- `experiments/r3_e2e_20261130/build_strata_manifest.py` — hashcontrole, joinlogica en bron-/instrumentcategorisering.
- `experiments/r3_e2e_20261130/stratified_eval.py` — end-to-end-metrieken, paired delta's en bootstrap.
- `experiments/r3_features_20261130/r3_feature_provider.py` — CAS9 CPU-fastpath uitschakelen en K1-pariteitsgate.
- `docs/AUDIT_2026-11-19.rst` — CAS9 CPU-fastpath-diagnostiek van 30 november.
- GitHub issues #4 en #11 en pull request #9 — gedeelde backlog, afhankelijkheden en code-review.

## Aanvulling 5 december 2026 — pariteit versus kwaliteitsbewijs

De 300-/120-querywaarden hierboven zijn door Claude gerapporteerde historische diagnostiek; zij zijn in de latere afsluiting van issue #10 niet integraal opnieuw uitgevoerd. Wel is een afzonderlijk, exact aan ep8 gebonden CPU/GPU-bewijs vastgelegd: 40 queries, 39 informatieve correlaties, mediane Spearman 0,999968709, maximale absolute afwijking 0,001763821. De oude mutable-NPZ-vergelijking en R3-pariteitsuitzondering blijven bewaard met hun beperkingen. Zie [broninventaris, softwareafscherming en historische annotaties](../../issue10/README.md). Numerieke pariteit bewijst geen leak-safe timsTOF-kwaliteit; dat vervolg blijft onder issue #11.

## Aanvulling 5 december 2026 — eerste onafhankelijke broncontrole voor issue #11

De kandidaatcohort is vervolgens op Kaggle CPU opnieuw tegen de gemounte
officiële train-snapshot gelegd. Alle 414 manifest rijen kwamen exact overeen
op `ingest_lib`, SMILES, beide identiteitssleutels, formule, ionisatiemodus,
adduct en precursor-m/z. De train-snapshot bevatte 2.539.608 rijen en heeft
SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`.
De kolom `instrument_type` labelde alle 414 rijen als `timsTOF`.

Deze controle maakt de bron en het instrument vast, maar toont juist dat de
huidige checkpoints niet lekvrij zijn: 19.592 trainingsrijen vallen onder 162
van de 164 ruwe/metric-uitsluitingssleutels. De nieuwe FPNet-uitsluiting,
ranker-uitsluitingsaudit, modelbouw en paired DEV/HOLDOUT-panelen zijn daarom
niet afgedaan. De Kaggle-omgeving rapporteerde `pandas_imported=true`; de
worker zelf importeert uitsluitend Arrow en gebruikt geen pandas-dataframe.
De uitkomst is vastgelegd in `reports/issue11_timstof_20261205/` en verandert
de status van issue #11 van geblokkeerd naar gereed voor retrain, niet naar
gesloten.
