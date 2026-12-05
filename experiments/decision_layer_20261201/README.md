# M8 — automatische beslislaag

De uitvoerbare module scheidt classificatie, prioritering en molecuulniveau vroeg stoppen. CatNet kan de taxonomieas leveren; een toekomstige chemische classifier en Jev krijgen elk eigen bron-/modelhashes en eigen calibratie. Ontbrekende chemische voorspellingen worden niet verzonnen.

## Gebruik vanuit Python

```python
import sys
sys.path.insert(0, "experiments/decision_layer_20261201")
from decision_layer import decide, score_in_order
from cascade import run_cascade, choose_heavy_model

# policy is vooraf gefit en vastgezet; observations bevat querykansen.
decision = decide(policy, observations, model_hashes, domain, ood=False)

# Verander alleen de verwerkingsvolgorde; de callback ziet de HELE pool.
scores, plan = score_in_order(candidates, decision, frozen_pool_scorer)

# Geef echte scorerfuncties mee. Zonder apart molecuulcertificaat wordt
# heavy_predict aangeroepen. Kies CAS9 uitsluitend bij een gevalideerd model.
result = run_cascade(query, candidates, decision,
                     cheap_predict, heavy_predict, certificate=None)
```

De complete poolcontext in `frozen_pool_scorer(pool, indices)` is belangrijk: normalisatie per deelbatch kan de ranking veranderen. De module retourneert scores in de oorspronkelijke kandidaatvolgorde en houdt alle kandidaten. Specialisten eerst betekent hier prioriteren, niet dat er al een chemische specialist is getraind of dat dure inference wordt overgeslagen.

## JSON-interface

```bash
python experiments/decision_layer_20261201/cli.py fit \
  --cases calibration.jsonl --models models.json \
  --domain observed_training_domain --out policy.json
python experiments/decision_layer_20261201/cli.py route \
  --policy policy.json --query query.json --out dispatch.json
```

Een calibratieregel heeft `identity` (officiële canonical metricidentiteit), `axis`, `probabilities` en `labels`. Meerdere spectra/aliassen worden eerst geaggregeerd. Taxonomie is exclusief; chemische labels kunnen overlappen. Voor runtime gebruikt `query.json` de velden `observations`, `model_hashes`, `domain`, eventueel `ood`, en `candidates` met per kandidaat `key` en `tags`. Tags hebben een prefix zoals `taxonomy:plant` of `chemistry:lipid`. Als het domein niet gevalideerd is, gebruik `unknown`; de module kiest de brede route.

De beslisuitvoer bevat `mode`, `selected_tags`, `reasons`, details per as en een stabiel batchplan. Een onbekende kandidaat blijft in de brede restbatch. Model-/policywijzigingen, ontbrekende kansen, schemafouten of OOD leiden tot abstentie. Kandidaten met meerdere tags komen precies eenmaal voor.

## CPU-exit versus zware route

`certify_exit` vereist een aparte identiteitgescheiden audit van goedkope molecuulantwoorden, volledige RR25 en top1-correctheid. De policyhash van de classificatielaag en die van de goedkope scorer worden vastgelegd. De einduitvoer moet 25 unieke, toegestane sleutels bevatten. Een klasseconfidence alleen kan geen vroege exit toestaan. Bij gewijzigde hashes, onvoldoende bewijs, ongeldige lijsten of een fout in de goedkope route wordt de zware scorer aangeroepen.

`choose_heavy_model` kiest een eigen CAS9 alleen bij `trained=true`, `production_ready=true` en een checkpoint-SHA. Afgewezen C1/CAS9-prototypes zijn geen productiecheckpoint. De huidige rangschikker blijft fallback. De echte scoreradapters blijven verantwoordelijk voor bron-, metric-, runtime- en submitchecks.

## Jev

De gebruiker bedoelde Jev van TypeSafe AI. `jev_adapter.py` bouwt een getypeerd onderzoeksverzoek en decodeert opgeslagen Choice/Noul-antwoorden. De adapter verricht geen netwerkverzoeken en exporteert geen wedstrijdtestdata. Geen live Jev-inference uitgevoerd. CatNet-calibratie kan niet voor Jev worden hergebruikt. API-confidence wordt niet als onafhankelijk bewijs naast dezelfde kansen opgeteld. De bestaande offline-competitiebeperking blijft gelden; zie het eerdere protocol `experiments/confidence_routing_20261123/PROTOCOL.md`.

## Bewijs en grenzen

`PROTOCOL.md` legt criteria vooraf vast. `test_decision.py`, `test_cascade.py` en `test_jev.py` draaien in de private Kaggle CPU-notebook. `stage_catnet.py` gebruikt uitsluitend eerder uitgesloten DEV, canonicaliseert met RDKit 2026.03.3 en houdt CONFIRM gesloten. `run_colab.py` voert de bevroren CatNet-audit uit via een begrensde eigen L4-sessie en stopt die daarna. Biologische labels in deze audit zijn huidige catalogus-/bronannotaties, geen bewezen organismeherkomst en geen exacte herhaling van de historische labelset.

Nog geen nieuwe onafhankelijke molecuulcertificatie of volledige GPU-besparing aangetoond. Klasse-acceptatiedekking, kandidaatbehoud, MRR en volledige runtime zijn afzonderlijke metingen. Jev-leveranciersbenchmarks worden niet omgezet in CASMI-scorewinst.

De functionele release is getest als `develuse/casmi26-m8-decision-contracts/4`: 26 tests geslaagd; bronhashes voor beslislaag en cascade komen overeen. Dit staat los van een echte validatie van vroege molecuulvoorspellingen.

Voor remote reproductie: voer in de eigen node2-clone eerst `fetch_catnet_contract.py` uit en daarna `stage_catnet.py`. De downloader haalt de gepubliceerde eigen Kaggle-notebook op, controleert de bronhash en extraheert alleen het broncontract; de oorspronkelijke training wordt niet uitgevoerd. De modelgewichten en de bestaande training/exclusies blijven remote. Start daarna lokaal alleen de orchestratietool `run_colab.py`; die streamt de benodigde bestanden zonder laptopdataset en sluit de eigen VM af.
