# Twee opvolgende rangschikkers voor gerichte bevestiging

## Wat de nieuwe vergelijking onderzoekt

De ontwikkelproeven van Gravity laten een afruil zien. Extra spectrale kenmerken kunnen nieuwe kandidaten helpen, terwijl bekende natuurproducten soms slechter worden gerangschikt. We willen daarom vóór verdere uitbreiding weten wanneer een spectrale specialist aanvullende informatie geeft en wanneer een betrouwbare bibliotheekmatch bescherming verdient.

V19 en V20 zijn twee opeenvolgende onderzoeksversies. Zij hergebruiken bestaande H2c-experts en veranderen de keuze tussen die experts. Er is geen nieuwe spectrumencoder getraind. De kandidaatselectie, chemische identiteit en documentatieprior blijven gelijk. Zo kan een gepaarde vergelijking het effect van deze routekeuze onderzoeken.

## V19 gebruikt de sterkte van het beschikbare bewijs

V19 combineert standaard drie gestandaardiseerde rangschikkers: het productiemodel met gewicht 0,35, de H2c-rangschikker met aanvullende kenmerken met gewicht 0,35 en de H2c-rangschikker zonder binaire catalogusvlag met gewicht 0,30. De documentatieprior behoudt gewicht 0,15. De standaardisatie gebeurt binnen dezelfde kandidatenlijst.

Een sterke directe bibliotheekmatch kan een andere behandeling rechtvaardigen. Daarom gebruikt V19 de productierangschikker met gewicht 0,70 en de aanvullende H2c-rangschikker met gewicht 0,30 wanneer de beste directe match minstens 0,85 is én de grootste directe marge minstens 0,10 is. Deze getallen zijn vooraf gekozen ontwerpgrenzen. Zij zijn niet als optimale drempels bewezen.

Dit is geen regel die het eerste antwoord vastzet. Alle kandidaten houden hun geleerde score. De proef vraagt of meer gewicht voor de vertrouwde route regressie bij sterke bibliotheekinformatie beperkt. De juiste klasse, referentie-identiteit en uitkomst zijn geen invoerkenmerken van de route.

## V20 voegt een specialist toe bij weinig bibliotheekinformatie

V20 begint met dezelfde regels. Wanneer zowel de hoogste directe match als de hoogste entropiematch onder 0,50 liggen, mengt V20 de V19-basisscore voor de helft met de gestandaardiseerde spectrale H2c-expert. De documentatieprior wordt daarna eenmaal toegevoegd.

Deze expert laat de binaire catalogusvlag en de afgeleide rang- en fusiekenmerken uit de productie-rangschikker weg. Daardoor gebruikt hij andere informatie. Dat maakt hem niet automatisch vrij van iedere herkomstbias: de training en de overige kenmerken kunnen nog steeds indirecte aanwijzingen bevatten. De term spectrale specialist beschrijft zijn ontwerp, geen bewezen onafhankelijkheid van zijn fouten.

De drempel 0,50 is een vaste hypothese over weinig bibliotheekinformatie. Na het bekijken van de uitslag wordt zij niet bijgesteld binnen dezelfde toets. Een nieuwe grens zou een nieuwe ontwikkelversie met een nieuwe bevestigingsvraag zijn. *(Toelichting 24-11, zcode: de volgorde in het dossier is dat de eerste gepaarde ontwikkeldiagnostiek (`reports/successors_20261124/diagnostic`, 23:24 UTC op 23-11) aan het preregistratie-document voorafging (`PREREG.md`, 00:16 UTC op 24-11; de map stond op dat moment niet in git). Vóór die ontwikkelmeting zijn de drempels dus niet aantoonbaar vastgelegd, en de ontwikkelvergelijking is verkennend. De vrijgavegrens op verse bevestigingsidentiteiten is niet geraakt.)*

## Een voorbeeld van de routekeuze

Bij een beste directe match van 0,91 en een marge van 0,14 gebruiken beide versies de beschermde bibliotheekroute. Bij directe en entropiematches van respectievelijk 0,38 en 0,42 gebruikt V19 het standaardensemble en geeft V20 de specialist extra gewicht. Bij een directe match van 0,72 gebruiken beide het standaardensemble.

Deze voorbeelden verklaren de regel. Het zijn geen gemeten succesgevallen. Een zwakke bibliotheekmatch kan ook het gevolg zijn van weinig pieken, een andere ionvorm of een ontbrekende referentie. Daarom moet de foutanalyse de routefrequentie en de resultaten per relevante proefgroep laten zien.

## De eerste meting houdt de kandidatenlijst vast

De ontwikkeldiagnostiek gebruikt de bestaande T2u- en H1-panelen. Beide nieuwe versies worden vergeleken met V17 en de standaard V18-combinatie; V20 wordt bovendien rechtstreeks vergeleken met V19. Waar verstoringspanelen bestaan worden die afzonderlijk gerapporteerd. Ontbrekende verstoringsgegevens blijven ontbrekend.

De H1-panelen bevatten nog de oudere kandidaatvoorselectie. De productieversies gebruiken H1b. De ontwikkelvergelijking op H1 meet daarom uitsluitend de rangschikking op die vaste kandidatenpool. Zij is geen volledige toets van de nieuwe productiecode. Ook details zoals gelijke scores en de daaropvolgende sorteervolgorde moeten identiek zijn voordat bytepariteit kan worden geclaimd.

Een verbetering tegenover een ouder productiemodel is onvoldoende als dezelfde variant tegenover V17 achteruitgaat. Beide vergelijkingen blijven zichtbaar. De gebruikte gewichten 0,25, 0,20 en 0,55 vormen een scenario voor het combineren van eigen proefgroepen en zijn geen bekendgemaakte samenstelling van de verborgen test.

## Voorwaarden voor een volgende inzending

Voor een effectclaim wordt de complete methode vóór de bevestiging vastgezet. Dat omvat experts, kandidaatselectie, drempels, prior, bronbestanden, sorteervolgorde en rekentijdbudget. Alle upstream trainingsuitsluitingen moeten overeenkomen met de bevestigingsidentiteiten. Een natuurproductcohort met 200 identiteiten draagt alleen conclusies over de daarin aanwezige groepen.

De eerder afgesproken vrijgavegrens is minimaal 0,020 gewogen MRR-winst tegenover een vooraf bevroren referentie, een positieve eenzijdige ondergrens met correctie voor de twee kandidaten en geen klasse- of stressverlies groter dan 0,005. Groepen die ontbreken of te klein zijn krijgen geen impliciete voldoende. V20 krijgt daarnaast zijn eigen vergelijking met V19.

Totale rekentijd wordt over de volledige route gemeten. De eerdere voorbeeldruns gebruikten 24 volledige queries en 376 terugvalqueries. De nieuwe notebooks laten alle queries aan de volledige route beginnen. Het tijdsbudget kan alsnog terugval veroorzaken; daarom tellen de aantallen daadwerkelijk volledig verwerkte en teruggevallen queries mee in de beoordeling. Een geldige uitvoer met 400 rijen bewijst op zichzelf geen geslaagde volledige looptijd.

## Huidige bewijsstatus

De twee versies zijn uitgewerkte uitvoerbare kandidaten. De eerste gepaarde ontwikkeldiagnostiek is inmiddels beschikbaar en laat geen robuuste winst volgens de afgesproken grens zien; hoofdstuk 109 rapporteert de verschillen. Onafhankelijke bevestiging ontbreekt. *(Correctie 24-11: in het V19-standaardensemble en in de V17-referentie droegen de kenmerken rk en fusion nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De conclusies blijven staan. Het gaat wel om hergebruikte DEV-panelen zonder onafhankelijke bevestiging; zie ook hoofdstuk 109. Bron: bus #282.)* Een score boven 0,400 is geen afleiding uit de som van losse ontwikkelwinsten. Een verworpen kandidaat blijft een bruikbare uitkomst wanneer duidelijk is welke afruil zij zichtbaar maakt.
