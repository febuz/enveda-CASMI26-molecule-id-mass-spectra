# Voorregistratie: werkelijk spectrum verwisselen

## Vraag en model

Meet of de eigen single-FPNet naast massa, adduct, instrument en mode rangschikkingssignaal haalt uit de pieken. De proef gebruikt uitsluitend de vooraf bestaande eigen DEV-groepen en de voltooide trainingsrun `develuse/casmi26-full-own-fp-training-20261205/2`. De run is niet gepromoveerd en deze evaluatie kan hem niet promoveren.

## Bevroren populatie en controlegroep

- Gebruik dezelfde deterministische selectie als de engine-2 bewijsnotebook: seed 20261205, maximaal 3000 ontwikkelgroepen, massavenster 10 ppm met minimum 0,003 Da.
- Score alleen groepen met ten minste twee kandidaten en een afleidbare querymassa; rapporteer daarnaast alle geselecteerde groepen en ontbrekende/ongeldige gevallen.
- Voor elke query wordt een donorspectrum gekozen uit een andere DEV-identiteit met exact hetzelfde adduct, instrument en ionisatiemodus, en de kleinste absolute afstand in afgeleide neutrale massa. Gelijke afstanden worden deterministisch op identiteit-ID gebroken. Een query zonder geldige donor blijft buiten de gepaarde spectrumvergelijking en telt mee in het dekkingsrapport.
- Vervang uitsluitend de piek-m/z- en intensiteitsarrays van de eerste queryweergave. Behoud queryprecursor, adduct, instrument, collision energy en mode. Dit is dus een werkelijk spectrum van een andere identiteit, gematcht op meetcondities; geen verwisselde voorspelling en geen spectrum van een andere meetmodus.
- Gebruik de al vooraf gespecificeerde zero-peaks-arm met querymetadata als metadata-vloer. Verander geen kandidaten, featureselectie, score of model.

## Uitkomsten en onzekerheid

Rapporteer aantallen donors, top-1, MRR, kansniveau en paired identiteitsbootstrap-interval (90%, 2000 herhalingen, seed 20261205) voor echt S1, matched-wrong-spectrum en zero-peaks. Geen leaderboardscore, geen modelselectie, geen holdout en geen officiële inzending. De donorcontrole meet piekinformatie bovenop de gematchte metadata; ze valideert geen externe generalisatie.

## Herkomst en hashes

De bewijsnotebook is gebaseerd op de bestaande, gepinde engine-2 proof-notebook. De modelinput moet exact bronkernelversie 2 zijn; vóór interpretatie worden checkpoint-, bitmasker-, prior-, notebook- en uitvoerhashes vastgelegd. Elke bron- of schema-afwijking maakt de proef ongeldig.
