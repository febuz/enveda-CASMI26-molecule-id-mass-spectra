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
