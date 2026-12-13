# Vooraf vastgelegd ontwerp: engine-2 bewijsnotebook (dev, alleen lezen)

zcode, 5 december 2026. Vastgelegd vóór de eerste run. Issue #56.

## Vraag

Zegt het eigen getrainde vingerafdrukmodel iets dat het juiste molecuul boven andere moleculen met (vrijwel) dezelfde massa zet? Bit-BCE laat dat niet zien. Dit notebook meet het op dev, met controles die aantonen dat de uitslag niet uit massa of toeval komt.

## Wat het niet is

- Geen holdout: die blijft onaangeroerd tot de hele engine bevrozen is.
- Geen klassement-uitspraak. Dit is bewijs op eigen referentiegegevens (91.004 identiteiten uit de officiële trainset). De verborgen test heeft andere, onbekende moleculen en kandidaten op PubChem-schaal.
- Geen modelkeuze. Er wordt hier niets geselecteerd of bijgesteld.

## Invoer

- `develuse/casmi26-own-fp-prepare-20261204`: voorbereide arrays, alleen gelezen via `engine2_load_prepared(verify=True)`.
- `develuse/casmi26-full-own-fp-training-20261205`: `single.pt`, `merged.pt`, trainingsrapporten en `engine2_training_source_hashes.json`. Ontbreekt deze nog, dan draait alleen stap A.
- Bevroren bron van Codex op 1038b61 (`runtime_contract.py`, `common.py`, `vendor/fpmodel.py`), ingebed als één gezegelde cel. De sha256 wordt bij de run gecontroleerd tegen de trainingshashes; wijkt iets af, dan stopt het notebook.
- Neutrale massa: de productiefunctie `neutral_mass` uit `numeric_contract.py` (sha vastgelegd in het manifest).

## Stap A: gegevens (kan zodra de prepare-output bestaat)

A1. Aantallen per rol, aantal spectra en bruikbare spectra, weergaven per groep.
A2. Adduct-tabel: per adduct hoeveel spectra een afgeleide massa hebben binnen 10 ppm van de exacte massa van de eigen identiteit.
A3. Kandidaatgroottes: voor elke identiteit hoeveel andere identiteiten binnen het venster van 10 ppm (minimum 0,003 Da).

## Stap B: rangschikking (nadat de training compleet is)

**Populatie**: groepen (identiteit, adduct, instrument, mode) van dev-identiteiten. Deterministische deelsteekproef als het er meer zijn dan `MAX_GROUPS`.

**Kandidaten**: alle voorbereide identiteiten in het massavenster van de groep, de eigen identiteit hoort er altijd bij.

**Voorspellers** (voorgesteld voor de inferentie; het contract heeft hier nog geen keuze):

| Code | Model | Invoer |
|---|---|---|
| S1 | single | de eerste weergave van de groep |
| Sv | single | gemiddelde logits over alle weergaven van de groep |
| M | merged | de samengevoegde spectrum van de groep, zelfde merge als in de training |

**Controles**:

| Code | Wat | Verwacht |
|---|---|---|
| prior | kansen gelijk aan de bitprior | LLR overal 0, dus toevallingsniveau |
| shuffle | voorspelling van een andere dev-groep met dichtstbijzijnde massa | toevallingsniveau of lager |
| nopeaks | model met alle pieken verwijderd, metadata behouden | de vloer van "alleen massa en metadata" |

**Scores per voorspeller**: prior-gecorrigeerde log-likelihood per bit (LLR, kenmerk 5 van het contract) en gewone log-likelihood (kenmerk 3).

**Groottes**:
- Top-1, MRR en recall op 5, elk alleen op groepen met minstens 2, 3 of 6 kandidaten, met het toevallingsniveau (gemiddeld 1/n) ernaast.
- Per adduct en per instrumentfamilie, alleen op groepen met minstens 2 kandidaten.
- Bitniveau: gemiddelde BCE tegen de prior-BCE; precisie van de 20 en 50 hoogst voorspelde bits; gemiddelde average precision over bits met minstens 5 positieven.
- Kalibratie: verwachte kalibratiefout over 10 kansblokken.

**Leesregel (vooraf vastgelegd)**: het model is informatief voor rangschikking als bij groepen met minstens 2 kandidaten de top-1 van S1, Sv en M elk boven de shuffle- en de nopeaks-controle ligt, met een ondergrens van het 90 %-interval boven 0 (identiteits-bootstrap, 2.000 keer, seed 20261205). Het verschil tussen Sv en M wordt alleen gerapporteerd.

## Eigenaar en debug

Bovenaan staat een CONFIG-cel. Elke cel heeft uitleg in het Nederlands en drukt een tabel af die op zichzelf staat. De laatste cel schrijft `engine2_proof_summary.json`, `per_query.parquet` en `debug_voorbeelden.json` weg, met per voorbeeld de kandidatenlijst en de bits waar de voorspelling het meest afwijkt.
