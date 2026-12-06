# Werkelijke wrong-spectrumcontrole voor de eigen FP-engine

## Vraag

Blijft de eigen single-FPNet een ontwikkelmolecuul juist rangschikken wanneer de pieken uit een ander spectrum komen, terwijl de querymetadata hetzelfde blijven? Dit is een DEV-diagnose op de eigen model-/trainingsdata, geen CASMI-leaderboardmeting.

## Opzet en herkomst

- Kaggle CPU-kernel `develuse/casmi26-engine2-matched-spectrum-control-20261206/2`, status `COMPLETE`; kernel-id `150071590`.
- Modelinput `develuse/casmi26-full-own-fp-training-20261205/2`; single checkpoint stap 11.409, getraind maar **niet gepromoveerd**.
- Voorbereide eigen train/DEV-input `develuse/casmi26-own-fp-prepare-20261204`.
- Vastgelegde basisselectie: seed 20261205, maximaal 3.000 groepen, kandidatenvenster 10 ppm met minimum 0,003 Da.
- Van 3.000 geselecteerde groepen waren 2.534 scorebaar met minstens twee kandidaten en het ware identiteit-ID in de massapool. Voor alle 2.534 was een donorspectrum beschikbaar met een andere identiteit en hetzelfde adduct, instrument en mode. De donor was de dichtstbijzijnde massa binnen die metadata-groep; alleen de piekarrays zijn vervangen. Querymetadata, kandidaatpool en rankscore bleven gelijk.
- De zero-peaks-arm behield de querymetadata en zette alleen de pieken op nul. Intervallen zijn paired identiteitsbootstrap, 2.000 trekkingen, 90% interval.

## Resultaat

| Arm | Groepen | Top-1 | MRR | Kansniveau top-1 |
|---|---:|---:|---:|---:|
| Echt queryspectrum (S1) | 2.534 | 49,37% | 0,6559 | 15,78% |
| Werkelijk spectrum andere identiteit, metadata gematcht | 2.534 | 14,56% | 0,3740 | 15,78% |
| Geen pieken, querymetadata behouden | 2.534 | 17,36% | 0,3691 | 15,78% |

De paired top-1-delta is **+34,81 procentpunt** versus de wrong-spectrum-arm (90%-BI **[+32,72, +36,97]**) en **+32,00 procentpunt** versus zero-peaks (90%-BI **[+29,82, +34,37]**). Beide intervallen liggen boven nul. De wrong-spectrumarm zelf zit 1,22 procentpunt onder het gemiddelde kansniveau voor deze ongelijke kandidaatpool.

## Interpretatie en beperking

Op deze eigen DEV-groepen draagt de piekinhoud sterk bij aan de rangschikking bovenop adduct-, instrument-, mode- en querymetadata. Dit ondersteunt dat het eigen FP-model molecuulspecifiek spectraalsignaal leert. Het bewijst geen overdracht naar de verborgen CASMI-test of een leaderboardwinst: de data zijn eigen train/DEV, kandidaatpool is de voorbereide eigen bibliotheek, en het model blijft `TRAINED_UNPROMOTED`. Donors waren het dichtstbijzijnde beschikbare spectrum met dezelfde meetmetadata; er is geen extra maximumafstand opgelegd, dus dit is geen strikt op massa afgekapt isomeerpanel.

De eerder gerapporteerde top-1/mrr uit de hergebruikte 108-molecuulpanels (klasse 2/3) blijft een apart, exploratief replay-resultaat. Deze controle vervangt geen verse scoremeting op de CASMI-klassepanelen.

## Bewijsbestanden

- Ruwe controle-uitkomst: `matched_spectrum_control.json`.
- Bron-/runmanifest: `version_record.json`.
- Kaggle-runlog-hash: `4babba9610218e75b2bdbc496062512b966bbdd0f93ef451d3f29bc098a2e815`.
- Notebook SHA-256: `1895ae66a49363326d87cb28b5d056db1bdc9e148a1f0cad882215224a665cd7`.
- Controle-JSON SHA-256: `0c3b39df95e78dd7e10a636b8803b3a47eb1104c4375a8631363ba1836d91017`.
- Basisbewijs JSON SHA-256: `877ff07e3248dec43f289377e9f6dcf246e4451af42d197e088ee27dee3f3f44`.
