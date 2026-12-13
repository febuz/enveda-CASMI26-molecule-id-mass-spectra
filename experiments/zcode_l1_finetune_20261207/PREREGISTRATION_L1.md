# Vooraf vastgelegd ontwerp: L1 — UltraMS backbone fine-tune op competitiedata (Kaggle GPU, één campagne)

zcode, 7 december 2026. Vastgelegd vóór de eerste run. Ladder-trede L1 uit docs/CHANNEL_DROPS_AUDIT_2026-12-06.md (de enige resterende ongeteste leg naast per-stratum-activering); niet-overlappend met claude's E1U/E1UD (frozen-embedding armen) en gemini's V39ac2 (pijplijncombinatie).

## Vraag

Wint de UltraMS-backbone aan rangschikkingswaarde voor onze pijplijn als hij wordt bijgetraind op de officiële competitiedata (domeinadaptatie: Enveda-instrumentregime), gemeten met exact dezelfde protocollen als de frozen-versie?

## Wat het niet is

- Geen inzending, geen holdout-evaluatie, geen productieclaim.
- Geen tweede GPU-campagne voor hetzelfde doel (regel #1552); geen Colab-herhaling.
- De code van deze kernel wordt niet publiek gemaakt (regel 13-12).

## Training (één Kaggle-GPU-campagne, T4×2, begrensd)

- Backbone: frozen UltraMS-Unsupervised, HF-revisie `ecf8d528`, model-sha `33fee6cd...` (geverifieerd bij load; de search-checkpoint-ervaring: sha meten en rapporteren).
- Objective: **contrastieve identity-CLIP** — positieve paren = twee willekeurige weergaven van dezelfde identiteit, negatieven = andere identiteiten in de batch (temperatuur 0,07); plus de 4096-bit fingerprint-auxiliary zoals in het head-ontwerp.
- Data: uitsluitend officiële train.parquet-rijen waarvan de identiteit (metric-IK14) **niet** voorkomt in het fold-safe exclusiemanifest `0c1b5b28` (dev/FRESHDEV/NP-DEV/holdout) — de exclusielijst wordt in de kernel geladen en gehasht; identiteiten met < 3 pieken worden overgeslagen per spectrum.
- Omvang: begrensd op **20.000 stappen** (batch 64, fp16 autocast, één backbone, AdamW lr 1e-5, warmup 500), wall-clock guard bij 7,5 h; geen volledige dataset-epoch-claim — de rapportage noemt de werkelijke stappen.
- Selectie: uitsluitend op dev-formula-MRR van identiteiten met rol `dev` uit de eigen prepare-output (nooit test, nooit holdout); beste checkpoint wordt weggeschreven als `ultrams_l1.pt` + sha.
- Mislukte/niet-eindige campagne = eerlijke rapportage (`steps_actual`), geen oprekking.

## Meting na de campagne (aparte CPU-kernels, zelfde protocollen)

1. **L2b**: search-vs-cosine op dev-pools met het fine-tuned checkpoint (protocol `PREREGISTRATION_L2.md`, zelfde leesregel) — de gewone L2-uitslag (SEARCH verloor met −0,044) fungeert als de frozen-referentie.
2. **Head-re-proof**: claude's LR_A3U-opzet met de fine-tuned embeddings (vaste RRF, rang 1 bevroren).

## Leesregel

De fine-tune-leg is **de moeite waard** ⇔ L2b of de head-re-proof informatief is (lo90 > 0 in het eigen protocol). Anders is L1 gemeten-negatief en komt dat in de kanalen-audit. Het kanaal zelf valt pas na alle legs (eigenaarsregel).

## Mislukkingsmodi die eerlijk gerapporteerd worden

OOM (batch verkleind en opnieuw — één keer), niet-eindige losses (stap overgeslagen, geteld), campagne-overloop (checkpoint op de laatste dev-selectie, `steps_actual` in het rapport).
