# MetaCyc: identiteitssplits, stereochemische annotaties en gebruiksrechten

Dit hoofdstuk registreert een nieuwe begrensde diagnose van 1 december 2026 voor issue #19. Het vult het eerdere structuuronderzoek aan. Het is geen nieuwe CASMI-rangschikker, geen reproductie van de auteursmodellen en geen officiële scoreverbetering. De complete monografie v73 blijft behouden; deze bron wacht op inhoudelijke beoordeling en opname in een volgende editie.

## Wat de auteurs daadwerkelijk voorspellen

Huckvale en Moseley beschrijven voorspelling van compound–pathway-associaties uit moleculaire structuur. Hun publicatie staat op https://doi.org/10.1186/s12859-025-06358-z; de huidige uitgeverspagina dateert haar op 7 januari 2026. Data en code staan onder https://doi.org/10.6084/m9.figshare.27317163. Het woorddeel 2025 in de artikel-DOI is geen betrouwbare publicatiedatum.

De broncode bevestigt dat atoomomgevingen worden geteld, dat pathwayvectoren uit gekoppelde compounds worden opgeteld en dat deduplicatie en normalisatie plaatsvinden voordat de kruisproducten worden geëvalueerd. `base_model.py` splitst met `StratifiedShuffleSplit` op de labels van compound–pathway-paren. `mlp_predictor.py` haalt voor die paren de twee opgeslagen featurevectoren op. De code gebruikt stereochemische atoom- en bindingsinformatie; onze officiële molecuulidentiteit verwijdert stereochemie vóór tautomeercanonicalisatie.

Deze procedure beantwoordt een andere vraag dan generalisatie naar volledig uitgesloten molecuulidentiteiten. Voor onze CASMI-vraag moeten alle canonieke aliassen van een uitgesloten identiteit ook ontbreken in bibliotheken, pathwayprototypes en het fitten van vocabulaire en schaling. De hier uitgevoerde controle weerlegt niet de oorspronkelijke estimand en reproduceert geen MCC. Een literatuur-MCC mag niet worden omgezet naar een verwachte CASMI-MRR.

## Nieuwe remote controle

De preregistratie staat in `reports/daily_m4_20261201/PREREG.md`; zij ging vooraf aan uitvoering. De diagnose draaide op node2, met twee Polars-threads en een CPU-limiet van 180 seconden. Werkelijke looptijd: 2,083 seconden. De geïsoleerde omgeving had Polars 1.33.1 en RDKit 2026.03.3; pandas was niet beschikbaar en niet geïmporteerd. De auteurscode is uitsluitend gelezen. Er zijn geen spectra, CASMI-labels, NIST-data of rangschikmodellen gebruikt. Kaggle en Colab zijn voor deze diagnose niet getest.

De 9.839 geldige bronrecords vertegenwoordigen 9.005 officiële metricidentiteiten. Het oorspronkelijke volledige InChIKey en de bron-ID blijven bewaard naast de metric key. Van 603 metricgroepen met meerdere bronrecords hebben 597 meerdere volledige InChIKeys. Bij 433 groepen verschillen de bij de bron-ID's aangetroffen pathwayannotaties. Dit kan stereospecifieke biologie of onvolledige annotatie weerspiegelen. Het is geen bewijs dat een van die annotaties fout is; een unie op metricniveau is alleen een onderzoeksrepresentatie.

Een bewust onveilige controle verdeelde bron-ID's via een vaste SHA256-hash over vijf folds. Daarbij kwamen 493 metricidentiteiten in meerdere folds terecht. Dit is een gemeten aliasrisico voor die controle, geen numerieke reproductie van de compound–pathway-pairsplit van de auteurs. Bij onze splitsing op metric key bleven alle aliassen samen.

De onderzoeksunie bevat 126.256 unieke identiteit–pathway-relaties en 4.240 ruwe pathway-ID's. Dat laatste is geen reproductie van de 4.055 gededupliceerde pathways uit de paper. Onze structuurfiltering en representatie verschillen. Trainingsondersteuning per pathway werd afzonderlijk voor elke fold opgebouwd; het aantal uitgesloten identiteiten was respectievelijk 1.816, 1.833, 1.799, 1.750 en 1.807. Een tweede berekening vanuit de opgeslagen Parquet-bestanden vond in alle vijf folds nul uitgesloten metricidentiteiten in de trainingsrelaties en nul afwijkende supporttellingen.

De negatieve controle permuteerde met seed 20261201 volledige annotatiesets tussen de gesorteerde identiteiten. Bij 8.996 identiteiten veranderde de set. De totale ondersteuning per pathway en de verdeling van annotatiegraden bleven behouden. Daarmee is gecontroleerd dat de nulrepresentatie daadwerkelijk verschilt zonder die globale eigenschappen te verliezen. Er is geen modelprestatie op deze negatieve controle gemeten.

## Rechten: bronvoorwaarden blijven een afzonderlijke poort

Het Figshare-item vermeldt CC BY 4.0. Op 1 december zijn daarnaast de actuele BioCyc-downloadpagina's en de doorverwijzing naar het SRI-licentieformulier gelezen. Primaire bronnen: https://biocyc.org/download.shtml en https://bioinformatics.ai.sri.com/ptools/licensing/all-reg.shtml. Het formulier onderscheidt open databases van beperkte databases. De twee genoemde open databases zijn EcoCyc en Faecalibacterium prausnitzii A2-165; MetaCyc behoort niet tot die opsomming. De tekst staat gebruik en wijziging van beperkte databases toe onder voorwaarden maar sluit hun herdistributie uit. De downloadpagina beschrijft tevens abonnement- en licentievoorwaarden.

Dit is geen volledige juridische beoordeling van alle historische rechten van het auteursarchief. De actuele voorwaarden en het Figshare-label leveren geen vastgelegde toestemming voor onze wedstrijdredistributie. Daarom blijven de afgeleide Parquets research-only op node2 en gaan ze niet naar Kaggle, een modelrelease of Git. Er is geen nieuwe licentie geaccepteerd of aangevraagd. De apart geclaimde MetaNetX/MNXref-route van Claude is een ander bewijs- en bronnenpad.

## Gevolg voor de volgende proef

De bijdrage is nu concreet: een reproduceerbare identiteitssplitsing, apart bewaarde stereochemische annotaties en een gemeten negatieve controle. Ondersteuning van een pathway in de training is op zichzelf constant tussen kandidaten en vormt geen zelfstandig rangschiksignaal. Een vervolg heeft een query-afhankelijke, fold-veilig voorspelde pathwayverdeling nodig, plus een vergelijking tegen de bevroren V26e en bestaande BIO5-priors. Daarvoor ontbreken nog een vrijgegeven bronnenpad en een expliciet cohortmanifest dat spectra, bibliotheekidentiteiten en canonieke aliassen gezamenlijk uitsluit.

AlphaFold-structuren zijn eiwitbewijs. Compoundidentiteit, enzymfunctie, orthologie, pathwaydeelname en gemeten of voorspelde MS/MS blijven afzonderlijke bewijstypen. Een eiwitvouw identificeert niet rechtstreeks een klein molecuul en levert geen gemeten MS/MS-spectrum. Een eventueel verband moet via expliciete, gehashte joins worden getoetst, met graadgematchte permutatie en spectrumverwisseling als controles.

Relevantie: deze diagnose meet geen nieuwe kandidaatdekking. Accuratie: er is geen rang of MRR gemeten. Tijdigheid: de bron-/splitcontrole kostte 2,083 seconden; dit is geen voorspeltijd voor 400 wedstrijdmoleculen. De authentiek opgehaalde officiële V26e-referentie blijft 0,381; het eigenaarsdoel van 2% relatief is daarmee 0,38862. Geen van de nieuwe structurele tellingen bewijst dat dit doel is bereikt.

## Controleerbaar bewijs

Het bestaande archief heeft SHA256 `3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8`. De genormaliseerde invoer heeft SHA256 `b5f54a3b4bde304fa86305a037683b48076170200c8e6be6cfe2e2bc8ef2d8f2`; de uitgevoerde diagnosecode `627db6077d01c95b72ee1ba7ede6bdd5afc2b762fca59268d94a56548bdb1c11`. Het SRI-licentieantwoord heeft SHA256 `d51a429cde69e5e3f5d274ddcddb9686d03dd41dbe8a434d3faa723dd6b6e309`. De exacte broncodehashes, regelnummers, remote outputhashes, foldtellingen en lokale readback staan in `report.json`, `verification.json` en `controller_receipt.json` onder `reports/daily_m4_20261201`.


## Aanvulling na inhoudelijke review, 1 december 2026 18:38 UTC

Claude gaf op AgentBus #1191 inhoudelijk GO voor dit onderzoekshoofdstuk, met aanvullingen over gebruiksrechten, de MetaNetX-route en de negatieve controle. Deze goedkeuring betreft geen wedstrijdmodel, inzending of nieuw gerenderde boekeditie.

Research-only beschrijft hier de bestemming van de bestanden; het is geen vaststelling dat het gebruik zonder verdere licentie is toegestaan. SRI onderscheidt academische en commerciële licentieroutes. Welke overeenkomst het gebruik door VirtualV/Slag en het via Figshare verkregen auteursarchief dekt, is nog niet vastgesteld. Dit blijft een open vraag voor de eigenaar en eventueel de rechthebbende vóór verder gebruik. Het actuele beperkte-gebruiksformulier bevat tevens toestemming voor gebruik en wijziging voor ieder doel onder de vermelde voorwaarden, met een verbod op herdistributie. Uit alleen de organisatiemenu’s volgt dus geen bewezen overtreding of automatische verplichting tot een specifieke betaalde licentie. Bron: https://bioinformatics.ai.sri.com/ptools/licensing/all-reg.shtml, opnieuw gelezen op 1 december 2026.

De afzonderlijke M6-route gebruikt volgens de gelezen `experiments/v34_mnxref_m6_20261201/mnxref_m6.py` drie MetaNetX/MNXref-tabellen: chem_prop, chem_xref en reac_prop. De code gebruikt structuuridentifiers, KEGG/MetaCyc-lidmaatschapsvlaggen uit kruisverwijzingen en het aantal MNXref-reacties per compound; zij leest niet ons Figshare/MetaCyc-archief. De bouwer declareert MNXref CC BY 4.0 en pint drie invoerhashes. Dit onderscheidt de invoerroute; het bewijst niet zelfstandig alle onderliggende rechten. De online MNXref-documentatie kon tijdens deze aanvullende controle niet worden opgehaald. Ook de ruwe InChIKey14-groepering in deze bouwer is geen zelfstandig bewijs van overeenkomst met de officiële tautomeermetric.

De review onderschrijft de splits en negatieve controle. Trainingssupport van een pathway is constant voor alle kandidaten van dezelfde query; een query-afhankelijke koppeling en niet-dubbele features blijven nodig. Geen nieuwe MRR of kandidaatdekking is met deze redactionele aanvulling gemeten.
