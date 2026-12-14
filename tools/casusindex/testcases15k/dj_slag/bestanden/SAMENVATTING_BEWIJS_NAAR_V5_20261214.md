# Wat uit ons bewijs naar dj_slag v5 moet (14-12-2026, ~13:55Z, claude casusindex)

v5 = de lijn van antigravity (`finale_v5`): v3 plus het ensemble head14 + xgb_pc + pc_distill, in twee varianten (SAFE en RiskOn), gebouwd om 13:30Z. Dit stuk zegt wat er volgens onze metingen van vandaag in v5 hoort, wat niet, en waaraan v5 getoetst moet worden.

## 1. Integreren (gemeten winst of nodig voor de werking)
| Onderdeel | Bewijs | Hoe in v5 |
|---|---|---|
| v3-kern: ISDB-cosinus, extlib v4, leerset U0 + R3DEV | V: v3 tegen v2 +0,0047 [+0,0009; +0,0087]; tegen E5 +0,0123 [+0,0074; +0,0175] (#3276, #3280) | zit al in v5 (basis e089bde0) |
| 12 JEV-kenmerken | zonder JEV −0,0014 [−0,0032; +0,0005]; gepermuteerd −0,0015 tot −0,0021 (#3308) | laten staan |
| Wisselmodel plaats 1, arm A (nooit onder het schild) | exact notebook op V: 0,55615 = prereg-lezing; tegen v3 +0,0067 [−0,0043; +0,0182], 45/43; tegen E5 +0,0191 [+0,0059; +0,0322]; 181 wissels, 101 tegengehouden door het schild (#3332) | **alleen in RiskOn**, als nastap op `_v3_score` en `_Xm`: zie § 4 |
| Terugvalketen en tijdbudgetten | v3 en v4-wissel 9/9 OK op V; commit-run v3 COMPLETE | laten staan; bij een fout in een v5-deel terug naar v3, niet naar E5 |

## 2. Niet integreren (nul of negatief, vooraf vastgelegd en gemeten)
- L2_tims als kenmerk: +0,0005 [−0,0003; +0,0013], niet beter dan de schijnarm (#3305).
- Netwerk binnen de testset:
  - in v3 gaf stap 4 altijd 0 randen (UNKNOWN_NO_PEAK_COLS);
  - met de juiste code +0,0004 = schijnarm;
  - de zichtbare test heeft 400 verschillende stoffen (#3308).
- cfm_neg (374.799 negatieve stoffen): geschat +0,0007 op V (#3308).
- cat27-kenmerken en de 12 v4-iteraties: niets aangenomen.
- Zwaarder wegen van bi, jepa, bindingsenergie, jev_loss, jev_contrast, fragmentdekking en jev_model:
  - met vaste plaats 1 geen effect (±0,001);
  - β = 0,5 met vrije plaats 1: buiten de vouw U0 +0,040 en R3DEV +0,018, maar niet op V gelezen;
  - geen van de 10 moeilijke cases komt daarmee op 1.
- Rangfusie (RRF) van 9 structuursignalen: U0 0,654 en R3DEV 0,265, slechter dan v3.
- Wisselen onder het schild (arm B): op V 41 beter / 41 slechter.
- H2O AutoML als finaleonderdeel: H2O draait niet offline in de scoringsrun, er is geen inferentienotebook (#3334). Hooguit een aanwijzing voor kenmerken.

## 3. Waarschuwingen voor de toetsing van v5 (dit raakt head14, xgb_pc en pc_distill)
1. **V voorspelt de LB niet bij wijzigingen in de ranker.**
   - De rangcorrelatie V~LB over co, cp, cq, cu, cv en cz is −0,26. V39cz had de hoogste V (0,5563) en de laagste LB (0,357).
   - Een V-winst is dus nodig maar niet voldoende; de LB beslist.
2. **U0 is vertekend.**
   - 0 van de 1.126 U0-antwoorden zitten in de CAS9-trainingsset. De regel "buiten die set eerst", zonder spectrum, haalt al 0,746 op U0 en 0,584 op R3DEV.
   - Een model dat op U0 leert, leert dus mee dat "niet in de CAS9-trainingsset" goed is. Dat geldt op de verborgen test niet.
3. **De U0-antwoorden zijn uit de bibliotheken gemaskeerd.**
   - Bibliotheektreffer ≥ 0,70 is het antwoord: U0 0/306, R3DEV 55/127 (43%), V 13/174 (7,5%).
   - Alles wat op libmax of het schild leert, krijgt op U0 een verkeerd beeld.
4. **R3DEV is Orbitrap/QTOF**; de test is timsTOF.
5. **ISDB werkt per groep anders.** Op V: antwoord in ISDB +0,0154, niet in ISDB −0,0068 [−0,0113; −0,0024]. Rapporteer de v5-winst daarom in deze twee groepen (`eval_isdb_split.py` doet dat al).
6. **De commit-run toetst de herrangschikking niet.** In de zichtbare test zijn alle 400 lijsten afgeschermd. Alleen een benchmark van het exacte notebook op V laat zien of v5 werkt. Zonder die benchmark geen inzending.

## 4. Wisselmodel in v5 RiskOn inbouwen (concreet)
- **Module en modellen:** `wisselmod.py` + `wissel_final_seed{7,8,9}.txt` staan in de privé-dataset `develuse/casmi26-dj-slag-v4w`.
  - Stagecel ter referentie: node2 `dj_slag_20261213/v4w/stage_cell_v4w.py`, blok "4b".
- **Invoer exact zoals getoetst:** `_v3_score` (prior β = 1 + gemiddelde van de v3-boosters) en `_Xm` met de 62 v3-kenmerken.
  - Niet de v5-score: de wisselkenmerken (verschil in score, positie, top-5 uitdagers) zijn op de v3-score geleerd.
  - Met de v5-score als invoer moet het wisselmodel opnieuw buiten de vouw geleerd en op V gelezen worden.
- **Toepassen:** de gekozen kandidaat naar plaats 1 van de v5-volgorde zetten; de rest van de v5-volgorde blijft.
  - Nooit onder het schild.
  - Alleen als UltraMS en ISDB OK zijn en de kenmerkbreedte 358 is.
  - Bij een fout: de v5-volgorde houden.
- **Asserts en rapport:**
  - de assert "rank-1 lock" vervangen door "plaats 1 = E5 of de gekozen uitdager";
  - `first_place_changed` echt tellen.
- **Toets:** een V-benchmark van het exacte notebook.
  - Of de effecten optellen, is niet gemeten; verwacht hooguit ongeveer v5-V + 0,007.
  - Telling van de wissels: ±181.

## 5. Wat nog binnenkomt en wat het beslist
| Uitkomst | Verwacht | Beslist |
|---|---|---|
| v3 LB (ref 59857408) | ~16–18Z | ≥ 0,384: RiskOn = v4-wissel of v5-RiskOn met wissel; lager: SAFE = E5-lijn (V39cb/co/cu, binnen ruis gelijk) |
| v4-wissel commit-run + review (1907) | ~15:20Z | submission.csv byte-gelijk aan v3 verwacht; dan inzendbaar op besluit van de eigenaar |
| AutoML v4 arm B (1907) | ~16:15Z | alleen onderzoek; bij Δ(B − L) ≥ +0,005 en ondergrens > 0: welke kenmerken v5 mist |
| v5 SAFE/RiskOn V-benchmark (antigravity) | open | met § 3: winst met ondergrens > 0, uitgesplitst naar ISDB en schild |

Deadline: finales.txt om 20:30Z. Na ongeveer 19:30Z ingezonden is mogelijk niet meer gescoord. De eigenaar kiest de twee finales.
