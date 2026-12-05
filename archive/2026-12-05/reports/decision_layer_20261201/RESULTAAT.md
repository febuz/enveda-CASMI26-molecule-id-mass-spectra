# M8 — automatische beslislaag, 1 december 2026

De aparte laag is gebouwd en functioneel getest. Zij scheidt een voldoende onderbouwde groepsprioriteit van een betrouwbare goedkope molecuulvoorspelling. De huidige echte-data-proef levert geen geldige prioriteringsregel en geen GPU-besparing op; alle 506 auditqueries behouden daarom de brede route.

## Opgeleverd

- `decision_layer.py`: calibratie met vaste drempels en simultane exacte foutbovengrenzen, abstentie, onafhankelijke taxonomie-/chemieassen, model/policy/domein/OOD-controle en stabiele kandidaatplanning.
- `cascade.py`: aparte molecule-level CPU-exit; zonder geldig certificaat wordt de zware callback aangeroepen. Certificaten binden de goedkope scorer, classificatiepolicy en het domein. CAS9 wordt alleen gekozen als getraind en gevalideerd; anders de bestaande rangschikker.
- `cli.py`: uitvoerbare JSON/JSONL `fit`- en `route`-interface. Scorecallback ziet de volledige pool; kandidaten en scorevolgorde blijven behouden.
- `jev_adapter.py`: TypeSafe Choice/Noul-request- en replay-adapter voor publieke onderzoeksfeatures, zonder netwerkverzoeken. Jev is niet TypeScript/JEPA. De eerdere Jev-protocol- en paperlijn is teruggevonden. Geen live Jev-inference; CatNet-calibratie is niet overdraagbaar naar Jev.
- Documentatie, preregistratie, Kaggle CPU-notebook, remote dependency recovery/preprocessing, begrensde Colab-audit en hoofdstuk 131.

## Bewijs

Kaggle `develuse/casmi26-m8-decision-contracts/4`: COMPLETE, 26 tests PASS. De tests bestrijken abstentie, model/schema/domein/OOD, multilabels, kandidaatbehoud, volledige poolcontext en score-equivalentie, gewijzigde policies/certificaten, foutieve goedkope uitvoer en CPU/GPU-callbackkeuze op synthetische certificatiegevallen. Bronhashes zijn gecontroleerd.

De echte proef gebruikte een bevroren eigen CatNet-checkpoint en de gepubliceerde, gehashte Kaggle-encoderbron. Voorbereiding: 1.000 raw DEV-identiteiten, 999 canonieke metricidentiteiten, 4.798 spectra. Eén conflicterende canonical-labelgroep is uitgesloten. Vaste splitsing: 492 calibratie- en 506 auditidentiteiten. Oorspronkelijke classifierexclusies zijn gecontroleerd; volledige upstream canonical-aliasblootstelling blijft nog niet opnieuw bewezen. Huidige cataloguslabels zijn bronannotaties, geen bewezen organismeherkomst en geen exacte herhaling van de oude labels. CONFIRM bleef dicht; DEV is hergebruikt.

De Colab L4-aanvraag faalde met Service Unavailable. De eigen T4-sessie is werkelijk uitgevoerd en daarna gestopt. Worker 3,442 s; classifierinferentie 1,102 s voor 4.798 spectra; calibratie 0,602 s; beslissing mediaan 0,346 ms en p95 0,425 ms. Dit zijn componentmetingen, geen volledige CASMI-runtime of versnellingsfactor.

Resultaat: nul regels voldoen aan de vooraf gekozen 2% bovengrens voor annotatiefouten. Alle 506 auditqueries gaan breed door. Selectieve fout is onbepaald omdat nul queries zijn geaccepteerd. Audit-classificatie tegenover de huidige labels: 71,94%; niet rechtstreeks vergelijkbaar met het eerdere 65%-rapport door andere annotaties, canonicalisatie en noemer. Er is geen nieuw classifiermodel getraind.

Er is nog geen echte onafhankelijke goedkope molecuulcertificatie. CPU-exit blijft uit; geen CAS9-prototype wordt geactiveerd, geen officiële MRR-winst of nieuwe inzending geclaimd. Het resultaat is dus uitvoerbare, geteste besturing met expliciete onthouding, niet een bewezen versneld productiemodel.

## Coördinatie en vervolg

AgentBus #1157–1162 verwerkt de eigenaarsopdracht, Jev-verduidelijking en de aparte M8-claim. V33/V34 en de M4/M7-lijnen blijven bij hun bouwers. Het HIGH releaseguard-risico uit #1160 wordt niet omzeild of gewijzigd. M8 promoveert geen notebook en heeft geen eigen submitclaim.

De volgende stap vereist een beter gevalideerde klassevoorspeller en/of een goedkope molecuulroute met voldoende onafhankelijke auditgevallen. Drempels worden niet achteraf op dezelfde DEV versoepeld. De API ondersteunt nieuwe modelproviders na eigen calibratie. Bronnen en scopes staan in hoofdstuk 131 en PROTOCOL.md.
