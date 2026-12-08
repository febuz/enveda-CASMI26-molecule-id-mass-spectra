# Backlog voor de eigen GPU's en de EPYC-server

Opgesteld op 21-11-2026 door Claude, op verzoek van Edwin.

Zodra de server draait, wordt dit lijstje van boven naar beneden afgewerkt. **De GPU's en de EPYC-kernen werken tegelijk**, want elk item staat in één van die twee sporen.

**Regels voor elk item:**

- Alleen eigen code, wedstrijddata en datasets die we zelf uit primaire bronnen hebben gebouwd (`docs/ASSET_PROVENANCE.md`).
- Elk item heeft een vooraf vastgelegde beslisregel. Die staat in `docs/AUDIT_2026-11-19.rst` vóórdat de run start.
- Uitvoer gaat naar een **privé** Kaggle-dataset en wordt opgenomen in `registry/model_registry.jsonl`.
- Het token komt alleen uit `~/.kaggle/access_token` of een omgevingsvariabele.
- Codex hoort vooraf op `~/agentbus` wat er draait, zodat niets dubbel loopt.

De hardware is nog niet precies bekend. Daarom staan schattingen in GPU-uren en kernuren. Als referentie: Kaggle heeft 4 kernen, dus een EPYC met 64 tot 128 kernen is 15 tot 30 keer zo snel per CPU-taak.

## Minimum voor dag 1 (22-11)

Dit is het strikte minimum. De rest is optioneel en hangt af van de uitkomsten.

| # | Spoor | Taak | Toets | Script | Duur | Status |
|---|---|---|---|---|---|---|
| G1 | GPU | Architectuurzoektocht FPNet: families mlp, tf, cnn, met selectie op de onbekende groep | T5 | `server_nas.py` (draaiboek `SERVER_NAS_RUNBOOK.md`) | ~8 u wandklok op 6 kaarten | **klaar** |
| G2 | GPU (1 vrije kaart) | Wereldmodel (JEPA-stijl) en drie wereldtoetsen | T7 | `fpnet_train.py --epochs-wm` (draaiboek, laatste sectie) | 2–4 GPU-uur | **klaar** |
| E1 | EPYC | Officiële wedstrijdsleutel (RDKit 2026.03.3, tautomeer-InChIKey14) voor de **hele eigen PubChem-laag** | voorwaarde voor T10 | `experiments/own_assets/build_pubchem_keys.py` | ~110 mln structuren × ~15 ms ≈ 460 kernuur, dus 4–8 u | wacht op `casmi26-own-pubchem` |

**Waarom E1 op dag 1.** De eigen PubChem-laag komt binnen met de standaard-InChIKey. De metriek gebruikt echter de tautomeer-canonieke sleutel.

Op Kaggle is die omrekening voor 110 miljoen structuren onhaalbaar (ruim 100 uur op 4 kernen). Op de EPYC is het één nacht. Daarna scoort het PubChem-kanaal direct in dezelfde sleutelruimte als de metriek, zonder tautomeerlekken.

## Daarna, in volgorde van verwachte winst

| # | Spoor | Taak | Toets | Beslisregel (vooraf) | Duur | Hangt af van |
|---|---|---|---|---|---|---|
| E2 | EPYC | **Grotere TRAIN-panelen**: harness-v4-panelen (fragmentkenmerken v3, bibliotheek, fp-kenmerken) voor alle publieke NP-identiteiten buiten DEV, HOLDOUT en het verse panel | basis voor T11 en T12 | meer identiteiten ≥ 3× huidige TRAIN | Kaggle deed ~11 u per deel; EPYC ~0,5–1 u | – |
| E3 | EPYC | **Rangschikker opnieuw trainen** op E2 (klasse-gemengd LambdaRank, zaden 17/41/83), plus een geneste hyperparameterzoektocht | T11 | vers panel: ≥ +0,011, geen klasse < −0,01 | 1–2 u | E2 |
| G3 | GPU | **Experts per energie** (20/40/60 eV) met poort: gemiddelde, product, geleerde poort, orakel; op de NAS-winnaar | T3 | poort overbrugt ≥ 30% van de afstand gemiddelde→orakel, geen groep slechter | 1–2 GPU-uur | G1 |
| G4 | GPU | **FPNet met bibliotheek-dropout en nadruk op klasse 3**: de NAS-winnaar opnieuw trainen met de uitsluitingslijst | T11 | niet-inferieur en ≥ 30% minder bibliotheekafhankelijk | 3–6 GPU-uur | G1 |
| G5 | GPU | **Eigen voorwaarts spectrummodel** (structuur → spectrum, per energie), getraind op wedstrijddata. Gebruikt om kandidaten te herordenen met de gelijkenis tussen voorspeld en gemeten spectrum | nieuw (laag C) | vers panel: klasse 2 ≥ +0,011, looptijd in het notebook ≤ 30 min voor ~4 mln kandidaten op T4 | 8–16 GPU-uur | – |
| E4 | EPYC | **NP-uitbreiding v2 op volle schaal**: tweede reactiestap op alle COCONUT-ouders en eigen LOTUS/NPAtlas-ouders | T9 | gewonnen juiste eerste antwoorden > verloren | 2–6 u | eigen LOTUS-build |
| E5 | EPYC | **Fragmentkenmerken v3 voor het verse panel** (Codex: 1.000 DEV + 200 CONFIRM), één keer berekend en bevroren | T9–T12 | n.v.t. (infrastructuur) | ~1 u | afstemming Codex |
| G6 | GPU | **Precisiestudie** voor de onbekende groep: fp32 tegen bf16 tegen fp16, en de fijne massacodering aan of uit | ch. 57 | RMSE en isomeer-MRR per groep; kies de goedkoopste precisie zonder verlies > 0,005 | 1–2 GPU-uur | G1 |
| E6 | EPYC | **QEC-2 kruissyndroom** en vervolg op T1, zonder labels op S1 en de test | T8 | als T1 | < 1 u | T1-uitslag |

## Bewust niet op de server

- **Vingerafdrukken voor de hele PubChem-laag vooraf berekenen.** Dat kost ~56 GB voor 110 miljoen structuren. In het notebook kost het voor ~4 miljoen kandidaten in de massavensters ~17 minuten op 4 kernen. We doen het dus ter plekke.
- **Bibliotheekgroei uit externe spectrumbronnen.** Geen NIST en geen derden. Alleen wedstrijddata.
- **Een tweede Kaggle-account** voor extra rekenkracht. Dat is verboden: één account per deelnemer.

## Bediening

- **GPU-spoor:** `tmux new -s gpu`, dan `python server_nas.py ...` zoals in het draaiboek. G2 en G6 gaan op de kaart die vrijkomt.
- **EPYC-spoor:** `tmux new -s cpu`. Elk E-script krijgt `--workers N` (standaard: alle kernen min 4) en `--out ~/casmi26_server/<item>/`. Het schrijft een `manifest.json` met hashes, en uploadt met `--upload` naar een privé dataset `develuse/casmi26-server-<item>`.
- **Na elk item:** Claude neemt de uitkomst op in het auditdocument, het register en hoofdstuk 58. Het item gaat pas naar het inzendnotebook na bevestiging op het verse panel én akkoord van Edwin.

## Nog te bouwen vóór de server vrij is

1. ~~`build_pubchem_keys.py` (E1)~~ gebouwd op 21-11: hervatbaar, `--workers`, controleert RDKit 2026.03.3 en aspirine.
2. `experiments/audit_20261119/server_panels.py` (E2 en E5): de bestaande harness-v4-worker met `--workers` in plaats van de Kaggle-limiet van 4.
3. Een sectie "EPYC-spoor" in `SERVER_NAS_RUNBOOK.md`, met de commando's van E1 tot en met E3.

## Opslagplan voor grote bestanden

Opgesteld op 21-11, op aanwijzing van Edwin: plan schijfruimte en geheugen voor de grote PubChem-bestanden over Kaggle, de MacBook, Colab en de server.

**Uitgangspunt.** Het grote spul blijft in de cloud.

- De MacBook heeft 25 GB vrij (88% vol) en houdt alleen code, rapporten en manifesten.
- Bronbestanden worden gestreamd en nooit opgeslagen.
- Elk groot bestand bestaat op precies één plek als bron van waarheid: een privé Kaggle-dataset of Kaggle-kerneluitvoer. Andere omgevingen halen het daar één keer op.

| Bestand | Grootte | Kaggle | MacBook | Colab (ehhauwert, premium) | EPYC-server |
|---|---|---|---|---|---|
| PubChem-FTP-bronnen (`CID-InChI-Key` 7,4 GB, `CID-SID` 2,0, `CID-SMILES` 1,5, `CID-Mass` 1,4, `CID-PMID` 0,3) | 12,6 GB gz | **gestreamd**, nooit op schijf | nooit | gestreamd (alleen bij noodroute) | gestreamd (alleen bij herbouw) |
| Eigen PubChem-laag (`pubchem_own_*.parquet`, ~110 mln rijen, zstd) | ~5–6 GB | **bron van waarheid**: uitvoer van `casmi26-own-pubchem`; volgende kernels koppelen hem alleen-lezen, zonder kopie | **nooit**; alleen `pubchem_own_manifest.json` (KB) | alleen als noodroute (zie onder), uitvoer naar Drive `casmi26/own_pubchem/` | één keer ophalen via de Kaggle-API voor E1 |
| Sleutels voor de officiële metriek (E1, `keys_*.parquet`) | ~1,5 GB | privé dataset `casmi26-server-pubchem-keys` | nooit | – | lokaal gemaakt, daarna geüpload |
| Eigen documentatieprior (`own_pool_popularity.csv`, ~711k structuren) | ~30 MB | kernelbron van popdev-own en van het inzendnotebook | mag (klein), maar niet in git | mag | mag |
| Bibliotheek (1,02 mln spectra), FPNet, rangschikkers | 1–3 GB | bestaande privé datasets en kernels | nooit | ophalen bij Colab-training | ophalen voor G1–G6 |
| Grotere TRAIN-panelen (E2) | naar schatting 5–15 GB | privé dataset; **eerst het quotum controleren** bij meer dan 10 GB | nooit | – | lokaal gemaakt, daarna geüpload |

**Geheugen en schijf voor de PubChem-build op Kaggle.**

- Arrays van 260 miljoen plaatsen: massa 1,0 GB, filter 0,3 GB, InChIKey 3,6 GB en vier tellers 4,2 GB.
- Elke array wordt vrijgegeven zodra hij verwerkt is. De InChIKeys gaan zonder Python-lijst naar strings. Een eerdere versie bouwde een lijst van 110 miljoen strings, ongeveer 8 GB; die is op 21-11 vóór de volle run gerepareerd.
- Verwachte piek: ongeveer **15 GB RAM**. Elke stap logt `rss_gb`.
- Schijf: de shards plus één spilbak, piek ongeveer 7 GB van de 20 GB voor `/kaggle/working`.

**Noodroute: Colab Pro van ehhauwert@gmail.com.**

- Wanneer: de Kaggle-run stopt door geheugen, of `rss_gb` komt boven 25 GB.
- Hoe: High-RAM-runtime (~51 GB) met hetzelfde script. `--out` wijst naar de Drive-map `casmi26/own_pubchem/` van ehhauwert; daar is premiumcapaciteit.
- Daarna: van Drive als privé Kaggle-dataset uploaden, zodat er weer één bron van waarheid is.
- Het token komt alleen uit Colab Secrets. De Drive van develuse wordt niet gebruikt; die dient voor de chat-sync.

**MacBook-regels.**

- Geen downloads boven 100 MB per item.
- Geen datasets in `~/Kaggle/CASMI/CASMI2026`. De repository blijft onder 1 GB; nu 838 MB.
- `reports/` bevat alleen JSON- en tekstsamenvattingen.
- Lokaal draaien geen data- of modelexperimenten (AGENTS.md).

## G7: JEPA-voorselectie voor snelheid en minder rekenwerk (owner 22-11)

- **Idee.** Het wereldmodel (G2) leert een inbedding $\mathbf{z} = g(\mathbf{x})$ van het spectrum en een voorspeller $h(\mathbf{f},\mathbf{c})$ uit vingerafdruk en omstandigheden. Alle kandidaten krijgen in één matrixproduct $\mathbf{H}\mathbf{z}$ een score. Daarna krijgen alleen de beste $K$ (bijvoorbeeld 200) de dure RDKit-fragmentkenmerken.
- **Waarom het loont.** Nu kost een volledig gescoord molecuul ongeveer 5,4 s op CPU, vooral aan fragmentkenmerken voor alle kandidaten in het venster. De mediaan in PubChem-vensters is ~10.000 kandidaten. Voorselectie maakt het fragmentwerk naar verwachting 5–50× kleiner, en daarmee past ook het grotere eigen PubChem-kanaal (T10) binnen de looptijd.
- **Beslisregel, vooraf.** Op het NP-ontwikkeldeel en daarna het verse panel:
  - de juiste structuur blijft in de top-$K$ bij ≥ 99% van de klasse-1/2-identiteiten;
  - MRR niet-inferieur (≥ −0,005);
  - looptijd van de fragmentstap ≥ 5× lager.
- **Hangt af van:** G2 (wereldmodel getraind; Colab-notebook van zcode staat klaar).
- **Niet:** JAX/XLA. Het knelpunt is RDKit op CPU, en dat versnelt JAX niet. De bibliotheekzoektocht draait al als GPU-matrixproduct.
