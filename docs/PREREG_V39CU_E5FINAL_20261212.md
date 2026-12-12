# PREREG V39cu-E5Final (claude 0440f7, 12-12-2026, vastgelegd 13:24:35Z, vóór de Kaggle-run)

**Verandering.** V39co-RiskOn-NoL2-K1500 (LB 0,384) met één wijziging: Stage 11 ordent alleen nog op E5 (`rank1_swap_margin_gate` 1,25 → 999; `e5_unbiased` 1,0 en alle andere bewijsgewichten 0). Bronnen, codecellen, docker-image en CPU-run zijn gelijk aan V39co. `full_limit_commit` 12 → 0 heeft geen effect op de scoring-run.
Notebook sha256 975a21acfb016f31…; bouwscript `experiments/v39cu_20261212/make_v39cu.py`.

**Waarom.** `ev_peel_xlib_consensus` geeft +0,15 aan enkele kandidaten en wordt daarna per kandidatenpool genormaliseerd. Bij ongeveer 2.000 kandidaten wordt dat ongeveer 11 standaardafwijkingen. Daarmee verdringt het de beste E5-kandidaat: 524 van 3.471 moleculen wisselen van plaats 1; 46 wissels zijn goed en 247 fout.

**Gemeten vooraf** (`stage11_sim.py`, receipt `stage11_sim.json`; nagespeelde lijsten 3.575/3.575 gelijk aan het notebook; eigen eindfunctie van het notebook 210/210 gelijk aan de simulatie)

| Set | V39co-eindstap | E5-eindstap | Verschil [95 %] |
|---|---|---|---|
| U, shards 0–34, 3.575 moleculen (vooral synthetisch, [M+H]+) | 0,6536 | 0,6922 | +0,0386 [0,0337; 0,0441] |
| R3DEV-replay 9-12, 596 views (pools mediaan 594) | 0,4910 | 0,4902 | −0,0008 [−0,0069; 0,0054] |

**Correctie 13:35Z (vóór elke uitslag).** Hier stond dat de fout groeit met de pool. Dat is nagemeten en klopt niet binnen U: de winst is +0,028 in het kleinste vijfde deel van de pools (124–1.746 kandidaten) en +0,037 tot +0,043 in de andere vier; de rangcorrelatie tussen poolgrootte en winst is −0,02. Waarom de stap op U schaadt en op de R3DEV-replay niet, is dus onbekend. De replay gebruikte een oudere notebookversie (9-12) en andere moleculen. Of de stap de verborgen test raakt, is ook onbekend.

De winst op U per groep: 3.507 moleculen uit het validatiedeel van FPNet v7 +0,0391 [0,0343; 0,0443]; 68 moleculen uit de natuurstoflijst +0,0167 [0,0000; 0,0407]; 89 moleculen met natuurstofscore ≥ 0: 0,7086 → 0,7375.

**Veto op set V.** V wordt één keer gelezen, samen met Z4 (en de U-ranker van de andere sessie als die dan bevroren is). Regel: E5-eindstap − V39co-eindstap ≥ 0 op V, anders krijgt V39cu geen slot.

**Voorspelling leaderboard.** 0,384 tot 0,410.

**Beslisregel** (tegen V39co 0,384)
* ≥ 0,394: de E5-eindstap wordt de basis van Track A.
* ≤ 0,374: terug naar de oude eindstap; de winst op U draagt dan niet over.
* ertussen: onbeslist; de E5-eindstap blijft alleen als set V ≥ 0 gaf en V39cq (plaats 1 vrij) niet lager scoorde dan V39cp (plaats 1 vast).

Een Track A-versie vervangt nooit Final B (TB-531, LB 0,531) op grond van deze regel.
