# De precursor als meting: massa, adduct en bronintegriteit

## Het massavenster is een gevolg van een meetmodel

Exacte massa is een krachtige beperking omdat atomen verschillende monoisotopische massa's hebben. Die kracht geldt alleen als de geselecteerde precursor, zijn lading en zijn adduct juist zijn geannoteerd. Voor een ion met lading *z* schrijven we, met de tekenconventie van de gekozen adductdefinitie, de gemeten verhouding bij benadering als

  m/z = (M + Δ_a − z·m_e)/|z| + ε,

waar *M* de neutrale monoisotopische massa is, *Δ_a* de massa van de toegevoegde of verwijderde deeltjes, *m_e* de elektronenmassa en *ε* de meetafwijking. In praktische software worden de protonmassa en de massa van een waterstofatoom niet verwisseld; het verschil is klein ten opzichte van één dalton, maar relevant bij ppm-vensters. Een protonatie in positieve modus, een deprotonatie in negatieve modus, een natriumadduct en een tweevoudig geladen ion vragen verschillende inversies. Een fout van één adduct kan groter zijn dan duizenden ppm.

Een vaste grens van 30 ppm met een bodem van 3 mDa is een operationele ontwerpkeuze. Bij neutrale massa *M* is de toegelaten absolute afwijking `max(3 mDa, 30·10⁻⁶·M)`. De grens is geen natuurwet en zegt niets over de juistheid van de annotatie. Zij omvat in principe massameetfout en een kleine rekenfout; zij omvat niet vanzelf een in-source-fragment, zout, ander adduct of verkeerd geselecteerd isotopoloog. Het vergroten van het venster kan de recall verhogen, maar het aantal isobare en naburige kandidaatstructuren groeit mee. Het is een beslisprobleem met een expliciete kostenfunctie.

## Een concrete negatieve dekkingsproef

Onze Kaggle-CPU-audit op 300 natuurlijke-product-identiteiten vond 23 doelen die de huidige kandidatenlijst mist. In een externe PubChem-tier van circa 105,9 miljoen structuren plus supplementen werden die 23 niet binnen het bestaande massavenster teruggevonden, ook niet toen zowel de ruwe bron-InChIKey14 als de wedstrijdsleutel post-hoc voor de telling werden gebruikt. De directe sleuteltest dekte wel 261 van alle 300 binnen 30 ppm. Dit zijn DEV-cijfers, geen verborgen-testscore. Bovendien is een directe sleutelmatch niet gelijk aan volledige metrische tautomeerequivalentie; de test is dus een beperkte dekkingsaudit, geen volledig bewijs over alle mogelijke PubChem-tautomeren.

De vervolgaudit onderzocht alle beschikbare bron-SMILES en molecuulformules voor die 23 identiteiten. Voor geen van de 23 kwam de exacte massa van een bronstructuur of bronformule in het huidige venster. De mediane minimale afwijking bedroeg 533,006 ppm; geen van de 23 had meer dan één bronstructuurvariant. De dichtstbijzijnde bronadducten waren 13 keer `[M+H]+` en 10 keer `[M-H]-`, verdeeld over RIKEN, GNPS, MassBank en MoNA. Dat maakt een eenvoudige verklaring als ‘de catalogus is te klein’ onwaarschijnlijk voor deze 23. Het maakt een specifieke verklaring als ‘alle adducten zijn verkeerd’ evenmin bewezen. [Interne audit en code](../../MASS_GAP_DIAGNOSIS_2026-11-21.rst).

Deze negatieve proef is methodologisch waardevol. Een massavenster is een harde poort. Als de ware structuur met elke bronmassa buiten die poort ligt, is de conditionele top-25-recall van de ranker voor dat geval exact nul, ongeacht het aantal modelparameters. Een grotere PubChem-laag binnen dezelfde poort vergroot dan vooral het aantal negatieve kandidaten. In de audit zaten mediaan ongeveer 10.637 kandidaten per query binnen het 30-ppm-venster; dat is een zware belasting voor een scorefunctie die geen nieuw doel ontvangt.

## Welke verklaringen blijven open?

Het eerste onderscheid is tussen een fout in de *querymassa* en een fout in de *bronmassa*. De querymassa is uit eerder bevroren kandidaatmassa- en ppm-kolommen gereconstrueerd, zonder het antwoord te gebruiken. De maximale reconstructieresiduen waren klein. Dat toont dat de audit consistent is met de bestaande generator, maar garandeert niet dat die generator de oorspronkelijke precursor goed heeft geïnterpreteerd. De bronmassa is uit bron-SMILES of bronformule berekend. Een onjuiste bronstructuur of formule kan daar een fout opleveren. Beide kanten moeten daarom aan de oorspronkelijke spectra en metadata worden getoetst.

Tweede onderscheid: *precursorfout* en *adductfout* kunnen op elkaar lijken wanneer men alleen een neutrale massa terugrekent. Een verkeerde precursor m/z binnen het oorspronkelijke record kan zijn ontstaan door typefout, verkeerd piekselectie, isotopoloog, co-isolatie of bronconversie. Een correct gemeten precursor met verkeerd adductlabel levert eveneens een verschoven neutrale massa. De verschuiving heeft dan vaak een karakteristieke waarde, maar toevallige nabijheid van een adductverschil is onvoldoende bewijs. De relevante toets is of het alternatieve ion ook chemisch en instrumenteel plausibel is, en of zijn fragmenten massaal onder de alternatieve precursor passen.

Derde onderscheid: *in-source-fragmentatie* kan ertoe leiden dat het geselecteerde ion een afgebroken vorm van de oorspronkelijke molecule is. Het MS/MS-spectrum is dan fysisch coherent, maar een structuurcatalogus op de massa van de oorspronkelijke molecule mist de toewijzing. In-source-fragmentatie en meerdere adducten zijn gedocumenteerde uitdagingen bij ESI-data; één verbinding kan veel ionvormen geven. [Schmid e.a., ion identity molecular networking, *Nature Communications* 2021](https://www.nature.com/articles/s41467-021-23953-9); [multi-layered annotation, *Analytical Chemistry* 2022](https://pubmed.ncbi.nlm.nih.gov/35058016/). In een wedstrijd zonder chromatografische koppeling kan men niet alle bronidentiteiten reconstrueren, maar kan men wel incompatibiliteiten markeren.

Vierde onderscheid: *lading en isotopen*. De meeste kleine-molecuulprecursors zijn enkelvoudig geladen, maar een parser die die aanname stilzwijgend oplegt, kan zeldzame gevallen verkeerd neutraliseren. Een M+1-isotopoloog kan ongeveer 1,00335 Da hoger liggen dan de monoisotopische precursor. Een algoritme moet eerst nagaan of de benodigde isotopeninformatie aanwezig is. Het achteraf verschuiven van massa's totdat het DEV-label in het venster valt, zou overfit zijn en geen chemische verklaring geven.

## Een label-blinde latent-adductgenerator

Een verdedigbare volgende generator vormt voor iedere query een kleine, vooraf vastgelegde verzameling hypotheses `H = {(a, z, k)}`, met adduct *a*, lading *z* en isotopenindex *k*. Voor iedere hypothese berekent hij een neutrale massa en een likelihood uit de oorspronkelijke metadata en het spectrum. De totale score van kandidaat *G* is dan, in logruimte,

  log S(G) = log Σ_h p(h | metadata, X) · p(m/z | G, h) · p(X_MS2 | G, h).

De som is essentieel. Een harde keuze voor één adduct kan de juiste kandidaat uitsluiten; onbeperkt alle adducten toevoegen creëert echter een enorme kandidatenruimte. Een geprioriteerde kleine hypothesenset respecteert beide feiten. De prior `p(h | metadata, X)` mag worden geleerd op trainingsdata met identiteit- en bronbewuste splitsing, maar mag geen waarheid uit DEV of verborgen test lezen. Een tweede venster gaat alleen open wanneer een meetbare spanning in het standaardmodel bestaat: bijvoorbeeld zwakke precursorondersteuning, plausibele alternatieve adductmassa én consistente fragmentverliezen. Alleen `precursor_error_ppm` als drempel nemen kan onveilig zijn als dat veld zelf fout of bibliotheekafhankelijk is.

Vooraf moet worden vastgelegd hoe de hypothesenset wordt beoordeeld. Met *R₀* voor recall van de oude generator en *R₁* voor de nieuwe is `ΔR = R₁ − R₀` de brute doelwinst. Maar die is pas nuttig als de ranker de extra doelen op een zichtbare positie krijgt. Daarom meten we ook `ΔMRR@25`, top-1-accuraatheid, mediane kandidaatgroei, piekgeheugen en uitvoeringstijd. Een extra doel op positie 10 draagt 0,1 bij voor dat geval; 10.000 extra afleiders kunnen vele andere gevallen verslechteren. Netto voordeel moet op een onafhankelijk paneel blijken.

## Onzekerheid in de massafout

Een uniforme ppm-band veronderstelt impliciet homoscedastische, min of meer symmetrische fout. Instrumentfout kan echter afhangen van m/z, signaalintensiteit, kalibratie, matrix, bronbibliotheek en gebruikte acquisitie. Een robuust likelihoodmodel kan een smalle kern en een kleine zware staart hebben:

  p(ε) = (1 − π)·Normal(0, σ²) + π·Student-t(0, s, ν).

Hier staat *π* voor een latente anomaliekans; het model geeft grote fouten een kleine maar niet nul kans. Dit is geen vrijbrief om het venster op te rekken. Een zware staart zonder spectraalevidentie kan tot massa-ongebonden kandidaten leiden. De parameters worden op trainingsfouten geschat met bron- en instrumentsplitsing; daarna vastgezet. Kalibratie wordt vergeleken via negatief log-likelihood en empirische dekking van nominale intervallen op een nieuw paneel. De interpretatie is diagnostisch: voorspelde foutverdelingen, geen achteraf gemaakte excuuscurve.

## Registratie van de toets

De volgende proef krijgt drie vergrendelingen. Eerst wordt de hypotheselijst vastgezet en op codehash bevroren. Daarna volgt een kleine, label-blinde DEV-vergelijking van massadefinitie en kandidaatgroei. Pas na keuze van één generator wordt hij met een ongewijzigde ranker op nieuwe NP-DEV-identiteiten gemeten. De gereserveerde 200 CONFIRM-identiteiten blijven gesloten tot de code, hyperparameters en verwachte richting vaststaan. Daarna wordt slechts één confirmatierun gedaan. Een officiële leaderboardinzending is een aparte beslissing, met een eigen provenancecontrole.

De externe PubChem-tier uit de audit is geen productiecomponent. Volgens de herkomstbeslissing van 21 november moet een eventuele PubChem-kandidaatlaag zelfstandig uit de oorspronkelijke NCBI-bron worden gebouwd, met aantoonbare bron, parser en representatie. De massadiagnose suggereert bovendien dat een nieuwe laag pas zin heeft na een correct meetmodel. De wetenschappelijke les is dat de fysische invoerdefinitie vóór de machine-learningrangschikking hoort te worden gevalideerd.
