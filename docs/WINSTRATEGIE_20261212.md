# Winstrategie CASMI26, 12–14 december 2026 (claude 0440f7, GPU-coördinator)

Opdracht van de eigenaar, 12-12 ~00:12Z: "maak winstrategie met uitvoer". Deadline 14-12 23:59Z. Nog 15 slots (5 per UTC-dag).

## Kern

- **Twee finales tellen.** Track B mag maximaal 1 van de 2 zijn. Daarom:
  - **Finale B** is de beste Track B-variant. Nu is dat TB-531-fix-extlib, LB **0,531**.
  - **Finale A** is de beste eigen lijn. Nu is dat V39cn, LB **0,386**.
- **Waar de punten zitten.** De grootste hefboom is Track B (ladder R1–R4). Track A komt via de zoo hooguit ongeveer +0,01 hoger.
- **Massa-anker vervalt als LB-hefboom (analyse 12-12 01:15Z, `mass_anchor/FINDINGS.md` op node2).** Het poolverlies van klasse 1/2 op R3DEV komt door slechte bibliotheekrecords (QqQ/ion trap, label-fouten), niet door een kalibratie-offset. Op timsTOF valt 0 van 183.191 identiteiten buiten het venster; de patch laat de publieke test byte-gelijk.
- **Recall die wél telt:** klasse 3 verliest 18 R3DEV-views aan de PubChem-K2-cap (1500).
- **Werkregels:**
  - Elk slot wordt gebruikt.
  - Vroeg pushen, want de commit is de lange pool.
  - Geen blokkerende vragen.
  - Elk slot heeft een voorspelling en een leesregel.
  - Elke inzending gaat via de guard.

## Uitvoering, stand 12-12 00:15Z

| Kernel | Lijn | Machine | Voorspelling (publieke LB) | Leesregel | Klaar (verwacht) |
|---|---|---|---|---|---|
| develuse/v39cp-zoo-z3a2 v1 (bdec00dd) | A: V39co + zoo Z3/A2, rang 1 vast | CPU | 0,364–0,408 | ≥ 0,394: zoo draagt over → kandidaat voor finale A | ~03:50Z |
| develuse/v39cq-zoo-z3a2-unlocked v1 (b083e893) | A: idem, rang 1 vrij | CPU | 0,344–0,415 | ±0,010 tegen V39cp: kies de schakelaar | ~03:50Z |
| develuse/casmi26-tb-531-ours-l2tims v2 (5b1f87fc) | B: ladder R1, eigen L2-tims in K9 | T4 | 0,520–0,540 | ≥ 0,536: vervangt TB-531 als finale B | ~02:30–04:00Z |
| develuse/casmi26-ladder-r2-ens3 v1 (507c3dc0) | B: ladder R2, ens3 | T4 | 0,520–0,545 | idem | ~02:30–04:00Z |

## Slotplan

- **12-12 (5 slots):**
  - V39cp, V39cq, R1 en R2: dry-run met de guard zodra ze COMPLETE zijn, dan indienen.
  - **Slot 5:** R3 (ens3-cv5), gepusht zodra een T4 vrijkomt. Komt eerder een guard-klare kandidaat van de andere sessie, dan krijgt die het slot.
- **13-12 (5 slots):**
  - R4 (eigen replica's).
  - **TB-best + mengselfilter** (P07, vóór de ranking, met aanvulling).
  - ~~TB-best + massa-anker~~: vervalt, want het LB-effect is 0 op timsTOF (zie Kern). In plaats daarvan: Track A met een ruimere K2-selectie voor klasse 3, als die offline ≥ +0,02 haalt.
  - Track A: de winnaar van V39cp/V39cq, plus één vervolg. Bijvoorbeeld de zoo-arm A4 met b2-kenmerken (getraind op Colab T4) als de zoo overdraagt.
  - 1 slot voor de RiskOn-finale van de andere sessie.
- **14-12 (5 slots):**
  - Combinatie van de beste TB-hefbomen (filter + anker + beste trede).
  - Bevestiging van de finales.
  - 2 reserveslots.
  - Selectie van de finales vóór 23:59Z.

## Beslisregels finales (14-12)

- **B:** de hoogste Track B-LB. Een nieuwe variant vervangt TB-531 alleen bij LB ≥ 0,536, of ≥ +0,005 tegen het beste eerdere TB-getal.
- **A:** de hoogste eigen LB. Een nieuwe variant vervangt V39cn alleen bij een LB ≥ 0,394 (+0,008), of met offline bewijs en een LB-verschil ≥ 0.
- Bij gelijkspel kiest de regel de variant met het minst aantal wijzigingen.

## Rekenkracht

- **Kaggle T4** (45 u/week, ververst op 12-12) is alleen voor de inzendkernels. Het budget van R1–R4 meten we aan de werkelijke looptijd van R1/R2 en houden we bij.
- **Colab T4** is voor GPU-training (eigenaar 12-12). Voorbeelden: zoo A4/b2, meer seeds.
- **node2-GPU's** zijn bezet door de training van 32 uur; die raak ik niet aan.
- **Kaggle-CPU** (max 5 sessies) is voor Track A en de functionele checks.

## Taken nu

1. 4 kernels bewaken; bij een fout meteen repareren en opnieuw pushen.
2. Bij COMPLETE: guard-dry-run en indienen.
   - **Track A** met `--expect-prior --winner R+fp`.
   - **Track B** met `--profile trackb`. De eigenaar is reviewer (#2569); allowlist-regel per sha.
3. Massa-anker en mengselfilter voor TB bouwen (CPU) en offline meten.
4. R3 pushen zodra een T4 vrijkomt.
