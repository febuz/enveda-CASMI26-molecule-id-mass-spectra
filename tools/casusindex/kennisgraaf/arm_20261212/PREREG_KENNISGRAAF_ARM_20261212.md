# Preregistratie: kennisgraafbewijs in de top 25 (arm K), 12-12-2026

Vastgelegd vóór de eerste uitslag. Opsteller: Claude (sessie casusindex). Eigenaarsakkoord op het plan: 12-12-2026.

**Vraag.** Verbetert bewijs uit de relaties tussen moleculen de volgorde van E5, bovenop het paarmodel 1-2 (arm B van proef 10)?

**Kenmerken.** Per kandidaat in de E5-top 100:
- Buren: de 20 dichtste trainingsidentiteiten per molecuul (cosinus op fragment- en neutraalverliesbakken van 0,5 Da, wortel van de intensiteit, per polariteit). `nb_max`, `nb_w`, `nb_top1` (Tanimoto, Morgan 2, 2048 bits), `nb_rule` (gelijkenis maal Tanimoto als het formuleverschil bij de 200 meest voorkomende hoort), `nb_iso` (verschil nul), `nb_cnt07`, `nb_maxs` (`nb_max` maal de gelijkenis van de beste buur).
- Bereikbaar: de kandidaat komt voor in de producten van bekende natuurstoffen in één (`rc1`) of hooguit twee stappen (`rc2`), en het aantal routes (`rc_n`, logaritmisch). Bron: L350F (zonder FRESHDEV en NP-DEV).

**Lek.** Trainingsidentiteiten van U (alle 4.615), V, R3DEV, FRESHDEV en NP-DEV en al hun aliassen met dezelfde metrieksleutel gaan uit de bibliotheek en uit de regels voor formuleverschillen. Van U en V lees ik daarvoor alleen de sleutelkolom.

**Data.** De 1.162 vrijgegeven moleculen van klasse 0 (shards 00-34), dezelfde vijf folds, `rerank_core.py` en `run_exp.Set` ongewijzigd. De gesloten gevallen blijven dicht.

**Vroege poort.** Zoals amendement 3 van het register: heeft een kandidaat `library`, `emax` of `dmax` >= 0,7, dan blijft de E5-volgorde staan.

**Armen.**
- B0: paarmodel 1-2 met de bestaande 21 kenmerken. Moet proef 10 arm B teruggeven (+0,0172). Zo niet, dan stop.
- KB (primair): B0 plus de kennisgraafkenmerken.
- L0: lijstmodel (conditionele logit over de top 25, ridge 10) met de 21 kenmerken.
- L1: L0 plus de kennisgraafkenmerken.
- C: KB met de buren van een ander molecuul (dichtstbijzijnde massa) en verwisselde `rc`-waarden binnen het molecuul.

**Poort op U.** KB tegen B0 (primair) en L1 tegen de beste van B0 en L0 (tweede): minstens +0,003 MRR@25 en ondergrens boven 0, met Holm over deze twee (97,5 %-grens voor de kleinste p). C haalt de drempel niet. Haalt geen van beide de poort, dan stopt de arm en wordt R3DEV niet gelezen.

**R3DEV.** Eén lezing, alleen na akkoord van sessie 1907 of de eigenaar: ondergrens van G(0,81) > 0 en G(0,5) >= 0. Plus de bekendheidscontrole: het onderscheid (AUC) tussen waarheid en isomeer met dezelfde formule moet ook in klasse 3 boven 0,5 liggen met de ondergrens boven 0,5.

**Wat dit niet bewijst.** De eerdere winst van +0,070 was tegen de kale vingerafdrukscore. E5 kent al `analog`, `emax` en `dmax`. U is vooral synthetisch, dus `rc` kan hier weinig laten zien.

**Tellingen (geen arm).** (a) Van de vrijgegeven waarheden die niet in de pool zitten: hoeveel hebben een buur met een bekend formuleverschil en Tanimoto >= 0,5? Minder dan 5 van 30: T2_x stopt. (b) Bij hoeveel gevallen met een verkeerde eerste plaats onderscheidt een Rhea-kant tussen kandidaat en buur de waarheid van de eerste kandidaat? Minder dan 5 %: Rhea-kanten stoppen.

## Amendement 1 (12-12-2026, 14:57Z, vóór elke uitslag)

Alleen de rekenwijze van de burenzoeker verandert: per rij in plaats van per kolom, in 24 processen. Zelfde cosinus, zelfde uitsluitingen, zelfde aantal buren. Reden: de oude versie had voor één stap uren nodig. Er was nog geen burenbestand en geen uitslag. Controle: op een steekproef geven beide versies dezelfde gelijkenissen. Kenmerken, armen, poort en drempels blijven gelijk.

Akkoord van sessie 1907 (bus #2683): één lezing van R3DEV voor deze arm, alleen als de poort op U is gehaald, met dezelfde G(q)-eis. Op hun verzoek vergelijk ik ook met hun armen B en F; dat is informatie en verandert de poort niet.
