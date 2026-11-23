# Samenvatting

Een onbekende kleine molecule herkennen aan haar tandemmassaspectrum is een omgekeerd probleem. Het spectrum toont de brokstukken die een ion na botsingen achterlaat, en veel structuren laten gelijkende sporen na, vooral isomeren. Deze monografie beschrijft een onderzoeksprogramma rond de CASMI 2026-wedstrijd. De vraag is welke onderdelen van een identificatiepijplijn de officiële maat werkelijk verbeteren, en waarom. Die maat is de gemiddelde reciproque rang over 25 plaatsen, op het eerste blok van de InChIKey.

Drie keuzes dragen het werk:

- **Vooraf vastleggen.** Elke wijziging krijgt vooraf een beslisregel en een verwachtingsvenster, vóórdat er een uitkomst is. Missers worden even zorgvuldig vastgelegd als treffers.
- **Een klassengesimuleerde toets.** Die onderscheidt drie situaties. In klasse 1 heeft de juiste stof een bibliotheekspectrum. In klasse 2 staat ze in een catalogus zonder spectrum. In klasse 3 is ze nieuw. Later kwam daar een toets met een echte nieuwe klasse bij, waarin de waarheid uit elke catalogus is verwijderd.
- **Zero-trust.** Alles wat wordt ingediend, bouwen we zelf uit primaire, openbare bronnen. Daaronder vallen een eigen PubChem-laag van 102,8 miljoen structuren uit de NCBI-FTP en een eigen documentatieprior.

**Op het publieke klassement steeg de score in gemeten stappen van 0,177 naar 0,341**, steeds met eigen middelen:

| Stap | Winst | Toelichting |
|---|---|---|
| Een grotere referentiebibliotheek, samen met vertrouwen in sterke treffers | +0,086 | Volgens de Shapley-ontleding vooral interactie |
| Een documentatieprior | +0,021 | Later vervangen door een eigen prior, die op de rangschikker +0,010 gaf |
| Een klassengemengde, geleerde rangschikker met neurale vingerafdrukkenmerken | +0,040 boven de bibliotheekstap | De laatste harde bibliotheekregel weghalen kostte niets: de rangschikker had geleerd wanneer een treffer te vertrouwen is |
| Een biosynthetische uitbreiding van COCONUT, met een ouderprior | +0,021 | De eerste route naar klasse 3 |
| Een eigen PubChem-kandidatenkanaal | +0,007 | |

De uitbreiding past zes maatwerkreacties toe en levert 2,76 miljoen producten op. In de ontwikkeltoets vindt ze 24% van de achtergehouden natuurproducten terug. Op de test is dat volgens het klassement ongeveer 8%; ongeveer een derde draagt dus over. Een deel van dat verschil herleidden we later tot een optimistische behandeling van de nieuwe klasse in onze eigen toets.

Een verdunningsmodel, $R = 1+\mathrm{Bin}(N,q)$ met $\hat q \approx 0{,}0046$, verklaart waarom meer kandidaten evenveel kunnen kosten als ze opleveren. Het verklaart ook waarom meer ouderstructuren (LOTUS, NPAtlas) niets toevoegden: COCONUT bevat ze al.

**Klassementsstatistiek.** De publieke score rust op ongeveer 132 moleculen, met een standaardfout van ongeveer 0,03 tot 0,04. Het beste van $N$ pogingen ligt ongeveer $\sigma\sqrt{2\ln N}$ te hoog. Over de 5.829 teams verklaart het aantal inzendingen de score beter dan welke achtergrond ook. Teams met een Kaggle-competitiemaster staan 2,6 keer zo vaak in de top 100. De tien beste teams publiceerden geen enkel notebook. Het grootste deel van het veld forkt één publieke lijn van ongeveer 0,49, gebouwd uit openbare onderdelen die wij onder zero-trust niet overnemen. **Onze afstand tot die lijn is een afstand in overgenomen onderdelen, niet in modelleerkunst.**

**Het veld als laboratorium.** Alle 2.046 openbare notebooks zijn verwerkt tot een ondertekende Knitweb-kennisgraaf, die openbaar staat op knitweb.art/chemfield/casmi26 en methoden, notebooks en klassementsgroepen verbindt. We beschreven zestien technieken die wezenlijk anders zijn dan de publieke lijn én dan onze pijplijn, en leidden hun theorie af. De kern:

- generatieve in plaats van discriminatieve training van voorwaartse fragmentatiemodellen, met de protonatieplaats als latente variabele, om positie-isomeren te scheiden;
- een expliciete term in het optimum van contrastief leren die herkomst beloont. Die verklaart waarom lokvogels uit de verkeerde verdeling herkomst aanleren in plaats van spectra;
- een omslagpunt voor gerichte generatie;
- een kijk op het beschermen van rang 1 als selectieve classificatie.

Een aantal hiervan toetsten we tegen vooraf vastgelegde regels:

- Rang 1 beschermen en herordenen binnen een formuleblok leverden niets op, omdat onze uitbreidingskandidaten door dezelfde rangschikker worden gescoord.
- Generatie vanuit spectrale buren bereikt alleen minder dan de brede uitbreiding, maar vult haar sterk aan. Samen bereiken ze 34 tot 38% van de achtergehouden identiteiten, met maar enkele extra kandidaten per molecuul.

**Negatieve uitkomsten krijgen evenveel ruimte.** Spectrumfilters en een zuivering naar het voorbeeld van foutcorrectie gooiden informatie weg die de modellen gebruiken; de wiskunde van herhalingscodes verklaart dat. Een cataloguspoort op de uitbreiding verlaagde de score. Een offline beter model draagt niet vanzelf over naar het klassement; dat patroon vonden we ook in het hele veld.

**De resterende afstand zit in klasse 3**, waar de juiste structuur in geen enkele lijst staat, en in het scheiden van isomeren. De monografie sluit af met:

- de geschiedenis van de CASMI-reeks als theorie;
- de wiskunde van de pijplijn in matrixvorm;
- een onderzoeksprogramma voor het genereren van kandidaten, eigen voorwaartse modellen en een eerlijke validatie, geijkt aan de eigen klassementsgeschiedenis.
