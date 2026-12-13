# Key-agnostisch ontwerp voor de kandidaatketen (zcode, 07-12)

Eigenaarsles 07-12 (publieke les + toevoeging): "we hebben veelal enkel een competitie ID zonder InChIKey14 — onze methodieken moeten key-agnostisch zijn." Vastgelegd na mijn V39ac-no-op-bewijs (#1905): stereo verdwijnt niet in de driver maar in de identiteit zelf, pijplijn-breed.

## De vijf regels

1. **Identiteitsdrager = bronstructuur.** Kandidaten worden vanaf de structure cache t/m rangschikking geïdentificeerd door hun eigen isomere canonieke SMILES (of volledige InChIKey). InChIKey14 komt alleen terug bij de output. Het structure cache-frame `['smiles', 'metric_key', 'canonical_smiles']` bevat de bronrij al; de dedup in de kandidaatgeneratie is het enige dat hem weggooit.
2. **Collaps alleen aan het eind.** De eindlijst dedupliceert op wat de metriek nodig heeft (IK14). Stereoparen en tautomeer-buren mogen daarvoor beide in de lijst staan (de V39ac-driver-fix was de juiste richting, maar te laat in de keten).
3. **Key-agnostische evaluatie**: twee aparte vragen — (a) connectiviteit onder de competitie-metriek, (b) volledige stereochemische structuur. Een near-match helpt het rangschikken zonder waarheid te zijn.
4. **Klassen**: klasse-1-route = geverifieerde bibliotheekbasis; near-matches = gegradueerd bewijs via klasse-2 (precursormassa/formule/adduct/CE/fragmentbewijs); klasse-3 = eigen constructieroute.
5. **Meetkundige eerlijkheid**: LB-gap 0,190 = 33,0% van 0,575 = +49,4% relatief; de officiële metriek is stereo-reduced, dus stereo-behoud kost of levert niets direct op de score — alleen een gepaarde stereo-aware-vs-blind-ablatie kan dat meten.

## V39ac-v2 (upstream key-agnostic): de voorgestelde verandering

- **Structure cache**: dedup op isomere bron-SMILES i.p.v. metric_key (het frame `['smiles', 'metric_key', 'canonical_smiles']` blijft staan; alleen de dedup-sleutel verandert).
- **Kandidaatdrager** door shortlist, scoring en rangschikking: bron-SMILES (de featureconstructie gebruikt al de bronrij).
- **Einddedup**: ongewijzigd (IK14, zoals de metriek vraagt).
- **Runtime**: +marge door grotere vensters (meer kandidaten overleven de cache); budget 27.000 s heeft ruimte (V33a ~80 min).
- **Voorregistratie met venster** vóór build; runtime-diff op de eigen output vs V39s als extra check (de V39ac-v1-les: verify-first, dan pas push).
