# Engine 2 bewijs: vindt het eigen vingerafdrukmodel het juiste molecuul?

**Wat dit notebook doet.** Het leest de eigen getrainde vingerafdrukmodellen (`single.pt`, `merged.pt`) en de eigen voorbereide trainingsdata. Het meet op **dev**-identiteiten of het model het juiste molecuul boven andere moleculen met vrijwel dezelfde massa zet. Controles laten zien dat de uitslag niet uit massa of toeval komt.

**Wat het niet doet.** Geen training, geen modelkeuze, geen holdout (blijft onaangeroerd), geen inzending. Dit is bewijs op eigen referentiegegevens: de verborgen test heeft andere moleculen en kandidaten op PubChem-schaal. Over het klassement zegt dit notebook niets.

**Zelf aan het werk.** Cel 1 bevat de instellingen. Elke cel drukt een tabel af die op zichzelf staat. De laatste cel schrijft `engine2_proof_summary.json`, `per_query.parquet` en `debug_voorbeelden.json` weg. Het vooraf vastgelegde ontwerp staat in `PREREGISTRATION.md` (repositorium).

**Opbouw.** Stap A (gegevens) draait altijd. Stap B (rangschikking) draait alleen als er een getraind model als invoer is meegegeven.