# Technische identificatiecasus van ruwe pieken naar molecuulrang

## Afbakening en gegevenscontract

Deze casus volgt de daadwerkelijke verwerkingsonderdelen uit `casmi_final.py`, de fragment-contracten en de bevroren rangschikkers. De numerieke invoer hieronder is een expliciet hypothetisch rekenvoorbeeld. Zij vormt geen gemeten CASMI-molecuul, nieuw spectrum of gevalideerde identificatie. De bestaande uitvoeraudits in hoofdstuk 97 geven het afzonderlijke bewijs dat de software op wedstrijdqueries is uitgevoerd. Deze didactische casus verklaart de berekeningen en hun voorwaarden.

Een query bestaat uit een molecuul-ID en een verzameling spectra. Ieder spectrum bevat precursor-m/z, adduct, polariteit, botsingsenergie waar aanwezig, piek-m/z en intensiteit. Het manifest registreert bronversie, bestandshash en softwareomgeving. Geen chemische bewerking kan ontbrekende meetcondities achteraf tot waargenomen feiten maken.

![Figuur 101.1. Proces van broncontrole tot export en scorekaart. De pijlen geven dataverwerking aan en vormen geen bewijs van causale effectgrootte.](figuren/case101_pipeline.png)

## Precursor naar neutrale massa

Laat $u$ de gemeten precursor-m/z zijn, $z$ het positieve ladingsgetal in absolute waarde en $\Delta_a$ de totale massaschuiving van het aangegeven adduct ten opzichte van het neutrale molecuul. Dan geldt voor een expliciet geparseerd adduct

$$
M=z u-\Delta_a.
$$

Voor $[M+H]^+$ is $z=1$ en wordt de protonmassa gebruikt, ongeveer 1,007276 Da. De massa van een neutraal waterstofatoom is een andere grootheid. Elektronenmassa nogmaals aftrekken na gebruik van de protonmassa zou dubbel corrigeren. Voor $[M-H]^-$ is de massaschuiving negatief. De algemene parser moet iedere ondersteunde adductvorm en ladingsgraad expliciet behandelen.

Neem als hypothetische neutrale massa $M=180{,}063388$ Da. De berekende precursor voor $[M+H]^+$ is dan $181{,}070664$ m/z bij enkelvoudige lading. Een gemeten waarde $181{,}070700$ geeft na adductcorrectie $180{,}063424$ Da. De afwijking ten opzichte van de hypothetische referentie bedraagt

$$
\epsilon_{ppm}=10^6\frac{180.063424-180.063388}{180.063388}\approx0.200.
$$

In gewone woorden verwijderen we eerst de massa van het toegevoegde geladen deeltje. Pas daarna zoeken we neutrale structuren. Een verkeerd adduct kan een correcte structuur buiten het massavenster plaatsen voordat een AI-model haar ooit ziet.

Een massavenster wordt per kandidaatbron gedefinieerd. Voor een grens $\tau$ in ppm is de bijbehorende absolute afwijking $M\tau10^{-6}$ Da. Een absolute ondergrens kan aanvullend worden toegepast als de implementatie dat voorschrijft. Een venster van 30 ppm rond 180,063388 Da heeft een halve breedte van ongeveer 0,005402 Da. De PubChem-route gebruikt eigen venster- en prefilterregels. Deze bronafhankelijke regels moeten in iedere vergelijking expliciet gelijk blijven.

## Pieken en neutrale verliezen

Schrijf het spectrum als $S=\{(m_i,I_i)\}_{i=1}^{n}$. De intensiteit kan op totale intensiteit worden genormaliseerd als $w_i=I_i/\sum_j I_j$, mits de som positief is. Een lege of volledig nul-intensieve query krijgt een uitvalreden en een beschreven fallback. De basepeak-normalisatie en somnormalisatie zijn verschillende definities en moeten in referentie en query consistent worden gebruikt.

Een hypothetische fragmentpiek op 163,060099 tegenover precursor 181,070664 heeft verschil 18,010565 Da. Dit verschil is verenigbaar met het neutrale verlies van water onder passende ladings- en fragmentatieaannamen. Het verschil bewijst geen unieke functionele groep of structuur. Verschillende moleculen kunnen hetzelfde verlies vertonen.

Bij piekmatching wordt een voorgestelde massa $\hat m$ alleen als match geteld als de gemeten massa binnen de gespecificeerde tolerantie valt. Zowel een vaste absolute tolerantie als een ppm-grens kunnen onderdeel van het contract zijn. Dubbel tellen van dezelfde piek via meerdere fragmenthypothesen moet expliciet worden vermeden of als meervoudige hypothese worden geregistreerd. De helper `clean_peaks` en de fragmentcontracten bepalen de feitelijke filtering. Een nieuwe selectie van pieken is daarom een modelwijziging die een gepaarde controle vraagt.

De intuïtie is dat een piek een beperkt bewijsstuk vormt. Tien mogelijke fragmentstructuren voor dezelfde gemeten piek leveren geen tien onafhankelijke waarnemingen op.

## Kandidaatbronnen en identiteit

De initiële kandidaatset is een unie van catalogus-, trainings-, biosynthetische en eventueel PubChem-kandidaten binnen de toegestane bronregels. Iedere bron krijgt een herkomstlabel. Dezelfde structuur kan via meerdere bronnen verschijnen. Deduplicatie gebeurt op de gepinde wedstrijdidentiteit, inclusief de voorgeschreven stereoverwijdering en tautomeercanonicalisatie. De uiteindelijke geëxporteerde SMILES moet nogmaals tot die identiteit worden herleid.

Laat $C_q$ de kandidaatset zijn en $y_q$ de referentie-identiteit. Definieer de dekkingsindicator

$$
D_q=\mathbf{1}\{y_q\in C_q\}.
$$

Voor een generator zonder verdere structurele aanvulling geldt $RR_q\le D_q$. Wanneer de waarheid ontbreekt, is de rangschikkingsbijdrage nul ongeacht de scorer. De generatieproef en rangschikkingsproef meten daarom verschillende onderdelen. De miljoenen extra tweestapskandidaten uit hoofdstuk 93 tonen waarom het aantal geproduceerde structuren geen effectieve dekkingswinst bewijst.

## Fingerprints en probabilistische gelijkenis

De scorer berekent voor kandidaat $c$ een binaire fingerprint $b_c\in\{0,1\}^{d}$. De spectrumencoder levert kansen $p_q\in[0,1]^d$. De gebruikte probability-Tanimoto heeft de vorm

$$
T(p_q,b_c)=\frac{\sum_{k=1}^{d}p_{qk}b_{ck}}{\sum_kp_{qk}+\sum_kb_{ck}-\sum_kp_{qk}b_{ck}+\varepsilon}.
$$

Met het illustratieve vierbitvoorbeeld $p=(0.8,0.2,0.7,0.1)$ en $b=(1,0,1,0)$ is de overlap 1,5 en de noemer zonder kleine stabilisatieterm 2,3. De gelijkenis is ongeveer 0,65217. Een tweede kandidaat $b'=(1,1,0,0)$ krijgt overlap 1,0 en noemer 2,8, dus 0,35714. Deze getallen zijn gelijkenisscores, geen gekalibreerde posterioren op molecuulidentiteit.

De featuregap is $T_c-\max_jT_j$. Zij beschrijft hoe ver een kandidaat achter de beste fingerprintmatch ligt. De code combineert MLP- en transformerwaarschijnlijkheden waar beide aanwezig zijn. Het toevoegen van een CNN mag deze bestaande ensemblefeature niet laten verdwijnen; die integratiefout is met modelaanwezigheidsgevallen getoetst. Een eventuele drieledige combinatie zou opnieuw gekozen en gevalideerd moeten worden.

## Fragmentbewijs en de ranker

Fragmentfeatures omvatten onder meer verklaarde intensiteit, piekdekking, neutral-loss-ondersteuning en een straf voor veel hypothesen. Een eenvoudige verklaringsmaat is $E_c=\sum_iw_i\mathbf{1}\{m_i\text{ matcht }F_c\}$. Een grote verzameling $F_c$ kan toevallig meer pieken raken. Daarom moeten dichtheid, molecuulgrootte en nulcontroles in de foutanalyse worden betrokken.

De bevroren LightGBM-rangschikkers verwerken de gespecificeerde featurevolgorde. Voor $K$ seeds gebruikt de scorer het gemiddelde $r_c=K^{-1}\sum_kr_{kc}$. De features en hun volgorde zijn onderdeel van het modelcontract. Een ontbrekende feature stilzwijgend als nul invoeren kan gedrag wijzigen. Laden van een nieuw checkpoint vereist daarom controle van architectuur, dimensies en de feitelijk gemaakte featurekolommen.

De priorcombinatie gebruikt de per-query gestandaardiseerde rangschikkingsscore en het vastgelegde priorgewicht. In de relevante variant is de vorm $s_c=z_q(r_c)+0.15P_c$. Uitbreidingsproducten krijgen afhankelijk van de vastgezette variant nulprior of een ouderprior met straf. De gekozen bron-, schaal- en priorregels moeten in een ablatietest worden bevroren. Deze additieve score is geen posterior zonder aanvullende kansmodellering en kalibratie.

## Ranglijst, export en beoordeling

Een illustratieve lijst met correcte structuur op rang 4 heeft $RR=1/4$. Als alleen een staartbewerking die structuur naar rang 8 verplaatst, daalt de bijdrage met 0,125 terwijl de eerste kandidaat gelijk kan blijven. De uitgevoerde staartproef laat dergelijke mogelijkheden empirisch zien, maar deze rekenwaarden zijn een onderwijsvoorbeeld.

Iedere query-ID verschijnt precies eenmaal in de export. De rij bevat maximaal 25 geldige, op wedstrijdidentiteit unieke SMILES, geordend van hoogste naar laagste score. Het exportbestand krijgt een hash. De uitvoeraudit vermeldt hoeveel queries de volledige keten en hoeveel een fallback doorliepen. Een 400-regelig bestand met 399 fallbacks bewijst geen volledige uitvoering van de 400-query-modellenketen.

Dezelfde top-25 wordt bij gelabelde validatie beoordeeld met MRR, top-1 en recall@25. Fingerprint-RMSE vraagt daarnaast de werkelijke bitlabels en voorspelde kansen op een vooraf afgescheiden populatie. Geen enkele stap uit deze hypothetische casus voegt nieuwe prestaties aan de centrale resultaatentabel toe.

## Causale controle en vervolgvragen

![Figuur 101.2. Vereenvoudigde causale structuur. Ingrepen beïnvloeden kandidaatsets en features; bron en trainingsblootstelling kunnen de effectschatting verstoren.](figuren/case101_causal.png)

Een ingreep op de kandidaatgenerator werkt zowel via extra ware structuren als via extra afleiders. Een nieuwe fingerprintencoder kan tevens door veranderde trainingsblootstelling verschillen. Om een componentbijdrage te schatten worden die paden afzonderlijk gecontroleerd. Het expliciete raamwerk en de estimands staan in hoofdstuk 100.

De te beantwoorden vragen zijn vervolgens concreet. Welke waarheid ontbreekt al na de massapoort? Welke kandidaat verdwijnt bij de prefilter? Welke aanwezige waarheid verliest rang door een onjuiste prior? Welke bron of adductgroep verklaart een concentratie van fouten? Het querymanifest en de scorekaart moeten deze vragen met dezelfde identiteiten ondersteunen voordat een volgend model op basis van de antwoorden wordt gekozen.
