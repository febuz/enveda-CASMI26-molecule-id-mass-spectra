# Addendum: hoe het eindresultaat te reproduceren (V39e en V39f van 3 december 2026)

## Doel en maatstaf

Dit addendum beschrijft hoe een derde, bijvoorbeeld de organisator bij de controle van de winnaars, het ingediende resultaat kan nagaan en opnieuw opbouwen. Het gaat over de inzendingen van 3 december, V39e en V39f. Beide zijn V33a met de bekendheidsterm uit hoofdstuk 127. Het addendum steunt op de reproduceerbaarheidsaudit van dezelfde dag (`docs/REPRODUCIBILITY_AUDIT_V39_2026-12-03.md`). Daarin is de volledige afhankelijkheidsboom via de Kaggle-API doorlopen.

De maatstaf komt van de organisator. Externe checkpoints en tussenbestanden mogen worden gebruikt, maar de deelnemer blijft verantwoordelijk *"for ensuring that the training code and permitted data are available and that the model and final solution are reproducible, with reasonable allowance for variability due to random seeds"* (discussie 750330, 22 november). Gesloten bronnen zoals NIST zijn uitgesloten, ook in afgeleide gewichten. De regels voor externe data staan in hoofdstuk 46. De opbouw van het eindnotebook staat in hoofdstuk 45.

## Drie niveaus van reproductie

Reproduceren betekent hier drie verschillende dingen. Elk niveau heeft een eigen toets.

1. **Inferentie herhalen.** Hetzelfde notebook draait opnieuw met dezelfde invoerversies. Verwachting: een byte-identieke uitvoer. De toets is de SHA-256 van `submission.csv`, die het notebook zelf in `submission_audit.json` vastlegt.
2. **Invoer herbouwen.** Elke data-invoer wordt opnieuw gemaakt met eigen code uit de wedstrijddata en primaire bronnen. Verwachting: identiek, of een gemeten en verklaarde afwijking. Primaire bronnen zoals PubChem en Rhea worden namelijk bijgewerkt.
3. **Modellen hertrainen.** Gewichten worden opnieuw getraind met de vastgelegde code, data, uitsluitingen en seeds. Verwachting: niet byte-identiek (GPU-numeriek, bf16), wel binnen een redelijke marge. Die marge is hieronder vooraf gedefinieerd.

Voor niveau 2 en 3 geldt een expliciete acceptatieregel. Laat $\Delta$ het gepaarde verschil zijn tussen de herbouwde en de originele pijplijn op FRESHDEV, in W_COMP (hoofdstuk 128). De herbouw is aanvaard als

$$|\Delta| \le \sigma_{\mathrm{FD}} \approx 0{,}004,$$

de spreiding van een enkele FRESHDEV-meting (hoofdstuk 84). Dat is minder dan een half publiek molecuul (0,008). Een afwijking binnen deze marge valt onder de "reasonable allowance" van de organisator.

## De afhankelijkheidsgraaf

Het notebook heeft veertien invoeren naast de wedstrijddata: twee geüploade datasets en twaalf Kaggle-kerneluitvoers. Recursief doorlopen gaat het om ongeveer dertig kernels. Elke kernel is zelf een opnieuw te draaien bouwstap.

| Laag | Invoer | Bouwwijze | Bron |
|---|---|---|---|
| 0 | wedstrijddata | organisator | `train.parquet`, `test.parquet` |
| 0 | `casmi26-ensemble-assets` | eigen upload (15 november); broncode in `project_source.zip` | wedstrijdtraining; COCONUT via URL + SHA-256 |
| 1 | `casmi26-own-pubchem`, `casmi26-own-prior-fast` | Kaggle-kernel, internet aan | NCBI PubChem FTP |
| 1 | `casmi26-knownness-syn-gen` | Kaggle-generator, internet aan | PubChem Extras, md5 tegen NCBI afgedwongen |
| 1 | `casmi26-quantized-np-library` | Kaggle-kernel, internet aan | LOTUS (Zenodo-record 19360665, onveranderlijk), NPAtlas, COCONUT |
| 1 | `casmi26-bio5-m234-evidence` | Kaggle-kernel, internet aan | Rhea FTP, AlphaFold DB API (v6), AlphaFill API |
| 1 | `casmi26-library-asset`, `-fragment-ablation-and-audit`, `-np-expansion-full` | Kaggle-kernel, internet uit | wedstrijddata, ensemble-assets |
| 1 | `casmi26-canonical-structure-cache` | Kaggle-kernel, internet uit | memoïsatie van structuren (zie gat 2) |
| 2 | panels en rangschikkers (`audit-v4-*`, `t2u-*`, `h1-*`, `h2e-rkfix`, `h2g-regularized-ranker`) | Kaggle-kernels | lagen 0 en 1 |
| 2 | `casmi26-fpnet-v7-node2-a5000-20261128` | eigen upload; training op node2 (A5000) | wedstrijdtraining met 3.110 uitgesloten identiteiten |

## Stap 1: de inferentie herhalen

**Uitvoeren.**
1. Open de ingediende kernel (`develuse/v39e-v33a-knownness-k2-lock`, versie 1; notebook-SHA-256 `887165b1…`).
2. Draai hem zonder wijziging, CPU, internet uit. Kaggle koppelt de invoer standaard aan de versie waarmee het notebook is opgeslagen. Wijkt een invoer toch af, dan stoppen de hashcontroles in het notebook de run.

**Controles in het notebook zelf.** Het notebook stopt bij elke afwijking:
- **RDKit:** 2026.03.3 wordt offline geïnstalleerd uit een vastgezette wheel in de invoer (`--no-index`). De metriek hangt van die versie af.
- **Hashes van de invoer:** elk bestand van de bibliotheekinvoer wordt tegen zijn manifest-hash gecontroleerd. Daarnaast worden de BIO5-bestanden (M2 `a898a78c…`, M3 `76b8e632…`) en de bekendheidstabel (`dad49a04…`) tegen hun vaste hash getoetst.
- **Bronbeleid:** het bevroren bronregister (`source_registry.json`) wordt tegen de werkelijke invoerlijst gecontroleerd (`source_policy.validate_sources`). Een bron die niet in het register staat, stopt de run.

**Toets.** `submission_audit.json` bevat onder meer:
- `submission_sha256`;
- `status = passed`;
- `degraded = 0`;
- `pandas_imported = false`;
- de bekendheidsvelden (`knownness_rows`, `knownness_locked`, `knownness_applied`).

Bij V39e is de vastgelegde uitvoer-SHA-256 `bfc98ac1…`.

**Uitgevoerde controle (3 december).** Een ongewijzigde kopie van het notebook draaide als aparte kernel (`develuse/casmi26-repro-v39e-check-20261203`, notebook `887165b1…`). Die gaf `submission_sha256 = bfc98ac1…`, **byte-identiek aan V39e**, met dezelfde bekendheidsvelden (297 vergrendeld, 103 toegepast; 5.719 s; AUDIT f24d3e5). Niveau 1 is daarmee aangetoond.

**Kanttekening.** Bij een inzending draait Kaggle het notebook opnieuw op de verborgen test. De uitvoer van een commit-run hoort bij de zichtbare test, een kopie uit de training (hoofdstuk 127). Byte-identiteit op die kopie bewijst dat de code deterministisch is. Over de verborgen test zegt het niets.

## Stap 2: de invoer herbouwen

**Uitvoeren.**
1. Kopieer elke bouwkernel van laag 1 (fork) en draai hem.
2. Vergelijk de SHA-256 van zijn uitvoer met de hash die in het notebook is vastgezet.
3. Bouw daarna laag 2 op de herbouwde laag 1.

De code van elke kernel staat op Kaggle. De lokale bouwscripts staan in git; de paden zijn per bron gegeven in het bronregister en in `docs/ASSET_PROVENANCE.md`.

**Verwachte afwijking door bijgewerkte bronnen.** PubChem, Rhea en AlphaFill worden bijgewerkt. Een herbouw op een later moment geeft daardoor andere bestanden, en dus een andere hash. Zo'n afwijking wordt gemeten en niet weggepoetst.

Het voorbeeld is de bekendheidstabel. De generator haalt de PubChem-Extras op en controleert ze tegen NCBI's md5. Met de bestanden van 28 november reproduceerde dezelfde code de screenwaarden voor alle 258.459 panelsleutels exact. Met de bestanden van 3 december verschilden 337 sleutels, met een gemiddelde $|\Delta \ln(1+n_{syn})|$ van $2{,}8\cdot10^{-5}$ (AUDIT bc301d7). Elke generator rapporteert op deze manier:
- de bronversie en checksum per bestand;
- het aantal gewijzigde sleutels;
- de grootte van de wijziging.

## Stap 3: de modellen hertrainen

**FPNet v7** (vingerafdrukgewichten, gebruikt sinds V26e). `run_manifest.json` in de dataset legt vast:

| Wat | Waarde |
|---|---|
| Trainingsdata | wedstrijdtraining, SHA-256 `9423f90e…`; 2.320.687 spectra na uitsluiting van 3.110 identiteiten (lijst `0c1b5b28…`) |
| Validatiesplitsing op identiteit | `sha256(inchikey14 + 'fpval') % 100 < 3` |
| PeakTransformer | 12 epochs, seed 20261128 (d 256, 6 lagen, 8 heads) |
| MLP | 10 epochs, seed 20261129 (breedte 3072, diepte 3) |
| Rekentijd | ongeveer 1,8 uur op een RTX A5000 |
| Trainingsscript | `experiments/v24_colab_proofs_20261126/worker_node2_a5000_fpnet_v7.py`, SHA-256 `39fa96df…` |

De hertraining kan op Kaggle-GPU of Colab. De acceptatie verloopt in twee stappen:
- **Gepaarde screen:** de screen van het origineel herhalen (isomeer-MRR@25 op 7.396 fpval-identiteiten). Het verschil met de originele v7 moet binnen het 95%-interval van de oorspronkelijke screen liggen.
- **Eindtoets:** de acceptatieregel $|\Delta| \le 0{,}004$ op FRESHDEV.

**Rangschikkers** (H2e, H2g). Dit zijn LightGBM- en ExtraTrees-modellen op CPU, met vaste seeds, getraind in Kaggle-kernels. Hertrainen is opnieuw draaien. Een eerdere controle gaf exacte CPU-pariteit tussen lokaal en Kaggle (manifest van `ensemble-assets`: *"CPU folds reproduce local exactly"*).

## Stap 4: opnieuw indienen onder dezelfde poorten

Een herbouwde inzending gaat door dezelfde guard als het origineel. De guard (`submit_own.py`) eist:
- een claim die minstens 10 minuten oud is;
- dat bouwer en indiener dezelfde zijn, en een onafhankelijke reviewer;
- dat er geen dubbele inzending is;
- dat de uitvoer geldig is volgens RDKit 2026.03.3;
- dat het bronbeleid klopt.

Zolang node2 uit staat, draait dezelfde guard ongewijzigd op een Colab-VM (`tools/colab_guard.py`). Het tool controleert eerst de SHA's van de guard-bestanden. De dry-run voor V39e gaf daar 29 controles, waarvan alleen "geen dubbele inzending" rood was, zoals verwacht.

## Herkomst, licenties en NIST

Elke bron heeft een vermelding in het bevroren bronregister: afhankelijkheden, bewijs en NIST-status. De licenties per onderdeel staan in `ensemble-assets/LICENSES.txt`:
- eigen code: MIT;
- COCONUT: CC0;
- LOTUS, NPAtlas en Rhea: CC BY 4.0;
- PubChem: publiek domein.

Er zit geen NIST-data en geen gewicht dat van NIST is afgeleid in de keten. De eigen externe spectrabibliotheken (MassBank, GNPS) zitten niet in V39e/V39f.

## Bekende gaten en hun herstel

De audit van 3 december vond drie gaten en één documentatiefout. Ze staan hier ongepolijst, omdat een controleur ze anders zelf vindt.

1. **Het trainingsscript van FPNet v7 stond niet in git.** Het bestond alleen ongecommit in de werkmap van de agent die het schreef, en op node2. Herstel: het script wordt gecommit (gevraagd op de bus, #1424). Zonder dat script is stap 3 voor deze gewichten niet uitvoerbaar.
2. **De structurencache leest een dataset van derden** (`rishavae/casmi-2026-candidate-database`, PubChem-shards).
   - De cache memoïseert alleen de omzetting van een ruwe SMILES naar metric-sleutel en canonieke SMILES. Hij bevat geen kandidaten, query-sleutels of voorspellingen.
   - Elk bestand wordt op SHA-256 gecontroleerd, en een steekproef van 32 regels wordt met RDKit nagerekend.
   - Herstel: de cache herbouwen uit de eigen PubChem, of weglaten (looptijd 1,7 uur tegen een budget van 9 uur). Toets dan of de uitvoer byte-identiek blijft.
3. **Niet elke download heeft een vaste versie of afgedwongen checksum.** Dat geldt voor NPAtlas, Rhea, AlphaFill/AlphaFold en de PubChem-downloads in `own-pubchem` en `own-prior-fast`. Herstel: elke generator legt per bestand versie en checksum vast, en dwingt die af zoals de bekendheidsgenerator doet.
4. **Documentatie.** Het bronregister noemde gat 2 niet. Bovendien selecteerde `casmi26-fresh-np-manifest` de FRESHDEV- en CONFIRM-cohorten met een popularity-prior van een derde partij (`dmitriigluzdov/casmi26-pubchem-popularity-prior`). Die cohorten bepaalden welke 1.200 identiteiten buiten de FPNet-training bleven.
   - Dat is geen trainingsinhoud, maar wel herkomst, en hoort in het register.
   - De cohorten opnieuw afleiden zou de uitsluitingslijsten en dus de modellen veranderen. Dat is vóór de codevries niet haalbaar. Daarom staat het hier vermeld.

## Controlelijst voor een controleur

| Stap | Handeling | Verwacht |
|---|---|---|
| 1 | Draai `develuse/v39e-v33a-knownness-k2-lock` v1 ongewijzigd | `submission_sha256 = bfc98ac1…`, `status = passed` |
| 2 | Draai `casmi26-knownness-syn-gen` | md5-controle tegen NCBI geslaagd; driftrapport per sleutel |
| 3 | Vergelijk de invoer-SHA's in het notebook met de herbouwde uitvoer van laag 1 | gelijk, of een gedocumenteerde drift |
| 4 | Hertrain FPNet v7 met het vastgelegde script, de data en de seeds | gepaarde screen binnen het 95%-interval; $\lvert\Delta\rvert \le 0{,}004$ op FRESHDEV |
| 5 | Lees het bronregister naast de afhankelijkheidsgraaf | elke bron verantwoord; afwijkingen staan bij de gaten hierboven |

## Herkomst

| Onderdeel | Locatie |
|---|---|
| Reproduceerbaarheidsaudit | `docs/REPRODUCIBILITY_AUDIT_V39_2026-12-03.md`; AUDIT 44bb9ba |
| Reproductiekernel | `experiments/repro_20261203/` (kopie van het notebook `887165b1…`) |
| Guard op Colab | `tools/colab_guard.py`; AUDIT a2f5f2b |
| Bekendheidsgenerator en pariteit | `experiments/v39e_knownness_20261203/`; AUDIT bc301d7, c5e509f |
| FPNet v7 | Kaggle-dataset `casmi26-fpnet-v7-node2-a5000-20261128` (`run_manifest.json`, `RESULT.md`) |
| Opmerkingen van de organisator | discussies 746430 en 750330; de vraag van de eigenaar in 764288 (3 december nog onbeantwoord) |

## Na de deadline: de twee geselecteerde eindinzendingen (15 december 2026)

Dit hoofdstuk beschrijft de reconstructie van V39e en V39f, de inzendingen van 3 december. Die twee zijn **niet** de uiteindelijk geselecteerde finales. Voor de wedstrijdcontrole telt onderstaande tabel; zij is per inzending afzonderlijk vastgelegd.

| Veld | dj_slag v5 RiskOn v2 (geteld) | dj_slag v5 SAFE |
|---|---|---|
| Inzending | 59882417 | 59882412 |
| Kernel | `develuse/dj-slag-v5-riskon` | `develuse/dj-slag-v5-safe` |
| Notebook sha256 | `e7fc473bd436bc46a1146187e7cd42b6ed202688b965fddb5be07f6278151f40` | `f4a6bb721ca37ecbf12856bba8d601074861768e110ace98082a8219f96f9f8d` |
| Notebookomvang | 395.499 byte | 395.476 byte |
| Basis | dj_slag v3, `e089bde0b7725bf3` | dj_slag v3, `e089bde0b7725bf3` |
| Gewichtenpakket | `casmi26-dj-slag-v5`, receipt `036c5d01001fb674c85b575b213793292406d661be5a4d404dcb3fb65ff3d9ae` | idem |
| Bronnenregister | 49 vermelde bronnen (`source_registry.json`) | 49 vermelde bronnen |
| Publiek / privé | 0,381 / 0,340 | 0,379 / 0,332 |
| Uitvoercontrole | COMPLETE; 400 moleculen, 25 unieke identiteiten per molecuul | COMPLETE; idem |

Het bronnenregister legt per bron de afhankelijkheden en het bewijs vast, maar bevat geen licentieveld. De licenties staan per dataset op Kaggle en in hoofdstuk 46; wie de inzending narekent, moet ze daar en niet in het register opzoeken. Dat is een tekortkoming van het register, niet van de inzending.

## Het narekenen van een claim van derden

Een gemelde score is een auteursclaim totdat zij is nagerekend. Wie dat wil doen, heeft de exacte versie nodig, niet de huidige stand van een tak. De winnende inzending meldt 0,509 privé; de bijbehorende code staat onder MIT en de te gebruiken versie is de tag `v13-winning-submission`, commit `4f4a5b34e81a42bb91c2193a0ee28ab0bb33bdbb`. De latere herschrijving op `main` is een andere oplossing en is dus de verkeerde basis voor reproductie van die claim. In die vastgelegde versie leest `scripts/forward_v6/eval_forward_v6.py` op de regels 494 tot 518 zowel de correcte als de gepermuteerde koppelingen in; die structuur is onafhankelijk nagelezen (15 december 2026) en vormt de aanleiding voor de negatieve controle in hoofdstuk 136.
