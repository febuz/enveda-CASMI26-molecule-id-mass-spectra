# CASMI26: kritische paperreview

Negen hoofdstukken | 8 december 2026 | Onderzoeksdoel 0,80

Gereviewde editie van het actuele negenhoofdstukkenmanuscript. Geen claim dat de volledige oudere monografie is herzien. Modelresultaten, hypotheses en ontbrekend bewijs blijven onderscheiden.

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


# 2. Datamodel, herkomst en kennisbronnen

## 2.1 Contract en gerealiseerde migratie

Claim C04. Een Arrow- of Polars-schema bewijst nog niet dat alle producenten ernaar zijn gemigreerd. De eerdere contracttest valideerde een voorbeeldpakket; de volledige migratie en een gezamenlijk productiebewijs blijven afzonderlijke werkzaamheden. Ook het importeren van een ZeroPandas-guard bewijst niet dat alle afhankelijkheden in een schone kernel functioneren. Leg vast wat is ontworpen, wat als broncode bestaat, wat een fixture doorstaat en wat werkelijk in de volledige uitvoering actief is.

Het gewenste model scheidt spectrum_id, molecule_id, structure_id en metric_key. Een spectrum heeft één meetrecord; een molecuul heeft mogelijk meerdere meetrecords; een volledige structuur hoort bij een metrische groep. Een kandidaatrelatie gebruikt molecule_id en structure_id. Een bronrelatie mag meerdere bronnen per structuur bewaren. Daardoor blijven identiteit, meting en herkomst apart controleerbaar.

De bestaande fysieke M1-M6-pakketten mogen niet stilzwijgend worden hernoemd naar de conceptuele onderzoekslagen. In het fysieke datamodel zijn spectra, structuurregister, fingerprints, taxonomie en modelrepresentaties afzonderlijke pakketten. De conceptuele M6-laag voor 3D en thermodynamica is geen bewijs dat een fysiek pakket met dezelfde naam al quantumchemische data bevat.

## 2.2 Bewijs per bestand en voorspelling

Voor ieder werkelijk gebruikt bestand zijn bron-URI, exacte versie, SHA256, bytegrootte, verkrijgingsmoment en transformatiecode nodig. Voor modellen komen checkpoint, featureschema, preprocessing en trainingsuitsluitingen erbij. De uitvoer bewaart per kanaal hoeveel queries en structuren werkelijk zijn gescoord. Een gemounte map of geladen checkpoint is geen actief model.

Claim C05. De profielnamen SAFE_COMPLIANT en RISK_ON_MAX zijn configuratielabels. Zij bewijzen geen toestemming, licentie of reproduceerbaarheid. Een forumverwijzing naar een dataset geldt niet automatisch voor iedere afgeleide tabel of ieder checkpoint. Bewaar per artefact de toepasselijke bronvoorwaarden en de exacte wedstrijdverwijzing. In deze review zijn de eerder genoemde forumuitspraken niet opnieuw integraal geauthenticeerd; daarom wordt de eerdere algemene claim van 100% toegestane bronnen niet overgenomen.

De eerdere aantallen 289.456 spectra en 138.299 identiteiten zijn evenmin een universele bibliotheekdekking. Daarvoor ontbreken in deze review de gebonden bronversies, deduplicatieregels en meetontvangstbewijzen. Zij blijven historische bronclaims. Nieuwe resultaten noemen de unieke identiteiten na dezelfde canonicalisatie en de extra juiste identiteiten op een gelabeld panel.

## 2.3 Biologische kennis als aanvullende prior

GNPS kan experimentele spectra verbinden met structuren. MetaCyc beschrijft reacties en pathways; BRENDA enzymrelaties; LOTUS biologische herkomst; AlphaFold voorspelde eiwitstructuren. Hun relaties hebben verschillende bewijsniveaus. Een eiwitstructuur voorspelt niet rechtstreeks het MS/MS-spectrum van een klein molecuul en bewijst geen metabolietproductie. Bij ontbrekende herkomst mag een kandidaatprior geen organisme als waargenomen feit invoeren.

LightRAG kan dergelijke relaties met bronverwijzingen terugvinden. Het is geen nieuwe experimentele meting. Gekopieerde relaties uit dezelfde oorspronkelijke publicatie tellen niet als onafhankelijke bevestigingen. Een ontbrekend kennisbestand krijgt een beschikbaarheidsstatus; een nulscore mag niet suggereren dat een molecuul biologisch is weerlegd.


# 3. Architectuur vóór de eerste selectie

## 3.1 De beslissende grens

Claim C06. Een later model kan een structuur die nooit in zijn invoer verschijnt niet alsnog beoordelen. Dit is een beperking van de datastroom, niet van subprocessen op zichzelf. Een subprocess kan een correcte gedeelde tabel lezen; in-process code kan nog steeds te laat koppelen. De geraadpleegde finalistbuilder roept in fase 5 eerst casmi_final.main() aan en bindt daarna e5_dump.parquet aan CTX. Die volgorde bewijst geen kandidaatconstructie vóór de eerste afkap.

Het gewenste ontwerp opent één kandidaatregister voordat catalogusselectie begint. Bibliotheekretrieval, analoge zoekers, virtuele transformaties en M7 voegen daarin structuren toe. Iedere relatie bewaart oorspronkelijke SMILES, volledige structuuridentiteit, metrische groep, bron, eventuele ouder en generatiehandeling. Pas daarna volgen berekende kenmerken en een bevroren selectiebeleid. Meet de ware identiteit vóór en ná iedere afkap op gelabelde data.

## 3.2 Verplichte scorers en ontbrekende waarden

Claim C07. Een verplicht model moet stoppen wanneer gewichten, vereiste features of gevraagde voorspellingen ontbreken. De scoretabel gebruikt molecule_id en structure_id; dubbele sleutels, onbekende structuren en onverklaarde ontbrekende rijen zijn contractfouten. Geen glob-first bestandskeuze zonder versiecontrole. Een manifest noemt de feitelijk gelezen bytes, ook voor grote bestanden. Een lijst van maximaal 500 bestandsnamen is geen volledige lineage.

Een optioneel kanaal mag ontbreken wanneer het rankingmodel daarmee is getraind en een expliciet beschikbaarheidsmasker krijgt. Dat is een andere toestand dan een werkelijk gemeten nulscore. Een generieke nan_to_num maakt dit onderscheid onzichtbaar. De bestaande tolerantie waarbij een klein deel ontbrekende panel-features met nul wordt gevuld voldoet daarom niet aan het gewenste verplichte contract.

Het buurnetwerk moet de echte kolommen ms2_mzs en ms2_normalized_intensities lezen. Een lege standaardwaarde bij onbekende kolomnamen kan een hele module uitschakelen zonder crash. Verwijder zelfranden tussen spectra van hetzelfde molecuul en begrens de bijdrage van gecorreleerde buren. Label test-testpropagatie als transductieve inferentie en controleer de toepasselijke wedstrijdvoorwaarden.

## 3.3 Twee niveaus en correcte export

Binnen iedere metrische groep blijven volledige structuren afzonderlijk scorebaar. Kies een representant met de beschikbare structurele bewijskracht; leg onbesliste stereochemie vast. Rangschik vervolgens metrische groepen voor maximaal 25 slots. Een grotere groep krijgt niet automatisch meer stemmen doordat zij meer stereovarianten bevat.

De export volgt exact de molecule_id-volgorde van sample_submission.csv. Een molecuul met meerdere spectra krijgt één rij. Ontbrekende of extra IDs, ongeldige SMILES en dubbele metrische sleutels zijn fouten. Een succesvolle AST-parse bewijst alleen syntactische geldigheid: JSON-woorden true en false zijn geldige Python-namen maar veroorzaken zonder definitie een NameError. Voer de gegenereerde configuratie daarom ook in een schone Python-procescontext uit.


# 4. M7: begrensde generatie en domeinreductie

## 4.1 Definitie van het domein

Claim C08. M7 onderzoekt een begrensde verzameling moleculaire grafen, geen verzameling willekeurige SMILES-strings. Verschillende strings kunnen dezelfde structuur beschrijven. Declareer elementen, maximale atoomaantallen, ladingen, radicalen, toegestane toestanden en de behandeling van stereochemie. Noem deze eindige doelverzameling Ω0. Houd de werkelijk onderzochte subset apart: een generator met een tijdlimiet heeft niet noodzakelijk heel Ω0 opgesomd.

De drie routes zijn behoud van bestaande structuren, bibliotheekretrieval en generatie van nieuwe structuren. Behoud is een kwaliteitseis voor alle routes; het is geen zelfstandig retrievalresultaat. M7 voegt geldige nieuwe grafen toe met generatieversie, ouderstructuur en afleidingshandeling. Geen van deze velden bewijst dat de structuur in de natuur voorkomt.

## 4.2 Zeven kaders zonder dubbeltelling

De besproken kaders zijn chemie, fysische plausibiliteit, quantummechanica, elektronische structuurregels, stechiometrie, stabiliteit/energie en spectrale consistentie. Zij overlappen: elektronische regels horen gedeeltelijk bij chemie en quantummechanica; stabiliteit raakt fysica en quantumchemie. Houd de zeven rapportagelabels bruikbaar, maar geef iedere concrete test één regel-ID. De uiteindelijke afwijzing is de unie van gefaalde toepasselijke harde regels.

Schrijf Ωj = Ω(j-1) ∩ Cj en Nj = |Ωj|. De totale reductie is 1 - Nfinal/N0; het absolute aantal is N0 - Nfinal. Tussentijdse overlevingsfracties vermenigvuldigen exact wanneer zij conditioneel op de vorige stap zijn gemeten. Vermenigvuldigen van afzonderlijke, marginale slagingspercentages veronderstelt onafhankelijkheid en is hier niet gerechtvaardigd. Wanneer een noemer nul is, is de bijbehorende ratio ongedefinieerd.

Claim C09. Maak PASS, FAIL, UNKNOWN en NOT_APPLICABLE onderscheidbaar. Alleen een toepasselijke, gerechtvaardigde harde FAIL verwijdert een kandidaat. Ontbrekende isotopen, onzekere adducten, onvolledige fragmentatie en mislukte berekeningen mogen niet automatisch FAIL worden. Als N0 = P + U + F, met F uniek afgewezen kandidaten en U nog onbesliste kandidaten, is de actuele reductie F/N0. De uiteindelijke regelbeslissing kan tussen F/N0 en (F+U)/N0 uitkomen. Dit is een deterministische onzekerheidsband, geen statistisch betrouwbaarheidsinterval.

## 4.3 Overlap kwantificeren

Een illustratie met 1.000 kandidaten: regel A verwerpt 160, B verwerpt 120 en 40 vallen in beide verzamelingen. De unie verwerpt 240, dus 24%; 760 blijven over. Eerst A toepassen geeft bijdragen 160 en 80. Eerst B geeft 120 en 120. De totale reductie verandert niet; de marginale toeschrijving wel. Bij 60 nog onbesliste kandidaten bedraagt de mogelijke reductie 24% tot 30%. Deze aantallen zijn een rekenvoorbeeld, geen CASMI-meting.

Voor een symmetrische toeschrijving van uitsluitend de dekkingsfunctie kan iedere afgewezen kandidaat die k verschillende regels faalt, 1/k aan elk van die regels bijdragen. Dat is de Shapley-toeschrijving van dit specifieke uniespel wanneer alle regeluitkomsten bekend zijn. In het voorbeeld krijgt A 140 en B 100. Het is geen effectschatting op MRR en rechtvaardigt geen causale claim over identificatie. UNKNOWN-uitkomsten verhinderen een volledige punttoeschrijving.

## 4.4 Wat historische aantallen niet bewijzen

Het conceptmanuscript noemt 378.182 kandidaat-spectrumparen en 188.932 overlevende paren: rekenkundig 50,042% reductie. De oorspronkelijke rij-identiteiten, regelmaskers, uitvoerhashes en juistheidsretentie zijn in deze paperreview niet gereproduceerd. De aantallen worden daarom als gerapporteerd experiment bewaard, niet als geverifieerde moleculaire domeinreductie. Ook een dataframe met een funnelnaam bewijst geen uitgevoerde quantumchemische validatie.

Vergelijk evenmin 2.764.724 expansion-producten met een niet-identieke CSI-priorpopulatie van 25.000. Een bibliotheekcap is selectie, ontbrekende Atlas-scores zijn beschikbaarheidsverlies, en een MassGuard-rangdemotie verwijdert geen structuren. Iedere reductieclaim noemt één begindomein, één teleenheid en dezelfde identiteit vóór en na. Meet daarnaast het aandeel ware structuren dat door iedere regel verloren gaat.

## 4.5 Quantumchemie als getoetste ondersteuning

Valentie, atoomtelling en adductmassabalans zijn goedkope eerste tests. Conformeroptimalisatie en semi-empirische berekeningen volgen op een shortlist. Een bindingsdissociatie-energie is geen activeringsbarrière; een grondtoestandsenergie is geen fragmentintensiteit. Vergelijk energieën alleen binnen een consistente reactie, samenstelling, lading, methode en correctieconventie. SCF-falen, ontbrekende parameters en onzekere overgangstoestanden leveren UNKNOWN op.

RRKM beschrijft onder toepasselijke aannames snelheden afhankelijk van interne energie en toestandsdichtheid. De ingestelde botsingsenergie is geen exacte interne energie van ieder ion. Protoneringsplaats, concurrerende routes, detectie en tijdschaal blijven relevant. Een eenvoudige xTB-descriptor mag daarom geen hard verbod op een gemeten piek afdwingen zonder gevalideerd foutmodel. Quantumfeatures verdienen rekentijd wanneer zij op vaste kandidaten extra MRR opleveren, ook op ongeziene skeletten, tegen hun eigen kosten.

De onzekerheid van energieoverdracht en concurrerende routes is ook bij experimentele CID-thermochemie expliciet relevant [R6].


# 5. Modellen, features en gecontroleerde zelfverbetering

## 5.1 Actieve kanalen aantonen

Claim C10. Een lijst van UltraMS, DreaMS, MIST, JESTR, ICEBERG en GLACIER is geen werkzaam ensemble. Iedere scorer moet een exact checkpoint, preprocessingcontract en scoretabel op de gezamenlijke kandidaatidentiteit leveren. De eerdere rapportage van L2_tims noemt T = 0,850 en ALL = 0,767 in AgentBus 2072. Zonder dezelfde datasetdefinitie, kandidaatruimte en metriek zijn deze getallen geen officiële MRR en geen bewijs dat 0,80 al dichtbij is.

De historische panelrapportage noemt 59 van 84 behouden features, R3DEV 0,6608 en FRESHDEV 0,4578. Voor R3DEV circuleren baselines 0,4405 en 0,4419. Daarom blijven ongeronde verschillen en significantie onbevestigd totdat de gepaarde query-uitkomsten beschikbaar zijn. Een bootstrapfractie positieve verschillen van 1,0 is niet automatisch een frequentistische p-waarde van 1,0. FRESHDEV dat herhaaldelijk modelkeuzes beïnvloedt is ontwikkeldata, geen onaangeraakte confirmatieset.

## 5.2 Features die nieuwe informatie kunnen toevoegen

Spectrale kenmerken omvatten massa-afwijking, gematchte intensiteit, neutral-loss-dekking en energieafhankelijke fragmentconsistentie. Structuurkenmerken omvatten fingerprints en formulecompatibiliteit. Aanvullende kanalen leveren forward-spectrumscores, analoge steun, instrumentcontext en biologische priors. Sla bronfamilie en beschikbaarheid op. De correlatie tussen twee kanalen is zelf informatief over redundantie.

Interactiefeatures worden gericht gemaakt: forward-score maal fingerprintovereenkomst, adduct maal neutral-loss-steun, modelonenigheid maal bibliotheekmarge, en populariteit maal spectrale steun. Voeg niet blind alle producten toe. Train transformaties op TRAIN en selecteer families op gegroepeerde OOF. Hogere momenten van de piekverdeling kunnen spreiding, scheefheid en kurtosis beschrijven; normalisatie, m/z-bereik en piekselectie moeten vastliggen. Een meetprotocolverschil kan zulke momenten anders domineren dan chemie.

Maak negatieve controles: spectrum shuffelen binnen een formulegroep, alleen een prior gebruiken, een kanaal permuteren binnen een query en een hele gedeelde bronfamilie weglaten. Als een biologisch of neuraal kanaal dezelfde winst zonder het juiste spectrum behoudt, kan de winst vooral een prior of lek zijn. Dat is een andere verklaring dan betere fragmentatieherkenning.

## 5.3 Zelfverbetering met een bevroren beslisgrens

De leerlus bewaart OOF-voorspellingen, zoekt moeilijke negatieven en groepeert fouten naar generatieverlies, selectieverlies en rangverlies. Isomere of isobare negatieven worden uit de TRAIN-pool gemijnd. Gebruik evaluatielabels niet om trainingsnegatieven of generatiegrammatica achteraf gunstig te kiezen. Pseudolabels blijven voorspellingen met eigen herkomst en gewicht.

Een confidence-model voorspelt op OOF de kans op een correcte top-1 onder het vastgelegde kandidaatbeleid. Meet kalibratie en risico versus dekking per instrument en conditie. Een hoge marge is geen universele waarschijnlijkheid. De beslislaag mag goedkope hoge-zekerheidsgevallen afhandelen en dure scorers op onzekere gevallen richten, maar alleen met gemeten foutkosten, gemeten tijdwinst en een algemene fallbackroute.

Iedere promotie vraagt dezelfde bevroren vergelijking: extra juiste kandidaten, behouden juiste eerste plaatsen, verloren eerste plaatsen, delta-MRR, interval en rekentijd. Geen model promoveert doordat tien varianten zijn geprobeerd en alleen de gunstigste DEV-uitkomst wordt getoond. Een nieuwe onafhankelijke confirmatieset wordt één keer gebruikt nadat de selectieprocedure vastligt.


# 6. Foutenanalyse en bewijssterkte

## 6.1 Wat de code aannemelijk maakt

Claim C11. De tien eerdere root-cause-items zijn codewaarnemingen en onderzoekshypotheses, geen causale ontleding van het leaderboardverschil. De historische scorer bevat een ruwe populariteitsterm; afkappen vóór aanvullende scoring kan kandidaten verliezen; vroege metrische deduplicatie kan volledige structuurvarianten verwijderen; een BIO5-anker uit de eigen topkandidaten kan fouten versterken. Dat zijn concrete mechanismen om te testen. Hun gezamenlijke bestaan bewijst niet hoeveel officiële punten ieder mechanisme kost.

Aan de actuele finalistvoorstellen zijn bovendien start-, export- en integratieproblemen verbonden. Een verbeterde CFG-bronrepresentatie herstelt de JSON/Python-verwarring, maar heeft een schone-procesproef nodig. De late CTX-binding lost de eerste afkap niet op. Bestaande scorehooks bewijzen geen volledige modelinferentie. Een tolerantie voor ontbrekende verplichte features blijft strijdig met het gewenste fail-fast-contract. Deze beperkingen zijn geen toekomstige modelonderzoeksvragen: zij moeten eerst als functionele fouten worden hersteld.

## 6.2 Publieke notebooks vergelijken

Het conceptmanuscript bevat een tabel met tien publieke notebooks en gerapporteerde scores tussen ongeveer 0,465 en 0,531. In deze review zijn de exacte notebookversies, uitvoerreceipts en bronbestanden niet opnieuw compleet geauthenticeerd. De tabel wordt daarom niet als actuele leaderboardbenchmark herdrukt. De genoemde ideeën blijven zoekrichtingen: analoge retrieval, externe spectra, adductconditionering, virtuele kandidaten, forward-scoring en een neurale rang-1-wissel.

Verschillen van +0,004, +0,009 of +0,08 uit uiteenlopende notebooks mogen niet bij elkaar worden opgeteld. Bronnen, queryverdeling, kandidaatpool en andere wijzigingen verschillen. Een notebook dat na meerdere wijzigingen hoger scoort is bewijs voor die volledige versie; het is geen geïsoleerde ablatietest. Ook een gelijkblijvende score bewijst niet dat iedere wijziging nutteloos was: winst en verlies kunnen elkaar compenseren.

## 6.3 Drie fouttabellen

De eerste tabel registreert per gelabeld molecuul welke bron de ware metrische identiteit als eerste toevoegt en bij welke selectie deze verdwijnt. De tweede tabel registreert binnen dezelfde kandidaatpool de rang vóór en na iedere scorerfamilie. De derde tabel registreert operationele fouten: ontbrekende assets, ontbrekende scoredekking, ongeldige identiteit, time-out en fallback. Vermeng deze fouttypen niet.

Vergelijk Safe en Risk-On eerst met identieke rangschikker, gewichten, marges en tie-breaks. Verander alleen de bronset en meet het verschil in ruwe unie, geselecteerde pool en officiële metrische uitkomst op hetzelfde gelabelde panel. Verander daarna afzonderlijk de ranking. Dit maakt zichtbaar of een tweede finalist werkelijk complementaire kandidaten of alleen een andere afstelling toevoegt.

Een onafhankelijke foutanalyse rapporteert ook negatieve uitkomsten. De historische MassGuard-uitvoering wijzigde geen zichtbare top-25-lijsten; dat is geen bewijs van kwaliteitswinst. De geaccepteerde inzending 59513718 is een uitvoerfeit, terwijl haar actuele publieke score in deze review niet opnieuw is opgehaald. De nieuwe finalisten erven de historische V39ac-score niet.


# 7. Validatie, finalisten en rekeninfrastructuur

## 7.1 Vier bewijsniveaus

Claim C12. Onderscheid statische broncontrole, functionele uitvoering, gelabelde kwaliteitsmeting en officiële wedstrijdscore. AST PASS bewijst geen uitvoerbaarheid; een complete kernel bewijst geen goede rangschikking; een DEV-verbetering bewijst geen officiële score. Iedere registratie bindt notebookversie, bronhash, datahash, kandidaatbeleid, features en checkpoints aan de passende bewijsstatus.

De herhaald gebruikte R3DEV- en FRESHDEV-panelen zijn geschikt voor ontwikkeling, mits hun gebruik wordt gedocumenteerd. Noem ze niet onaangeraakt wanneer ze modelkeuzes hebben gestuurd. Splits alle spectra en canonicalisatie-aliassen van een identiteit gezamenlijk. Voeg voor de moeilijke condities scaffold- en bronholdouts toe. Een kolom truth_* verwijderen uit inferentie-assets is noodzakelijk maar onvoldoende: afgeleide features, checkpoints en generatiebibliotheken kunnen dezelfde waarheid al hebben gezien.

## 7.2 Gepaard meten

Rapporteer per query de reciproke rang van basis en nieuwe variant, kandidaatrecall vóór selectie, na selectie, op 60 en op 25, plus top-1. Bereken intervallen met resampling van moleculaire identiteiten of scaffoldclusters. Een pure rankingablatie gebruikt dezelfde kandidaten; een generatieablatie meldt de veranderde pool. De afweging tussen meer recall en meer verwarrende negatieven wordt zo zichtbaar.

Rapporteer per operationele conditie aantallen en ontbrekende labels. Onbekende private klassegewichten krijgen geen verzonnen puntwaarde. Een openbaar leaderboardtotaal kan die gewichten niet identificeren. Publiceer eventuele mengsels uitsluitend als expliciete gevoeligheidsscenario's. Houd volledige-structuurrecall naast metrische recall; zij hebben verschillende waarheidsdefinities.

## 7.3 Status van de finalisten

De namen Finalist-1-Safe-060 en Finalist-2-RiskOn-RC9-10 benoemen voorgestelde uitvoerprofielen. Hun namen en 24 cellen bewijzen geen score boven 0,60. De eerder gedrukte korte notebookhashes zijn niet hergebruikt: een rebuild verandert de relevante bytes. Het finale manifest moet de daadwerkelijk ingediende volledige hashes bevatten.

De eerdere V39bc-uitvoering liep tegen de CatBoost-querylimiet aan; 1.136 kandidaten overschreden de grens van 1.023. Een aangepaste fallback of herstart is een nieuwe run en erft geen succesvolle uitvoering. Historische voortgangstabellen met RUNNING worden daarom niet als actuele resultaten overgenomen. De paneluitkomsten blijven gerapporteerde DEV-metingen met de in hoofdstuk 5 genoemde beperkingen.

## 7.4 Hardwarestatus is tijdgebonden

AgentBus 2098 rapporteerde op 8 december 2026 om 06:26 UTC herstel van node2 na een power cycle, met een geslaagde twee-GPU-smoketest; bericht 2100 beschrijft hervatte planning. Dit is een gedateerd operationeel bericht, geen eigen modelkwaliteitsmeting en geen garantie voor latere beschikbaarheid. De gedeelde GPU-planning blijft bij de bestaande eigenaar van de queue.

De TPU-pilot heeft broncode en voorbereide data. De eerder uitgevoerde synthetische stappen bewijzen compatibiliteit, geen training op de moleculaire dataset. De trainingssessie verdween en vervangende allocaties faalden; er is geen getraind eigen TPU-checkpoint in deze bewijsstand. Een nulbalans aan betaalde Colab-units bewijst op zichzelf niet dat iedere gratis accelerator onbeschikbaar is.

Registreer accelerator, werkelijk gebruikte backend, batchgrootte, geheugen, looptijd, checkpoint/resume en foutstatus. CPU-formulezoekwerk en GPU-neurale inferentie zijn verschillende taken. xTB en CREST zijn niet automatisch GPU-versneld. Voor rangkwaliteit telt nuttige extra informatie per rekenseconde, niet alleen hoge bezettingsgraad.


# 8. Andere benchmarks en grenzen van analogieën

## 8.1 Waar 95% recall werkelijk is gerapporteerd

Claim C13. Hoge recall is in andere retrievaltaken aantoonbaar, maar de noemer en kandidaatlimiet bepalen de betekenis. XTR rapporteert in tabel D.2 voor het basismodel met tokenbudget 1.000 een Recall@100 van 96,4% op ArguAna en 99,1% op Quora. Het gemiddelde over de dertien BEIR-datasets is 67,1%. Dit zijn documentretrievalresultaten, geen moleculaire recall of MRR@25. De overdraagbare les is om juist de eerste retrievalstap voor relevante kandidaten te trainen [R2].

DeepBlocker rapporteert in tabel 6 voor gestructureerde Amazon-Google-data 97,1% blockingrecall met K = 50 en 68.200 kandidaatparen. De unie met de vergeleken regelgebaseerde blocker bereikt 98,8% bij 77.700 paren. Dat is behoud van ware entiteitsmatches vóór matching, geen finale identificatie-accuratesse. De studie toont zowel complementaire routes als hun kosten; prestaties op moeilijke tekstuele data zijn duidelijk anders [R3].

Deze voorbeelden ondersteunen een testbare CASMI-strategie: train en evalueer kandidaatgeneratie apart van de ranker, voeg routes toe op basis van gezamenlijk gemiste waarheden en meet hoeveel extra kandidaten de winst kosten. Zij bewijzen niet dat 95% recall bij eenzelfde poolomvang voor onbekende moleculen haalbaar is. Ook ANN-recall tegen exacte embeddingburen is geen recall tegen de ware molecuulidentiteit.

## 8.2 Competities als ontwerples

OTTO gebruikt een gewogen Recall@20 voor verschillende aanbevelingsacties. De taak en het gewichtenschema verschillen van één juiste molecuulidentiteit met reciproke rang. Een kandidaat-unie gevolgd door ranking is bruikbaar als architectuuridee, maar een OTTO-score mag niet numeriek naar CASMI worden vertaald. De officiële competitiepagina is de primaire taakverwijzing [R4]. Deze review presenteert geen ongecontroleerde 95%-claim voor OTTO.

Bij iedere externe vergelijking leggen we vast: taak, dataset, split, aantal relevante antwoorden, kandidaatlimiet, metriek, bron en eventuele domeinverschuiving. Een mooi percentage zonder deze velden wordt geen vergelijkingspunt. MassSpecGym blijft voor chemische generalisatie de relevantere benchmark, met afzonderlijke taken voor retrieval, generatie en simulatie [R1].

## 8.3 Verbeelding met een falsificatietoets

Claim C14. De overeenkomst tussen een molecuul en zijn spectrum is geen aangetoonde AdS/CFT-dualiteit of diffeomorfisme. Het experiment verliest informatie. Een bidirectioneel model kan consistentie leren, maar exacte invertibiliteit volgt daar niet uit. De termen bulk en boundary mogen hoogstens als metafoor worden gebruikt; zij leveren geen bewijs voor een scoregrens bij 0,80.

Instrumentconditionering is wel concreet te testen. Leer op gedeelde standaardverbindingen hoe spectra per instrument en energie verschillen. Houd alle spectra van confirmatie-identiteiten buiten de kalibratie en vergelijk vervolgens rangkwaliteit met en zonder correctie. Een vaste massadrift van +0,80 ppm of een asymmetrisch venster is pas empirisch wanneer calibranten, residuen en onzekerheid zijn vastgelegd. Deconvolutie mag geen ontbrekende informatie fabriceren.

Equivariante 3D-modellen, persistent-homology-features en analysis-by-synthesis zijn onderzoeksmogelijkheden. Iedere arm krijgt een eenvoudige baseline, een vast kandidaatbudget en een negatieve controle. Een generator kan een fout van zijn forward-model leren uitbuiten; een goede overeenkomst met dezelfde simulator is daarom geen onafhankelijke bevestiging van een nieuwe structuur. Externe spectra of andere onafhankelijke waarnemingen blijven nodig.

## 8.4 Primaire referenties

R1. Bushuiev en collega's, MassSpecGym, NeurIPS 2024: https://arxiv.org/abs/2410.23326

R2. Lee en collega's, Rethinking the Role of Token Retrieval in Multi-Vector Retrieval, NeurIPS 2023, tabellen D.1-D.2: https://proceedings.neurips.cc/paper_files/paper/2023/file/31d997278ee9069d6721bc194174bb4c-Paper-Conference.pdf

R3. Thirumuruganathan en collega's, Deep Learning for Blocking in Entity Matching: A Design Space Exploration, PVLDB 14(11), 2021, tabel 6: https://www.vldb.org/pvldb/vol14/p2459-thirumuruganathan.pdf

R4. OTTO Recommender Systems, officiële competitie: https://www.kaggle.com/competitions/otto-recommender-system

Deze bronnen onderbouwen de bijbehorende taak- en benchmarkclaims. Zij vormen geen bewijs dat onze finalisten dezelfde prestaties behalen. Forumclaims en niet-geauthenticeerde versiegebonden resultaten zijn bewust geen literatuurresultaten geworden.

R5. Chiral mass spectrometry: An overview: https://www.sciencedirect.com/science/article/pii/S016599361930439X

R6. Cationic Noncovalent Interactions: Energetics and Periodic Trends: https://doi.org/10.1021/acs.chemrev.5b00688


# 9. Een toetsbare route naar 0,80 MRR en 95% recall

## 9.1 Doel, geen voorspelde limiet

Claim C15. Een MRR@25 van 0,80 is een ambitie. Deze review leidt geen theoretische grens af en voorspelt geen tijdstip waarop die score wordt gehaald. De eerdere historische scoretabel bevatte versies zonder per rij opnieuw gecontroleerde receipts en schreef sprongen causaal aan modules toe. Daarom wordt zij niet als volledig geverifieerde chronologie herdrukt. Historische registraties blijven behouden in hun oorspronkelijke bestanden; een actuele scoretabel vereist een koppeling per rij aan exacte notebookversie, bronhash en officiële scoreontvangst.

De genoemde historische Track-A-band rond 0,383-0,385 is een uitgangspunt voor onderzoek, geen meting van de nieuwe architectuur. De paper publiceert evenmin een actuele leiderscore zonder verse verificatie. De kernvraag is welke meetbare fouten tussen kandidaatgeneratie en finale rangschikking moeten verdwijnen om 0,80 mogelijk te maken.

## 9.2 Exacte ontleding

Neem één gelabeld panel met n moleculen en één juiste metrische identiteit per molecuul. Laat Rpool de fractie zijn waarvan die identiteit in de werkpool met K kandidaten aanwezig is, met K minimaal 25. Laat S25 het aandeel van die bereikte identiteiten zijn dat in de uiteindelijke top 25 blijft. Laat C25 de gemiddelde reciproke rang zijn onder alleen de top-25-treffers. Dan geldt exact:

MRR25 = Rpool × S25 × C25 = R25 × C25.

Dit is een ontleding op dezelfde queries; zij veronderstelt geen onafhankelijkheid. Bij nul treffers is C25 ongedefinieerd en rapporteren we null, terwijl MRR nul is. Het orakel dat elke bereikte waarheid op rang 1 zet, haalt hoogstens Rpool. Iedere query waarvan de waarheid nooit in de pool staat draagt nul bij, ongeacht de kwaliteit van de ranker.

Claim C16. Bij R25 = 0,95 en gewenste MRR25 = 0,80 moet C25 gelijk zijn aan 0,80/0,95 = 0,842105. Dit is geen top-1-accuratesse, maar een gemiddelde van 1/r onder de treffers. Het resultaat laat zien dat hoge recall alleen onvoldoende is: het merendeel van de getroffen waarheden moet zeer hoog eindigen.

Schrijf T1 voor top-1 op alle queries. De andere top-25-treffers dragen maximaal 1/2 bij. Daardoor geldt MRR25 maximaal (R25 + T1)/2. Met de genoemde doelen moet T1 dus minimaal 2×0,80 - 0,95 = 0,65 zijn. Omdat iedere overige treffer minimaal 1/25 bijdraagt, is bij exact dezelfde R25 en MRR bovendien T1 maximaal (25×0,80 - 0,95)/24 = 0,79375. Dit zijn noodzakelijke algebraïsche grenzen, geen voorspellingen van onze modellen.

## 9.3 De plaats van 95% maakt verschil

95% recall in de ruwe unie is iets anders dan 95% in de uiteindelijke top 25. Stel uitsluitend ter illustratie dat de unie 0,95 haalt, dat 98% daarvan de selectie naar 60 overleeft en dat 99% daarvan de top 25 haalt. Dan is R25 = 0,95×0,98×0,99 = 0,92169. Voor 0,80 MRR moet de conditionele reciproke rang dan ongeveer 0,867971 zijn en top-1 minimaal 0,67831.

Als daarentegen Rpool slechts 0,75 is, kan zelfs de perfecte ranker geen 0,80 halen. Daarom heeft de eerste meetronde prioriteit boven meer modelcomplexiteit: bepaal het waarheidsbereik van de onbegrensde bronunie, de budgetpool, top 60 en top 25. Het woord recall zonder de poolgrens is onvoldoende voor een investeringsbeslissing.

## 9.4 Een recall-budget opbouwen

Voor iedere route bewaren we de set teruggevonden gelabelde waarheden. De extra waarde van route B boven A is de fractie waarheden in B maar niet in A, niet de afzonderlijke recall van B. Tien sterk gecorreleerde encoders leveren geen tien onafhankelijke kansen. Meet gezamenlijk gemiste identiteiten en groepeer routes naar trainingsfamilie, catalogusherkomst en generatieprincipe.

Een scenario maakt de kosten zichtbaar. Een aanvullende bron die op 4% van alle queries als enige de juiste identiteit toevoegt, kan hoogstens 0,04 MRR extra leveren wanneer iedere nieuwe treffer rang 1 krijgt en geen bestaande rang verslechtert. In werkelijkheid liggen nieuwe treffers vaak lager en kunnen zij andere kandidaten verdringen. Een hogere ruwe recall kan daarom met lagere MRR samengaan.

Voor onbekende catalogusstructuren moet M7 echt nieuwe volledige grafen leveren. Alleen nieuwe SMILES-schrijfwijzen of nieuwe stereo-aanduidingen van dezelfde metrische groep verhogen de officiële kandidaatrecall niet. Meet nieuwe metrische waarheden, volledige-structuurwaarheden en gegenereerde duplicaten apart. Bewaar voldoende exploratie voor families die slecht door populariteitspriors worden gedekt, maar noem een populariteitsquota geen gegarandeerde klasse-3-dekking.

## 9.5 Rangverlies terugdringen

Met een vaste pool trainen we een OOF-meta-ranker op daadwerkelijk beschikbare bibliotheek-, fingerprint-, forward-, analoge en instrumentkanalen. Een zeldzame maar juiste kandidaat moet kunnen winnen door spectrumafhankelijk bewijs. Train op moeilijke negatieven uit dezelfde formule en op analogen die de forward-modellen verwarren. Controleer of bronpopulariteit daarbij een chemische verbetering maskeert.

Een volgende arm gebruikt meerdere energieën en adducten gezamenlijk. De winst moet ontstaan op dezelfde moleculen, met één primaire evaluatierij, en moet ook bij ontbrekende meetviews robuust blijven. Een extra view die alleen in training bestaat mag geen impliciete afhankelijkheid worden. De calibratie van instrument- en massafoutkenmerken gebeurt op TRAIN-standaarden, niet met verborgen identiteiten.

Een confidence-router kan dure forward- of 3D-berekeningen beperken tot queries waarbij onzekerheid én verwachte besliswaarde hoog zijn. Meet de router tegen volledige uitvoering met hetzelfde vaste tijdsbudget. Te vroege goedkope afsluiting kan een onjuist bibliotheekslot beschermen. Rapporteer daarom selectieve top-1-fouten, terugvalfrequentie, vrijgespeelde tijd en het effect op alle andere queries.

## 9.6 Hoeveel bewijs vraagt 95%?

Claim C17. Een waargenomen recall van 380 uit 400 is 95%, maar is geen bewijs dat de populatierecall minstens 95% is. Een tweezijdig Wilson-interval op 95%-niveau heeft onder onafhankelijke Bernoulli-aannames een ondergrens van ongeveer 92,4%. Verwante moleculen en gedeelde scaffolds kunnen de effectieve informatie verder verminderen. Gebruik daarom vooraf gekozen panelen, aantallen en clusterintervallen; selecteer niet na afloop het gunstigste subpanel.

Voor een werkelijke claim van minstens 95% moet de passende onderste betrouwbaarheidsgrens boven de doelwaarde liggen, onder een verdedigbaar steekproefmodel. De zichtbare voorbeeldtest zonder labels kan dat bewijs niet leveren. Ook een trainingsoverlap of al vaker geraadpleegde DEV-set maakt de nominale intervalinterpretatie onbetrouwbaar. Rapporteer bij ontbrekende waarheid null met reden.

Een klassegemiddelde kan tekorten verhullen. Neem een louter hypothetische menging met aandelen 0,30, 0,40 en 0,30 en klasse-MRR's 0,99, 0,80 en 0,40. Het totaal is 0,737. Als de eerste twee gelijk blijven, moet de derde 0,61 bereiken om op 0,80 uit te komen. De aandelen zijn geen schatting van de private test. Het voorbeeld maakt alleen zichtbaar dat een moeilijke subgroep het totale doel kan bepalen.

## 9.7 Realisatie en stopcriteria

Eerst herstellen we de uitvoercontracten: schone configuratie, één exportregel per molecuul en verplichte modeldekking. Daarna meten we kandidaatconstructie vóór de eerste afkap met oorspronkelijke volledige structuren. Vervolgens vergelijken we bronroutes met dezelfde ranker. Pas dan optimaliseren we ranking, confidence-routing en geselecteerde quantumfeatures. Iedere stap krijgt een bevroren baseline en een gemeten tijdsbudget.

Een generatiearm stopt met opschalen wanneer hij onder het afgesproken budget geen aanvullende juiste metrische identiteiten terugvindt. Een rankingarm stopt wanneer zijn paired interval en verlies aan bestaande juiste top-1 geen praktisch voordeel ondersteunen. Een quantumarm stopt wanneer hij alleen zijn eigen descriptor-RMSE verbetert zonder downstreamwinst. Een bronarm stopt wanneer extra rijen vooral duplicaten of gecorreleerde stemmen leveren.

Het beslisrapport toont daarom altijd ruwe-unie-recall, selectie-retentie, top-60-recall, top-25-recall, top-1, C25, MRR25, volledige-structuurkwaliteit en kosten. Iedere waarde noemt cohort, datum, bronhash en bewijsstatus. Dit maakt het doel van 0,80 concreet: meer juiste structuren daadwerkelijk bereikbaar maken, hun bewijs behouden en hen vroeg genoeg hoog rangschikken. De haalbaarheid blijft een experimentele vraag.
