# Neurale netwerken die deelstructuren uit spectra lezen

## Waarom een vingerafdruknetwerk

De klassengesimuleerde toetsopzet uit hoofdstuk 42 liet zien waar de productieversie faalde: in de klasse van stoffen met een openbaar referentiespectrum. Dat probleem is grotendeels opgelost met een grotere bibliotheek en een regel die sterke treffers vertrouwt. In de andere twee klassen, waar de ware stof geen referentiespectrum heeft, blijft het probleem bestaan dat het model isomeren met dezelfde molecuulformule moet ordenen. Daar levert een bibliotheek alleen analoge informatie: welke bekende stoffen lijken spectraal op de query, en hoeveel lijken hun structuren op elk van de kandidaten.

Een vingerafdruknetwerk voegt een directe en onafhankelijke bron van informatie toe. Het leert uit het spectrum welke deelstructuren in de onbekende stof aanwezig zijn, en vergelijkt die voorspelling met elke kandidaat. Waar de analoge zoektocht afhangt van het bestaan van spectraal gelijkende bekende stoffen, werkt het vingerafdruknetwerk ook als zulke analogen ontbreken: het heeft de relatie tussen fragmentpatronen en deelstructuren uit honderdduizenden voorbeelden geleerd.

Een eerdere poging in dit project trainde zo'n netwerk op slechts 8.192 identiteiten met één spectrum per identiteit. Als zelfstandige rangschikker haalde het een MRR van ongeveer 0,09 voor de eigen transformer en ongeveer 0,18 voor een kop op bevroren DreaMS-representaties. Dat is zwak, maar de oorzaak lag voor de hand: de trainingsset bevatte nog geen drie procent van de beschikbare identiteiten. De competitie levert 2,54 miljoen trainingsspectra van ruim 275.000 identiteiten. Het nieuwe netwerk gebruikt die volledige set.

## De doelrepresentatie

Het netwerk voorspelt een Morgan-vingerafdruk met radius twee en 4.096 bits, zonder chiraliteit. Elk bit staat voor de aanwezigheid van een of meer lokale atoomomgevingen tot twee bindingen ver, gehasht naar een positie in de vector. Er zijn drie redenen voor deze keuze. De representatie is goed gedefinieerd en reproduceerbaar met de vastgelegde versie van RDKit. Zij is fijn genoeg om veel positie-isomeren te onderscheiden, omdat een substituent op een andere plaats andere lokale omgevingen oplevert. En zij is dezelfde die in de analoge zoektocht van de productieversie al wordt gebruikt, zodat de twee informatiebronnen in dezelfde taal spreken.

Chiraliteit wordt weggelaten omdat de wedstrijdmetriek stereochemie negeert. Een netwerk dat moeite doet om stereo-informatie te voorspellen, verspilt capaciteit aan een onderscheid dat niet wordt beoordeeld.

## De invoer: wat het netwerk van het spectrum ziet

Elk spectrum wordt teruggebracht tot maximaal 64 pieken. Pieken boven de precursormassa min 0,5 worden verwijderd, omdat het precursorgebied vooral isotopen en het intacte ion bevat en weinig over de structuur zegt. Van de overblijvende pieken worden de 64 meest intense bewaard, met een intensiteit genormaliseerd tot de wortel van de verhouding met de sterkste piek. De wortel dempt het verschil tussen dominante en zwakke pieken, zodat de zwakkere fragmenten, die vaak het meest diagnostisch zijn, niet worden overstemd.

Naast de pieken krijgt het netwerk een kleine metadatavector: de precursormassa, de ionisatiemodus, de botsingsenergie voor zover bekend, een vlag die aangeeft of die energie ontbreekt, en het adduct, gecodeerd als een van de twaalf meest voorkomende adducten of als overige.

## Twee architecturen op dezelfde invoer

Er zijn twee netwerken gebouwd, met dezelfde invoer en dezelfde doelrepresentatie, zodat hun verschil alleen aan de architectuur ligt.

**Het meerlaagse perceptron.** Het eerste netwerk zet de pieken om in een vaste vector. De fragmentmassa's worden in vakken van 1 dalton van 0 tot 1.500 geplaatst, en de neutrale verliezen, het verschil tussen precursormassa en fragmentmassa, in vakken van 1 dalton van 0 tot 500. Per vak wordt de hoogste intensiteit bewaard. Deze vector van 2.000 waarden wordt met de metadata samengevoegd en door twee volledig verbonden lagen van 2.048 eenheden gevoerd, elk met GELU-activatie, laagnormalisatie en twintig procent dropout, waarna een laatste laag de 4.096 bits voorspelt. Deze vorm komt overeen met de vingerafdruknetwerken die in de openbare wedstrijdnotebooks worden gebruikt. Hij is eenvoudig, snel en verrassend sterk. Zijn beperking is de vakbreedte van 1 dalton: twee fragmenten die minder dan een dalton verschillen vallen in hetzelfde vak, en de hoge massanauwkeurigheid van het instrument gaat daarmee verloren.

**De piekentransformer.** Het tweede netwerk behandelt de pieken als een ongeordende verzameling tokens, zonder positie-inbedding. Elke piek wordt beschreven door de sinus en cosinus van zijn m/z-waarde op zestien frequenties, logaritmisch verdeeld over het massabereik, en dezelfde zestien frequenties voor het neutrale verlies. Daarbij komen de intensiteit, de logaritme ervan, en de geschaalde m/z en het geschaalde verlies. Deze Fourier-codering geeft het netwerk toegang tot de exacte massa op meerdere schalen tegelijk: lage frequenties onderscheiden grote massaverschillen, hoge frequenties kleine. Een lineaire laag zet elke piek om in een vector van 256 dimensies. De metadata krijgen een eigen token, en een geleerd classificatietoken verzamelt de informatie. Vier transformerlagen met acht aandachtskoppen en een tussenlaag van 1.024 eenheden, met laagnormalisatie vóór elke sublaag, verwerken de reeks. De uitvoer van het classificatietoken gaat via een kleine kop naar de 4.096 bits.

Het theoretische voordeel van de transformer is tweeledig. Hij gebruikt de exacte massa in plaats van een vak. En hij kan relaties tussen pieken leren: een paar pieken waarvan het massaverschil overeenkomt met een karakteristiek neutraal verlies, ongeacht waar dat paar in het spectrum ligt. Het meerlaagse perceptron kan zulke relaties alleen indirect leren, via de vaste vakken van fragmenten en verliezen ten opzichte van de precursor. Of dit theoretische voordeel in de praktijk tot een betere rangschikking leidt, is een empirische vraag. Beide netwerken worden daarom getraind en op dezelfde maat vergeleken, en ook hun gemiddelde wordt getoetst.

## De scheiding tussen training en toetsing

De belangrijkste ontwerpkeuze betreft niet de architectuur, maar welke identiteiten het netwerk wel en niet ziet. Het netwerk levert een kenmerk voor de rangschikker uit hoofdstuk 42. Die rangschikker wordt getraind op het trainingsdeel van de klassengesimuleerde toetsopzet en getoetst op het ontwikkel- en bevestigingsdeel. Als het vingerafdruknetwerk een van die identiteiten in zijn training had gezien, zou het voor die identiteit een te goede vingerafdruk voorspellen. De rangschikker zou dan leren het kenmerk te sterk te vertrouwen, en de toetsing zou een te rooskleurig beeld geven.

Daarom zijn alle identiteiten die de toetsopzet in welke rol dan ook gebruikt, uit de training van het vingerafdruknetwerk verwijderd: de ontwikkel-, bevestigings- en trainingsidentiteiten van de tweede versie, de volledige S1-pool, en de 276 identiteiten waarop de bevroren productierangschikker is ontwikkeld. Het netwerk schrijft de lijst van uitgesloten identiteiten weg. Het scoringsprogramma dat de kenmerken voor de toetsopzet berekent, controleert hard dat elke identiteit waarvoor het een kenmerk berekent in die lijst staat, en stopt anders.

Een eerste opzet sloot alle identiteiten uit de enveda-bibliotheken uit. Een proefuitvoering liet zien dat dat 183.191 identiteiten zijn, twee derde van de trainingsdata. De enveda-180-bibliotheek bleek dus geen bibliotheek van 180 stoffen, maar een grote synthetische verzameling. Die uitsluiting zou het netwerk het grootste deel van zijn leermateriaal hebben ontnomen, terwijl alleen een paar duizend identiteiten werkelijk in de toetsopzet worden gebruikt. De uitsluiting is daarom beperkt tot precies die identiteiten.

Binnen de overblijvende identiteiten wordt drie procent, gekozen via een hash van de identiteit, apart gehouden als validatieset voor het netwerk zelf. Op die set worden het beste trainingstijdstip gekozen en de twee architecturen vergeleken. Deze validatieset staat los van de toetsopzet.

## De meetmaat voor het netwerk

De gebruikelijke maat voor een vingerafdruknetwerk is de gemiddelde Tanimoto-overeenkomst tussen voorspelde en werkelijke vingerafdruk, of de nauwkeurigheid per bit. Voor dit doel zijn die maten onvoldoende. Een netwerk kan de algemene vorm van een vingerafdruk goed voorspellen, en daarmee hoog scoren op Tanimoto, terwijl het juist de bits mist die twee isomeren onderscheiden.

De primaire maat is daarom een **isomeer-MRR**. Voor elk validatiespectrum worden alle identiteiten in de trainingsdata met dezelfde molecuulformule als kandidaten genomen. Die worden geordend op de waarschijnlijkheids-Tanimoto tussen de voorspelde bitkansen en hun werkelijke vingerafdruk, en de rang van de ware identiteit wordt bepaald. Dit bootst precies de moeilijkste deeltaak van de wedstrijd na: het onderscheiden van isomeren met dezelfde massa. Ter vergelijking wordt de verwachte MRR van een willekeurige ordening binnen dezelfde groepen gerapporteerd.

Daarnaast worden drie secundaire maten gerapporteerd. De **wortel van de gemiddelde gekwadrateerde fout** van de bitkansen, en het kwadraat daarvan, de Brier-score, vergeleken met een eenvoudige referentie die elk bit zijn frequentie in de training toekent. Zoals hoofdstuk 5 uiteenzet, is die referentie essentieel: bij een spaarzame vingerafdruk kan een netwerk dat weinig leert al een lage fout halen, en pas het verschil met de frequentiereferentie laat zien of het netwerk werkelijk iets over het spectrum heeft geleerd. Verder de Tanimoto-overeenkomst bij een drempel van 0,5. Dit is de plaats in het onderzoek waar de door de opdrachtgever gevraagde reductie van de kwadratische fout een betekenisvolle maat is: het gaat om een regressie van kansen per bit, niet om een rangschikking.

## Precisie: welke getallen, waar en waarom

Numerieke precisie heeft in dit project al eerder een rol gespeeld. Het voorgetrainde DreaMS-model gaf in 32-bit precisie reproduceerbare resultaten, faalde in 16-bit en was instabiel in bfloat16. Voor de nieuwe netwerken zijn de keuzes daarom expliciet vastgelegd.

De training gebruikt automatische gemengde precisie in 16 bit op de grafische processor, met een gradiëntschaler die voorkomt dat kleine gradiënten tot nul afronden. De hoofdgewichten en de optimalisatietoestand blijven in 32 bit. Deze combinatie is standaard voor de Tesla T4, die snelle 16-bit-rekeneenheden heeft maar geen ondersteuning voor bfloat16. Kritieke bewerkingen, zoals laagnormalisatie en de softmax in de aandacht, worden door het framework automatisch in 32 bit uitgevoerd. Het verlies wordt in 32 bit berekend.

De opgeslagen gewichten zijn 32-bit. Het scoringsprogramma voor de toetsopzet en de uiteindelijke inzending voeren de netwerken in 32 bit uit op de centrale processor. Na de training wordt op de validatieset een **precisiecontrole** uitgevoerd: dezelfde voorspellingen in 16 en in 32 bit, met de grootste absolute afwijking in de bitkansen en de isomeer-MRR in beide precisies. Alleen als die afwijking verwaarloosbaar is en de isomeer-MRR gelijk blijft, zou 16-bit inferentie overwogen kunnen worden. Omdat de inferentie in de wedstrijd met hooguit enkele duizenden spectra in ruim negen uur ruimte heeft, is daar geen reden voor. De 32-bit uitvoering is de veilige keuze.

## De integratie in de rangschikker

Het netwerk wordt niet als zelfstandige rangschikker gebruikt. Voor elke query in de toetsopzet worden de voorspelde bitkansen gemiddeld over de spectra van de query, en voor elke kandidaat wordt de waarschijnlijkheids-Tanimoto met zijn werkelijke vingerafdruk berekend. Dat getal, voor het perceptron, de transformer en hun gemiddelde, wordt als kenmerk aan de kandidaatpanelen toegevoegd.

De klassengemengde rangschikker uit hoofdstuk 42 wordt in twee varianten getraind: zonder en met deze kenmerken. Beide varianten krijgen precies dezelfde trainingspanelen, dezelfde hyperparameters en dezelfde drie willekeurige startwaarden. Het verschil tussen de twee varianten op de ontwikkeldata meet de bijdrage van het netwerk. De vooraf vastgelegde selectieregel kiest daarna één winnaar, die eenmalig op het bevestigingsdeel wordt gemeten.

Deze opbouw beantwoordt een vraag die een zelfstandige vingerafdrukrangschikking niet kan beantwoorden: voegt het netwerk informatie toe die de bibliotheek, de analoge zoektocht en de fragmentatiekenmerken nog niet bevatten? Een netwerk dat als zelfstandige rangschikker sterk is, maar alleen herhaalt wat de bibliotheek al wist, levert in de combinatie niets op.

## Rekenkosten

Het perceptron heeft ongeveer twaalf miljoen parameters, de transformer ongeveer vier miljoen. De training draait op één Tesla T4 binnen een begroting van 170 minuten voor beide netwerken samen, met twaalf tijdperken voor het perceptron en zes voor de transformer, of minder als de begroting eerder op is. De gegevensvoorbereiding, het inlezen van 2,5 miljoen spectra en het berekenen van 275.000 vingerafdrukken, gebeurt op de centrale processor en duurt naar schatting tien tot vijftien minuten. Een proefuitvoering op een kleine deelverzameling, op de centrale processor en zonder grafisch quotum, controleert de volledige keten voordat de grafische processor wordt gebruikt.

## Resultaten

De training draaide op één Tesla T4 in 84 minuten, inclusief ongeveer een kwartier voor het inlezen van 2,46 miljoen spectra en het berekenen van 273.924 vingerafdrukken. Uit de training waren 1.886 identiteiten verwijderd: alle identiteiten die de toetsopzet gebruikt, plus de ontwikkelidentiteiten van de bevroren rangschikker. De validatieset bestond uit 8.169 identiteiten die het netwerk nooit heeft gezien, met 69.980 spectra. Voor de isomeermaat werden 5.265 van die spectra gebruikt: spectra waarvan de molecuulformule bij minstens twee identiteiten in de data voorkomt. De mediane groep bevatte twintig isomeren. Een willekeurige ordening binnen zulke groepen geeft een verwachte MRR van 0,250.

| Netwerk | Parameters | Isomeer-MRR@25 | Top-1 | Bit-RMSE | Tanimoto bij 0,5 |
|---|---:|---:|---:|---:|---:|
| Willekeurige ordening | – | 0,250 | – | – | – |
| Frequentiereferentie | – | – | – | 0,0950 | – |
| Meerlaags perceptron (12 tijdperken) | 16,7 miljoen | 0,519 | 37,4% | 0,0858 | 0,304 |
| Piekentransformer (6 tijdperken) | 7,6 miljoen | 0,509 | 35,6% | **0,0856** | **0,311** |
| **Gemiddelde van beide** | – | **0,530** | **38,3%** | – | – |

Drie waarnemingen springen eruit.

De netwerken verdubbelen ruim de scheiding tussen isomeren ten opzichte van toeval. Van de spectra van ongeziene stoffen plaatst het gemiddelde van beide netwerken de juiste structuur bij 38 procent op de eerste plaats tussen gemiddeld twintig isomeren met dezelfde formule. Dat is precies het soort onderscheid dat in klasse 2 en 3 ontbreekt.

De wortel van de gemiddelde gekwadrateerde fout van de bitkansen ligt 9,7 procent onder die van de frequentiereferentie voor het perceptron en 9,9 procent voor de transformer. De referentie kent elk bit zijn trainingsfrequentie toe zonder naar het spectrum te kijken. Het verschil is dus de informatie die het netwerk werkelijk uit het spectrum haalt. Dit is de plaats waar een reductie van de kwadratische fout een betekenisvolle maat is.

De twee architecturen zijn ongeveer even sterk, maar verschillend. Het perceptron scheidt isomeren iets beter, de transformer voorspelt de bits iets nauwkeuriger. Hun gemiddelde is beter dan elk afzonderlijk, wat erop wijst dat zij deels verschillende informatie gebruiken. De transformer bereikte zijn niveau met minder dan de helft van de parameters, maar elk tijdperk kostte ruim tien minuten tegen 41 seconden voor het perceptron. Met meer tijdperken was de transformer naar verwachting verder gestegen: zijn validatiescore nam bij het laatste tijdperk nog toe.

**Precisie.** In 16-bit inferentie week de bitkans van het perceptron hoogstens 0,003 af van de 32-bit voorspelling, die van de transformer hoogstens 0,008. De isomeer-MRR bleef in beide gevallen op de derde decimaal gelijk. De 16-bit training met gradiëntschaling was dus stabiel, en de 32-bit inferentie in de inzending is een veilige, niet een noodzakelijke keuze.

**Voorbehoud.** De isomeermaat rangschikt alleen tussen trainingsidentiteiten met dezelfde formule, terwijl de wedstrijdkandidaten ook COCONUT-structuren bevatten en binnen een massavenster in plaats van op exacte formule worden gekozen. Of het netwerk de wedstrijdscore verhoogt, bepaalt de klassengemengde rangschikker op de toetsopzet: daar wordt de vingerafdrukovereenkomst als kenmerk toegevoegd en gemeten tegen dezelfde rangschikker zonder dat kenmerk.

## De productieversie en de foldveilige versie voor het natuurproductprotocol

Na de eerste training zijn twee varianten getraind, elk met een eigen doel.

De **productieversie** is bedoeld voor de inzending. Zij leert van alle beschikbare spectra, behalve drie procent van de identiteiten, die op basis van een hash van de sleutel apart zijn gezet als validatie. Beide architecturen kregen twaalf tijdperken. Het perceptron had 43 seconden per tijdperk nodig, de transformer ongeveer 628 seconden. De hele training duurde 152 minuten op één Tesla T4.

De **foldveilige versie** dient de toetsing op het natuurproductprotocol uit hoofdstuk 42. Uit haar training zijn alle 1.910 identiteiten van dat protocol verwijderd, zodat de vingerafdrukkenmerken op het ontwikkel- en controledeel niet uit het geheugen komen. Om rekentijd te sparen is alleen het perceptron getraind, in 24 minuten.

| Variant | Netwerk | Isomeer-MRR@25 | Top-1 | Bit-RMSE (referentie) |
|---|---|---:|---:|---:|
| Productie | Perceptron | 0,520 | 37,8% | 0,0857 (0,0948) |
| Productie | Transformer, 12 tijdperken | 0,552 | 40,9% | 0,0845 (0,0948) |
| Productie | **Gemiddelde** | **0,558** | **41,7%** | – |
| Foldveilig v4 | Perceptron | 0,530 | 38,8% | 0,0861 (0,0950) |

![Figuur 6. Leercurven van de productieversie. De transformer haalt het perceptron na zes tijdperken in en vlakt daarna af; de gestippelde lijn is willekeurige ordening.](figuren/fig06_fpnet_leercurven.png)

Willekeurige ordening geeft in deze validatiegroepen een MRR van 0,244 tot 0,254.

Twee punten vallen op. Ten eerste bevestigt de transformer de verwachting uit de eerste training. Met twee keer zoveel tijdperken steeg hij van 0,509 naar 0,552 en werd hij duidelijk sterker dan het perceptron. Zijn validatiescore steeg ook in het twaalfde tijdperk nog licht, van 0,5507 naar 0,5516. Verdere training levert dus waarschijnlijk alleen nog weinig op. Ten tweede liggen de foldveilige en de productieversie van het perceptron dicht bij elkaar. Het verwijderen van de 1.910 protocolidentiteiten kost het netwerk geen meetbare kwaliteit. Een kenmerk dat op het protocol helpt, mag daarom ook in de productieversie worden verwacht.

De precisietest gaf hetzelfde beeld als eerder. In 16-bit inferentie week de bitkans van de transformer hoogstens 0,013 af van de 32-bit waarde, maar de isomeer-MRR veranderde pas in de vierde decimaal: 0,5515 tegen 0,5516.

## Precisie voor de onbekende groep en automatische architectuurzoektocht

Voor stoffen die het systeem al goed herkent, telt vooral de bibliotheek. Voor de onbekende groep moet het netwerk elk spoor uit het spectrum halen. Daarom is de vraag naar precisie op twee niveaus opnieuw bekeken.

**Rekenprecisie.** Training in 16-bit gemengde precisie met 32-bit hoofdgewichten kostte geen meetbare kwaliteit. Op de eigen GPU-server wordt bfloat16 gebruikt: dat heeft hetzelfde bereik als 32-bit en vraagt geen schaling van de gradiënten. De inzending rekent de voorspellingen in 32-bit.

**Precisie van de invoer.** Hier zat wel een verlies. De transformer codeert de massa van elke piek met sinus- en cosinusfuncties. De hoogste frequentie was ongeveer 0,3 cyclus per dalton. Een verschuiving van 0,01 dalton veranderde de invoer daardoor hoogstens 0,014 op een schaal van −1 tot 1. Juist zulke kleine verschillen dragen chemische informatie. Het massadefect onderscheidt bijvoorbeeld C₂H₄ (28,031) van CO (27,995), en CH₂ (14,016) van N (14,003). Ook atomen als zwavel, chloor en fosfor laten een kenmerkend defect achter. Het netwerk zag die verschillen dus niet. Er zijn daarom twee opties toegevoegd: een massacodering tot ongeveer 200 cycli per dalton, waarbij dezelfde 0,01 dalton de invoer tot 1,76 verandert, en een ingangslaag die volledig in 32-bit rekent. Of het netwerk die extra informatie benut, beslist de architectuurzoektocht.

**Automatische architectuurzoektocht.** Die zoektocht is ingebouwd volgens de lessen uit de literatuur, zoals hoofdstuk 53 beschrijft: willekeurig zoeken met *successive halving*, een selectie die gescheiden is van de rapportage, en een log van elke proef. Twee keuzes zijn specifiek voor dit project.

- De selectie gebeurt op de **onbekende groep**: validatie-identiteiten waarvoor geen enkele trainingsstof een Tanimoto-overeenkomst van 0,7 of meer heeft. Dat is dezelfde regel als voor klasse 3 in de toetsopzet. De zoektocht optimaliseert dus voor de stoffen waar het netwerk het verschil moet maken.
- Elke training rapporteert sindsdien zijn scores apart voor de onbekende en de bekend-analoge groep.

Een functionele proef op een kleine deelverzameling vond een echte fout voordat er GPU-tijd werd gebruikt. In korte zoekrondes besloeg de opwarmfase van de leersnelheid minder dan twee stappen, waardoor de planner door nul deelde. De volledige zoektocht staat klaar voor twee omgevingen:

- Colab met een GPU;
- de eigen server van de opdrachtgever, met zes GPU's. Daar zoeken vier kaarten transformerarchitecturen en twee perceptronarchitecturen, elk met een eigen deel van de zoekruimte. Daarna worden de winnaars parallel volledig getraind.

## Naschrift (30-11): het trainingsdoel

FPNet traint met binaire kruisentropie per bit en rangschikt met een probability-Tanimoto. Volgens De Waele e.a. (NeurIPS 2026) is dat een doel-mismatch: nauwkeurigheid per bit en retrieval liggen op een Paretofront. Een lijstgewijs doel over kandidaten van gelijke massa rangschikt beter.

In dit project is dat getoetst door FPNet v7 fijn te stemmen met dat doel, eerst de kop en daarna het geheel, met interpolatie naar v7:
- op de eigen trainingsbibliotheken (BLIND) gaf dat +0,11 tot +0,15 MRR@25;
- op de NP-ontwikkelsets niet aantoonbaar meer dan een prior.

Hoofdstuk 123, §2.2 en §5.3 geven de details.
