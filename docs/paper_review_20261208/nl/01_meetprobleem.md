# 1. Meetprobleem en doelidentiteit

## 1.1 Het inverse probleem

Een tandem-massaspectrum is een onvolledige waarneming van ionen die uit een molecuul kunnen ontstaan. De moleculaire graaf beschrijft atomen en bindingen; een conformatie voegt ruimtelijke coördinaten toe. Geen van beide beschrijft op zichzelf het hele experiment. Adduct, lading, protoneringsplaats, botsingsenergie, instrumentrespons en mogelijke co-isolatie beïnvloeden de waarneming. Structuuropheldering vraagt daarom een verzameling hypotheses met onzekerheid. Verschillende structuren kunnen binnen de meetresolutie sterk vergelijkbare spectra opleveren.

MassSpecGym onderscheidt molecuulretrieval, nieuwe structuurgeneratie en spectrumvoorspelling. Het is een benchmark met software, geen afzonderlijk rankingmodel. In onze architectuur genereert een retriever of M7 kandidaten, voorspellen aanvullende modellen kenmerken of spectra, en ordent de rangschikker de kandidaten. Deze rollen moeten afzonderlijk worden geëvalueerd [R1].

## 1.2 Twee doelen, twee identiteiten

Claim C01. Het vastgelegde projectcontract gebruikt RDKit 2026.03.3: stereochemie verwijderen, de tautomeer canonicaliseren en vervolgens de eerste veertien tekens van de InChIKey vergelijken. De officiële uitvoer bevat maximaal 25 verschillende metrische sleutels per molecuul. De implementatie van dit contract blijft aan de exacte release gebonden; deze paper vervangt geen versiegebonden uitvoeraudit.

Daarnaast wil het project de volledige isomerische SMILES correct reconstrueren. Bewaar daarvoor de oorspronkelijke bron-SMILES, een canonieke isomerische SMILES en een eigen volledige structuuridentiteit. Gebruik de metrische sleutel als groepssleutel, niet als vervanging van de oorspronkelijke structuur. Tautomeren, protoneringstoestanden en conformeren krijgen eigen gekoppelde toestanden. Een ongespecificeerd stereocentrum is niet hetzelfde als een experimenteel bepaalde configuratie.

Claim C02. Stereobehoud voorkomt informatieverlies, maar bewijst geen stereochemische identificeerbaarheid. Enantiomeren zijn in gewone achirale MS/MS doorgaans niet te onderscheiden. Diastereomeren kunnen verschillen, zonder garantie dat een bepaald experiment voldoende informatie bevat. Als chiraal bewijs ontbreekt, moet de uitvoer die onzekerheid behouden. De stereo-ongevoelige wedstrijdmetriek en volledige-structuurcorrectheid worden afzonderlijk gerapporteerd [R5].

## 1.3 Operationele klassen

Wij gebruiken drie onderzoekscondities. In conditie 1 is een referentiespectrum van de ware identiteit beschikbaar uit een toegestane andere bron. In conditie 2 zijn zulke spectra verwijderd, terwijl de ware structuur nog in een bevroren catalogus kan staan. In conditie 3 worden bovendien nabije referentieanalogen verwijderd. Binnen die derde conditie rapporteren we apart of de ware structuur überhaupt in de catalogus aanwezig is.

Claim C03. Deze onderzoekscondities zijn geen rechtstreeks waarneembare verborgen wedstrijdlabels. Een populariteit van nul is geen bewijs van een onbekende of nieuwe structuur. Ook lage bibliotheekovereenkomst bewijst dat niet. Bronversie, uitsluitingsregels, gelabelde identiteit en catalogusaanwezigheid bepalen de conditie. Een router mag alleen beschikbare meetkenmerken gebruiken en behoudt een algemene route bij twijfel.

## 1.4 Meetniveau

Een molecuul kan meerdere spectra hebben. Scores kunnen per spectrum ontstaan, maar de finale ranglijst en primaire evaluatie worden per molecule_id opgebouwd. Replicaten geven meer informatie, geen extra stemmen in de primaire noemer. Rapporteer moleculen, spectra en kandidaatparen afzonderlijk. Dit onderscheid is ook nodig om de omvang van M7 niet te verwarren met het aantal regels in een featurebestand.
