# Dossier: de 10 moeilijke cases, per case en per stap van de keten (14-12-2026, claude)

Vraag van de eigenaar: welke factoren in een vroeg stadium van ons model hadden het juiste antwoord al hoog kunnen zetten, en wat kan er nog bij (NN, boommodel, JEV-regels, kennisgraaf, extra data)?
Gemeten op de leerset: U0 (1.162 moleculen) en waar vermeld R3DEV (711). Set V is niet geopend. Er staan geen SMILES van antwoorden in dit bestand.
Scripts en uitkomsten op node2: `knight1/casusindex_nbextra_20261214/` (dossier.py → dossier10.json, wissel.py → wissel_K5.json en wissel_K10.json).

## 1. Methode

- **Vroege signalen:** de rang van het antwoord per afzonderlijk signaal binnen de E5-top-250, met gelijke scores als optimistisch/pessimistisch paar. "1/250" betekent: alle 250 kandidaten hebben dezelfde waarde, dus het signaal zegt hier niets.
- **v3 buiten de vouw:** de rang met vaste plaats 1 (zoals ingezonden) en met vrije plaats 1.
- **Verklaring (SHAP):** v3 opnieuw geleerd per vouw (herhaling 0), met de case in de toetsvouw. Daarna de bijdragen per kenmerk (`pred_contrib`), per signaal opgeteld (z- plus gap-kolom). Weergegeven als bijdrage voor het antwoord min die voor E5-plaats 1. "E5-prior" is de startscore −ln(E5-rang) waarop v3 zijn afwijking leert.

## 2. Per case

| Case | Query | E5 | v3 vast / vrij | Vroege signalen die het antwoord als enige hoog zetten | Grootste duw omhoog (SHAP) | Grootste duw omlaag |
|---|---|---|---|---|---|---|
| U5K_0007 | 3× [M+H]+, 292,10 | 49 | 7 / 7 | jev_model 2, CAS9 jepa 4, jev_loss 7, bi 10 | jev_model +1,54, jepa +1,21, bi +0,70 | E5-prior −3,89 |
| U5K_0014 | 3× [M+H]+, 278,19; schild 0,79 | niet in de pool | – | – (bi en jepa zetten het op 1 als het wordt toegevoegd) | – | – |
| U5K_0034 | 2× [M+H]+, 317,11 | 70 | 10 / 10 | bi 5, jepa 5, jev_model 5, jev_ion 6 | jev_model +1,62, jepa +1,50, bi +0,79 | E5-prior −4,25 |
| U5K_0049 | 3× [M+H]+, 374,28 | 19 | 2 / 2 | **bindingsenergie 1, jev_loss 1, jev_contrast 1** (uniek), jev_for 3 | bindingsenergie +1,30 | E5-prior −2,94 |
| U5K_0059 | 3× [M+H]+, 399,15 | 19 | 8 / 8 | **cut_intensity_coverage 1, v2_int12w 1, CAS9 jepa 1, bindingsenergie 1** (uniek) | bindingsenergie +0,55 | E5-prior −2,94, jev_model −0,58 |
| U5K_0071 | 3× [M−H]−, 287,12 | 21 | 4 / 3 | bi 6, jepa 11, zP 13, fp_mlp 14 | jepa +1,58, UltraMS +1,03, bi +0,73 | E5-prior −3,04 |
| U5K_0112 | 3× [M+H]+, 286,20 | 32 | 3 / 2 | **jev_model 1** (uniek), bi 2, jepa 2, jev_contrast 2 | jev_model +1,67, jepa +1,36 | E5-prior −3,47 |
| U5K_0151 | 3× [M+H]+, 304,20; schild 0,92 | 54 | 7 / 7 (schild: > 25) | analog 1, bi 3, jepa 3, jev_model 3 | jev_model +1,34 | E5-prior −3,99 |
| U5K_0349 | 3× [M+H]+, 297,16 | 217 | 10 / 10 | **jev_model 1** (uniek), bi 5, jepa 6 | jepa +1,68, jev_model +1,24 | E5-prior −5,38, bindingsenergie −1,71 |
| U5K_0845 | 1× [M+Na]+, 6 pieken | 520 (buiten de lijst) | – | – (bi zet het op 5 in de volle pool) | – | – |

## 3. Wat over de cases heen opvalt

1. **De E5-prior beslist.** Bij alle 8 cases in de lijst is de startscore −ln(E5-rang) de grootste factor tegen het antwoord (−2,9 tot −5,4). De vroege structuursignalen samen duwen +1,5 tot +3,5 omhoog. v3 heeft een vaste β = 1 en een klein boommodel (7 bladeren, min. 200 per blad), dus het kan bij E5-rang 19–217 nooit genoeg afwijken. Het juiste antwoord wordt vroeg wel gezien, maar de prior overstemt het.
2. **De lijsten zijn bijna altijd isomeren.** Massa-, adduct-, massafout- en verliesdekkingskenmerken zijn binnen de lijst constant ("1/250"). Alleen structuursignalen onderscheiden hier: CAS9 bi/jepa, jev_model/jev_loss/jev_contrast, bindingsenergie, cut_intensity_coverage, v2_int12w, ISDB.
3. **Structuursignalen zijn op U0 sterk en op R3DEV zwak.** Rangfusie (RRF) van 9 structuursignalen zonder E5:

   | Set | MRR@25 | Plaats 1 goed (RRF / E5) | RRF goed waar E5 fout | RRF fout waar E5 goed | Moeilijke op 1 |
   |---|---|---|---|---|---|
   | U0 | 0,654 | 566 / 651 | 162 | 247 | 0007, 0049, 0151 |
   | R3DEV | 0,265 | 84 / 301 | 17 | 234 | – |

   Met alleen bi + jepa + jev_model komen 0007, 0112 en 0151 op 1 (U0).
4. **U0 is opgeblazen door een splitsingslek.** Geen enkel U0-antwoord (0 van 1.126) zit in de trainingsset van CAS9 (T1), tegen 3,6% van de kandidaten. Een regel zonder spectrum, "kandidaten buiten T1 eerst, dan E5", haalt op U0 MRR 0,746. Dat is dezelfde eliminatie-kortsluiting als in de lekaudit van 04-12, waar modellen op een blind paneel goed scoorden en niet doorwerkten naar de leaderboard. Op R3DEV zit 6% van de antwoorden in T1, maar 25% van de E5-plaatsen-1. Bij de moeilijke cases zelf helpt de regel nauwelijks (0007: 49 → 46).
5. **Het schild kan verkeerd uitpakken.** Bij 0151 (libmax 0,92) en 0014 (0,79) hoort de bibliotheektreffer bij een verkeerde stof; het schild houdt dan de foute E5-volgorde vast.
6. **Buiten bereik van herordening:** 0014 (niet in de pool) en 0845 (E5-plaats 520, één natriumspectrum met 6 pieken).

## 4. Getoetste aanvullingen (buiten de vouw, leerset)

| Onderdeel | Soort | U0 | R3DEV | Moeilijke op 1 | Oordeel |
|---|---|---|---|---|---|
| Wisselmodel plaats 1 (LightGBM, 3 klassen, wissel als p_c·(1−1/r_c) > 0,5·p_a) | boommodel | +0,034 [0,025; 0,044] | +0,021 [0,006; 0,036] | 0049 | sterkste kandidaat; toets op V |
| JEV-margepoort (jev_model in bi-top3, marge ≥ 2,295) | JEV-regel | +19 / −0 plaatsen-1 | nog te meten | 0112, 0151* | klein en veilig op U0; τ komt uit U0 |
| RRF van structuursignalen als plaats 1 | fusie | 0,654 | 0,265 | 0007, 0049, 0151 | niet als vervanger, hooguit als kenmerk |
| Regel "buiten T1 eerst" | lidmaatschap | 0,746 (lek) | 0,584 | – | alleen op V te beoordelen |

\* 0151 valt onder het schild van v3; de poort werkt daar alleen als het schild bij die case niet geldt.

## 5. Chemie per case

Volgt: onafhankelijke analyse van ionen en verliezen per kandidaat (RDKit-substructuren), de oorzaak van de constante verlieskenmerken en de waarde van een kennisgraaf of extra data.
