# 10. timsTOF-meetafwijkingen en precisie

## 10.1 Welke informatie de export draagt

Claim C18. De geïnspecteerde CASMI-export geeft precursor-m/z, adduct, polariteit, instrumenttype, fragment-m/z, genormaliseerde intensiteiten, basispiekintensiteit en de energielijst met oorspronkelijke energievelden. Het trainingsbestand geeft daarnaast structuur, bron en gerapporteerde precursormassafout. In het voorbeeldtestbestand zijn molecuul- en spectrum-ID beschikbaar. Directe MS1-isotopenenveloppen, retentietijd, 1/K0, CCS, isolatievenster, acquisitietijd en profielpiekbreedte ontbreken in de gecontroleerde schema's. Het instrumentlabel timsTOF is context voor elk spectrum.

TIMS scheidt ionen in een gasstroom met een elektrisch veld. Bij de beschreven PASEF-architectuur kunnen ionen parallel worden geaccumuleerd en vervolgens in verschillende mobiliteitsvensters voor fragmentatie worden geselecteerd. De quadrupool en TOF hebben afzonderlijke functies: isoleren van voorlopers en meten van massa per lading. Het PASEF-onderzoek motiveert energielijsten en mobiliteit als meetcontext. De concrete acquisitiemodus van een CASMI-rij vereist een bronrecord. [R7]

Als mobiliteitswaarden beschikbaar komen, bewaar 1/K0, kalibranten, driftgas en de adduct- en ladingstoestand. CCS hangt van die toestand en het meetprotocol af. De vergelijking gebruikt een geobserveerde waarde plus gekalibreerde onzekerheid, eventueel tegen een voorspelde CCS-verdeling. Dit kan bij bepaalde structuurisomeren extra informatie geven. Voor een query zonder mobiliteitswaarde blijft dat kanaal afwezig. [R8]

## 10.2 Meetafwijkingen aan hun oorzaak koppelen

Claim C19. Precursormassabias is het systematische verschil ten opzichte van een referentie. Precisie betreft de spreiding van herhaalde metingen onder gespecificeerde omstandigheden. Massaresolutie vraagt om een piekbreedte of een aantoonbaar onderscheid tussen nabije ionen. Uit afgeronde, genormaliseerde pieklijsten kunnen we veldkwaliteit, residuen en overeenstemming afleiden. De precisie van ruwe metingen en de werkelijke resolutie vragen extra gegevens. [R9]

Een ppm-schaalfout groeit in absolute massa met m/z. Een constante fout in Da heeft juist een groter ppm-effect bij lage m/z. Adductverwisseling, selectie van een isotopoloog en meervoudige lading vragen afzonderlijke ionhypotheses. Co-isolatie kan een tweede fragmentreeks introduceren. Detectiedrempels, centroiding, top-piekselectie en basispieknormalisatie beïnvloeden de opgeslagen pieklijst. Voor ieder mechanisme stellen we eerst vast welke observatie het zou kunnen bevestigen.

Een tweede samenhangende reeks intense fragmenten kan op co-isolatie wijzen. Een geplande test vergelijkt het aandeel onverklaarde intensiteit tussen energiegematchte views van hetzelfde molecuul en gebruikt als positieve controle gesimuleerde mengsels van twee gelabelde referentiespectra. Ruwe MS1-, retentie- of mobiliteitsinformatie kan het onderscheid sterker maken. Een vergelijkbare reeks kan ook voortkomen uit een onvoldoende fragmentatiemodel. Bewaar dus een onzekerheidsfeature. [R10]

De energielijst is onderdeel van de waarneming. Een spectrum samengesteld uit meerdere instellingen behoudt de oorspronkelijke lijst, het bereik, het aantal energieën en een beschikbaarheidsindicator. Een gemiddelde energie is een samenvattende feature. Voor een reconstructie per energie zijn afzonderlijk opgeslagen spectra vereist. Vergelijk bij instrumenttransfer eerst gelijke structuren, adducten en overlappende energieën. Daarmee neemt de confounding door chemische bronverschillen af.

## 10.3 Massaresidu afleiden en toetsen

Bereken voor een gelabelde, neutrale referentiestructuur de monoisotopische massa M. Onder een expliciet gespecificeerde adducthypothese is de ionwaarde x = (n × M + Δion)/|z|. De ionterm bevat de elektronenboekhouding één keer. Voor een cluster is n groter dan één. Het getekende residu is e = 10^6 × (waargenomen m/z − x)/x in ppm. Bewaar ook het verschil in mDa zodat schaal en offset onderscheiden kunnen worden.

De vastgezette Enveda-180-kalibratiebron motiveert een hypothese over een positieve natriumformiaatreferentie. Eén elektronenmassa is ongeveer 0,54858 mDa. Voor enkelvoudig geladen ionen komt dat bij m/z 250 overeen met 2,19 ppm en bij m/z 750 met 0,73 ppm. Een vaste +0,80 ppm heeft een andere massafhankelijkheid. De gebruikte verwerkingsversie, ankers en residuen bepalen of een offset toepasbaar is op een bronbestand. [R11] [R12]

Voor een fit gebruiken we per identiteit het mediane residu binnen een adductgroep. Vergelijk een constante in ppm, een constante in mDa en een robuuste combinatie van beide. Laat zwaardere detectiestaarten zichtbaar in de rapportage. Maak m/z-banden, polariteit en adduct expliciet. Wanneer meetrun en tijd beschikbaar zijn, schat precisie op herhaalde standaarden en test drift door complete runs of batches achter te houden. Een vaste broncorrectie heeft geen tijdscomponent.

Bij twee onafhankelijke technische metingen met gelijke foutvariantie geldt Var(x₁ − x₂) = 2σ². Deel dan de standaardafwijking van de verschillen door √2 voor een schatting van σ. Voor een robuuste kernspreiding kan dezelfde berekening met 1,4826 × MAD worden verkend. Een gedeelde kalibratiefout verdwijnt grotendeels in het verschil. Vergelijk daarom ook de absolute residuen tegenover een standaard. Als de covariantie onbekend is, rapporteer de spreiding van de verschillen zonder de stap naar σ.

Voor TOF geeft een eenvoudige lokale kalibratie x = a(t − t₀)². Bij vaste a en t₀ is de eerste-orde propagatie σx/x ≈ 2σt/(t − t₀). Dit model vraagt vlucht- of profielgegevens en een aparte onzekerheid voor de kalibratieparameters. Resolutievermogen R = x/Δx gebruikt een vastgelegde piekbreedteconventie, bijvoorbeeld FWHM. De afstand tussen naburige geëxporteerde centroids vervangt die breedte niet.

## 10.4 Audit op de gelabelde trainingsbron

Claim C20. De audit meet de reeds verwerkte Enveda-180-trainingsrecords. We nemen alleen expliciet als timsTOF gelabelde rijen en gebruiken gescheiden canonieke identiteiten voor fit en diagnose. Voor beide delen controleren we bronhash, de vastgelegde uitsluitingen, adduct en neutraliteit van de referentie. De natuurproductvoorbeelden en wedstrijdtest blijven buiten de berekening. De vooraf beschreven vergelijking houdt de halfbreedte op 3,8 ppm, zodat centrering bij een gelijk venster wordt gemeten. De node2-audit verwerkte 32.582 rijen voor 6.000 ruwe sleutels. De fit bevatte 4.156 canonieke identiteiten. De diagnose bevatte 1.844 disjuncte identiteiten en 10.066 rijen. De mediaan in de tabel is het ongewijzigde getekende residu. De overige kolommen tonen de fractie spectrumrijen in hetzelfde massavenster.

| Adduct | Rijen | Mediaan ppm | Nul | +0,80 ppm | Elektron | Fit mDa + ppm |
| --- | --- | --- | --- | --- | --- | --- |
| [M+H]+ | 6.134 | 2,27 | 97,44% | 99,82% | 99,93% | 99,92% |
| [M-H]- | 1.932 | 0,77 | 99,90% | 99,90% | 99,90% | 99,90% |
| [M+Na]+ | 136 | 0,78 | 92,65% | 96,32% | 93,38% | 95,59% |
| [2M+Na]+ | 1.864 | 0,70 | 96,24% | 96,14% | 96,14% | 96,35% |

Voor [M+H]+ levert +0,80 ppm een stijging van 2,46 procentpunt wanneer iedere identiteit gelijk weegt. Het gepaarde 95%-bootstrapinterval is 1,75 tot 3,19 procentpunt. Bij [2M+Na]+ daalt de massadekking licht en omvat het interval nul. De elektron- en fitmodellen zijn alternatieven met eigen uitkomsten. De absolute fout blijft in alle 10.066 rijen binnen 20 ppm vóór correctie. Daardoor heeft deze enge-venstertest geen aangetoonde dekkingswinst voor een breder 30-ppm-venster op dit panel.

De mediaan van het absolute verschil tussen herberekend en aangeleverd precursorresidu bedraagt 1,58 ppm. Een model dat de trainingskolom gebruikt moet daarom diens definitie, teken en referentiemassa afzonderlijk vastleggen. De diagnostische rijen vertegenwoordigen één reeds verwerkte leveranciersexport. Veruit de meeste geprotoneerde rijen vallen tussen m/z 200 en 400. De getoonde verschillen rechtvaardigen een adduct- en bronconditionele toets, met extra verificatie bij grotere massa en andere chemie.

## 10.5 Van piekovereenstemming naar bruikbare features

Claim C21. Gebruik een één-op-één koppeling van pieken. Bepaal per kandidaat de verklaarde intensiteit, aantal gesteunde fragmenten, robuuste residuspreiding en de score van het neutral-loss-patroon. Een gedeelde additieve fout kan bij het massaverschil precursor min fragment wegvallen wanneer lading en foutterm overeenkomen. Deze vergelijking heeft daarom een eigen foutmodel. Leer geen afgeleide verschuiving via dezelfde toevallige fragmentmatches waarmee een kandidaat vervolgens wordt bevestigd.

Voor de diagnose kiezen we één paar verschillende exports per identiteit met dezelfde volledige bronstructuur, hetzelfde adduct en dezelfde genoteerde energielijst. Match hoogstens 20 intense pieken per spectrum binnen max(0,002 Da, 20 ppm). Een vaste verschuiving van 0,05 Da is een vergelijkingscontrole. Er kwamen 11 identiteiten met geschikte paren uit deze strikte selectie. De koppeling leverde 154 matches, tegenover 1 na de verschuiving. De mediaan van de absolute matchafwijking was 2,29 ppm en het 95e percentiel 13,95 ppm. Matchtolerantie en peak picking begrenzen die verdeling. Voor instrumentprecisie zijn afzonderlijk geadministreerde herhalingen vereist.

Onder de diagnostische rijen hadden 2.829 minstens één piek boven precursor plus 2 Da. Bij 2.632 rijen bevatte de energielijst meerdere waarden. Dit zijn triagesignalen. Controleer bij verhoogde pieken eerst precursor- en adductsemantiek, co-isolatie en exportbewerking. Bewaar ruwe pieken naast eventuele kwaliteitsmaskers zodat een verwijderingsregel achteraf op waarheidretentie kan worden getoetst.

Een kandidaat voor de ranker krijgt de oorspronkelijke m/z, residu onder de gerapporteerde ionvorm, residu onder vooraf beperkte alternatieve ionvormen, een onzekerheidsindicator, aantal bruikbare views en spreiding tussen compatibele views. Bij slechte informatie blijft een ruimere, begrensde kandidaatroute open. Een gesigneerd residu kan een zachte prior verbeteren. De test op dezelfde kandidaten meet of het boven bibliotheek- en fragmentscores extra ranginformatie levert.

## 10.6 Toetsen op herkenning en overdracht

Claim C22. De stap naar 95% recall vraagt een gelabelde, bevroren timsTOF-toets die zowel massa-eligibiliteit als echte kandidaatdekking meet. Vergelijk eerst huidige massaselectie met de enkelvoudige meetcorrectie bij gelijk kandidaatbudget. Tel teruggewonnen en verloren waarheden vóór de afkap. Beoordeel daarna met dezelfde kandidaten het fragment- en kwaliteitsmodel. Rapporteer per adduct en energiestratum top-60, top-25, top-1, MRR en de tijdkosten.

De oudere R3-set had geen expliciet als timsTOF gelabelde queries in de gecontroleerde manifestversie. Het aparte manifest van 156 timsTOF-identiteiten kon instrumentherkomst aantonen. Voor modelvalidatie moet daarnaast uitsluiting uit alle gebruikte checkpoints worden bewezen. Deze audit toetst een meetmodel op één trainingsbron. Een afzonderlijke bron- of batchtoets is nodig voordat de instelling voor wedstrijddata kan worden gekalibreerd.

TIMS-Bench beschrijft ReFRAME-, NIST- en plant-spike-in-proeven, inclusief bronverwerking, tolerantievergelijkingen en mobiliteitsgegevens. Dit biedt een onderzoeksopzet om verloren pieken, co-isolatie en kalibratie te testen met beschikbare ruwe of verrijkte meetvelden. Een dergelijke laboratoriumtoets stelt een andere vraag dan structuurretrieval in CASMI. Beoordeel vooraf dataherkomst en mogelijke identiteitsoverlap. [R13]

## 10.7 Massaresidu uit een werkelijke acquisitie

De code combineert de neutrale monoisotopische massa met de adductbijdrage, corrigeert voor elektronen en deelt door de absolute lading. Het getekende residu wordt vergeleken met een vaste brede of smalle tolerantie. De casuscollector herberekent 105 precursorresiduen tegen de gelabelde theoretische ionmassa. De RMSE in de casusuitwerking vat deze residuen per query samen. Instrumentprecisie vraagt herhaalmetingen onder vastgelegde condities en een model voor gedeelde kalibratiefout. Hoofdstuk 10.4 gebruikt zijn eigen timsTOF-populatie en dekkingsproef.

```python
        theory = (multiplier * rdMolDescriptors.CalcExactMolWt(mol) + delta - charge * ELECTRON) / abs(charge)
        if math.isfinite(theory) and theory > 0:
            errors.append(1e6 * (measured / theory - 1))
```

[Adduct- en spectraschema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L931-L1068) · [Exacte timsTOF-audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/audit.py#L217-L231) · [Meetuitvoer timsTOF](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/metrology_result.json) · [Residuen per casus in notebook](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb)

## 10.8 Bronnen

R7. Meier en collega's, Online Parallel Accumulation–Serial Fragmentation with a Novel Trapped Ion Mobility Mass Spectrometer. [Bron](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283298/)

R8. Gabelica en collega's, Recommendations for reporting ion mobility mass spectrometry measurements. [Bron](https://doi.org/10.1002/mas.21585)

R9. JCGM, International Vocabulary of Metrology, begrippen 2.13–2.15 en 2.20–2.21. [Bron](https://jcgm.bipm.org/vim/en/)

R10. Pang en collega's, MetaboAnalystR 4.0, verwerking van chimerische spectra. [Bron](https://www.nature.com/articles/s41467-024-48009-6)

R11. Enveda-180, kalibratiebron op commit 2fb7a301470d3ead68769e07bdf736749f67182f. [Bron](https://raw.githubusercontent.com/enveda/enveda-180/2fb7a301470d3ead68769e07bdf736749f67182f/data_processing/ms_prepper/calibration.py)

R12. NIST, CODATA 2022, elektronenmassa uitgedrukt in atomaire massa-eenheden. [Bron](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf)

R13. Rajkumar en collega's, TIMS-Bench, datarelease v1.0.0. [Bron](https://zenodo.org/records/20816379)
