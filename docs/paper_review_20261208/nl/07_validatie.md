# 7. Validatie, finalisten en rekeninfrastructuur

## 7.1 Vier bewijsniveaus

Claim C12. Onderscheid statische broncontrole, functionele uitvoering, gelabelde kwaliteitsmeting en officiële wedstrijdscore. AST PASS bewijst geen uitvoerbaarheid; een complete kernel bewijst geen goede rangschikking; een DEV-verbetering bewijst geen officiële score. Iedere registratie bindt notebookversie, bronhash, datahash, kandidaatbeleid, features en checkpoints aan de passende bewijsstatus.

De herhaald gebruikte R3DEV- en FRESHDEV-panelen zijn geschikt voor ontwikkeling, mits hun gebruik wordt gedocumenteerd. Noem ze niet onaangeraakt wanneer ze modelkeuzes hebben gestuurd. Splits alle spectra en canonicalisatie-aliassen van een identiteit gezamenlijk. Voeg voor de moeilijke condities scaffold- en bronholdouts toe. Een kolom truth_* verwijderen uit inferentie-assets is noodzakelijk maar onvoldoende: afgeleide features, checkpoints en generatiebibliotheken kunnen dezelfde waarheid al hebben gezien.

## 7.2 Gepaard meten

Rapporteer per query de reciproke rang van basis en nieuwe variant, kandidaatrecall vóór selectie, na selectie, op 60 en op 25, plus top-1. Bereken intervallen met resampling van moleculaire identiteiten of scaffoldclusters. Een pure rankingablatie gebruikt dezelfde kandidaten; een generatieablatie meldt de veranderde pool. De afweging tussen meer recall en meer verwarrende negatieven wordt zo zichtbaar.

Rapporteer per operationele conditie aantallen en ontbrekende labels. Onbekende private klassegewichten krijgen geen verzonnen puntwaarde. Een openbaar leaderboardtotaal kan die gewichten niet identificeren. Publiceer eventuele mengsels uitsluitend als expliciete gevoeligheidsscenario's. Houd volledige-structuurrecall naast metrische recall; zij hebben verschillende waarheidsdefinities.

## 7.3 Status van de finalisten

De namen Finalist-1-Safe-060 en Finalist-2-RiskOn-RC9-10 benoemen uitvoerprofielen. Het laatste hoofdstuk geeft de daarna behaalde officiële scores. Hun namen en 24 cellen bewijzen geen score boven 0,60. De eerder gedrukte korte notebookhashes zijn niet hergebruikt: een rebuild verandert de relevante bytes. Het finale manifest moet de daadwerkelijk ingediende volledige hashes bevatten.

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
