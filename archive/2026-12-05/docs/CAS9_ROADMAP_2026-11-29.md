# CAS9-roadmap: naar nieuwe skeletten (29-11 tot de codevries op 11-12)

Opgesteld door Claude op 29-11-2026. **Doel van de eigenaar:** CAS9 moet na lang bijtrainen en opschalen **nieuwe skeletten goed herkennen**. Klasse 3, nieuw ten opzichte van de catalogus, weegt 55% van de score.

## Uitgangspunt (gemeten)

| Model | Blind TriModal Δ t.o.v. vergrendeld | Nieuwe skeletten (1.723) | Solo |
|---|---:|---:|---:|
| CAS9-30M, 3 epochs | +0,0049 | +0,005 | 0,782 |
| **CAS9-30M, 8 epochs** | **+0,0125** (lo90 +0,009) | **+0,0165** | **0,809** |
| CAS9-100M, 6 epochs | −0,045 (divergeert) | – | 0,35 |

**Lessen:**
- langer trainen helpt, en de winst is het grootst op nieuwe skeletten;
- groter trainen faalt zolang het **niet stabiel** traint;
- dev_sel plateaut vanaf epoch 5 (≈ 0,687), met een train/val-gat van ≈ 19%;
- **V26f (Pad57 TriModal op V26e) scoorde 0,367 tegen 0,381.** Een blinde isomeer-MRR-winst (Pad57 +0,09) zegt dus niets over het LB-effect. CAS9 is van Pad57 afgeleid; de V28-screen werd om dezelfde reden ingetrokken (#1004).

## A. Eerst meetbaar maken wat "nieuwe skeletten" is

1. **Blind stratum met nieuwe skeletten:** 1.723 identiteiten zonder Murcko-skelet in train. Bestaat al.
2. **MassSpecGym-MCES-split:** een testfold met structuren die chemisch ver van train liggen (MCES ≥ 2), met retrieval-kandidaten per formule en per massa. Dit maakt CAS9 vergelijkbaar met de literatuur. *(download loopt)*
3. **Familie- en skeletgescheiden train/dev-split**, zodat de modelselectie generalisatie beloont en geen herkenning. Codex bereidt dit voor als CAS9 V2 (#954).
4. **Testachtig:** NP-DEV en enveda-np, timsTOF.

**Poort per stap:** Δ op nieuwe skeletten ≥ +0,005 met lo90 > 0, en overall ≥ 0. Altijd rapporteren met het train/val-gat.

**Poort vóór een inzending (les uit V26f):** het model moet winst geven in een **replay van het productiepad**, niet alleen in de blinde isomeertoets. Dat betekent: de query-afgeleide precursor- en adductretrieval, popw 0,3, k2 = 300, en de samenvoeging en ontdubbeling van kandidaten (zie Codex #995). De toets draait op een identiteitsfold die nog niet is ingezien, en het model werkt als kenmerk in de geleerde rangschikker (R3), niet met een vast gewicht.

## B. Data (verzameld 29-11, `research_ext/cas9_data`, met een SHA-256-manifest)

| Data | Licentie | Gebruik in CAS9 | Status |
|---|---|---|---|
| train.parquet (2,4M spectra; 1,15M timsTOF) | wedstrijd | basis | aanwezig |
| **GNPS ALL_GNPS_NO_PROPOGATED** (5,1 GB) | CC0 | **Bruker-subset** (maXis, impact, timsTOF) met structuur, en extra skeletten; NIST14-MATCHES uitgesloten | download |
| MassBank (CC BY, BY-SA, CC0) | per record | extra skeletten (bronablatie) | aanwezig |
| MSnLib (Zenodo, CC BY 4.0) | CC BY | veel unieke structuren, waaronder de NIH-NP-bibliotheek (Orbitrap) | aanwezig |
| **MassSpecGym** (TSV, MCES-disjuncte moleculen 4M, kandidaten) | MIT (compilatie) | evaluatie (MCES), moeilijke negatieven, voortraining van de molecuultoren. **Voor training eerst de licentie per record controleren** | download |
| **GeMS A10** (14,6 GB) | MIT; voorwaardelijk GO | zelfgesuperviseerde voortraining van de spectrumtoren (masked peaks, contrast tussen spectra) | download |
| LOTUS frozen, NPAtlas | CC BY 4.0 | NP-skeletdiversiteit, voortraining van de molecuultoren, doelen voor synthetische spectra | download |
| COCONUT (catalogus) | CC0 | idem | aanwezig |
| ISDB (CFM-ID 4, 12 GB) | CC BY 4.0 | synthetische NP-spectra | **onderzoek-only** tot bekend is of de CFM-ID 4-trainingsdata NIST bevat |
| MULTIPLEX (synthetisch, met dubbelzinnige isomeren) | CC0 | **niet** als positief label (v7ext: −0,013); hooguit de eenduidige subset als ablatie | aanwezig |

## C. Model en training

1. **Lang trainen van de beste grootte (30M):** EMA-gewichten, cosine-restarts, sterkere regularisatie (dropout, weight decay). Het gat van 19% moet omlaag. Een parallelle sessie draait al 80 epochs (`cas9_30M_ep80`).
2. **Stabiel opschalen** (60M → 100M → 300M): lr 6e-5 tot 1e-4, warmup 5.000 stappen, grad-clip 1,0, layer-wise lr-decay, en de attention bias in fp32. Pas daarna 1B, en alleen bij een stijgende curve.
3. **Een molecuultoren als graaf (GNN of graph transformer)** in plaats van de fingerprint-MLP. Fingerprints onthouden substructuren; een graaf generaliseert beter naar ongeziene skeletten. Als ablatie tegen de MLP. **Uitgesteld (29-11):** er is geen direct bewijs voor winst op retrieval; eerst de spectrumcontrole en het listwise fine-tunen (zie `docs/ONDERZOEK_METHODIEK_MODELLEN_2026-11-29.md`).
4. **Moeilijke negatieven:** MCES-nabije lokvogels (MassSpecGym-kandidaten) en PubChem-isomeren met dezelfde formule.
5. **Voortraining:**
   - de spectrumtoren op GeMS A10, als ablatie met en zonder GeMS. **Lage prioriteit (29-11):** volgens de literatuur geeft voortraining van de spectrumkant geen consistente winst (arXiv 2602.16507, 2610.37979), en DreaMS-B is gesloten. Voorrang krijgen: spectrumcontroles, listwise fine-tunen met LP-FT en WiSE-FT, soups, en de timsTOF-adaptatie met alleen de laatste 2 blokken ontdooid;
   - de molecuultoren op MassSpecGym-4M, LOTUS, NPAtlas en COCONUT.
6. **Synthetische spectra voor skeletten die niet in train voorkomen:** eigen ICEBERG met NIST-vrije MassSpecGym-gewichten, of ISDB na de herkomstcontrole. Laag gewicht, als ablatie.

## D. Integratie

- CAS9-embeddings voor alle 103M D1-kandidaten (D2), als kenmerk in de geleerde rangschikker. Het R3-project van de parallelle sessie krijgt de M8- en L350-kenmerken.
- Kaggle: de spectrumtoren in int8 op CPU, of op een GPU-notebook (Colab-koppeling). Inclusief een runtimetest.

## E. Planning tot de codevries

| Datum | Werk |
|---|---|
| 30-11 t/m 2-12 | evaluatieharnas (MCES en nieuwe skeletten), Bruker-subset uit GNPS, schone MSnLib-, MassBank- en LOTUS-builds, GeMS-voortraining 30M |
| 3-12 t/m 6-12 | ablaties: databronnen, GNN-toren, synthetische spectra, stabiel 60M/100M |
| 7-12 t/m 9-12 | beste CAS9 → D2 → rangschikker → vooraf vastgelegde inzendingen |
| 10-12 en 11-12 | keuze voor de finale, codevries |

**Eerlijke verwachting:** CAS9 verbetert de rangschikking op nieuwe skeletten stap voor stap. "Alle nieuwe skeletten goed" is met MS/MS-informatie fysiek niet haalbaar. Het meetbare doel is het nieuwe-skeletten-stratum zo hoog mogelijk te krijgen, en elke stap moet door de poort.
