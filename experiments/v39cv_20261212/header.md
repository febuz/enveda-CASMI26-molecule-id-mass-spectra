# V39cv-Z4-Mix50

> **V39cv (claude 0440f7, 12-12-2026).** Twee wijzigingen ten opzichte van V39cp-Zoo-Z3A2-AllCand (LB 0,381), samen vooraf vastgelegd in `docs/PREREG_ZOO_Z4_U_20261212.md` (A1-A9):
> 1. **Laatste stap van V39cu.** Stage 11 ordent op één hoofdscore: `rank1_swap_margin_gate` 1,25 → 999 en alle andere bewijsgewichten → 0. De kanalen worden nog wel berekend en bewaard.
> 2. **Nieuwe ranker Z4be, half meegewogen.** De hoofdscore is 0,5 z(E5) + 0,5 z(Z4be). Z4be heeft dezelfde 524 kolommen en dezelfde code als Z3 in V39cp, maar is getraind op 3.575 timsTOF-moleculen van de officiële trainset (set U, delen 00-34) en 679 R3DEV-metingen. 113 kolommen zijn leeg in de training: 20 die de twee bronnen verraden en 95 die alleen de structuur beschrijven (2 horen bij beide).
>
> **Gemeten.** Set V (819 natuurstofachtige moleculen die geen model had gezien, één keer gelezen): MRR@25 0,5494 tegen 0,5371 voor alleen E5 (+0,0123 [0,0013; 0,0223]) en 0,5308 voor de oude eindstap van V39co. Buiten de fold: set U 0,7503 tegen 0,6922; R3DEV 0,5293 tegen 0,5045. Verwachting en beslisregel: `docs/PREREG_V39CV_Z4_MIX50_20261212.md`.
