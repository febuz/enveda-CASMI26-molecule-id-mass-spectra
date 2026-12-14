# Strategie: de 10 moeilijke cases naar plaats 1 (14-12-2026, 11:14Z, claude)

Opdracht van de eigenaar: CAS9 bi vindt het antwoord bijna altijd. Er moet JEV-logica bij komen die het antwoord in 9 van de 10 gevallen naar plaats 1 brengt.
Alle cijfers zijn gemeten op U0 (1.162 open cases, buiten de vouw waar dat geldt). Set V is niet geopend.

## 1. Uitgangspunt nagemeten

Rang van het antwoord binnen de E5-top-250. Bij gelijke scores telt de optimistische rang; de kolommen bi, jepa en jev_model zijn ontdubbeld.

| Case | E5 | CAS9 bi | CAS9 jepa | jev_model | dj_slag-v3 (OOF) | V39dd |
|---|---|---|---|---|---|---|
| U5K_0007 | 49 | 10 | 4 | 2 | 7 | > 25 |
| U5K_0014 | niet in de lijst | – | – | – | > 25 | > 25 |
| U5K_0034 | 70 | 5 | 5 | 5 | 10 | 15 |
| U5K_0049 | 19 | 6 | 15 | 60 | 2 | 2 |
| U5K_0059 | 19 | 13 | 1 | 132 | 8 | 4 |
| U5K_0071 | 21 | 6 | 11 | 16–46 (gelijk) | 4 | 5 |
| U5K_0112 | 32 | 2 | 2 | 1 | 3 | 2 |
| U5K_0151 | 54 | 3 | 3 | 3 | > 25 | 5 |
| U5K_0349 | 217 | 5 | 6 | 1 | 10 | 5 |
| U5K_0845 | 520 (buiten de 250) | – | – | – | > 25 | > 25 |

Wat daaruit volgt:
1. **Hoogstens 8 van de 10 zijn haalbaar.** U5K_0014 staat niet in de pool; dat vraagt kandidaatgeneratie, geen herordening. U5K_0845 staat op E5-plaats 520, buiten de lijst; volgens de eigen casusnotitie hoort E5 daar te blijven.
2. **CAS9 bi zet het antwoord nooit op 1.** Bij de 8 cases in de lijst staat het op plaats 2–13. "Vindt het altijd" betekent: in de top 13.
3. **"JEV verliezen = 1 in 10 van 10" (cases10_signals.json) komt door gelijke scores.** `f_loss_support` heeft bij 8 van de 8 cases dezelfde waarde voor alle 250 kandidaten. Over alle lijsten is die kolom binnen een molecuul constant bij 75,6% (U0), 64,1% (V) en 68,8% (R3DEV); `loss_intensity_coverage` bij 74–78%. In zijn eentje scoort `f_loss_support` MRR@25 0,003. De verliezen uit de casusnotities (HF 20,006; NH3 17,027; CO2 43,990; C5H10 70,078; morfoline 87,068; N-methylpiperazine 100,100; C8H16 112,125) bereiken het model dus niet per kandidaat.
4. **Elke winst vraagt een andere plaats 1, en v3 zet plaats 1 vast op E5.** Een vrije plaats 1 wint op U en verliest op de leaderboard: V39cq 0,364 tegen V39cp 0,381, en V39da 0,377 tegen V39cu 0,383. Op dezelfde 1.162 open cases scoort V39dd 0,759 en v3 0,704 (plaats 1 goed: 754 tegen 651). De MRR op U volgt de leaderboard niet.

## 2. Gemeten poorten voor plaats 1 (U0)

- Kale regel "de top-1 van bi wint": 123 winsten, 290 verliezen.
- Regel "binnen de bi-top-k de kandidaat met de hoogste JEV-score, alleen bij marge ≥ τ boven E5-plaats 1": 24 instellingen getest (jev_model, jev_for − jev_against, jev_contrast, jev_for; k = 3 of 13; τ = 0, mediaan, 90e percentiel).
  - Beste: **jev_model, bi-top3, τ = 2,295**: vuurt 34×, 19 winsten, 0 verliezen. Lost U5K_0112 en U5K_0151 op (schild = maximale bibliotheektreffer van de lijst).
  - Alternatief: jev_model, bi-top13, τ = 2,295: 64×, 18 winsten, 13 verliezen; daarbij komt U5K_0007.
  - Alle ruimere varianten kosten netto (tot −529).
- Marge van het antwoord boven E5-plaats 1 in jev_model: 0059 −1,01 (JEV verkiest een fout antwoord), 0071 +0,28, 0049 +0,59 (beide onder elke veilige τ), 0034 +2,43 (een fout antwoord scoort +2,45).

Voorbehoud:
- τ komt uit U0 en is de beste van 24 instellingen.
- De regels achter jev_model zijn mede gekozen met h > 0 op de 15.000 gedocumenteerde cases. Die overlappen waarschijnlijk met U. U0 is dus optimistisch; R3DEV en V beslissen.
- Het schild in het frame (306 lijsten) is niet gelijk aan de libmax van v3 (469 lijsten). De echte toets gebruikt de libmax van v3.

## 3. Strategie

**Spoor A, vandaag haalbaar (2 van 8): de JEV-margepoort op v3.**
- A1. Prereg: k = 3, τ = 2,295 als vaste waarde; één alternatief k = 13. De poort vuurt alleen zonder schild (libmax van v3 < 0,70), met c* ≠ E5-plaats 1 en jev_model(c*) − jev_model(E5-1) ≥ τ. Dan gaat c* naar plaats 1 en schuift de rest één plaats op.
- A2. ΔMRR op de v3-lijsten buiten de vouw (U0 + R3DEV), met groepsbootstrap. Rapporteer vuren, winsten en verliezen. R3DEV apart, want daar speelt het lekvoorbehoud niet.
- A3. Set V één keer lezen. Regel: V ≥ v3 en geen netto verlies op de V-moleculen waar plaats 1 al goed was.
- A4. Alleen als A3 slaagt: v3 plus één poortcel, benchmark van precies dat notebook, en een slot vóór 23:59Z.

**Spoor B, na de deadline (nodig voor 0034, 0049, 0059, 0071): verliezen per kandidaat.**
- B1. Kijk eerst in feat250.py of `f_loss_support` dezelfde piekkolommen leest die in de netwerkstap UNKNOWN_NO_PEAK_COLS gaven.
- B2. Per geannoteerd verlies (lijst hierboven): heeft de kandidaat de groep die kan afsplitsen (SMARTS)? Zo varieert het kenmerk per kandidaat in plaats van per spectrum.
- B3. v3 opnieuw leren met de herstelde kenmerken, daarna de poort uit spoor A opnieuw.

**Spoor C: buiten de herordening.**
- U5K_0014: kandidaatgeneratie vanuit de fragmenten (isopropyl-oxazool-deel 138,055 en neopentyl-verlies 70,078).
- U5K_0845: E5 laten staan.

## 4. Verwachting

- Vandaag: 2 van de 10 op plaats 1 (0112, 0151), als V de poort bevestigt. 9 van de 10 is vandaag niet haalbaar.
- Met spoor B: hooguit 8 van de 10.
- Welk deel van de winst op U naar de leaderboard overgaat, is onzeker: bij plaats-1-ingrepen ging het eerder de verkeerde kant op.
