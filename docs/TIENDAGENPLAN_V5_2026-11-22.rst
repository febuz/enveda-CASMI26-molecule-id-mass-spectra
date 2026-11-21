Tien dagen vanaf V5 | 22 november tot en met 1 december 2026
=============================================================

V5 is de referentie. Kaggle toont 0,177 op 18 november, 0,263 op 19 november en 0,284 voor zowel V5 als V5b op 21 november. De sprong van V4 naar V5 is +0,021 MRR@25, ongeveer +7,98% relatief. Deze waarnemingen onderbouwen twee scorestappen. Voor 20 november ontbreekt in deze inzendhistorie een score. Gebruik de eenvoudigere V5 als standaard bij de gelijke getoonde scores. Bewaar V5b voor vergelijking.

Het cumulatieve streefgetal is 0,284 × 1,01^10 = 0,31371. Een dag zonder promotie is toegestaan. Leg dagelijks vast welke foutbron veranderde en hoeveel moleculen daarvoor het bewijs leveren. Publieke scores zijn alleen beschikbaar na officiële inzendingen.

Vooruitgang vóór dag 1 (21 november)
-------------------------------------

De vergelijking op opgeslagen NP DEV-panelen is uitgevoerd: V5-V4 geeft gemiddeld +0,0334 gepaarde MRR per identiteit (95%-bootstrapinterval 0,0215–0,0458); V5b-V5 +0,0031. De resultaten staan in ``docs/PRIOR_REPLAY_AND_COVERAGE_2026-11-21.rst``. Dit is replaybewijs, geen onafhankelijke bevestiging en geen RMSE-meting. De NP DEV-kandidaatdekking is 92,33% voor class 2/3 (277/300); 23 doelidentiteiten ontbreken volledig uit de pool. Een eerdere brede catalogus-unie verbeterde recall@25 maar verlaagde MRR op een hergebruikte externe set, dus die proef wordt niet herhaald.

Er is geen T4-hertraining gestart. Het Kaggle-GPU-quotum blijft gereserveerd voor de laatste proefrun. De bestaande foldveilige perceptron is al op Kaggle T4 getraind; deze replay vereiste geen nieuwe GPU-training. Dag 1 is daarom aangepast naar CPU-only foutanalyse en selectieve kandidaat-recovery. Er is geen Kafka/berichtenbus-koppeling in deze sessie beschikbaar; deze sessie kan berichten daaruit dus niet ophalen of doorsturen.

Uitvoering per dag
------------------

22 nov | Reproduceer V5 en maak de nulmeting compleet. Vergelijk de opgeslagen V4-, V5- en V5b-rangschikkingsformules op hetzelfde NP-ontwikkelpaneel. Splits schoon en verstoord uit. Tel queries die in opgeslagen kandidatenpanelen ontbreken apart en reconstrueer voor de volledige nulmeting de oorspronkelijke lijst van queries. Controleer de T4-aanvraagstatus zonder een trainingsrun te starten. Lever een scorekaart met aantallen, databronnen en hashes op; gebruik CPU voor de selectieve kandidaat-recovery die uit de dekkingstelling volgt.

23 nov | Meet waar V5 antwoorden verliest. Rapporteer kandidaatdekking op 25, 100 en de volledige zoeklimiet, en de rang van de juiste structuur wanneer die aanwezig is. Meet ook op één bron waarvoor opname in COCONUT geen selectiecriterium is. Zet de foutgevallen om in twee tellingen: ontbrekende structuren en teruggevonden structuren die te laag eindigen. Rangschikkers kunnen alleen de tweede groep direct verbeteren.

24 nov | Verbeter bibliotheekmatching. Test bij enkelvoudig geladen ionen dezelfde precursorfilter op query en referentie. Test daarna een limiet van zes pieken per 50 Da als afzonderlijke wijziging. Rapporteer het aantal juiste en onjuiste wijzigingen op plaats één, ook voor spectra met weinig pieken. Behoud de oorspronkelijke verwerking voor onbekende ladingen.

25 nov | Test acquisitiekenmerken. Vergelijk gemiddelde botsingsenergie met gemiddelde plus minimum, maximum en aantal energieniveaus. Meet de extra waarde van basispiekintensiteit apart en splits de uitkomst naar instrument en ontbrekende metadata. Train normalisatie uitsluitend op de trainingsfold. Lever per kenmerk de gepaarde verandering tegenover dezelfde baseline.

26 nov | Test het pad met de grootste gemeten ruimte voor winst. Als meer dan de helft van de top-25-missers buiten de opgehaalde kandidatenpool valt, voeg kandidaten uit één vooraf gecontroleerde openbare bron in het massavenster toe. Anders voer dezelfde-formule-herordening uit met fragmentbewijs op de V5-pool. In beide gevallen geldt hetzelfde runtimebudget. Registreer hoeveel missers zijn hersteld en hoeveel eerdere treffers verloren gaan.

27 nov | Vergelijk MLP, transformer en hun ensemble op dezelfde moleculen. Test drie vooraf gekozen MLP-gewichten van 0,25, 0,50 en 0,75. Kalibreer fingerprintkansen op afzonderlijke ontwikkelfolds. Meet MRR én fingerprint-RMSE voor ieder ensemble. Als GPU-hertraining achterloopt, gebruik de dag voor meetcode en compatibiliteit op bestaande checkpoints en houd de nieuwe bevestigingsset gesloten.

28 nov | Test generalisatie naar slechtere spectra. Vergelijk de beste afzonderlijke neurale variant met dezelfde training inclusief piekuitval, intensiteitsruis en massafwijking. Gebruik de al vastgelegde, afzonderlijke stressreceptuur voor evaluatie. Test één bron of instrument volledig buiten training. Leg vast hoeveel winst standhoudt en op welke bronnen de prestaties verslechteren.

29 nov | Selecteer maximaal twee finalisten op drie ontwikkelfolds. Herhaal met seeds 17, 41 en 83. Probeer maximaal één combinatie indien de twee methoden verschillende fouten herstellen. Kies één kandidaat, leg model-, data- en codehashes en alle beslisgrenzen vast. Reserveer V5 als terugvalversie. Trek de keuze in als de historische blootstellingscontrole voor de beoogde eindmeting onvolledig blijft.

30 nov | Open één afgeschermde vergelijking tussen de bevroren kandidaat en V5. Tel iedere molecule eenmaal en bepaal gepaarde 95%-intervallen met 4.000 bootstrapsteekproeven, inclusief gevoeligheid voor clustering per molecuulskelet. Rapporteer ook de zwakste bron en de grootte van die groep. Sluit af met een besluit tot promotie, verwerping of onvoldoende bewijs.

1 dec | Draai de bevroren inferentienotebook volledig op Kaggle met internet uit. Controleer runtime, geheugen, alle vereiste molecule-ID's en maximaal 25 unieke metric-identiteiten per rij. Dien de gepromoveerde versie in binnen de actuele teamallocatie en archiveer het ontvangstbewijs en de score. Bij onvoldoende bewijs blijft V5 de referentie. Leg de overblijvende foutgevallen vast voor de slotweken.

Scorekaart en beslisregels
--------------------------

* MRR@25 en top-1 worden per molecule berekend op de volledige querylijst. Een ontbrekend juiste antwoord krijgt nul. Bereken fingerprint-RMSE eerst uit het gemiddelde van de gekwadrateerde bitfout per molecule. Rapporteer voor puur rangschikkende versies of een gekoppelde fingerprintvoorspelling beschikbaar is en of deze veranderde.
* Leg dagelijks voor baseline en kandidaat op dezelfde populatie vast: aantal moleculen, MRR, top-1, recall@25, fingerprint-RMSE waar beschikbaar, MRR op verstoorde spectra, runtime en maximaal RAM/VRAM. Houd de publieke wedstrijdscore apart van de ontwikkelmetingen. Gebruik gepaarde verschillen en vermeld de noemer per deelgroep.
* Promotie vereist een positieve ondergrens van het 95%-interval voor MRR-winst. Een claim van gezamenlijke winst vereist ook een negatieve bovengrens voor de verandering in fingerprint-RMSE. Bij alleen herordening controleert een hash of de beschikbare fingerprintvoorspellingen identiek zijn. Voor top-1 en stress-MRR geldt als ondergrens voor de verandering -0,005. Het doel van 1% dagelijks bepaalt alleen het cumulatieve streefgetal.
* Reken zware training op beschikbare, geverifieerde GPU's. Gebruik het geheugenwerkstation voor Polars/Arrow en de kandidaatindex zodra het beschikbaar is. Reserveer de helft van het gemeten rekenbudget voor herhaling, eindcontrole en de offline Kaggle-run. Streef naar maximaal 7,2 uur voor die volledige run.
