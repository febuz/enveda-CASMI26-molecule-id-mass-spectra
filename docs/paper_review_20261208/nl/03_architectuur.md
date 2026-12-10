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

[Kandidaatconstructie en matrix](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2511) · [Aggregatie naar query](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L183-L226) · [Gepaarde replaycode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/collect_cases.py#L140-L151) · [Concept-export en bewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/140) · [Uitvoercontract](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2698-L2733)
