# 6. Foutenanalyse en bewijssterkte

## 6.1 Wat de code aannemelijk maakt

Claim C11. De tien eerdere root-cause-items zijn codewaarnemingen en onderzoekshypotheses, geen causale ontleding van het leaderboardverschil. De historische scorer bevat een ruwe populariteitsterm; afkappen vóór aanvullende scoring kan kandidaten verliezen; vroege metrische deduplicatie kan volledige structuurvarianten verwijderen; een BIO5-anker uit de eigen topkandidaten kan fouten versterken. Dat zijn concrete mechanismen om te testen. Hun gezamenlijke bestaan bewijst niet hoeveel officiële punten ieder mechanisme kost.

Aan de actuele finalistvoorstellen zijn bovendien start-, export- en integratieproblemen verbonden. Een verbeterde CFG-bronrepresentatie herstelt de JSON/Python-verwarring, maar heeft een schone-procesproef nodig. De late CTX-binding lost de eerste afkap niet op. Bestaande scorehooks bewijzen geen volledige modelinferentie. Een tolerantie voor ontbrekende verplichte features blijft strijdig met het gewenste fail-fast-contract. Deze beperkingen zijn geen toekomstige modelonderzoeksvragen: zij moeten eerst als functionele fouten worden hersteld.

## 6.2 Publieke notebooks vergelijken

Het conceptmanuscript bevat een tabel met tien publieke notebooks en gerapporteerde scores tussen ongeveer 0,465 en 0,531. In deze review zijn de exacte notebookversies, uitvoerreceipts en bronbestanden niet opnieuw compleet geauthenticeerd. De tabel wordt daarom niet als actuele leaderboardbenchmark herdrukt. De genoemde ideeën blijven zoekrichtingen: analoge retrieval, externe spectra, adductconditionering, virtuele kandidaten, forward-scoring en een neurale rang-1-wissel.

Verschillen van +0,004, +0,009 of +0,08 uit uiteenlopende notebooks mogen niet bij elkaar worden opgeteld. Bronnen, queryverdeling, kandidaatpool en andere wijzigingen verschillen. Een notebook dat na meerdere wijzigingen hoger scoort is bewijs voor die volledige versie; het is geen geïsoleerde ablatietest. Ook een gelijkblijvende score bewijst niet dat iedere wijziging nutteloos was: winst en verlies kunnen elkaar compenseren.

## 6.3 Drie fouttabellen

De eerste tabel registreert per gelabeld molecuul welke bron de ware metrische identiteit als eerste toevoegt en bij welke selectie deze verdwijnt. De tweede tabel registreert binnen dezelfde kandidaatpool de rang vóór en na iedere scorerfamilie. De derde tabel registreert operationele fouten: ontbrekende assets, ontbrekende scoredekking, ongeldige identiteit, time-out en fallback. Vermeng deze fouttypen niet.

Vergelijk Safe en Risk-On eerst met identieke rangschikker, gewichten, marges en tie-breaks. Verander alleen de bronset en meet het verschil in ruwe unie, geselecteerde pool en officiële metrische uitkomst op hetzelfde gelabelde panel. Verander daarna afzonderlijk de ranking. Dit maakt zichtbaar of een tweede finalist werkelijk complementaire kandidaten of alleen een andere afstelling toevoegt.

Een onafhankelijke foutanalyse rapporteert ook negatieve uitkomsten. De historische MassGuard-uitvoering wijzigde geen zichtbare top-25-lijsten; dat is geen bewijs van kwaliteitswinst. De geaccepteerde inzending 59513718 is een uitvoerfeit, terwijl haar actuele publieke score in deze review niet opnieuw is opgehaald. De nieuwe finalisten erven de historische V39ac-score niet.
