# 6. Foutenanalyse en bewijssterkte

## 6.1 Wat de code aannemelijk maakt

Claim C11. De tien eerdere root-cause-items zijn codewaarnemingen en onderzoekshypotheses, geen causale ontleding van het leaderboardverschil. De historische scorer bevat een ruwe populariteitsterm; afkappen vóór aanvullende scoring kan kandidaten verliezen; vroege metrische deduplicatie kan volledige structuurvarianten verwijderen; een BIO5-anker uit de eigen topkandidaten kan fouten versterken. Dat zijn concrete mechanismen om te testen. Hun gezamenlijke bestaan bewijst niet hoeveel officiële punten ieder mechanisme kost.

De oorspronkelijke finalistvoorstellen vertoonden bovendien start-, export- en integratieproblemen. De afgeronde versies staan in het laatste hoofdstuk. Een verbeterde CFG-bronrepresentatie herstelt de JSON/Python-verwarring, maar heeft een schone-procesproef nodig. De late CTX-binding lost de eerste afkap niet op. Bestaande scorehooks bewijzen geen volledige modelinferentie. Een tolerantie voor ontbrekende verplichte features blijft strijdig met het gewenste fail-fast-contract. Deze beperkingen zijn geen toekomstige modelonderzoeksvragen: zij moeten eerst als functionele fouten worden hersteld.

## 6.2 Publieke notebooks vergelijken

Het conceptmanuscript bevat een tabel met tien publieke notebooks en gerapporteerde scores tussen ongeveer 0,465 en 0,531. In deze review zijn de exacte notebookversies, uitvoerreceipts en bronbestanden niet opnieuw compleet geauthenticeerd. De tabel wordt daarom niet als actuele leaderboardbenchmark herdrukt. De genoemde ideeën blijven zoekrichtingen: analoge retrieval, externe spectra, adductconditionering, virtuele kandidaten, forward-scoring en een neurale rang-1-wissel.

Verschillen van +0,004, +0,009 of +0,08 uit uiteenlopende notebooks mogen niet bij elkaar worden opgeteld. Bronnen, queryverdeling, kandidaatpool en andere wijzigingen verschillen. Een notebook dat na meerdere wijzigingen hoger scoort is bewijs voor die volledige versie; het is geen geïsoleerde ablatietest. Ook een gelijkblijvende score bewijst niet dat iedere wijziging nutteloos was: winst en verlies kunnen elkaar compenseren.

## 6.3 Drie fouttabellen

De eerste tabel registreert per gelabeld molecuul welke bron de ware metrische identiteit als eerste toevoegt en bij welke selectie deze verdwijnt. De tweede tabel registreert binnen dezelfde kandidaatpool de rang vóór en na iedere scorerfamilie. De derde tabel registreert operationele fouten: ontbrekende assets, ontbrekende scoredekking, ongeldige identiteit, time-out en fallback. Vermeng deze fouttypen niet.

Vergelijk Safe en Risk-On eerst met identieke rangschikker, gewichten, marges en tie-breaks. Verander alleen de bronset en meet het verschil in ruwe unie, geselecteerde pool en officiële metrische uitkomst op hetzelfde gelabelde panel. Verander daarna afzonderlijk de ranking. Dit maakt zichtbaar of een tweede finalist werkelijk complementaire kandidaten of alleen een andere afstelling toevoegt.

Een onafhankelijke foutanalyse rapporteert ook negatieve uitkomsten. De historische MassGuard-uitvoering wijzigde geen zichtbare top-25-lijsten; dat is geen bewijs van kwaliteitswinst. Inzending 59513718 behaalde daarna publieke MRR@25 van 0,527, op de getoonde precisie gelijk aan TB-base. De nieuwe finalisten erven de historische V39ac-score niet.

## 6.4 Waar verdwijnt de juiste kandidaat?

De collector vergelijkt het onvoorbereide opgeslagen panel met de voorbereide pool. Het label wordt herleid uit de canonieke structuur van de gemapte acquisities. Een ontbrekende referentie in het eerste bestand markeert een eerdere poolgrens. Een rang groter dan 25 in dezelfde pool markeert rangverlies. In deze demonstratie zijn 41 van de 45 referenties al aanwezig in het eerste bestand en blijven die 41 na voorbereiding aanwezig. De eerste trace meet de grens van wat het oude panel opsloeg. Klasse 3 in dit harnas is een bibliotheek- en catalogusconditie en kan een teruggevonden catalogus- of uitbreidingsrij bevatten.

```python
        recovered = [row for row in before if row["cand_key"] == truth]
        after = panel_groups.get(case["gid"], [])
        after_keys = {row["cand_key"] for row in after}
        if not after_keys <= before_keys or any(row["label"] != (row["cand_key"] == truth) for row in after):
            raise ValueError("A case does not reconcile to raw-panel membership and metric labels")
```

[Panelconstructie en bronvlaggen](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/archive/2026-12-05/experiments/audit_20261119/harness_t9.py#L323-L431) · [Labels en relaties](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1069-L1114) · [Herkomst per kandidaat](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L148-L182) · [45 casusrecords](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json)
