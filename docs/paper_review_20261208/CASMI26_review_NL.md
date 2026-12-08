# CASMI26: kritische paperreview

Tien hoofdstukken | 8 december 2026 | Onderzoeksdoel 0,80

De hoofdstukken koppelen meting, kandidaatdekking en rangschikking aan broncode, datamodel en bewijs. Het bijbehorende notebook rekent 45 gelabelde DEV-cases door en beoordeelt het concept per codeblok.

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

## 1.5 Van invoerstructuur naar metrische sleutel

Het fragment leest een SMILES als graaf, verwijdert stereo op die lokale graaf, canoniseert de tautomeer en leidt vervolgens InChIKey14 af. De oorspronkelijke invoer en de volledige structuur blijven eerder in de keten in `chemical_structure` bewaard. De competitierang van een metrische match zegt daarmee alleen iets over de gegroepeerde identiteit. De v1-definitie en de identiteitstests tonen waar het onderscheid wordt gemaakt.

```python
  m=Chem.MolFromSmiles(s)
  if m is None:return None
  Chem.RemoveStereochemistry(m);m=TAUT.Canonicalize(m)
  k=Chem.MolToInchiKey(m)
  return (k[:14],Chem.MolToSmiles(m,isomericSmiles=False)) if k else None
```

[Metrische broncode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/campaign_20261117/numeric_contract.py#L17-L25) · [Structuren en sleutels](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1149-L1282) · [Identiteitsfixture en CI](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668) · [Cases in het notebook](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/CASMI26_code_review.ipynb)


# 2. Datamodel, herkomst en kennisbronnen

## 2.1 Contract en gerealiseerde migratie

Claim C04. Een Arrow- of Polars-schema bewijst nog niet dat alle producenten ernaar zijn gemigreerd. De eerdere contracttest valideerde een voorbeeldpakket; de volledige migratie en een gezamenlijk productiebewijs blijven afzonderlijke werkzaamheden. Ook het importeren van een ZeroPandas-guard bewijst niet dat alle afhankelijkheden in een schone kernel functioneren. Leg vast wat is ontworpen, wat als broncode bestaat, wat een fixture doorstaat en wat werkelijk in de volledige uitvoering actief is.

Het fysieke model heeft 64 tabellen met 524 Arrow-kolommen. De primaire sleutel van `spectra_clean` is `(spectrum_id, preprocess_id)`. De query heeft een eigen `query_id` en behoudt `competition_molecule_id`. Het interne `molecule_id` beschrijft een conservatief afgebakende chemische entiteit. `chemical_structure` bewaart de volledige graaf met oorspronkelijke en isomerische SMILES, CXSMILES, stereogroepen en lading. Het metrische veld blijft een afzonderlijke afleiding. De 15 controles van Kaggle CPU-contract v2 dekken de fysieke specificatie met fixtures. Beide machines en alle producenten moeten hun eigen migratie-uitvoer nog aantonen.

De fysieke pakketten M1, M2, M3 en M4 bevatten spectra, structuren, fingerprints en taxonomie. M5 en M6 zijn respectievelijk UltraMS en DreaMS. Hun Parquet-index koppelt `(spectrum_id, preprocess_id, model_id)` expliciet aan `artifact_id` en `array_row_index` in NPY. De geometrische steunlaag gebruikt `conformer_registry` met verwijzingen naar coördinaten. Conceptnotebooks gebruiken eigen modulenamen.

## 2.2 Bewijs per bestand en voorspelling

Voor ieder werkelijk gebruikt bestand zijn bron-URI, exacte versie, SHA256, bytegrootte, verkrijgingsmoment en transformatiecode nodig. Voor modellen komen checkpoint, featureschema, preprocessing en trainingsuitsluitingen erbij. De uitvoer bewaart per kanaal hoeveel queries en structuren werkelijk zijn gescoord. Een gemounte map of geladen checkpoint is geen actief model.

Claim C05. De profielnamen SAFE_COMPLIANT en RISK_ON_MAX zijn configuratielabels. Zij bewijzen geen toestemming, licentie of reproduceerbaarheid. Een forumverwijzing naar een dataset geldt niet automatisch voor iedere afgeleide tabel of ieder checkpoint. Bewaar per artefact de toepasselijke bronvoorwaarden en de exacte wedstrijdverwijzing. In deze review zijn de eerder genoemde forumuitspraken niet opnieuw integraal geauthenticeerd; daarom wordt de eerdere algemene claim van 100% toegestane bronnen niet overgenomen.

De eerdere aantallen 289.456 spectra en 138.299 identiteiten zijn evenmin een universele bibliotheekdekking. Daarvoor ontbreken in deze review de gebonden bronversies, deduplicatieregels en meetontvangstbewijzen. Zij blijven historische bronclaims. Nieuwe resultaten noemen de unieke identiteiten na dezelfde canonicalisatie en de extra juiste identiteiten op een gelabeld panel.

## 2.3 Biologische kennis als aanvullende prior

GNPS kan experimentele spectra verbinden met structuren. MetaCyc beschrijft reacties en pathways; BRENDA enzymrelaties; LOTUS biologische herkomst; AlphaFold voorspelde eiwitstructuren. Hun relaties hebben verschillende bewijsniveaus. Een eiwitstructuur voorspelt niet rechtstreeks het MS/MS-spectrum van een klein molecuul en bewijst geen metabolietproductie. Bij ontbrekende herkomst mag een kandidaatprior geen organisme als waargenomen feit invoeren.

LightRAG kan dergelijke relaties met bronverwijzingen terugvinden. Het is geen nieuwe experimentele meting. Gekopieerde relaties uit dezelfde oorspronkelijke publicatie tellen niet als onafhankelijke bevestigingen. Een ontbrekend kennisbestand krijgt een beschikbaarheidsstatus; een nulscore mag niet suggereren dat een molecuul biologisch is weerlegd.

## 2.4 Schema, herkomst en uitvoercontrole

De schrijver cast de Polars-tabel naar het verwachte Arrow-schema vóór hij Parquet wegschrijft. Het schema komt uit de normatieve kolomvolgorde, datatypes, null-regels en versiehashes. De validator vergelijkt de bestanden met het manifest, controleert PK en FK, en weigert trainingstabellen in inferentiemodus. De fixture verandert doelbewust de schemahash en bestandsbytes. De private COCONUT-pilot had een afzonderlijke terugleescontrole van 48 bestanden. Het contract, deze beperkte data-uitvoer en de volledige productiemigratie krijgen eigen bewijsrecords.

```python
    arrow=frame.to_arrow().cast(expected)
    pq.write_table(arrow,path,compression='zstd',compression_level=3,row_group_size=65536,version='2.6')
```

[Normatief schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/schema.json) · [Validator](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/validate.py#L22-L43) · [CPU-contractbewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/138) · [Pilot-terugleesbewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/reports/mass_factory_20261207/dataset_readback.json)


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

## 3.4 Koppel scores voordat je rangschikt

De replay koppelt elke score op het paar `(_group, cand_key)` in het oude paneel. `validate="1:1"` detecteert dubbele kandidaatrijen en de null-controle maakt een ontbrekende verplichte score zichtbaar. De v1-migratie hoort op kandidaatsleutel te scoren, de acquisities expliciet te aggregeren en `structure_id` tot na de exacte structuurkeuze te bewaren. De top-100-bouwer in het concept gebruikt M9 vóór de eindrangschikking. De concept-export sorteert query-ID's en kiest de eerst geregistreerde SMILES per metrische sleutel. Exacte sample-ID's, uitvoervolgorde en de meest onderbouwde volledige variant vereisen een aparte end-to-end-controle.

```python
    panel = panel.join(ranks, on=pair, how="left", validate="1:1")
    if panel["s_E1U"].null_count():
        raise ValueError("Stored meta-ranker does not cover the paired replay pool")
```

[Kandidaatconstructie en matrix](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2511) · [Aggregatie naar query](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L183-L226) · [Gepaarde replaycode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/collect_cases.py#L140-L151) · [Concept-export en bewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/140) · [Uitvoercontract](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2698-L2733)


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

## 4.6 De regelfunnel in code

Iedere regel retourneert een status per uniek query-kandidaatpaar. Alleen toepasselijke harde fouten worden per kader verenigd. De code telt overlappende fouten éénmaal, meldt onbesliste gevallen apart en verdeelt de toerekening van een gezamenlijke fout als 1/k. De test met 1.000 denkbeeldige paren controleert 240 uitgesloten en 760 resterende paren in beide regelvolgorden. Voor een CASMI-reductie zijn bronpopulatie, regels, set-hashes en retentie van de juiste structuur uit de echte uitvoering nodig.

```python
    for r, h, st in zip(ids, hard, S):
        if not h: continue
        fail[M7_RULES[r]["framework"]] |= st == int(Status.HARD_FAIL); unk |= st == int(Status.UNKNOWN)
    out = funnel_from_fails(fail, unk); rev = funnel_from_fails(fail, unk, order=FRAMEWORKS[::-1])
    assert rev["N7"] == out["N7"], "the union cannot depend on order"
```

[Vastgepinde M7-code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L222-L247) · [Kandidaatset en generatierelatie](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2448) · [Rekenfixture en CI](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)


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

## 5.4 Van modelscores naar één E5-score

Voor ieder component leest de E5-bouwer de vaste featurevolgorde, controleert de beschikbare bron en normaliseert de score per kandidaatgroep. Het getoonde fragment combineert de groepsscores met een documentatieprior. E0 voegt daarna het historische M1-BIO-signaal toe. In de replay levert E1U een nieuwe volgorde op dezelfde kandidaten. Een groepsscore is dimensieloos en krijgt pas de betekenis van een kans na afzonderlijke kalibratie. Vergelijk een extra scorekanaal met een gepaarde arm waarin dezelfde rangschikker dat kanaal weglaat.

```python
        frame = frame.with_columns((sum(weights[k]*pl.col('_z'+k) for k in weights)+.15*pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
```

[E5-broncode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/prepare_e5_full.py#L174-L191) · [Modelregister en features](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L519-L609) · [Voorspellingsrijen](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2611-L2646) · [E1U-audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/results/e_arms_report_E1U.json)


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

## 6.4 Waar verdwijnt de juiste kandidaat?

De collector vergelijkt het onvoorbereide opgeslagen panel met de voorbereide pool. Het label wordt herleid uit de canonieke structuur van de gemapte acquisities. Een ontbrekende referentie in het eerste bestand markeert een eerdere poolgrens. Een rang groter dan 25 in dezelfde pool markeert rangverlies. In deze demonstratie zijn 41 van de 45 referenties al aanwezig in het eerste bestand en blijven die 41 na voorbereiding aanwezig. De eerste trace meet de grens van wat het oude panel opsloeg. Klasse 3 in dit harnas is een bibliotheek- en catalogusconditie en kan een teruggevonden catalogus- of uitbreidingsrij bevatten.

```python
        recovered = [row for row in before if row["cand_key"] == truth]
        after = panel_groups.get(case["gid"], [])
        after_keys = {row["cand_key"] for row in after}
        if not after_keys <= before_keys or any(row["label"] != (row["cand_key"] == truth) for row in after):
            raise ValueError("A case does not reconcile to raw-panel membership and metric labels")
```

[Panelconstructie en bronvlaggen](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/archive/2026-12-05/experiments/audit_20261119/harness_t9.py#L323-L431) · [Labels en relaties](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1069-L1114) · [Herkomst per kandidaat](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L148-L182) · [45 casusrecords](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/case_evidence.json)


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

PR 135 herstelde de CAS9-CI en blokkeerde oude E5-scores zonder pariteitsbewijs.

## 7.5 Wat een geslaagde workflow aantoont

De schemafixture legt eerst de normale uitvoer vast en verandert daarna bewust de verwachte schemahash en bytes. Een stop bevestigt dat de controle een verkeerde input herkent. De CAS9-workflow en E5-fixture toetsen afzonderlijk de toegang tot legacy scores. De structuurtest controleerde 60 cellen en compileerde de 47 codecellen. Slechts de genoemde fixtures voeren delen van de route uit. Spectrale, hardware- en rankingkosten op volledige data worden in eigen runs vastgelegd.

```python
    try:schema_validate_bundle(root);checks['schema_hash_binding']=False
    except ValueError:checks['schema_hash_binding']=True
    emit(data)
    with (root/'data/spectra_clean/part-00000.parquet').open('ab') as handle:handle.write(b'corrupt')
    try:schema_validate_bundle(root);checks['file_hash_binding']=False
    except ValueError:checks['file_hash_binding']=True
```

[Schemafixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/verify_contract.py#L54-L75) · [Datamodel voor uitvoeringsbewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L716-L850) · [CAS9-hoofdworkflow](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48025603630) · [Laatste conceptfixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)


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

## 8.4 De noemer achter benchmarkrecall

De historische scorer behoudt het complete query-universum met een left join. Een view waarvoor de kandidaatbron niets oplevert draagt nul bij aan MRR en blijft in de noemer staan. Dat is hetzelfde algemene meetprincipe dat bij publicaties over retrieval en blocking telt. Zo rapporteert een Recall@100 op een documentdataset een andere populatie dan CASMI-Recall@25. Vergelijk altijd de query-eenheid, het kandidaatbudget en de relevantietest voordat een resultaat als referentie dient.

```python
def summarize(views, cohort):
    u_ = uni.filter(pl.col('cohort') == cohort)
    out = {}
    for name, v in views.items():
        out[name] = u_.join(v.select('_group', 'rr', 'top1', 'top1_ok'), on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0))
    return out
```

[Noemer in de scorercode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/e1_r3.py#L92-L106) · [Query-universum en resultaten](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2395) · [MassSpecGym-benchmarktaken](https://arxiv.org/abs/2410.23326v3)

## 8.5 Primaire referenties

R1. Bushuiev en collega's, MassSpecGym, NeurIPS 2024: [Bron](https://arxiv.org/abs/2410.23326)

R2. Lee en collega's, Rethinking the Role of Token Retrieval in Multi-Vector Retrieval, NeurIPS 2023, tabellen D.1-D.2: [Bron](https://proceedings.neurips.cc/paper_files/paper/2023/file/31d997278ee9069d6721bc194174bb4c-Paper-Conference.pdf)

R3. Thirumuruganathan en collega's, Deep Learning for Blocking in Entity Matching: A Design Space Exploration, PVLDB 14(11), 2021, tabel 6: [Bron](https://www.vldb.org/pvldb/vol14/p2459-thirumuruganathan.pdf)

R4. OTTO Recommender Systems, officiële competitie: [Bron](https://www.kaggle.com/competitions/otto-recommender-system)

Deze bronnen onderbouwen de bijbehorende taak- en benchmarkclaims. Zij vormen geen bewijs dat onze finalisten dezelfde prestaties behalen. Forumclaims en niet-geauthenticeerde versiegebonden resultaten zijn bewust geen literatuurresultaten geworden.

R5. Chiral mass spectrometry: An overview: [Bron](https://www.sciencedirect.com/science/article/pii/S016599361930439X)

R6. Cationic Noncovalent Interactions: Energetics and Periodic Trends: [Bron](https://doi.org/10.1021/acs.chemrev.5b00688)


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

## 9.8 Gepaarde uitkomsten en RMSE

We lezen 15 verschillende schone R3DEV-views per klasse uit een gedeclareerd panel van 750 views. De hashselectie wordt vóór rangschikking toegepast. Het codefragment toont hoe R25 en MRR per query worden berekend. In het notebook geeft de eerste missing kandidaat nul RR. Voor RMSE middelen we de gekwadrateerde absolute massa-afwijking van rang 1 over de views met een geldige waarde en nemen daarna de wortel. Per case staan rang, reciproke bijdrage, de massafout en haar gekwadrateerde bijdrage naast elkaar.

```python
def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0

def rmse(errors):
    values = [value for value in errors if value is not None]
    return sqrt(mean(value ** 2 for value in values)) if values else None
```

[Uitvoerbaar notebook met alle cases](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/CASMI26_code_review.ipynb) · [Herkomst en 45 casusrecords](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/case_evidence.json) · [Metriekvelden en scope](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L806-L850)

| Klasse | In pool | Massa MRR | Massa RMSE | E0 MRR | E0 RMSE | E1U MRR | E1U RMSE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 13/15 | 0,0044 | 0,653 | 0,5957 | 1,400 | 0,5779 | 4,494 |
| 2 | 14/15 | 0,0000 | 0,725 | 0,6911 | 1,918 | 0,6284 | 2,280 |
| 3 | 14/15 | 0,0039 | 0,866 | 0,2318 | 3,595 | 0,4400 | 3,595 |

MRR is MRR@25. De RMSE-kolommen zijn in ppm. Sorteren op massa wint op zijn eigen residu en levert weinig juiste identiteiten hoog in de lijst. E1U brengt in deze kleine selectie klasse 3 vaker naar voren en verliest tegenover E0 in klasse 1 en 2. De 45 cases vormen bewust een gelijkgewogen demonstratie. De conclusie betreft een gepaarde replay van deze views met vaste kandidaten.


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

[Adduct- en spectraschema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L931-L1068) · [Exacte timsTOF-audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/audit.py#L217-L231) · [Meetuitvoer timsTOF](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/metrology_result.json) · [Residuen per casus in notebook](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/CASMI26_code_review.ipynb)

## 10.8 Bronnen

R7. Meier en collega's, Online Parallel Accumulation–Serial Fragmentation with a Novel Trapped Ion Mobility Mass Spectrometer. [Bron](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283298/)

R8. Gabelica en collega's, Recommendations for reporting ion mobility mass spectrometry measurements. [Bron](https://doi.org/10.1002/mas.21585)

R9. JCGM, International Vocabulary of Metrology, begrippen 2.13–2.15 en 2.20–2.21. [Bron](https://jcgm.bipm.org/vim/en/)

R10. Pang en collega's, MetaboAnalystR 4.0, verwerking van chimerische spectra. [Bron](https://www.nature.com/articles/s41467-024-48009-6)

R11. Enveda-180, kalibratiebron op commit 2fb7a301470d3ead68769e07bdf736749f67182f. [Bron](https://raw.githubusercontent.com/enveda/enveda-180/2fb7a301470d3ead68769e07bdf736749f67182f/data_processing/ms_prepper/calibration.py)

R12. NIST, CODATA 2022, elektronenmassa uitgedrukt in atomaire massa-eenheden. [Bron](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf)

R13. Rajkumar en collega's, TIMS-Bench, datarelease v1.0.0. [Bron](https://zenodo.org/records/20816379)
