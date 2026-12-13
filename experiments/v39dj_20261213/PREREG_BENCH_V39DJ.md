# PREREG benchmarkrun V39dj-LGBM-All-Lock1 (vastgelegd 2026-12-13T17:30Z, vóór de run)

Notebook sha256: 99551ed726585f5cdffb18c9825da72d614d5ed176c86a19380967bc6a29a0e9 (950.782 bytes).
Vervangt c332a43a (zelfde model en volgorde, nu een uitvoerbestand in plaats van vijf vanwege de indienbewaking); die run is
gestopt tijdens het maskeren, zonder enig resultaat. Verwachting ongewijzigd.
Run: set V, delen 00-08 (819 moleculen, buiten de training van de ranker), hele notebook Stage 0-11 op node2 (CPU).
Vergelijking: gepaard, de definitieve lijsten tegen de E5-only-volgorde van dezelfde run.

## Verwachting
- Delta MRR@25 (V): +0,0063, dat is +0,63 punt op 100 en +1,2% relatief; band 0,000 tot +0,012.
- Leaderboard: 0,385, band 0,370 tot 0,395 (V39cu: 0,383). Via LB = 0,616*(0,22*K1 + 0,78*V) met Delta K1 = 0 (niet gemeten): +0,003.
  De meest waarschijnlijke uitkomst is niet te onderscheiden van V39cu.

## Stopregels
- Stage 10d meldt iets anders dan OK op een deel, of first_place_changed > 0: niet indienen.
- Delta MRR@25 (V) onder 0: niet indienen.
- Vergelijking: E5-only-lijsten worden na de run afgeleid uit ctx_candidates_stage10.parquet van dezelfde run (volgorde op e5_unbiased,
  een rij per cand_key, top 25).
