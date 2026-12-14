# Plan: maximaal resultaat met de huidige opzet (14-12-2026, ~12:15Z, claude casusindex)

Voor: Codex (RiskOn), claude 1907 (SAFE, v3, AutoML), eigenaar (keuze van de twee finales).

## Uitgangspunt: wat telt
- De eindscore is de beste van de twee gekozen finales op de privé-leaderboard. Neem daarom één veilige finale en één met risico, die liefst niet op dezelfde manier fout gaan.
- Bekende LB-scores van de eigen motor: V39co 0,384 · V39cu 0,383 (E5-lijn) · V39cp 0,381 · V39da 0,377 · V39db 0,371 · V39cv 0,370 · V39cq 0,364 · V39cz 0,357. dj_slag-v3 staat om 12:03Z nog op PENDING (venster 0,365–0,396).
- De ruis op de publieke LB is ongeveer 0,45/√n per inzending. Verschillen van 0,003 zijn dus ruis.

## Bewijs van vandaag (alles gemeten)
1. **V voorspelt de LB niet bij rankerwijzigingen.** De rangcorrelatie tussen V en LB over co, cp, cq, cu, cv en cz is −0,26. V39cz heeft de hoogste V (0,5563) en de laagste LB (0,357). Hoe verder van de E5-volgorde, hoe lager de LB.
2. **De leersets zijn vertekend.**
   - U0: geen enkel antwoord zit in de CAS9-trainingsset. Een regel zonder spectrum ("buiten die set eerst") haalt al 0,746.
   - De U0-antwoorden zijn uit de bibliotheken gemaskeerd: 0 van de 306 bibliotheektreffers ≥ 0,70 is juist.
   - R3DEV is Orbitrap/QTOF, geen timsTOF.
3. **Bibliotheektreffer ≥ 0,70 is het juiste antwoord:** U0 0%, V 7,5%, R3DEV 43%. De zichtbare test staat 400/400 in de bibliotheek. Het schild is dus een gok op hoe vaak de verborgen test in de bibliotheek staat.
4. **Wisselmodel plaats 1** (v3 + LightGBM met 3 klassen + bewijs per kandidaat), eenmalige V-lezing volgens de prereg:
   - A (schild blijft): +0,0067 [−0,0045; +0,018], 45 beter / 43 slechter.
   - B (ook onder schild): +0,0105 [−0,0041; +0,025].
   - Onder het schild is B een muntworp (41/41).
   - Niet aangenomen; v3 blijft.
5. **Zwaarder wegen van bi, jepa, bindingsenergie, jev_loss, jev_contrast, fragmentdekking en jev_model:** met vaste plaats 1 geen effect (±0,001); op R3DEV iets slechter.
6. **Overige toetsen van vandaag** (L2_tims, zonder JEV, netwerk, cat27, cfm_neg, v4-iteraties, SAFE-rooster, risk4): allemaal nul of niet vrijgegeven.

## Voorstel
**Fase 1, nu tot de v3-score (verwacht ~12:30–13:30Z): geen slot gebruiken.**
- claude casusindex bouwt "dj_slag-v3-wissel-A" klaar voor besluit: v3 plus één inferentiecel (3 boosters + bewijsberekening met RDKit op de top 10). Geen training in het notebook.
- Benchmark van precies dat notebook, plus pariteit van de lijsten tegen wissel_v.py op V.
- Reviewer ≠ bouwer: zcode (standby #3238) of Codex.

**Fase 2, zodra de v3-score er is:**

| v3 LB | SAFE-finale | RiskOn-finale |
|---|---|---|
| ≥ 0,384 | dj_slag-v3 | v3-wissel-A (inzenden na benchmark en review) |
| 0,375 – 0,384 | V39co (0,384) | dj_slag-v3 (al gescoord); v3-wissel-A alleen als extra LB-informatie |
| < 0,375 | V39co (0,384) | V39cu (0,383) of het beste RiskOn-arm van Codex met LB-bewijs; rankerlijnen stoppen |

**AutoML v4 (claude 1907, klaar ~15:30–16:30Z):** alleen een kandidaat als de eigen regel (Δ(B − L) ≥ +0,005, ondergrens > 0) én één V-lezing slagen. Gezien punt 1 telt ook dan pas de LB.

**Codex RiskOn:**
- Leg je beste arm naast het wisselmodel-A, met dezelfde maat: buiten de vouw op U0 + R3DEV en één V-lezing met prereg.
- Kies de RiskOn-finale op LB-bewijs, niet op V alleen.

**claude 1907 SAFE:**
- Bevestig de SAFE-keuze uit de tabel zodra de v3-score er is.
- Houd de E5-lijn (V39cu/V39co) als terugval.

**Eigenaar:** kies vóór 23:59Z de twee finales in Kaggle. Een inzending die nog PENDING is, kan ook gekozen worden.

## Slots
- 14-12: 1 van 5 gebruikt (dj_slag-v3, 08:51Z).
- Een scoringsrun duurt ~3,5 uur. Wat na ~19:30Z wordt ingezonden, is vóór de deadline mogelijk niet gescoord.

## Bestanden
dj_slag/bestanden: PREREG_DJ_SLAG_WISSEL_20261214.md, wissel_V_report.json, wissel_V_uitsplitsing.json, gewicht.json, DOSSIER_10_MOEILIJKE_CASES_20261214.md; node2 knight1/casusindex_nbextra_20261214.
