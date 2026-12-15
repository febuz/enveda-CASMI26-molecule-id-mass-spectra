# Parkeerstand CASMI / AlphaFill / CASPER 1BN — 15-12-2026 (~17:15Z)

Besluit van de eigenaar: CASMI, de AlphaFill-versie en de 1BN-versie worden **voor nu geparkeerd**; de focus gaat naar transfer learning naar
Numerai en Signals (`~/Documents/Signals/Analysis/2026-12-15_molecuul_aandeel_transfer/ONTWERP.md`). Dit bestand is het plan en de backlog om later weer op te pakken.

## Wat er staat (PR #220, label `no-automerge`, branch `claude/casper-1bn-20261215`)
- `CASPER_1BN_technische_paper.md`: hoofdstuk 1-10 (model, statistiek, rangschikkingstheorie, licentie §4.5, massa-representatie §4.6, folds als componenten §9.3), **hoofdstuk 11 conclusie** (0,80 vraagt klasse-3-MRR 0,33-0,65, plan M0-M4 met poorten) en **Addendum A** (trainingsplan 4x RTX 4000 Ada + EPYC 9254, rekenbudget F1-F4 2,9-12,3 dagen).
- `00_OPZET.md` (verhaal, Deel III met 1e t/m 4e, 6e, 18e, 79e, 104e plaats en kadirov0/japanopendatalab).
- `repro/`: `technische_getallen.py`, `compute_4x4000ada.py` (+ uitvoer), `massgrid_check.py`, `score_xtest.py`, `KRUISTOETS_SET_V.md`, `PREREG_KRUISTOETS_20261215.md`.
- `ChemField/mbank` (PRIVÉ, v0.1.0, 36 tests): massa's als geheel getal (pico-Da), AME2020-tabel met sha256.

## Wat nog loopt (niet gestopt, behalve de monitor)
- Kaggle, privé, CPU: kernels `develuse/xtest-v5-safe`, `xtest-v5-riskon`, `xtest-v3`, `xtest-v4-wissel`, `xtest-cas9-25m` (RUNNING op 16:14Z) en `develuse/repro-kadirov0-e006` (GPU, verwacht privé 0,382). Ze bezetten de 5 CPU-sessies van het gedeelde account; ze eindigen vanzelf.
- De monitor `monitor_xtest.sh` is **gestopt** (mijn eigen taak), zodat hij tijdens het parkeren geen nieuwe kernel pusht. `xtest-v39cz` is dus **niet** gepusht (scratchpad `xrun_v39cz-volledig`).

## Backlog bij hervatten (in volgorde)
1. **Kruistoets afronden:** status ophalen (`kaggle kernels status`), `submission.csv` + `submission_audit.json` downloaden (controleer `export_order_source: dedup_test_parquet` en fallbacks), scoren op node2 met `score_xtest.py`, Spearman tegen privé (n=7 vraagt rho >= 0,786; zonder V39cz en TB531 maar 5 punten), addendum in prereg en paper §9.2.
2. **TB531** patchen (leest `COMP/'test.parquet'` op ~8 plaatsen): `COMP` herdefiniëren als spiegelmap met symlinks; kost GPU-quotum.
3. **e006-reproductie** eenmaal controleren en licentie vastleggen.
4. **Paper:** Deel V/VI van de OPZET zijn nog skelet; idempotentietoets van kappa_met (§2.3); recall per peellaag niet gemeten; AlphaFill-ablatie op **componentniveau** is een voorstel (§9.3), niet nagegaan of onze implementatie dat al deed.
5. **mbank:** de poort voor float64 meten op echte kandidaatlijsten (aantal lijsten waarvan de top-25 verandert bij tiebreak float32 -> geheel raster; SD van `precursor_error_ppm`), op node2.
6. **1BN-training:** machinetoegang, RAM/NVMe, `nccl-tests` en matmul-benchmark; downloads (japanopendatalab laag 1/2 van 259/295 MB, COCONUT, PubChem) alleen met go van de eigenaar, één download per bron.
7. **Universum** (laatste combinatie van de kennisgrafen in het dashboard, `knitweb-monitor` heeft alleen een tab "Knowledge graph"): welke grafen erin moeten is niet vastgelegd.
8. **Dataset-gebruik door anderen** (`develuse/*` op Kaggle): de lijsttaak is door de eigenaar gestopt; alleen downloadtellingen bekend (bijv. ultrams-head 410, extlib-v3 387, ensemble-assets 343).
9. **Infra:** node2 SSH time-out bij de banner (power cycle alleen met go van de eigenaar); `ehhauwert-gmail` geeft `invalid_grant` (geen herlogin); historische float64-documentatie nog niet gevonden.

## Blijvende regels
Geen CASMI-data, PDF's of code buiten Kaggle zonder nieuw akkoord; wedstrijddata zijn CC BY-NC 4.0 (regels 4a/4b); max 1 download per bron; laptop alleen code; eigen PR's `no-automerge` en alleen Codex merget; LLM-keuze bij de eigenaar; privésleutel `~/.casmi26_private/kg_public_key` is de PRIVÉ-sleutel.
