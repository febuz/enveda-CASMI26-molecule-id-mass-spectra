# De stand van de techniek in computationele molecuulidentificatie

## Een veld met drie generaties

Computationele identificatie van kleine moleculen uit tandemmassaspectra heeft zich in ruwweg drie generaties ontwikkeld. De eerste generatie vergeleek gemeten spectra met bibliotheken van referentiespectra. De tweede generatie voegde in-silico fragmentatie en geleerde voorspellingen van moleculaire eigenschappen toe, zodat ook stoffen zonder referentiespectrum konden worden gerangschikt. De derde generatie, die sinds ongeveer 2021 snel groeit, gebruikt diepe neurale netwerken die spectra en structuren in een gezamenlijke representatie leren, vaak voorgetraind op zeer grote ongelabelde verzamelingen spectra. Dit hoofdstuk plaatst de in deze monografie onderzochte aanpak in die ontwikkeling. Het doel is niet volledigheid, maar het benoemen van de methoden waartegen een nieuwe bijdrage moet worden afgezet, en van de lessen die het veld al heeft geleerd.

## Bibliotheekzoektochten en spectrale gelijkenis

De oudste en nog altijd krachtigste methode is het vergelijken van een gemeten spectrum met een bibliotheek van spectra van bekende stoffen. Als de stof in de bibliotheek staat en het spectrum onder vergelijkbare omstandigheden is gemeten, levert een goede gelijkenismaat vaak direct de juiste identiteit op. Openbare bibliotheken zoals MassBank, GNPS en MoNA bevatten tegenwoordig honderdduizenden spectra. De trainingsdata van deze wedstrijd zijn grotendeels uit zulke openbare bibliotheken samengesteld: bij de samenstelling van een onafhankelijke toetsset bleek dat van 144.692 doorzochte MassBank-records er 89.798 overlapten met identiteiten in de trainingsdata.

De klassieke gelijkenismaat is de cosinus tussen twee spectra, opgevat als vectoren van intensiteiten op gebinde of gematchte m/z-waarden. De gewogen of gemodificeerde cosinus houdt rekening met verschuivingen van de precursormassa, wat analoge stoffen beter herkent. Li en collega's introduceerden in 2021 de spectrale entropie-overeenkomst. Die behandelt een spectrum als een kansverdeling en meet de overeenkomst via de informatie-entropie van het samengevoegde spectrum. In hun vergelijking op een groot aantal spectra presteerde de entropie-overeenkomst beter dan tientallen andere gelijkenismaten, vooral bij spectra met ruis. Spec2Vec en MS2DeepScore leren een gelijkenismaat uit data: de eerste met woordinbeddingsmethoden op pieken, de tweede met een neuraal netwerk dat de structurele gelijkenis van de onderliggende moleculen voorspelt.

Voor deze monografie is een belangrijke les uit dit werk dat de gelijkenismaat en de inhoud van de bibliotheek samen de prestatie bepalen. Een uitstekende maat helpt niet als de juiste stof niet in de bibliotheek staat. Precies dat bleek in de productieversie van dit project het geval: de bibliotheek was beperkt tot 120.000 spectra en ongeveer de helft van de direct herkenbare stoffen ontbrak. Hoofdstuk 42 beschrijft hoe het herstellen van die dekking, samen met een regel die sterke treffers vertrouwt, in de klasse van direct herkenbare stoffen de grootste gemeten verbetering opleverde.

Een tweede les betreft herkenning over instrumenten heen. Een spectrum van dezelfde stof ziet er op een timsTOF-instrument anders uit dan op een Orbitrap of een kwadrupool-time-of-flight, door verschillen in botsingsenergie, activeringstijd en detectie. Een forumdeelnemer rapporteerde dat de mediane entropie-overeenkomst tussen timsTOF-spectra van natuurproducten en spectra van dezelfde stoffen in andere bibliotheken ongeveer 0,90 was, tegenover ongeveer 0,99 tussen openbare bibliotheken onderling. Een rangschikker die getraind is op naïef gesimuleerde bibliotheektreffers, leert zulke iets minder perfecte treffers te wantrouwen. Ook dit sluit aan bij de bevindingen in dit project.

## In-silico fragmentatie

Voor stoffen zonder referentiespectrum is de tweede generatie methoden ontwikkeld: in-silico fragmentatie. Het principe is eenvoudig. Voor elke kandidaatstructuur worden de fragmenten gegenereerd die door het breken van bindingen kunnen ontstaan. Een kandidaat is waarschijnlijker naarmate meer waargenomen pieken door die fragmenten verklaard worden.

MetFrag, ontwikkeld door Wolf en collega's en later uitgebreid door Ruttkies en collega's, is een van de bekendste combinatorische fragmentatiemethoden. Het genereert fragmenten door systematisch bindingen te verbreken, wijst ze toe aan waargenomen pieken en berekent een score die rekening houdt met de energie van de verbroken bindingen. CFM-ID, ontwikkeld door Allen en collega's en sindsdien in meerdere versies verbeterd, gaat een stap verder. Het leert een probabilistisch model van fragmentatie als een stochastisch proces, en kan daarmee volledige spectra voorspellen en vergelijken. MAGMa gebruikt een vergelijkbare combinatorische aanpak met een eigen scoring.

Een recentere ontwikkeling is het voorspellen van spectra met neurale netwerken die op de moleculaire graaf werken. FIORA van Nowatzky en collega's voorspelt fragmentintensiteiten op basis van de lokale omgeving van elke binding in een grafisch neuraal netwerk. ICEBERG van Goldman en collega's genereert fragmentatiegrafen autoregressief en voorspelt daarna hun intensiteiten. In dit project is FIORA met openbare gewichten op een T4-processor uitgevoerd en als herschikkingsstap voor de eerste twintig kandidaten gebruikt. Op een strikt gereserveerd panel van 256 identiteiten steeg de MRR@25 van 0,405 naar 0,416, met vier extra juiste eerste plaatsen.

De forumdiscussie leverde een opvallend inzicht op over de fijnere afstelling van zulke modellen. Eenvoudige spaarzaamheid, waarbij een fragment dat met één breuk te verklaren is meer krediet krijgt dan een fragment dat er twee nodig heeft, bleek beter te werken dan handgeschreven chemische voorkeuren voor bepaalde bindingstypen. Dit sluit aan bij de bredere ervaring dat robuuste principes in de breedte van natuurproductchemie beter generaliseren dan specifieke regels.

## Voorspelling van moleculaire vingerafdrukken

Een tweede lijn uit de tweede generatie keert de richting om. In plaats van voor elke kandidaat een spectrum te voorspellen en te vergelijken, voorspelt men uit het gemeten spectrum een beschrijving van de structuur en vergelijkt die met de kandidaten. De beschrijving is meestal een moleculaire vingerafdruk: een vector van bits die de aanwezigheid van deelstructuren codeert.

CSI:FingerID van Dührkop en collega's is hiervan het bekendste voorbeeld. Het berekent eerst een fragmentatieboom die de waargenomen pieken in een hiërarchie van formules plaatst, en voorspelt daaruit met kernelmethoden duizenden vingerafdrukbits. Ingebed in het SIRIUS-softwarepakket werd het in eerdere CASMI-edities een van de sterkste methoden. CANOPUS, van dezelfde groep, voorspelt uit dezelfde informatie direct de chemische klasse van een stof, zonder een specifieke kandidaat aan te wijzen.

De derde generatie vervangt de kernelmethoden door neurale netwerken. MIST van Goldman en collega's gebruikt een transformer die de pieken van een spectrum, voorzien van hun waarschijnlijke molecuulformules, als tokens verwerkt en daaruit een vingerafdruk voorspelt. In de oorspronkelijke publicatie presteerde MIST beter dan CSI:FingerID op een aantal benchmarks. MSNovelist van Stravs en collega's gaat nog een stap verder en genereert uit de voorspelde vingerafdruk nieuwe structuren, zodat ook stoffen buiten bestaande databases kunnen worden voorgesteld.

In dit project zijn MIST en de bijbehorende gewichten voorbereid en functioneel getest, maar niet in de productieversie opgenomen. Een eigen transformer die uit spectra vingerafdrukken voorspelde, werd in een vroege fase op slechts 8.192 identiteiten met één spectrum per identiteit getraind, en scoorde als zelfstandige rangschikker zwak. Hoofdstuk 43 beschrijft de opvolger: een netwerk dat op de volledige trainingsset wordt getraind en als kenmerk in de rangschikker wordt gebruikt.

## Voorgetrainde spectrummodellen

Een recente en invloedrijke ontwikkeling is het voortrainen van modellen op zeer grote verzamelingen ongelabelde spectra, naar analogie van taalmodellen. DreaMS van Bushuiev en collega's is getraind op tientallen miljoenen spectra uit openbare repositories, met een zelfgesuperviseerde taak waarin gemaskeerde pieken gereconstrueerd moeten worden. De resulterende representatie van een spectrum kan voor allerlei taken worden bijgesteld: vingerafdrukvoorspelling, gelijkenismaten, en het vinden van analogen.

In dit project is DreaMS offline uitgevoerd, op Colab en op Kaggle. In 32-bit precisie gaf het reproduceerbare inbeddingen; in 16-bit precisie trad een fout op, en in bfloat16 was het numeriek instabiel. Dit is een praktisch detail met algemene relevantie: voorgetrainde modellen zijn vaak in een specifieke precisie getraind en gevalideerd, en een andere precisie bij inferentie is niet vanzelf veilig.

## Een vierde lijn: spectrum en molecuul in één ruimte (2024–2026)

Na de fingerprintvoorspelling is een lijn opgekomen die spectrum en molecuul direct in één inbeddingsruimte plaatst en kandidaten rangschikt op de gelijkenis tussen die twee. Voorbeelden zijn JESTR, CSU-MS2 (getraind met grote gesimuleerde corpora), MVP, MSAlign en SpecBridge; de laatste koppelt een gedeeltelijk fijngestemde DreaMS-encoder aan een bevroren chemisch taalmodel. Ook de eigen CAS9 (hoofdstuk 121 en 123) hoort bij deze lijn.

Drie inzichten uit deze literatuur zijn voor dit project belangrijk:
1. **Het trainingsdoel moet bij de taak passen.** De Waele en collega's (NeurIPS 2026) tonen dat een fingerprintvoorspeller die op nauwkeurigheid per bit is getraind, slechter rangschikt dan een model met een lijstgewijs doel over de echte kandidaatverzameling. Op Enveda-180 is het verschil ongeveer negen tot tien procentpunt top-1.
2. **Een deel van elke gemeten winst is een kandidaat-prior.** Systemen zonder spectrum halen al een merkbare score, en training met kandidaatnegatieven geeft ook zonder spectrum winst. Een controle met een nul- of verwisseld spectrum hoort daarom bij elke evaluatie (hoofdstuk 123, §2.6).
3. **Benchmarkcijfers zijn kwetsbaar.** Een audit van het eerste jaar MassSpecGym (ICML 2026) vond in 17 tot 18 van de 26 artikelen datalekkage, shortcut learning of implementatiefouten. Daaruit volgde MassSpecGym v1.5.

Hoofdstuk 123 werkt deze lijn uit en toetst haar op de eigen data. De richting van het trainingsdoel bevestigt zich in het eigen trainingsdomein, maar is op de ontwikkelsets die het klassement voorspellen nauwelijks zichtbaar.

## Benchmarks en de valkuil van de verdeling

Het veld heeft lang te maken gehad met benchmarks die niet op de werkelijke toepassing leken. MassSpecGym van Bushuiev en collega's is een recente poging dat te verbeteren, met een benchmark die structuren op moleculaire afstand splitst in plaats van willekeurig. Daarmee wordt voorkomen dat een model op bijna-identieke structuren wordt getoetst als die in de training voorkwamen.

De Critical Assessment of Small Molecule Identification bestaat sinds 2012. Schymanski en collega's beschreven in 2017 de uitkomsten van de editie van 2016. Een les uit die editie was dat de sterkste resultaten kwamen van combinaties van methoden en van zorgvuldig gebruik van metadata, en niet van één enkele methode. De huidige editie, georganiseerd met Enveda op het Kaggle-platform, wijkt in twee opzichten af. De beoordeling is volledig geautomatiseerd met een vaste metriek, de MRR@25 op connectiviteit. En de testmoleculen zijn natuurproducten op een specifiek instrumenttype, met een onbekende verdeling over de mate waarin ze in openbare bibliotheken en databases voorkomen.

Precies die onbekende verdeling bleek in dit project de belangrijkste bron van misleidende interne metingen. Een forumdeelnemer illustreerde dit met een treffend voorbeeld. Een populariteitsprior, die stoffen die vaak in PubChem voorkomen hoger rangschikt, verhoogde de MRR op een validatieset van bibliotheekmoleculen met 0,50. Op het publieke leaderboard was dezelfde prior 0,075 waard. De verklaring: bibliotheekmoleculen zijn per definitie bekende, vaak bestudeerde stoffen, die in PubChem hoog scoren. De testmoleculen zonder openbaar spectrum zijn dat niet. Een validatieset die uit bibliotheekmoleculen bestaat, overschat daardoor systematisch de waarde van alles wat met bekendheid samenhangt.

## De openbare wedstrijdnotebooks

Een bijzondere categorie verwant werk zijn de openbare notebooks binnen de wedstrijd zelf. Op het moment van schrijven bereiken openbare notebooks een publieke score van ongeveer 0,49, en honderden teams staan op precies die score door varianten van dezelfde notebooks in te dienen. De gouden grens ligt rond 0,504. Deze notebooks combineren een bibliotheekzoektocht, een vingerafdruknetwerk, een populariteitsprior, een kandidatenlaag uit PubChem, een neurale scorer en een reeks regels voor het herschikken van de bovenste plaatsen.

Een forumbijdrage met de titel dat de score van deze notebooks nooit met kruisvalidatie is bevestigd, wees op een methodologisch probleem. Veel onderdelen zijn toegevoegd of verwijderd op basis van het publieke leaderboard alleen. Het publieke leaderboard bevat naar schatting ongeveer 130 moleculen. Een verschuiving van één molecuul van buiten de top 25 naar de eerste plaats verandert de score met ongeveer 0,008. Dat is van dezelfde orde als veel van de stappen waarmee de notebooks zijn verbeterd. Het risico is dat de opgestapelde verbeteringen deels ruis zijn, die op het private leaderboard, met de overige moleculen, verdwijnt.

Voor een team dat zich wil onderscheiden is dit tegelijk een waarschuwing en een kans. De waarschuwing: de openbare lijn is niet zonder meer betrouwbaar. De kans: een team dat de onderdelen van die lijn op een test-achtige validatie toetst en alleen de standhoudende onderdelen behoudt, kan bij de verschuiving naar het private leaderboard stijgen ten opzichte van teams die de lijn ongezien hebben overgenomen. De gastorganisatie bevestigde in het forum dat uit de trainingsdata afgeleide artefacten, en openbare databases zoals PubChem en COCONUT, mogen worden gebruikt.

## Positionering van deze monografie

Tegen deze achtergrond is de bijdrage van dit werk tot nu toe drieledig, en bescheidener dan het woord uitvinding zou suggereren.

Ten eerste een diagnose van waarom interne metingen in deze wedstrijd misleiden, en een toetsopzet die de drie klassen van de verborgen test nabootst. Die toetsopzet maakte zichtbaar dat de productieversie vooral in de klasse van direct herkenbare stoffen faalde, door een te kleine bibliotheek en een rangschikker die directe treffers niet vertrouwde.

Ten tweede een strikte scheiding tussen ontwikkeling en bevestiging, met vooraf vastgelegde selectieregels en een expliciete rapportage van keuzes die achteraf zijn gemaakt. Dat is in de context van een wedstrijd met een klein publiek leaderboard geen formaliteit, maar de enige manier om te voorkomen dat ruis voor vooruitgang wordt aangezien.

Ten derde een reeks concrete modelonderdelen die op die opzet worden getoetst: een meervoudige bibliotheek, een regel voor sterke treffers, entropie-overeenkomst, fragmentatie met ringbreuken en spaarzaamheid, en een vingerafdruknetwerk getraind op de volledige trainingsset. Geen van deze onderdelen is op zichzelf nieuw in de literatuur. De bijdrage ligt in de combinatie, in de toetsing per klasse, en in de eerlijkheid over wat wel en niet bewezen is.

Wat ontbreekt, en wat in de volgende hoofdstukken als onderzoeksprogramma wordt beschreven, is een directe vergelijking met de sterkste openbare lijn op dezelfde toetsopzet, en een systematische behandeling van stoffen die niet in een bestaande database staan.

## Literatuur bij dit hoofdstuk

- Allen F, Greiner R, Wishart D. Competitive fragmentation modeling of ESI-MS/MS spectra for putative metabolite identification. *Metabolomics* 2015.
- Bushuiev R, et al. MassSpecGym: a benchmark for the discovery and identification of molecules. *NeurIPS Datasets and Benchmarks* 2024.
- Bushuiev R, et al. Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS. *Nature Biotechnology* 2025. https://doi.org/10.1038/s41587-025-02663-3
- Dührkop K, Shen H, Meusel M, Rousu J, Böcker S. Searching molecular structure databases with tandem mass spectra using CSI:FingerID. *PNAS* 2015.
- Dührkop K, et al. SIRIUS 4: a rapid tool for turning tandem mass spectra into metabolite structure information. *Nature Methods* 2019.
- Dührkop K, et al. Systematic classification of unknown metabolites using high-resolution fragmentation mass spectra (CANOPUS). *Nature Biotechnology* 2021.
- Goldman S, et al. Annotating metabolite mass spectra with domain-inspired chemical formula transformers (MIST). *Nature Machine Intelligence* 2023.
- Huber F, et al. Spec2Vec: improved mass spectral similarity scoring through learning of structural relationships. *PLOS Computational Biology* 2021.
- Huber F, et al. MS2DeepScore: a novel deep learning similarity measure to compare tandem mass spectra. *Journal of Cheminformatics* 2021.
- Li Y, et al. Spectral entropy outperforms MS/MS dot product similarity for small-molecule compound identification. *Nature Methods* 2021.
- Ruttkies C, Schymanski EL, Wolf S, Hollender J, Neumann S. MetFrag relaunched: incorporating strategies beyond in silico fragmentation. *Journal of Cheminformatics* 2016.
- Schymanski EL, et al. Critical Assessment of Small Molecule Identification 2016: automated methods. *Journal of Cheminformatics* 2017.
- Stravs MA, Dührkop K, Böcker S, Zamboni N. MSNovelist: de novo structure generation from mass spectra. *Nature Methods* 2022.
- Wolf S, Schmidt S, Müller-Hannemann M, Neumann S. In silico fragmentation for computer assisted identification of metabolite mass spectra. *BMC Bioinformatics* 2010.

- De Waele G, Wydmuch M, Dembczyński K, Kotłowski W, Waegeman W. On objective mismatch in molecular retrieval from tandem mass spectrometry. *NeurIPS* 2026. arXiv:2602.16507.
- Kalia et al. JESTR: Joint Embedding Space Technique for Ranking candidate molecules. arXiv:2411.14464 (preprint).
- *MassSpecGym in the Wild: uncovering and correcting evaluation pitfalls in AI-driven molecule discovery.* *ICML* 2026. arXiv:2606.19624.
- SpecBridge: bridging mass spectrometry and molecular representations via cross-modal alignment. arXiv:2601.17204 (preprint; alleen de richtingen uit de ablaties gebruikt).

De overige literatuur over contrastieve retrieval, transfer learning en evaluatiecontroles staat bij hoofdstuk 123.

De bibliografische details van FIORA en ICEBERG, en van de forumbijdragen, staan in het bronnenhoofdstuk. Forumbijdragen zijn geen peer-reviewed bronnen en worden hier als waarnemingen van andere deelnemers aangehaald, niet als vastgestelde feiten.
