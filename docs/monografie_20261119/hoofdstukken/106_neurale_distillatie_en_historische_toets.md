# Neurale distillatie en een historische CASMI toets

## Welke vervanging wordt onderzocht

Een klein neuraal studentmodel kan proberen een dure kandidaat-rangschikker te benaderen. Dat is kennisdistillatie: de score of rangverhouding van een leraar wordt een aanvullend trainingsdoel. Het vervangen van de scorer bespaart alleen de kosten van die scorer. Als dezelfde dure fingerprint- en fragmentfeatures nog moeten worden gegenereerd, blijven hun kosten bestaan. Een echte versnelde route vereist daarom ook een scheiding tussen goedkope querykenmerken en optioneel berekende kenmerken.

kNN is een buurzoekmethode en geen neurale architectuur. Een CNN veronderstelt een zinvolle lokale structuur in de invoer. Naburige m/z-bins kunnen zo'n structuur bieden, maar willekeurig naast elkaar geplaatste tabelkolommen niet vanzelf. Een RNN veronderstelt een gespecificeerde volgorde; gesorteerde fragmentpieken zijn geen gemeten tijdsverloop. Voor de eerste tabulaire distillatieproef wordt daarom een MLP met lagen 64 en 32 gekozen. CNN- of sequentiële alternatieven vereisen een apart spectrumcontract.

De broncode `experiments/neural_distillation_20261123/student.py` verdeelt TRAIN-identiteiten met SHA-256 in twee helften. Iedere LambdaRank-leraar voorspelt uitsluitend de andere helft. Deze uitgesloten voorspellingen vormen de teacher-targets voor de student. De learner gebruikt acht vaste epochs, een bovengrens van duizend TRAIN-identiteiten en een vooraf gekozen combinatie van scorebenadering en kandidaatlabelverlies. Een vaste ensemblearm mengt 80 procent basisscore met 20 procent studentscore na beschreven groepsnormalisatie. Deze code is een ingediende remote GPU-proef, geen bewezen verbetering. De onafhankelijke uitsluiting van alle upstream modellen en het bekende ontwikkelpanelprobleem blijven afzonderlijke voorwaarden.

## Covariantie en conditionele foutcorrelatie

Diversiteit wordt gemeten in fouten op dezelfde, toegestane evaluatievragen. Voor methode j is bijvoorbeeld e_ij gelijk aan één minus de wederkerige rang van de juiste kandidaat. De covariantie tussen e_ij en e_ik beschrijft of methoden op dezelfde vragen moeite hebben. Een lage scorecorrelatie kan door een andere schaal ontstaan en is daarom onvoldoende om ensemblewinst te voorspellen. We tellen ook discordante successen, beschadigde top-1-antwoorden en netto MRR-verandering.

Een conditionele correlatie kan worden uitgesplitst naar bron, polariteit, massa, kandidaatenaantal of verstoring, mits die strata vooraf zijn bepaald en voldoende onafhankelijke identiteiten bevatten. Het label wordt alleen voor de foutmeting gebruikt. De router ziet bij inferentie geen klasse die uit het juiste antwoord is afgeleid.

Een Dynamic Conditional Correlation-model uit de tijdreeksanalyse heeft geordende residualen en een expliciete conditionele covariantiedynamiek nodig. Een willekeurige volgorde van CASMI-moleculen levert die structuur niet. De huidige proef rapporteert daarom gestratificeerde foutcovariantie en foutcorrelatie, geen zogenaamd gemeten DCC. Een latere stream met echte acquisitievolgorde en instrumentdrift kan een afzonderlijke DCC-hypothese rechtvaardigen.

## Jev en lokale beslisroutes

De officiële TypeSafe-documentatie beschrijft Jev als een model voor getypeerde beslissingen via een API. Een ondersteunde lokale gewichtuitvoering is in deze broncontrole niet vastgesteld. Daarmee is Jev nog geen uitvoerbaar onderdeel van de offline Kaggle-rerun. Het kan als externe onderzoekshypothese worden vergeleken met een kleine lokale router, maar leveranciersclaims tegenover taalmodelworkflows bewijzen geen voordeel tegenover native LightGBM. Bronnen: https://docs.typesafe.ai/models.md en https://docs.typesafe.ai/confidence.md.

De confidence van een Choice-antwoord wordt uit de aangeboden waarschijnlijkheidsverdeling afgeleid. Het is geen tweede, onafhankelijke correcte-antwoordmeting. Kalibratie op ons chemische domein, dekking en selectieve fout moeten afzonderlijk worden onderzocht. Een eventuele lokale student die leert van externe teacher-uitvoer vraagt bovendien een bron- en wedstrijdregelreview.

## CASMI 2022 als retrospectieve vergelijking

Op 23 november zijn de actuele officiële CASMI-pagina's teruggevonden onder https://fiehnlab.ucdavis.edu/resources/revisiting-casmi. De historische taak gebruikt één beste antwoord en exacte vergelijking van het eerste InChIKey-blok. Priority en bonus blijven gescheiden; uitdagingen 81, 282, 432 en 476 tellen volgens de organisatoren niet mee. De FAQ bevestigt ook dat een uitdaging niet noodzakelijk beide polariteiten heeft. Dit verschilt van een moderne querygroepering en van MRR met 25 kandidaten. Bronnen: https://fiehnlab.ucdavis.edu/resources/revisiting-casmi/faq en https://fiehnlab.ucdavis.edu/resources/revisiting-casmi/results.

De historische evaluator vergelijkt onze bevroren baseline, dezelfde baseline met een vast LLM-rerankprotocol en oorspronkelijke inzendingen. Alle geldige uitdagingen vormen de primaire noemer; niet beantwoorden telt als onjuist. Een secundaire vergelijking gebruikt alleen gezamenlijk beantwoorde vragen. Het aantal juiste antwoorden en het percentage bij gedeeltelijke deelname mogen geen onderling uitwisselbare winnaarsdefinitie worden.

`experiments/casmi2022_historical_20261123/evaluate.py` berekent top-1, gepaarde verschillen, een identiteitsbootstrap en een exacte tweezijdige McNemar-toets. MRR@25 wordt uitsluitend aanvullend berekend en niet tegenover een historisch top-1-percentage geplaatst. De invoer bewaart de gekozen identiteitconventie; modern tautomeercanonicaliseren mag de historische sleuteldefinitie niet ongemerkt vervangen. Kleine synthetische fixtures controleren uitsluitingen, dubbele ID's, ontbrekende antwoorden en de afwijkende top-1/MRR-noemer. Dat is uitvoerbewijs voor de evaluator, geen resultaat op echte CASMI 2022-spectra.

Het T4-notebook is geplaatst in de Drive van ehhauwert@gmail.com: https://colab.research.google.com/drive/1xIRdbzd-Fy-xRNJXd4U5vRtvBuKAvz8L. De officiële bronmappen en historische inzendingen zijn via de Drive-koppeling onder de afzonderlijk geverifieerde account develuse@gmail.com geïnventariseerd. De antwoordkey is nog niet als modelinvoer gelezen. De eerste notebookversie bevat de hardwarecheck, bronmetadata-download en evaluator, maar de spectra-ingestie, productieadapter en toegestane LLM-gewichten zijn nog open. Een actieve Colab-GPU of modelresultaat is hiermee niet aangetoond.

## Welke superioriteitsclaim mogelijk is

Een hoger aantal juiste structuren kan aantonen dat een specifieke versie op dezelfde historische taak beter scoort dan een bepaalde gepubliceerde inzending. Het bewijst niet dat alle deelnemers algemeen worden overtroffen. Nieuwere catalogi, bekende oplossingsstructuren en onbekende LLM-pretrainingblootstelling kunnen de vergelijking beïnvloeden. Het weglaten van een uitdaging-ID uit de prompt voorkomt een eenvoudige antwoordzoekroute, maar verwijdert geen mogelijk geheugen in het model.

Voor de LLM-arm worden prompt, checkpoint, kandidaatset, generatieparameters en decodeerregels vooraf vastgelegd. Alleen spectra, toegestane metadata en anonieme kandidaat-ID's met structuurinformatie worden aangeboden; historische antwoorden en webzoeken zijn uitgesloten. Ongeldige uitvoer valt terug op de baseline en wordt geteld. De analyse onderscheidt lookupbare structuren, aantoonbaar uitgesloten identiteiten en onbesliste blootstelling. Zonder die scheiding blijft de uitkomst een retrospectieve systeemprestatie, geen schoon bewijs voor ongeziene chemische generalisatie.
