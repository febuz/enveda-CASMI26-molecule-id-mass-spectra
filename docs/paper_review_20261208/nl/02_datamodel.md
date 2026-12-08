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
