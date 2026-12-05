# Dagelijkse Kaggle-inzendingsslots

Sinds 21 november 2026 leest `experiments/registry/daily_submission_slots.py` het officiële aantal gebruikte en resterende inzendingen. De UTC-dagsnapshot staat in `reports/official_submission/daily_slots/YYYY-MM-DD.json`; `latest.json` bevat de laatste meting. Het Kaggle-cijfer is leidend, niet dit bestand.

Op deze Mac draait `eu.ehmac.casmi26.daily-slots` dagelijks om **18:00 lokale tijd**. De taak voert `experiments.registry.daily_ready_queue` uit. Zij stopt na de wedstrijddeadline van 14 december 2026. Als de Mac uitstaat of het LaunchAgent niet draait, ontstaat geen nieuwe meting of inzending; voer het commando dan handmatig uit.

De wachtrij `experiments/registry/ready_queue.json` begint leeg. Een deelnemer aan het onderzoek voegt pas een item met `state: "ready"` toe nadat de variant is vooraf geregistreerd, de eigen bronbestanden zijn geverifieerd en de Kaggle-commitrun voltooid is. De vereiste velden zijn:

```json
{
  "state": "ready",
  "kernel": "develuse/NAAM",
  "version": 1,
  "winner": "NAAM_VAN_DE_VOORAF_GETESTE_VARIANT",
  "window": "0.25,0.32",
  "label": "V10",
  "authorization": "Edwin 21-11-2026: benut beschikbare dagelijkse slots met gevalideerde eigen varianten",
  "preregistration": "docs/BIJBEHOREND_VOORAF_REGISTRATIEBESTAND.md",
  "notebook_sha256": "DE_VOORAF_VASTGELEGDE_SHA256_VAN_NOTEBOOK_IPYNB"
}
```

De controller vergelijkt de notebookhash en het preregistratiebestand met de wachtrij. Vervolgens doet `submit_own.py` eerst een dry run en daarna, alleen bij alle geslaagde controles, de echte aanvraag. Die submitter controleert de Kaggle-status `COMPLETE`, een geldig uitvoerlog met het verwachte model, 400 moleculen, geen externe prior, geen pandas, geen foutmelding, uitsluitend eigen gekoppelde datasets en het actuele dagquotum. Een variant met een eigen maar niet-lege documentatieprior vereist een afzonderlijk, expliciet gecontroleerd submitpad; deze wachtrij accepteert die nu niet.

De taak gebruikt geen slots om een daglimiet kunstmatig te vullen. Zonder nieuwe, geteste kandidaat blijft de wachtrij leeg. V6 is Codex, V7 is Claude en V9 is zcode; V8 staat gepland voor 22 november na verificatie van de eigen PubChem-laag. Bij meerdere gelijktijdige handmatige inzendingen moet iedere eigenaar direct vóór de aanvraag de live Kaggle-limiet opnieuw lezen. De wachtrij gebruikt een lokale lock om twee automatische controllers te voorkomen.

Handmatig meten: `python3 experiments/registry/daily_submission_slots.py --write`. Handmatig een gevalideerde wachtrij afwerken: `python3 -m experiments.registry.daily_ready_queue`. De LaunchAgent-status is te zien met `launchctl print gui/$(id -u)/eu.ehmac.casmi26.daily-slots`; logbestanden staan in `reports/official_submission/daily_slots/`.
