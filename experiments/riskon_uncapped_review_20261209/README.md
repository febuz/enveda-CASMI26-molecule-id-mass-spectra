# RiskOn — review van het 5mart-auditpakket, 9 december 2026

De eigenaar wees expliciet naar `Documents/Admin/Ondernemen/5mart` als bron
van aanvullende fouten, caps en ontbrekende onderdelen. Deze review gebruikt
het aangeleverde `MS_Molecule/uncapped/casmi_uncapped_v2.zip`, SHA-256
`90b9fa17b24d0b787cc785baec31b26484d181e687af2480576e4438a2c4cb01`.
De oorspronkelijke bestanden zijn ongewijzigd. De bronmodules zijn aangeleverd
in die audit; `shared_matrix_runtime.py` hier is daarvan een afgeleide met
uitsluitend de hieronder beschreven compatibiliteitsfix.

## Uitgevoerd en gevonden

- Alle 22 modulehashes kloppen. Vier notebooks parsen; hun CFG-expressies zijn
  afzonderlijk uitgevoerd. De bronnotebooks bevatten geen opgeslagen resultaten.
- Op node2 slagen oorspronkelijk 25 van 26 regressietests. VT0 faalt omdat
  `LazyFrame.collect_batches` op de geïnstalleerde Polars ontbreekt.
- `polars_batch_compat.py` gebruikt die API indien beschikbaar. Anders schrijft
  Polars de gefilterde selectie naar een tijdelijk Parquetbestand en leest Arrow
  batches van hoogstens 4096 rijen. Alle geselecteerde rijen blijven beschikbaar.
  Een contextmanager ruimt ook bij vroegtijdig afbreken het tijdelijke bestand op.
- Na herstel slagen 29 tests op node2, inclusief volledige rijvolgorde en
  duplicaten voor 0, 1, 601, 4097 en 50001 rijen. Geen checkpoint/GPU-test.
- De aangeleverde NumPy L2-batchmock slaagt eveneens. Dit bewijst de mockformule
  en rijuitlijning; echte Torch/CUDA-inferentie is daarmee niet getest.

De compatibiliteitsnotebook verandert geen scoregewichten, caps of rangbeleid.
Het is een gecontroleerde revisie van de aangeleverde RiskOn-L2PC-uncapped-v2,
geen goedgekeurde inzending. De volledige kandidaatmatrix blijft in RAM in de
oudercode. Tijdslimieten, volledige modeldekking en piekgeheugen zijn open.

## Nieuwe onafhankelijke diagnose van de residual-ranker

`audit_existing_evidence.py` vergelijkt 21 features op dezelfde query/kandidaat-
sleutels. De opgeslagen R3DEV-trainingsrepresentatie en de inferentiereplay zijn
niet gelijk. `fp_mlp` verschilt op 1858/1870 C1-, 3725/3774 C2- en 3725/3773
C3-shortlistrijen. `coconut` verschilt op 177 C3-rijen. Baseline-gap/rang wijken
ook op enkele rijen af. Details en bronhashes staan in `evidence/evidence_audit.json`.

De exacte notebookexportreplay van de eerdere reparatie gaf MRR@25 0,49198,
tegen E0 0,50679. Klasse 3 verloor 26 juiste eerste plaatsen. De gerapporteerde
0,52873 uit het andere featurebestand wordt dus niet gereproduceerd door deze
integratie. De verschillen identificeren een contractbreuk; een afzonderlijke
feature-ablatie is nog nodig om het verlies causaal toe te rekenen. Niet oplossen
door bij evaluatie labels of oorspronkelijke ground-truthkenmerken terug te zetten.
De volgende training moet hetzelfde labelvrije featurepad gebruiken als productie.

## Caps — wat de beschikbare data wel en niet bewijzen

De opgeslagen fold-0 L2-windowproef omvat 150 identiteiten. De waarheid staat
129 keer in top25, 145 keer in top100, 149 keer in top300 en 149 keer in top600.
Eén juiste kandidaat staat lager dan 600 maar nog in de pool. Bij één query
is het bronvenster eerder door een count-selectie verkleind.

Dit is L2-rangschikking. Het is geen herberekening van de oorspronkelijke FPNet-
voorselectie. De oorspronkelijke scores per kandidaat en hun selectietrace
ontbreken in deze samenvatting; daardoor zijn de causale verliezen door FPNet,
de 30k-regel en het 75-quotum onbekend. Die moeten worden gelogd vóór afkap,
met afzonderlijke source-row, structure_id en metric-key. Verloren kandidaten
kunnen niet uit een reeds afgekapte `e5_dump` worden gereconstrueerd.

De 0,120 van de LockOnly-probe is een MRR-bijdrage, niet een vastgesteld aandeel
van 12% locked queries. Daarom is `0,12 + 0,88 * 0,49` geen bewezen forecast.
Meet de cohortfractie en de conditionele MRR op dezelfde populatie.

## Beslissingen voor de RiskOn-vervolgversie

| Onderdeel | Status en volgende stap |
|---|---|
| 600/30k/75 bronselecties | Aangeleverde uncapped-route omzeilt ze; geen nieuwe cap toegevoegd. Meet volledige vensters vóór selectie en log verlies per metricgroep. |
| Float64 massa, getekende ppm | Goede interfacecorrectie. Oude modelinput `mass_error_ppm` niet ongemerkt herdefiniëren. Priorbias apart kalibreren. |
| Volledige stereo en tautomeren | Behouden als structure_id; officiële slot-deduplicatie blijft aparte metric-key. Extra stereovarianten garanderen geen officiële recallwinst. |
| Verse scores en joins | Hash, rijidentiteit, finite/missing-status en dekking behouden. Datasetbestand niet boven verse werkscores laten kiezen. |
| Tijdsfallback | Rijen registreren met expliciet ontbrekende modelkenmerken. Registratie is geen voltooide scoring. |
| Buurnetwerk | Schemafix afzonderlijk testen. Activeren van dezelfde-key steun bij verschillende moleculen kan foutieve isomeren versterken. |
| Populariteit z-schaal | Nieuwe scoredefinitie, apart meten; geen ongemeten kwaliteitsclaim. |
| M7 | PASS/FAIL/UNKNOWN als diagnostiek; geen verzonnen quantum- of stabiliteitsbewijs. |
| L2 leider/prefilter | Geen huidige promotiegrond. Safe-L2Lead officieel 0,179, ref 59597225, via API opnieuw bevestigd. |
| Residual-ranker | Eerst featurecontract herstellen en train-only refit, daarna onafhankelijke domeinvalidatie. |

RiskOn RC9-10 staat officieel op 0,377, Safe-v3 op 0,382. Geen van deze
gerepareerde artefacten heeft een aangetoonde verwachting boven 0,50. De
geautoriseerde ene submissie is niet door deze review gebruikt. Afstemming met
Claude gebeurt via AgentBus #2305 en de daaropvolgende resultaten. Alexander
krijgt pas een nieuw exact-versiepakket wanneer uitvoering en scorebewijs kloppen.

## Reproduceren

Codegeneratie lokaal, alle model/data-tests op node2. Pak het hash-gecontroleerde
bronarchief uit in een eigen map. Kopieer deze `shared_matrix_runtime.py` en
`polars_batch_compat.py` naar `patched_modules/` en `test_polars_compat.py` naar
de uitgepakte hoofdmap. Voer daar uit:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 POLARS_MAX_THREADS=1 \
PYTHONPATH=patched_modules python3 -m unittest -v \
  test_uncapped_pipeline test_shared_runtime_audit test_polars_compat
```

`build_compat_notebook.py --source <original-l2pc-uncapped-v2.ipynb> --out <directory>`
vereist de exacte bronhash, compileert alle modules en cellen, voert CFG uit,
verwijdert oude celuitvoer en schrijft notebook plus hashmanifest. Dit voert
geen Kaggle-modellen uit en pusht niets naar Kaggle.

Bewijsbestanden bevatten alleen geaggregeerde resultaten, bronhashes en testlogs.
Raw data, checkpoints en de omvangrijke notebooks blijven buiten Git.
