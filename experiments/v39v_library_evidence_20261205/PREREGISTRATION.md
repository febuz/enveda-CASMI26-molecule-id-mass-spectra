# V39v externe spectrale evidence

Vastgelegd op 5 december 2026 voor de eerste uitvoering en score.

De basis is V39s met officiële publieke score 0,385, ontvangst 59387036. V39v voert dezelfde basis opnieuw uit op de actuele testinvoer en voegt daarna de twee toegestane GNPS- en MassBank-bronnen toe. Alle nieuwe regels staan in POLICY in library_evidence.py. Er is geen afstemming op de zichtbare testset.

De hypothese is dat meer gemeten spectra zowel nieuwe correcte identiteiten als betere plaatsing van bestaande kandidaten kunnen opleveren. De marge tussen identiteiten en de bestaande library lock beperken conflicterende signalen. Een bibliotheekduplicaat telt niet als een tweede query. MassBank-records die ook in GNPS staan kunnen wel beide bronlabels krijgen. Twee bronlabels vormen daarom geen bewijs van onafhankelijke biologische metingen.

Het vooraf vastgelegde diagnostische scorevenster is 0,370–0,420. Dit is een verwachting voor de eerste inzending. De ontbrekende gelabelde DEV-ablaties verhinderen een onderbouwde verbeterclaim. Een delta van minstens +0,004 tegenover 0,385 motiveert vervolgonderzoek. Iedere uitslag blijft aan deze exacte notebookversie gebonden.

De uitvoering schrijft een basislijst, twee conservatieve bronvarianten en de gezamenlijke lijst per molecule weg. De bronvarianten kennen maximaal één ondersteunende query toe. De gezamenlijke variant gebruikt het gemeten aantal queryspectra. Deze experimenten meten kandidaten en rangwijzigingen. Relevantie, top-1-accuratie en MRR per klasse blijven null zolang een gelabelde evaluatie ontbreekt.

De grote trainingsbibliotheek bevat de volledige V39s-trainingsspectra. De aantallen aanvullende GNPS- en MassBank-records, ruwe structuren en aangetroffen metric identities worden tijdens uitvoering gelogd. Meer data betekent geen vooraf bewezen scorewinst.

De externe bronnen krijgen vaste bestandshashes en afzonderlijke bronregistratie. De meegeleverde MassBank-herbouw is een bestaand script waarvan bit-identieke reconstructie niet is aangetoond. De bronregistratie van de V39s-basis is overgenomen. Een nieuwe volledige transitieve reconstructie van al haar historische caches is niet uitgevoerd.

## Onderzochte openbare notebooks

- Ishan koppelt een virtuele tier van 47,7 miljoen structuren aan een beperkte neurale shortlist. Auteurscore 0,509. https://www.kaggle.com/code/ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products
- Ouder-MS/MS wordt gebruikt binnen de virtuele tier. De auteur rapporteert 0,511 naar 0,512, terwijl een bredere verdringing van bestaande kandidaten 0,002 verloor. https://www.kaggle.com/code/ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence
- Formuleconsensus gaat vooraf aan beperkte ICEBERG- en GLACIER-herordening. Auteurscore 0,521. https://www.kaggle.com/code/kozykappa/casmi26-lb-0-521-isomer-fusion-as355
- Een filter op zwakke spectrale onderbouwing schakelt drie late herordeningen terug. De auteur rapporteert 0,521 naar 0,524. Dit ondersteunt het testen van een voorwaardelijke toepassing. https://www.kaggle.com/code/omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps

Deze scores zijn afkomstig uit de auteursnotebooks die via de Kaggle API zijn gelezen. Ze zijn geen resultaten van dit team. V39v implementeert een eigen externe-bibliotheekvariant. Ouderspectra en virtuele tiers maken geen deel uit van deze kandidaat.
