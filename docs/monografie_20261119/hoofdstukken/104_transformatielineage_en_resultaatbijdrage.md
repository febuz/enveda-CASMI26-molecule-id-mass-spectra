# Transformatielineage en de bijdrage aan het resultaat

## Een lineage die de verandering verklaart

Dataprovenance beschrijft oorsprong en rechten. Transformatielineage legt daarnaast vast welke bewerking een asset of voorspelling verandert. Een effectrecord verbindt die bewerking met een bevroren vergelijking. Deze drie onderdelen zijn nodig om te bepalen of een stap aantoonbaar helpt, uitvoer mogelijk maakt of slechts theoretisch gemotiveerd is.

Het actuele register staat in `reports/transformation_lineage_20261123/lineage.json`. Het is op 23 november opnieuw opgebouwd met officiële inzendingsreferenties en hun scores uit Kaggle. Iedere veranderingsrelatie heeft een baseline, kandidaat, operatie, kernelversie, inputverwijzingen en een hash van het indieningsbewijs. Het gekoppelde graph-bestand bevat dezelfde relaties in machineleesbare vorm. De bronnen zijn getraceerd op referentieniveau; volledige versiegebonden herhashing van alle remote inputbytes blijft een aanvullende controle.

![Figuur 104.1. Waargenomen publieke scoreverschillen tussen pipelineversies. Pijlen geven een gedocumenteerde versie-ingreep aan. Zij bewijzen geen afzonderlijk causaal effect van iedere interne bewerking.](figuren/lineage104_results.png)

## De geobserveerde transformaties

| ID | Baseline naar kandidaat | Transformatie | Publiek verschil in MRR@25 | Bewijsstatus |
|---|---|---|---|---|
| TR-V10 | V9 naar V10 | Eenstaps kandidaatuitbreiding met ouderprior | +0,021 | Positief totaalcontrast, mediatorbijdragen nog niet geïsoleerd |
| TR-V11 | V10 naar V11 | Harde poort op bibliotheekgelijkenis | −0,006 | Negatief totaalcontrast op openbaar beoordelingsdeel |
| TR-V12 | V10 naar V12 | Eigen PubChem-retrieval met prefilter | +0,007 | Hoogste publieke score, eigen X7-promotiegrens niet gehaald |
| TR-V13 | V10 naar V13 | Nulprior voor gegenereerde kandidaten | +0,001 | Klein verschil met onbesliste algemene betekenis |

De grootste van deze positieve verschillen hoort bij toevoeging van uitbreiding en ouderprior samen. Die ingreep verandert de kandidaatset en daarmee ook de concurrentie, featureverdeling en normalisatie. Het verschil mag niet geheel aan één gevonden molecuultype worden toegeschreven zonder gepaarde foutgegevens. Het kleine V13-verschil is evenmin bewijs dat ouderinformatie universeel schadelijk is.

## Transformaties zonder bewezen nauwkeurigheidswinst

| Stap | Input en output | Direct aantoonbare functie | Nog vereiste effectmeting |
|---|---|---|---|
| Adductparser | Annotatie en precursor naar neutrale massa | Geldige massapoort op ondersteunde ionvormen | Gecontroleerde vergelijking bij parserwijzigingen |
| Canonicalisatie | Structuurtekst naar metric-identiteit | Deduplicatie en vergelijkbaarheid | Aliasgevallen tegen gepinde metric |
| Piekcuratie | Ruwe pieken naar modelinvoer | Verwijdering of normalisatie volgens contract | Behoud van diagnostische informatie onder bronshift |
| Fragmentfeatures | Structuur en spectrum naar verklaringsmaten | Kandidaatgebonden bewijs voor de ranker | Ablatie met vast kandidaatvenster |
| Fingerprintencoder | Spectrum naar bitkansen | Probabilistische structurele representatie | Foldveilige gepaarde RMSE- en rangmeting |
| Broncontrole | Registry naar toelaatbaarheidsaudit | Blokkade van onbekende of uitgesloten bronverklaringen | Volledige asset-byte- en pretrainingaudit |
| OOM-adaptieve batching | Batchgrootte naar uitvoerbare inferentie | Kleinere batches bij geheugenuitval | Numerieke pariteit en remote uitvoercontrole |

Een transform die fouten voorkomt kan essentieel zijn zonder hogere MRR dan een reeds correcte baseline te geven. Lineage kent daarom afzonderlijke velden voor functionele noodzaak, nauwkeurigheid, robuustheid, kosten en toelaatbaarheid. De pipeline mag deze dimensies niet tot één ongedefinieerde kwaliteitswaarde reduceren.

## Effectrecord en sleutels

Een TransformVersion krijgt `transform_id`, codehash, configuratiehash en schema-in/schema-uit. Een TransformExecution koppelt die versie aan een run en de exacte input- en outputassets. Een EffectComparison koppelt twee uitvoeringen aan dezelfde evaluatiepopulatie, dezelfde metriek en een vooraf beschreven estimand. Deze entiteiten zijn uitbreidingen van het logische model in hoofdstuk 102; het huidige JSON-register implementeert een eerste beperkte versie.

Voor een gepaarde vergelijking berekenen we per identiteit $d_i=RR_i^{nieuw}-RR_i^{basis}$. De gemiddelde bijdrage is $\overline d=N^{-1}\sum_i d_i$. Een bootstrap op identiteit en een gevoeligheidsanalyse op scaffold beschrijven de onzekerheid van die populatie. Het openbare Kaggle-gemiddelde geeft zulke individuele uitkomsten niet vrij en kan dit interval niet vervangen.

De bronmetadata moeten onderscheid maken tussen commituitvoer en de verborgen platformrerun. Het receipt bevat de hash van de zichtbare commitexport en een commit-audit met eventuele fallbacks. Die hash mag niet worden gepresenteerd als zelf waargenomen hash van de verborgen beoordelingsuitvoer. Het officiële score-record blijft het bewijs voor die afzonderlijke beoordeling.

## Een voorbeeld van bruikbare effectlineage

Stel dat een grotere catalogus honderd extra correcte kandidaten oplevert, maar de ranker vijftig eerder correcte kandidaten omlaag plaatst. Het transformrecord vermeldt de extra dekking. Het effectrecord vermeldt het netto rangresultaat. De kandidaat-origin-relaties maken zichtbaar uit welke bron de nieuwe kandidaten kwamen. Alleen de combinatie van deze gegevens helpt kiezen tussen uitbreiding, een beter prefilter of verbeterde rangschikking.

Dezelfde lineage ondersteunt verwijdering van een uitgesloten bron. Alle afhankelijke kandidaatsets, features, checkpoints, voorspellingen en claims moeten dan worden gevonden. Een nieuw resultaat na herbouw krijgt nieuwe hashes en een eigen effectvergelijking. Zo kan governance direct worden gekoppeld aan modelontwikkeling.
