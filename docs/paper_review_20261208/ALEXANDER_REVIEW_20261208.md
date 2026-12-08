# Alexander-review op node2

De lokale Alexander-reviewdienst `council-27b` beoordeelde de 45
geanonimiseerde R3DEV-casussen. Het model kreeg per casus twee
aanwezigheidsvlaggen, de referentierangen voor E0 en E1U en de absolute
top-1-massaresiduen. De verbinding liep binnen node2 naar de bestaande
reviewdienst. De ontvangen beoordelingen en de geverifieerde getallen
zijn gekoppeld aan de SHA-256 van het oorspronkelijke casusbewijs.
[Casusbewijs](case_evidence.json) · [Reviewbewijs](alexander_review_20261208.json)

## Geverifieerde bevindingen

Alexander wees **C1-01, C1-08, C2-07 en C3-06** aan. In de eerste opgeslagen
kandidaatset ontbreken deze vier referenties al. Van de 41 aanwezige
referenties valt er tijdens voorbereiding geen weg. De eerdere oorzaak
van de vier missers blijft onbepaald binnen dit opgeslagen panel.

| Klasse | Hogere RR@25 | Gelijke RR@25 | Lagere RR@25 | Correcte top-1 gewonnen | Correcte top-1 verloren |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 10 | 4 | 0 | 0 |
| 2 | 1 | 9 | 5 | 1 | 2 |
| 3 | 8 | 6 | 1 | 4 | 0 |

De door Alexander gekozen voorbeelden kwamen exact overeen met het
casusbewijs. In **C2-10** gaat de juiste identiteit van rang 1 naar rang 2,
bij een gelijk top-1-massaresidu van 0,054200 ppm. In **C3-04** gaat zij van
rang 7 naar rang 1, bij een gelijk residu van 0,963117 ppm. Gelijke
massacompatibiliteit kan dus samengaan met zowel winst als verlies in
identificatie.

Bij de verificatie is de eerste formulering aangescherpt. De vier
missers waren al afwezig en bleven dat. RMSE is de wortel uit het
gemiddelde van de gekwadrateerde massaresiduen. Klasse-1-regressie
wordt beoordeeld op correcte eerste plaatsen en gepaarde MRR@25.
Een massa-afwijking kan daarnaast als metrologische diagnose dienen.

## Vervolgproef

In het tweede antwoord nam Alexander de RMSE-definitie en de
klasse-1-metingen over. Het voorstel verwarde het gelabelde toetspanel
met een kandidaatbron. De uitgewerkte proef hieronder gebruikt het
panel uitsluitend als evaluatiepopulatie.

Vergelijk op een vooraf bevroren, gelabelde en identiteitsgescheiden
populatie de huidige bronunie en de uitgebreide bronunie. Gebruik
dezelfde voorselectie en hetzelfde kandidaatbudget voor beide unies.
Beoordeel iedere geselecteerde pool met dezelfde twee vastgelegde
rangschikkers, E0 en E1U. Zo kunnen kandidaatbereik en rangschikking
op dezelfde queries afzonderlijk worden gemeten.

Leg per query de unieke volledige structuren vast in de bronunie,
direct na de afkap op 100 en in de geëxporteerde top 25. Bewaar de
metrische sleutel naast de volledige structuur. Gebruik `candidate_set_id`,
`candidate_id` en `structure_id` met de bron- en uitvoeringslineage.
Bereken per klasse teruggevonden referenties, Recall@100, Recall@25,
MRR@25 en verloren en gewonnen correcte eerste plaatsen. De
referentielabels blijven bij de evaluatie. Rapporteer verschillen met
gepaarde intervallen op identiteitsniveau. Deze proef staat als ontwerp
vastgelegd.
[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2511)
