# V30 hervat met bronbehoud en echte stereo-annotaties

Kaggle CPU v3 COMPLETE, 42/42 controles. Exacte uitgevoerde bronhashes zijn
vergeleken met de code in deze wijziging. Geen lokale modeltests, geen GPU-training,
geen heropening van R3HOLD/CONFIRM en geen officiële inzending.

- 35.096 kandidaatrijen en 26 bronmetingen, twaalf R3TRAIN-groepen.
- Veertien acquisitievelden blijven behouden, waaronder origineel adduct,
  botsingsenergie, eenheden, genormaliseerde eV-lijst, instrument en ruwe pieken.
- Structuurannotaties voor de query zijn van modelcontext gescheiden.
- COCONUT bevat 356.794 rijen met stereotokens op 479.689 bronstructuren.
- 1.061 labelvrij gekoppelde bronparen, waarvan 707 met stereotokens.
- 64 bevroren bronparen getest; 64 identiteits-/formule-/massabindingen geldig.
- 37 zuivere stereo-representatiewijzigingen met veranderde chirale kenmerken.

Behoud en featuriseerbaarheid zijn gemeten. Rangschikking en scoreverbetering zijn
niet gemeten. De oude V30 A/B-proef blijft `completed_no_promotion`. Bronstereo is
geen bewijs van de juiste query-stereovariant. Ontbrekende oorspronkelijke record-ID's
en de onvolledige bronvariantinventaris blijven expliciete beperkingen.

De Claude-overdracht en de concrete volgende gepaarde proef staan in de README en
CLAUDE_OVERDRACHT.md. Lopende queue-/GPU-jobs blijven intact. De volledige export-
pariteit en onafhankelijke bronreview staan nog open; geen productie-installatie.
