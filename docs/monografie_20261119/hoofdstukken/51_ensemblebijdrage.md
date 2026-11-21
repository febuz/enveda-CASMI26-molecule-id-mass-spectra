# Hoeveel draagt elk onderdeel van het ensemble bij?

We vergelijken op hetzelfde molecuul wat er gebeurt wanneer een scoreterm wordt toegevoegd of weggelaten. De kandidaten, het ontwikkelpaneel, de drempel voor een bibliotheekmatch en de productiegewichten liggen daarbij vast. De primaire maat is de verandering in MRR@25. Een stof die ontbreekt in de kandidatenlijst krijgt bij elke variant een nul.

De referentie rangschikt op overeenkomst met verwante spectra. Drie schakelaars voegen de getrainde rangschikker toe aan deze referentie, activeren de directe bibliotheekmatch en voegen de documentatiefrequentie uit PubChem toe. Alle acht combinaties worden doorgerekend. Voor iedere schakelaar middelen we de marginale bijdrage over alle zes mogelijke toevoegvolgorden. Deze Shapley-waarden tellen op tot het verschil tussen de volledige rangschikking en de referentie. De extra vergelijking met het volledige ensemble minus één onderdeel laat zien wat er bij daadwerkelijke verwijdering verloren gaat. Een gedeelde informatiebron kan verschillende termen beïnvloeden. De proef meet daarom de bijdrage van de scoreterm gegeven de overige beschikbare informatie.

Alle onzekerheidsintervallen volgen uit gepaarde hersteekproeven op molecuulniveau. Eerst middelen we de beschikbare klassen en de schone en verstoorde waarnemingen binnen iedere identiteit. We rapporteren daarnaast elke klasse en conditie afzonderlijk. De historische selectie van het ontwikkelpaneel begrenst de interpretatie. Het protocol omvat top-1 en recall@25. Een fingerprint-RMSE vraagt voorspelde bitkansen die in deze rangschikkingspanelen ontbreken.

## Bijdrage op 300 natuurproducten

De referentie behaalde 0,4088 MRR@25 op de opgeslagen ontwikkelpanelen. Het volledige V5-ensemble behaalde 0,4985. De kans op een juiste eerste positie steeg van 31,58% naar 38,50%. De fractie met een juiste structuur in de eerste 25 steeg van 70,64% naar 82,61%. Elk van de 300 moleculen weegt even zwaar. De simulatie met een onafhankelijke bibliotheekmeting was voor 150 moleculen beschikbaar. De andere twee simulaties omvatten alle 300 moleculen. Die mengverhouding bepaalt mede de hier gemeten opbrengst.

| Onderdeel | Shapley-bijdrage MRR | 95%-interval | Verlies bij weglaten uit V5 |
| --- | --- | --- | --- |
| Getrainde rangschikker in de fusie | +0,0618 | +0,0314 tot +0,0924 | 0,0801 |
| Voorrang bij directe bibliotheekmatch | +0,0022 | −0,0064 tot +0,0108 | 0,0024 |
| Documentatiefrequentie PubChem | +0,0256 | +0,0162 tot +0,0361 | 0,0339 |

De referentie op basis van analoge spectra heeft ook binnen de volledige combinatie zelfstandige waarde. Het verwijderen van haar expliciete scoreterm kostte 0,0226 MRR (95%-interval 0,0112 tot 0,0343). De getrainde rangschikker kreeg daarbij nog steeds zijn bestaande invoerkenmerken. Deze aanvullende vergelijking valt buiten de optelling van de drie Shapley-waarden.

De kleine gemiddelde opbrengst van de directe bibliotheekmatch verbergt een verschil dat van belang is voor gebruik op onbekende stoffen. Bij schone spectra met een afzonderlijke referentiemeting van dezelfde structuur voegde de voorrangsregel 0,2404 MRR toe. Na verwijdering van spectra van de juiste identiteit kostte deze regel 0,0503 MRR. Na aanvullende verwijdering van sterk gelijkende referenties kostte zij 0,0330 MRR. Onder verstoring waren de drie verschillen respectievelijk +0,1768, −0,0372 en −0,0260. De echte identiteit bepaalt de klasse achteraf en is voor een onbekend spectrum onbeschikbaar. Een toekomstige beslisregel moet de kwaliteit van de match daarom vooraf inschatten met waarneembare informatie, bijvoorbeeld het verschil tussen de twee beste referentiescores. Een aparte evaluatie moet vervolgens uitwijzen hoeveel juiste treffers zo behouden blijven.

Bron van de meetgegevens is Kaggle CPU-run develuse/casmi26-v5-ensemble-attribution, versie 1. De replay gebruikt opgeslagen kandidaat- en modelscores. Publieke pretraining en historische selectie van deze panelen maken een nieuwe bevestigingsset nodig voor uitspraken over generalisatie.

## Extra fragmentbewijs bij een zwakke bibliotheekmatch

Kaggle CPU-run develuse/casmi26-v5-fragment-attribution, versie 2, vergeleek V5 met één vooraf gekozen wijziging. Wanneer geen kandidaat een directe matchscore van 0,70 haalde, kreeg iedere kandidaat een toeslag voor de verklaarde piekintensiteit na één bindingsbreuk of twee ringbindingsbreuken. Een overeenkomst na twee breuken telde voor 60%. De binnen de kandidatenlijst gestandaardiseerde fragmentscore werd begrensd op −2 tot +2 en kreeg gewicht 0,25. Deze regel was actief bij 1.178 van de 1.500 combinaties van molecuul, klasse en conditie.

| Maatstaf | V5 | V5 met fragmentbewijs | Gepaard verschil en 95%-interval |
| --- | --- | --- | --- |
| MRR@25 | 0,49847 | 0,51022 | +0,01175 (+0,00481 tot +0,01988) |
| Top-1 | 38,50% | 40,44% | +1,94 procentpunt (+0,78 tot +3,36) |
| Recall@25 | 82,61% | 82,92% | +0,31 procentpunt (−0,22 tot +1,14) |

Na middeling per molecuul verbeterden 47 identiteiten, verslechterden 28 en bleven 225 gelijk. Zonder referentiespectrum van de juiste identiteit was de MRR-winst +0,0119 op schone en +0,0109 op verstoorde spectra. Met verdere uitsluiting van sterk gelijkende structuren bedroeg die winst +0,0099 en +0,0158. Voor schone spectra met een bekende bibliotheekreferentie was het verschil −0,0002. De deelgroepen bevatten herhaalde waarnemingen van dezelfde moleculen.

De CPU-berekening op de reeds beschikbare kenmerken duurde 4,7 seconden. Dit cijfer omvat alleen de replay. Bij inferentie uit ruwe spectra komt daar het berekenen van kandidaatfragmenten bij. De variant komt op basis van deze uitkomsten in aanmerking voor de vooraf geplande bevestigingsvergelijking. De relatieve winst van 2,36% geldt voor dit ontwikkelpaneel. De productie-invloed op runtime en de score op nieuwe moleculen staan nog open.
