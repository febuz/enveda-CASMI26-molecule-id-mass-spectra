# Resultaten en grenzen van de gevolgtrekking

De inferentieketen uit hoofdstuk 45 verbindt kandidaatbereik, conditionele rangschikking en uitvoerbaarheid. Dit hoofdstuk gebruikt diezelfde indeling om het gezamenlijke bewijs te beoordelen. De hoogste bevestigde publieke score in de hier vastgelegde meetreeks is 0,385 voor V33a. De meest directe conclusie is dat een betere ontwikkelscore of een groter model niet voldoende is om een volgende officiële verbetering te voorspellen. De experimenten moeten aanwijzen welk deel van de keten verandert en of dat verschil op dezelfde queries standhoudt.

## Officiële competitieuitkomsten

| Inzending | Publieke MRR@25 | Referentie | Betekenis van de vergelijking |
|---|---:|---|---|
| V26e | 0,381 | Kaggle 59042373 | Operationele basis met FPNet v7 |
| V33a | 0,385 | Kaggle 59219019 | Hoogste bevestigde uitkomst van deze meetreeks |
| V34a | 0,379 | Kaggle 59218818 | Volledig recept met M6; lager dan V33a |
| V35a | 0,381 | Kaggle 59227154 | V26e met forward-herordening; geen hoger totaal dan V26e |
| V28b | 0,378 | Kaggle 59232085 | CAS9 in de toenmalige volledige X7-route; geen promotie |
| V32c | 0,344 | Kaggle 59209792 | Klasse-2-fit van de rangschikking droeg niet over |
| V36e | 0,384 | Kaggle 59265423 | V33a met alleen ICEBERG; geen hoger totaal dan V33a |
| V39a | 0,380 | Kaggle 59266448 | IDF/LogOdds en formuleprior; lager dan V33a |
| V39b | 0,377 | Kaggle 59266468 | Multi-spectrumaccumulatie; lager dan V33a |
| V39c | 0,379 | Kaggle 59269170 | EmpBayes/Epistemic-combinatie; lager dan V33a |

De tabel presenteert alleen bevestigde officiële resultaten. De actuele uitleesdatum en alle lopende inzendingen staan in het voorwerk. V39e en V39f hadden bij de uitlezing van 3 december nog geen definitieve score. Een lopend experiment wordt niet als nul gescoord en zijn verwachte winst wordt niet aan een andere rij toegevoegd.

Een opeenvolgende totaalvergelijking is geen volledige attributie. De verschilscore V33a minus V26e is 0,004, maar de verborgen labels en de per-molecuulscorevector zijn niet beschikbaar. De twee inzendingen bewijzen hun eigen totaalscore. Een uitspraak over het afzonderlijke biologische mechanisme vraagt een gepaarde toets met dezelfde kandidaatroute, uitvoering en blootstelling. Hetzelfde geldt voor het negatieve resultaat van V28b: het toetst de volledige ingediende route en niet uitsluitend de representatiekracht van CAS9.

## Dekking en rangschikking kwantitatief gescheiden

De vaste-top60-diagnose op Kaggle CPU bevat 600 groepen van 300 identiteiten. Zij hergebruikt ontwikkeldata en voorspellingen; er is geen nieuw model getraind en geen bevestigingsset geopend. De noemer bevat alle 600 verwachte cachegroepen. Ontbrekende waarheden tellen als nul, terwijl eventuele queries die al vóór de opgeslagen cache zouden zijn weggelaten met deze diagnose niet worden gecontroleerd.

| Panel | Identiteiten | Waarheid in top60 | Bestaande MRR@25 | Oracle bij vrij herordenen | Oracle bij behoud formuleposities |
|---|---:|---:|---:|---:|---:|
| Klasse 2 buiten MSG op exacte sleutel | 108 | 90 | 0,50352 | 0,83333 | 0,82407 |
| Klasse 3 buiten MSG op exacte sleutel | 108 | 70 | 0,23151 | 0,64815 | 0,64352 |
| Klasse 3 alle identiteiten | 300 | 229 | 0,36820 | 0,76333 | 0,75521 |

MSG betekent hier de gebruikte MassSpecGym-training. Buiten MSG op exacte sleutel betekent niet cataloguszwart, skeletgescheiden of onbekend aan ieder ander model. De drie rijen zijn bovendien geen disjuncte strata die bij elkaar mogen worden opgeteld.

In de klasse-3-rij van 108 identiteiten ontbreken 38 juiste structuren uit de top60. Daar kan geen herordening helpen. Bij 70 queries is de waarheid wel aanwezig; daarvan staan er acht buiten de eerste 25. De resterende afstand tussen huidige MRR en het vrije oracle-plafond is 0,41664 binnen dit stratum. De conditionele MRR, gegeven aanwezigheid, bedraagt ongeveer 0,3572. Die cijfers lokaliseren een groot rangschikkingsprobleem naast het dekkingsprobleem.

![Figuur 97.1. Ontleding van de vaste pool in gerealiseerde MRR, nog beschikbare rangschikkingsruimte en afwezige waarheid. Dit is een oracle-diagnose op hergebruikt DEV; de segmenten voorspellen geen officiële score.](figuren/fig97_dekking_rangschikking.png)

Het kleine verschil tussen vrij herordenen en behoud van formuleposities laat zien dat de theoretische ruimte in deze cache grotendeels binnen de bestaande formulegroepen ligt. Dat resultaat ondersteunt onderzoek naar spectrale isomeerdiscriminatie. Het bewijst niet dat een concreet model die ruimte kan benutten, en evenmin dat generatie overbodig is. De primaire foutanalyse moet dezelfde ontleding op een volledige, query-afgeleide productie-evaluatie herhalen.

## Aanvullende modellen en interactie

De gepaarde ontwikkelproef met multi-spectrumaccumulatie en fingerprintweging laat zien waarom de som van losse winsten geen ensemblevoorspelling is. Binnen één run veranderde W_COMP met +0,002961 voor accumulatie, +0,005135 voor fingerprintweging en +0,004932 voor beide. De interactie $I_{AB}$ is op basis van de afgeronde puntwaarden -0,003164. Bovenop fingerprintweging levert de extra accumulatie in die run dus -0,000203 op.

De klasse-effecten verschillen: de gecombineerde arm verschoof klasse 2 met -0,012658 en klasse 3 met +0,013571. Onder de alternatieve W_C2-weging was de verandering -0,004248. Daarmee zijn de veronderstelde populatiemix en de afhankelijkheid tussen klassen wezenlijk voor de gevolgtrekking. W_COMP en W_C2 zijn gevoeligheidsanalyses, geen gemeten verborgen competitiegewichten.

De gebruikte V39b/V39c-experimentbestanden bevatten daarnaast twee beperkingen. Hun bootstrap trekt klassen afzonderlijk en behoudt daardoor niet de samenhang van dezelfde identiteit tussen klassen. Bovendien verschillen de gereconstrueerde referenties tussen ontwikkelruns. Binnen-run-puntcontrasten blijven leesbaar, maar de referentie moet worden vastgezet voordat een cross-run-interactie of een smalle positieve ondergrens als bevestiging wordt gebruikt. De experiment-ID's in deze alinea zijn historische bestandsnamen en geen nieuwe officiële modelnamen.

De eerdere BIO/forward-proef geeft een tweede aanwijzing voor overlappende informatie. Op 108 exact-key non-MSG-identiteiten was ICEBERG bovenop BIO +0,003772, met een identiteitsbootstrapinterval van -0,004882 tot +0,012870. ICEBERG plus GLACIER bovenop BIO gaf +0,002073, met interval -0,009740 tot +0,013950. Deze intervallen omvatten nul. De analyse gebruikt een beperkte bestaande top60 en reconstrueert niet de volledige V33a-kandidaatroute of de oorspronkelijke top150-poort. De uitkomst rechtvaardigt een complete integratietoets; zij bevestigt geen algemene forward-winst.

## Uitvoeringsbewijs en modelbewijs

De numerieke CAS9-pariteit werd opnieuw vastgesteld nadat bleek dat een gedeeld referentiebestand door een andere ablatierun was overschreven. De nieuwe referentie gebruikte het exacte ep8-checkpoint en de geordende invoer. Op 40 queries, waarvan één een singleton, gaf de CPU/GPU-vergelijking voor de 39 informatieve queries een mediane Spearman-correlatie van 0,999968709 en een minimum van 0,998632479. De referentie en het checkpoint zijn afzonderlijk gehasht. Dit is bewijs voor een beperkte uitvoeringstoets, niet voor een nieuw generalisatieresultaat.

De FastV2-controle van de V33a-uitvoering liet een andere grens zien. De volledige CSV was niet byte-identiek. Een onafhankelijke herlezing vond dezelfde eerste keuze voor alle 400 voorbeeldqueries, dezelfde top5-sets voor alle 400 en dezelfde top25-sets voor 399. Dertien volledige geordende lijsten verschilden. Een auditveld met de tekst fast_v2_exact verandert deze uitkomst niet. Een gecombineerd vervolgmodel moet daarom als een gewijzigd volledig recept worden besproken, niet als een zuivere scorerablatie op een bewezen identieke uitvoering.

Ook deze zichtbare uitvoerverschillen begrenzen het verborgen leaderboardverschil niet. Het voorbeeldbestand en de verborgen heruitvoering bevatten niet dezelfde queries. Zichtbare uitvoercontrole is geschikt om bestandconsistentie, bronversies, invarianten en uitvoerbaarheid te toetsen. Zij is ongeschikt om zonder verborgen labels de officiële effectgrootte te berekenen.

## Wat de precisie van het klassement wel zegt

Voor een ongewogen publieke MRR over $n_{\mathrm{pub}}$ queries verandert één query die van rang $r$ naar $s$ gaat de score met

$$
\Delta L_q=\frac{1}{n_{\mathrm{pub}}}\left(\frac{\mathbf{1}(s\le25)}{s}-\frac{\mathbf{1}(r\le25)}{r}\right).
$$

Bij een ontbrekende identiteit stellen we de rang oneindig en de bijbehorende term nul. Een overgang van rang 1 naar afwezig heeft grootte $1/n_{\mathrm{pub}}$; van rang 1 naar 2 de helft daarvan. Dit is een maximale bijdrage van één query, geen kleinste mogelijke scorestap. De overgang van rang 24 naar 25 heeft slechts grootte $1/(600n_{\mathrm{pub}})$. De drie getoonde decimalen zijn bovendien een afzonderlijke afrondingsconventie. Het exacte aantal publiek gescoorde verborgen queries is in deze analyse niet vastgesteld.

Een kleine totaaldelta kan dus uit weinig grote rangwisselingen of uit veel kleine wisselingen bestaan. Zonder de verborgen scorevector identificeren we die verdeling niet. Evenmin mag ieder klein negatief resultaat automatisch als ruis worden weggewuifd. De systematische richting van meerdere vooraf vastgelegde fouten, gekoppeld aan hun ontwikkelopzet, blijft relevante informatie voor de volgende proef.

De vier afgeronde toevoegingen aan de V33a-lijn geven inmiddels geen officiële verbetering. Dat versterkt de praktische noodzaak om ontwikkelwinst op de volledige keten te bevestigen. Het vormt geen geïsoleerde causale ontleding: V39c combineert meerdere aanpassingen, en de vaak genoemde ontwikkelwinst +0,00606 betrof de afzonderlijke EmpBayes-arm, niet het volledige gezamenlijke inzendingsrecept. De officiële score 0,379 mag daarom niet worden gebruikt om één van die onderdelen afzonderlijk te waarderen.

De reproduceerbaarheidsaudit van 3 december begrenst daarnaast de claim dat alle gewichten en assets volledig opnieuw kunnen worden opgebouwd. De genoemde ontbrekende Git-registratie van trainingscode, derdepartijherkomst van cache en cohortselectie en rollende upstreambronnen blijven open punten. De scoretabel bewijst daardoor de waargenomen competitieuitkomst, maar geen afgeronde audit van onafhankelijke bronherkomst of hertrainbaarheid.

## Bevestiging van de volgende integratie

De vervolgstap is een vooraf bevroren productie-evaluatie met minimaal vier gepaarde armen: bestaande route, alleen aanvullende kandidaten, alleen aanvullende rangschikking en beide. Zij meet volledige poolrecall, Recall@25, top1, MRR@25, foutoverlap, nieuwe juiste identiteiten en regressies. Formule- en adductinferentie blijven onderdeel van de keten. Geen primaire query krijgt de ware formule, een geïnjecteerde waarheid of bijzondere documentatiekenmerken.

Alle spectra en klassen van een identiteit worden gezamenlijk gebootstrapt. De training van de referentie, de inverse encoder, de molecuultoren, de generator en het forwardmodel krijgt een aantoonbare uitsluitcontrole. Een catalogue-masked cohort en een scaffold-disjoint cohort beantwoorden verschillende generalisatievragen en worden apart gerapporteerd. De huidige niet-MSG-cache vervangt geen van beide.

Een formulebegrensde generator wordt eerst beoordeeld op geldigheid en nieuwe exacte identiteiten bij een totaal voorstelbudget, inclusief dubbele, ongeldige en afgebroken voorstellen. Forwardgestuurde correctie wordt vergeleken met evenveel extra onafhankelijke monsters en willekeurige toegestane wijzigingen. De eerder gemeten generatiepilots leverden nog nul massa-geaccepteerde voorstellen. De architectuur is daarom een onderzoeksroute, geen gevestigde productieverbetering. DiffMS en de actuele MS-GPT-versie bieden mechanismen om te toetsen; hun bekende-formulebenchmarks zijn geen directe voorspelling van CASMI.

## Conclusie

Het gezamenlijke bewijs ondersteunt één heldere onderzoeksvolgorde. Kandidaten moeten bereikbaar worden zonder gunstiger labels of herkomstkenmerken dan de productie heeft. Aanvullende modellen moeten daarna aantoonbaar andere rangfouten oplossen op dezelfde queries. Pas een bevestigde verbetering van het volledige recept, binnen hetzelfde meetcontract en met gemeten middelengebruik, motiveert promotie. De officiële uitkomst en het gecontroleerde experiment blijven daarbij verschillende bewijssoorten.

Het hoogste bevestigde publieke resultaat van deze herziening is 0,385. Een niveau van 0,57 is geen afleiding uit de huidige ontwikkelwinsten. De vaste-pooldiagnose geeft wel een concrete reden om isomeerdiscriminatie en generatie gezamenlijk te onderzoeken. Daarmee volgt de volgende stap uit de gemeten foutstructuur, in plaats van uit de optelsom van modelnamen.

## Herleidbare bronnen van de synthese

De officiële rijen zijn gekoppeld aan hun Kaggle-referenties in het voorwerk en aan de geauthenticeerde uitlezing in het herzieningsverslag. De capaciteitsdiagnose is vastgelegd in reports/fusion_capacity_20261202/capacity_audit.json, broncommit 25546e7. De interactiecontrole staat in interaction_meta_audit.json in dezelfde map. De BIO/forward- en ep8-pariteitsproeven staan in reports/reviews/codex_submission_20261201. De FastV2-vergelijking gebruikt de oorspronkelijke V33a-CSV met SHA-256 251c145e en de controle-CSV met SHA-256 8b7ce193; dit zijn afgekorte herkenningscodes, de volledige hashes staan in het bewijsregister.

Methodologische literatuur: [DiffMS](https://proceedings.mlr.press/v267/bohde25a.html) beschrijft formulebegrensde graafgeneratie; [MS-GPT v2](https://arxiv.org/abs/2607.23607v2) bespreekt de mismatch tussen berekende en voorspelde fingerprints; [MassSpecGym in the Wild v2](https://arxiv.org/abs/2606.19624v2) analyseert blootstelling, shortcuts en metriekafwijkingen. Deze bronnen motiveren controles en architectuurkeuzen. Hun benchmarkuitkomsten worden hier niet als eigen gemeten resultaten gerapporteerd.
