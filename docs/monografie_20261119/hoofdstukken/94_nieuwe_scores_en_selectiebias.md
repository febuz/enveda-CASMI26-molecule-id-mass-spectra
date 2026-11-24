# Nieuwe inzendingsscores en de grenzen van modelselectie

## Officiële resultaten op 23 november

De Kaggle-API bevestigde op 23 november 2026 de volgende publieke MRR@25-scores. De getallen zijn afkomstig van voltooide officiële inzendingen. Ontwikkelmetingen en isomeerbenchmarks hebben een andere populatie en noemer.

| Versie | Methode | Publieke MRR@25 | Referentie |
|---|---|---|---|
| V9 | R+fp met eigen prior | 0,313 | 58699932 |
| V10 | Eenstapsuitbreiding met ouderprior | 0,334 | 58714147 |
| V11 | Uitbreiding alleen onder bibliotheekdrempel | 0,328 | 58726472 |
| V12 | V10 met eigen PubChem-kanaal | 0,341 | 58734466 |
| V13 | Uitbreiding met nulprior voor nieuwe kandidaten | 0,335 | 58745805 |

V12 voegt 0,007 toe tegenover V10 en is de hoogste geverifieerde publieke score. De vooraf vastgelegde X7-adoptiedrempel was V10 plus 0,020. V12 haalt die drempel niet. Zij mag als hoogste publieke meting worden geregistreerd, maar voldoet daarmee nog niet aan de eigen promotievoorwaarde. V13 ligt 0,001 boven V10. Zo'n klein verschil op één openbaar beoordelingsdeel draagt geen sterke claim over algemene superioriteit van de nulprior.

V11 verliest 0,006 tegenover V10. Deze vergelijking suggereert dat de harde bibliotheekpoort bruikbare kandidaten kan uitsluiten. De vergelijking vraagt een gepaarde validatie op nieuwe identiteiten om de aard en onzekerheid van dit effect te bepalen. Het dagdoel van een score boven 0,400 vraagt bij een afgeronde openbare score minimaal 0,401, dus 0,060 boven V12.

## Wat de vooraf vastgelegde voorspellingen leren

De vensters voor V10 en V11 waren respectievelijk 0,349–0,389 en 0,351–0,391. Beide resultaten vielen lager uit. V12 viel binnen het brede venster 0,30–0,45 en V13 binnen 0,30–0,39. Een breed venster omvat veel mogelijke uitkomsten en geeft weinig precisie. De overschatting voor T9 onderstreept dat regeneratie en ranking op publieke ontwikkelstoffen beperkt overdraagbaar zijn naar de verborgen competitiepopulatie.

In eenvoudige woorden kon de methode op ons oefenmateriaal vaker vanuit bekende stoffen bij de juiste nieuwe stof uitkomen dan de publieke score deed verwachten. Het verschil kan door chemische samenstelling, kandidaatdekking, verdunning of rangschikking komen. De openbare score alleen maakt die oorzaken niet afzonderlijk zichtbaar.

## Nieuwe ablaties uit de concurrentieanalyse

De vaste X2-, X4- en X5-proeven zijn op Kaggle-CPU uitgevoerd met eigen prior en zonder pandas. Zij gebruiken 300 eerder onderzochte NP DEV-identiteiten en zijn verkennend. X2, unieke toewijzing, gaf gemiddeld +0,001667 MRR over twintig pseudo-testtrekkingen. X5, gekruist gekozen rang-1-bescherming, gaf +0,002278 in de minst gunstige schone ontwikkelproxy en nul verschil onder verstoring. Beide bleven onder de vooraf gebruikte doorgangsdrempel van 0,011.

X4, gelijk gewogen kanaalfusie, verlaagde de minst gunstige schone proxy met 0,06408. Het verlies in klasse 2 was 0,11679 met gepaard bootstrapinterval van −0,14685 tot −0,08691. Een combinatie van alleen zwak gecorreleerde kanalen verloor eveneens. Dit resultaat laat zien dat geringe scorecorrelatie geen voldoende selectiecriterium voor een ensemble is. Een zwak kanaal kan onafhankelijk lijken en toch de rangorde verslechteren.

## Audit van hindsight en adaptieve keuzes

De audit gebruikt inzendingsbewijzen, broncode, voorafbeschrijvingen en de berichtenbus. De referenties en hashes van de V10–V13-receipts staan in `reports/hindsight_audit_20261123/evidence.json`. Een actuele hash controleert de huidige inhoud. Hij bewijst op zichzelf niet dat die inhoud vóór een resultaat onveranderlijk was vastgelegd. Onafhankelijke tijdstempels, eerdere commits en remote notebookversies versterken de chronologie waar die beschikbaar zijn.

Er zijn concrete maatregelen tegen vertekening. T9 beschreef E0 en E1 vóór de gerapporteerde paneluitkomsten. De aangehouden bronnen en vastgezette gewichten zijn traceerbaar in code en receipts. Negatieve resultaten, waaronder X8, de tweestapsproef en X4, zijn behouden. De aangeleverde voorbeeldtest wordt gebruikt voor uitvoering. Er is in deze audit echter geen uitputtende controle van alle historische scripts, bestanden en trainingsruns uitgevoerd.

Er zijn ook expliciete adaptieve keuzes. De keuze van het laatste slot voor E0 volgde nadat V10 en V11 waren gescoord, hoewel de E0-formule en DEV-resultaten eerder bestonden. De slot-4-regel voor het al dan niet behouden van de prior gebruikte bovendien expliciet het eerdere leaderboardverschil V9 versus V7. Herhaald gebruik van NP DEV kan selectieoptimisme veroorzaken. De resultaten ondersteunen daarom een gedeeltelijk prospectief onderzoeksproces met gedocumenteerde aanpassingen. Een volledige afwezigheid van hindsight of overfitting is hiermee niet bewezen.

Een eenvoudig voorbeeld helpt deze grens begrijpen. Als drie recepten vooraf bestaan en na één proef wordt besloten welk recept als volgende wordt getest, blijft de formule vooraf bestaand. De keuzevolgorde gebruikt wel de uitkomst van de vorige proef. Beide feiten moeten worden gerapporteerd om de onafhankelijke bewijskracht goed te beoordelen.

## NAS en onafhankelijke bevestiging

De Colab-NAS heeft productiecheckpoints gepubliceerd voor MLP, transformer en CNN. De uitsluitlijst is leeg. Daardoor kan het checkpoint ontwikkelidentiteiten hebben gezien die later in een NP-evaluatie worden gebruikt. De afzonderlijk gerapporteerde NAS-rapporthelft was daarnaast betrokken bij de keuze van het beste trainingscheckpoint. Zij vormt dus geen onaangeroerde bevestigingsset.

De NAS-compatibiliteitsproef op Kaggle controleert laden van de architecturen en verwerking door de scorer. Een integratiefout is hersteld zodat het MLP/transformer-ensemble beschikbaar blijft wanneer een CNN aanwezig is. Die foutcorrectie is met tien kleine modelaanwezigheidsgevallen gecontroleerd. De functionele proef gebruikt één volledige query en een expliciete fallback voor de overige queries. De uitvoer levert geen nieuwe onafhankelijke scoreclaim op.

De volgende valide effectmeting vraagt expliciete uitsluiting van alle ontwikkel- en bevestigingsidentiteiten tijdens training, inclusief de relevante aliascontrole. Modelkeuze, drempels en kandidaatsets worden vóór bevestiging vastgezet. Beide armen worden op dezelfde identiteiten beoordeeld met MRR, top-1, recall@25, verstoringsgedrag en toepasselijke fingerprint-RMSE. Een bevestigingspaneel dat al voor keuzes is geopend kan die onafhankelijke rol later niet opnieuw krijgen.
