# NIST uitsluiten en leren van CASMI 2022

## Gelijke toegang en de NIST-contingency

Op 23 november bepaalt de opdrachtgever dat commerciële NIST-data rechtstreeks buiten de competitiepipeline blijven, omdat andere deelnemers geen gelijke toegang hebben. Deze projectkeuze omvat ook afgeleide spectra, zoekindexen, embeddings en modellen waarvan NIST-blootstelling niet kan worden uitgesloten. Toegankelijkheid van een checkpoint zegt onvoldoende over de herkomst van zijn training. De algemene Kaggle-regels vragen beoordeling van beschikbaarheid van externe data en tools. Het strengere NIST-verbod in dit project volgt tevens uit de expliciete opdracht en wordt afzonderlijk vastgelegd. [Kaggle-regels](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules)

Bij een onverwachte NIST-afhankelijkheid wordt het bestand met zijn afgeleiden geblokkeerd voor verdere modelkeuze en indiening. De bronhash, getroffen componenten en eerdere inzendingen worden onderzocht. Herstel bestaat uit herbouw met toegestane bronnen en herhaling van de bevroren vergelijking. Een achteraf verwijderd bestand maakt eerdere resultaten niet automatisch vrij van die invloed. De incidentregistratie blijft daarom onderdeel van het onderzoek.

Een onderscheid vraagt aandacht. De naam `MassBank_NISTformat.msp` kan de tekstindeling van een openbaar MassBank-bestand beschrijven. Die naam alleen bewijst geen commerciële NIST-herkomst. Het concrete bronrecord, de release en de licentie moeten worden gecontroleerd. Omgekeerd wordt commerciële broninhoud door omzetting naar een ander formaat geen vrij beschikbare nieuwe meting.

## Eigen datasets openbaar beschikbaar maken

De eigen Colab-assets en NAS-uitvoer zijn op verzoek voor openbare toegang vrijgegeven, met metadata die de afhankelijkheid van de wedstrijdvoorwaarden en de validatiebeperkingen beschrijven. De publicatiereceipts staan onder `reports/publication_20261123`. De NAS-checkpoints behouden hun productiestatus en lege uitsluitlijst. Publicatie maakt hun interne validatieresultaten niet onafhankelijk.

Dit is de eerste gecontroleerde publicatietranche. Eigen aanvullende producten in private Kaggle-kerneluitvoer, waaronder grote catalogus- en uitbreidingslagen, vragen nog een eigen publicatiepakket met licenties, bronmanifesten en herkomstcontrole. Het bestaan van openbare brondata geeft niet vanzelf het recht alle afgeleide bestanden onder een nieuwe licentie te plaatsen. De private onderzoeksrepository blijft het werkarchief.

## De historische proef van 2022

CASMI 2022 biedt een bruikbare aanvullende taak voor chromatografie, adductinterpretatie en preprocessing. De organisatoren boden 500 doelen aan in twee groepen van 250, met ruwe LC-MS/MS in positieve en negatieve ESI, precursorinformatie en retentietijd. De officiële pagina meldt correcties voor uitdagingen 81, 282, 432 en 476. Die correcties horen in ieder afgeleid evaluatiemanifest. De historische taak vroeg het beste antwoord; vergelijking met MRR@25 vraagt daarom een nieuwe evaluatie met dezelfde metriek. [Officiële CASMI-pagina](https://www.fiehnlab.ucdavis.edu/casmi), [FAQ](https://www.fiehnlab.ucdavis.edu/casmi/casmi-faq)

De resultaten onderscheiden adducten, elementformules, structuurklassen en tweedimensionale structuren. De pagina noemt zestien deelnemersgroepen en verwijst naar methodesamenvattingen, ingediende antwoorden en workshopmateriaal. In de structuurresultaten staan voor Rutz en Nothias elk 58 juiste structuren uit 228 pogingen en voor Dührkop 57 uit 222. Dit voorkomt dat een beschrijving van deelname aan 228 uitdagingen wordt gelezen als 228 juiste identificaties. [Officiële resultaten](https://www.fiehnlab.ucdavis.edu/casmi/casmi-2022-results)

## Welke vernieuwingen en integraties relevant zijn

Een contemporain deelnemersverslag beschrijft een combinatie van SIRIUS, GNPS-bibliotheekzoeken, organismemetadata, LOTUS en taxonomische prioritering. De relevante vernieuwing voor ons is de integratie van chemische en biologische context bij kandidaatselectie. De beschreven software bestond deels al vóór de wedstrijd. We schrijven het ontstaan ervan daarom niet toe aan CASMI 2022. Het verslag noemt ook de bredere omgeving van fingerprint-, klasse- en betrouwbaarheidsvoorspelling. [Deelnemersverslag in CHIMIA](https://access.archive-ouverte.unige.ch/access/metadata/ed7dc7c9-89eb-444a-895f-f896f650d0a1/download)

Een eenvoudig voorbeeld verduidelijkt de hypothese. Twee kandidaten kunnen vergelijkbare fragmenten hebben, terwijl één stof vaak bij een bekende biologische bron is aangetroffen. Broninformatie kan de rangorde veranderen als zij al vóór identificatie uit een onafhankelijke meting beschikbaar is. De bron achteraf uit de juiste structuur afleiden en vervolgens als voorspeller terugvoeren zou de evaluatie vertekenen. Taxonomie wordt daarom alleen getest met labelblinde invoer en validatie waarbij biologische bronnen tussen splitsingen gescheiden blijven.

De methodemappen die de organisatoren linken zijn geïnventariseerd. De afzonderlijke Drive-write-ups zijn in deze ronde nog niet inhoudelijk uitgelezen. Ze krijgen de status gekoppeld maar inhoudscontrole open. Het contemporaine deelnemersverslag en de officiële tabellen ondersteunen de bovenstaande beperkte beschrijving.

## Onderzoeksprotocol voor hergebruik

Eerst controleren we de toestemmingen voor gebruik en herpublicatie van de oorspronkelijke bestanden. De geraadpleegde pagina's bevatten publieke downloadverwijzingen, maar leverden in deze ronde geen expliciete herdistributielicentie op. We publiceren daarom nog geen afgeleid CASMI2022-datapakket. Daarna worden spectra, bekende correcties, precursoren, polariteit, adduct en retentiemethode geïnventariseerd en gehasht.

Vervolgens controleren we identiteiten en spectrumoverlap met onze training, bibliotheken, catalogi en modelpretraining. Omdat de antwoorden inmiddels openbaar zijn, kan CASMI 2022 alleen een prospectieve bevestiging zijn wanneer alle keuzes vooraf zijn bevroren en de relevante modelblootstelling is vastgelegd. Anders is het een historische ontwikkelbenchmark. Bekende bibliotheektreffers en werkelijk ongeziene identiteiten krijgen afzonderlijke noemers.

Drie proeven zijn geschikt na die controle. De eerste vergelijkt bibliotheekretrieval met dezelfde rangschikker zonder bibliotheekinformatie. De tweede voegt gekalibreerde retentie-informatie toe als de meetmethode bekend is. De derde onderzoekt bron- en taxonomieprioren met bron-disjuncte splitsingen. Iedere proef rapporteert top-1, MRR@25, kandidaatrecall, foutklassen en onzekerheid. De uitkomst kan aanwijzen welke informatie ontbreekt in onze CASMI2026-route, zonder historische percentages rechtstreeks als actuele scorevoorspelling te gebruiken.
