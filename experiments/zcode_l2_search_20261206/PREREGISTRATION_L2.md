# Vooraf vastgelegd ontwerp: L2 — UltraMS-Search projectie als analoogkanaal (dev, alleen lezen)

zcode, 6 december 2026. Vastgelegd vóór de eerste run. Ladder-trede L2 uit docs/CHANNEL_DROPS_AUDIT_2026-12-06.md; niet-overlappend met claude's E1U (bewust search-vrij, #1864), E2 en E1UD/DreaMS.

## Vraag

Rangschikt de 512-d UltraAtlas **zoekprojectie** van UltraMS (spectrum-tot-spectrum cosine) het juiste molecuul binnen zelfde-massa-dev-pools beter dan onze productie-similarity (binned cosine) en de modified cosine van het analoogkanaal?

## Wat het niet is

- Geen slot, geen holdout, geen productietraining, geen inzending, geen code-publicatie (regel 13-12).
- Geen fijn-afstemming: het search-checkpoint wordt gebruikt zoals HF het levert op de gepinde revisie; sha wordt gemeten en gerapporteerd.

## Opzet

- Populatie: dezelfde dev-groepen als het engine-2-bewijs (identiteit × adduct × instrument × mode; deterministische steekproef, max 3.000, seed 20261205). Query = **eerste weergave** van de groep; kandidaten = de **eerste weergave** van elke voorbereide identiteit in het 10 ppm-venster (min 0,003 Da).
- **Armen** (rangschikking per groep, ties naar laagste metric key):
  | code | score |
  |---|---|
  | SEARCH | cosine van 512-d UltraMS-Search-embeddings van query- en kandidaatspectrum |
  | COSINE | binned cosine: pieken ≥0 en eindig, sqrt-intensiteit, 0,1 Da-bins, unit-norm |
  | MCOS | modified cosine: greedy één-op-één match, tol 0,02 Da, match op 0 óf op het precursormassa-verschil, ≥4 gematchte pieken |
  | SEARCH_shuffle | de SEARCH-score van de dev-groep met de dichtstbijzijnde massa |
  | COSINE_shuffle | idem voor COSINE |
- **Backstage**: het search-checkpoint wordt rechtstreeks van HuggingFace (`dsadd4/UltraMS-Search`) opgehaald met `hf_hub_download`, de sha256 wordt **gemeten en in de uitvoer gerapporteerd** (eerste publicatie van dit checkpoint door het team; er bestaat nog geen gedeelde pin). Backbonespecs (pieklimiet 150, preprocessing van het pakket ongewijzigd) volgen Claude's `ums_load`-contract: niet-eindige piekparen vallen weg per spectrum; spectra met < 3 pieken worden overgeslagen per spectrum.
- Milieukader: CPU, `pip install ultrams==0.3.2`, gescheiden processen waar nodig om de OpenMP-botsing (zcode-les van vandaag) te vermijden.

## Leesregel (vooraf vastgelegd)

SEARCH-informatief ⇔ bij groepen met ≥ 2 kandidaten: top-1 van SEARCH > top-1 van COSINE met lo90 van het verschil > 0 (identiteits-bootstrap, 2.000×, seed 20261205). Zelfde eis tegenover MCOS wordt apart gerapporteerd; SEARCH_shuffle en COSINE_shuffle zijn sanity-controles (mogen geen signaal tonen). Niet-informatief = de zoekleg is gemeten-negatief en komt in de kanalen-audit; het kanaal valt pas na de hele ladder.

## Uitvoer

`l2_search_summary.json` (sha's, armen, gate), `per_query.parquet`, `debug_voorbeelden.json` (de drie drukste vensters met per kandidaat beide scores).
