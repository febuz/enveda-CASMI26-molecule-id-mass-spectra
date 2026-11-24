# Theorie en notebookonderdelen verbinden in de kennisgraaf

## Van overeenkomst naar toetsbare relatie

De herlezing van hoofdstukken 88 en 89 levert zeven brongebonden verbanden op. De supplementaire Chemfield-graaf bewaart iedere uitspraak als een afzonderlijke claim, met subject, object, relatie, notebookverwijzing en bewijsstatus. Een relatie tussen twee begrippen vormt een onderzoeksvraag. Zij wordt pas een eigen empirisch resultaat na een beschreven proef op een passende evaluatiepopulatie.

| Theorie | Notebookonderdeel | Toetsbare gevolgtrekking |
|---|---|---|
| Negatieve sampling in contrastief leren | Score-head v3, notebook 137687375 | Bronspecifieke negatieven kunnen herkomstherkenning leren. Toets met lege spectra en bron-disjuncte kandidaten. |
| Nulmodellen voor toevallige matches | FR train, notebook 144485465 | Verschuivingscontroles kunnen dichtheidsbias schatten, mits de nulverdeling wordt gecontroleerd. |
| Informatiewaarde van zeldzame verklaringen | Progress report, notebook 136438979 | Veel voorkomende fragmentverklaringen dragen minder onderscheid. Toets de toegevoegde bijdrage van IDF. |
| MRR en begrensde ranginterventie | I2 RRF isomer, notebook 142253554 | Formuleblokken op hun oorspronkelijke posities houden begrenst welke kandidaten kunnen verschuiven. |
| Selectieve classificatie | Spectral Parallax, notebook 140382204 | Een poort verhandelt vervangingsfrequentie tegen foutkans. Validatie bepaalt de bruikbare drempel. |
| Kandidaatverdunning | Stage2 Class3 Sim, notebook 135804874 | Spectrale buren en massaverschillen kunnen generatie beperken tot relevantere kandidaten. |
| Generatieve fragmentatiemodellen | GS EGNN analysis, notebook 143220803 | Fragmentwaarschijnlijkheden kunnen positie-isomeren onderscheiden, mits met nieuwe structuren getoetst. |

De supplementaire graaf bevat 21 ondertekende records, 14 subject/object-kanten en zeven LightRAG-documenten met bronlinks. Ondertekening controleert integriteit en auteurschap van het record. Zij verleent een hypothese geen extra experimentele zekerheid. De private LightRAG-corpusmap bevat daarnaast de eigen X4- en staartproeven met bestandshashes en de waarschuwing dat NP DEV is hergebruikt. Synchronisatie van corpusbestanden bewijst nog geen verwerking door een actieve LightRAG-engine.

## Een nieuwe negatieve proef verduidelijkt de theorie

De gerelateerde staartproef is voltooid op Kaggle-CPU. De basis behoudt zijn eerste kandidaat en de volledige top-25-verzameling. Twee vaste varianten sorteren plaatsen 2–25 op fingerprint- of fragmentbewijs. De minst gunstige schone ontwikkelproxy daalt respectievelijk met 0,02486 en 0,02188. Onder verstoring bedragen de verschillen −0,03028 en −0,02432. Beide varianten falen hun doorgangspoort. De resultaten zijn opgeslagen onder `reports/tail_reorder_20261123`.

Deze proef behoudt de hele staart als één groep. De notebookmethode behoudt bovendien de posities van iedere formulegroep. De proef is dus een bredere interventie dan de formuleblokkenmethode. Het negatieve resultaat weerlegt geen exacte reproductie daarvan, maar toont wel dat behoud van de eerste keuze op zichzelf geen garantie voor MRR-winst geeft.

In eenvoudige woorden kan het eerste antwoord gelijk blijven terwijl het juiste tweede antwoord naar plaats twintig zakt. Top-1 verandert dan niet, maar MRR daalt. Het behouden van kandidaten voorkomt dekkingverlies; het voorkomt geen verlies door hun onderlinge volgorde.

## Drie gecorrigeerde theoretische uitspraken

De eerste correctie betreft LambdaRank. Onze actuele LightGBM-configuratie gebruikt een NDCG-gerichte surrogate en wordt met MRR beoordeeld. De algemene afleiding voor MRR-gevoelige paargewichten bewijst geen implementatie van die specifieke training in onze pipeline.

De tweede correctie betreft verschoven massapieken. Een niet-gehele verschuiving is geen universele garantie dat een nieuwe piek onmogelijk bij een fysisch fragment past. Het is een empirische nulconstructie waarvan de toevallige matches en gevoeligheid moeten worden gemeten.

De derde correctie betreft negatieve sampling. Kandidaten bij training laten lijken op de inferentiepool kan de mismatch verminderen. De verhouding van de positieve trainingsprior en negatieve samplingprior wordt daarmee niet automatisch constant. Bronspecifieke effecten vragen aanvullende controles.

## Volgende proeven en bronstatus

De eerstvolgende formuleblokkenproef moet kandidaatposities per formule exact behouden, inclusief deterministische tie-breaking. Daarna kan IDF of een gekalibreerd lokvogelkenmerk als afzonderlijke extra feature worden getoetst. Keuzes worden op ontwikkeldata gemaakt en vervolgens vastgezet vóór een onafhankelijke bevestiging. De graaf maakt de relatie tussen hypothese, bron en proef terugvindbaar; de meetresultaten blijven doorslaggevend voor promotie.
