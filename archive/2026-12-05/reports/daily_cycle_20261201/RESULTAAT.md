# Herstel CASMI26 BIO5 en dagelijkse uitvoering — 1 december 2026

De eerdere onderzoekslijn is hervat vanuit de echte bestanden, niet uitsluitend vanuit de aangeleverde chat. V17/V22 blijven historische referenties; V26e 0,381 is de officiële scorebasis. Nieuw modelonderzoek en deze M4-koppeling hebben nog geen nieuwe officiële score opgeleverd.

| Onderdeel | Vastgesteld | Openstaand |
|---|---|---|
| V22 BIO5 | M1/M2/M3 aanwezig; oude volledige BIO5 en M1-only produceerden gelijke uitvoer, met 376/400 bibliotheekterugvallen | Geen afdoende afzonderlijke negatieve test van volledige M2/M3 |
| V23 M5 | Historische combinatie en negatieve controle bekend | Geen productiepromotie; nieuwe interactiehypothese apart toetsen |
| V24 spectrale modules | Historische FPNet/instrument/ICEBERG/GLACIER-voorstellen blijven onderzoeksbacklog | Geen checkpointintegratie of scorewinst door dit dossier bewezen |
| H2e-features | E_bal 57 / E_spec 55, gedeeld 55, verschil coconut/rk | Post-rankerpriors afzonderlijk volgen |
| MetaCyc M4 | Figshare-archief werkelijk gedownload, checksums gecontroleerd, molfiles genormaliseerd op node2 | Onderliggende rechten, representatiereproductie en fold-veilige feature-ablaties |
| Nieuwe structuurbrug | 9.839 geldige records; 9.005 unieke metricidentiteiten; 254 gedeeld met bestaande example-kandidatencache | Geen volledige PubChem-dekking, MS/MS-dekking of validatiewinst |
| V33a M2/M3 | Andere bouwer heeft actuele claim; ontwikkelproxy positief | Geen officiële meerwaarde vastgesteld; claim niet dupliceren |
| C1/C1b CAS9 | Zes armen falen vooraf gestelde DEV-gate; fallback behouden | Geen officiële inzending gerechtvaardigd vanuit deze armen |

## Bewijs en grenzen

- `metacyc_audit.json`: Figshare-metadata, archiveleden, licentievelden, echte H2e-lijsten en hashes. Alleen kleine metadata gecommit; geen bronarchief/herdistributie.
- `metacyc_overlap.json`: RDKit 2026.03.3-normalisatie, bronhashes, noemers, cachemanifest en expliciete scope. Geen training/ranking uitgevoerd.
- `experiments/daily_cycle_20261201/`: herstartbare remote audit en overlap, dagelijkse controller, onafhankelijk geverifieerde Kaggle-receipts en paperuitbreiding.
- Hoofdstuk 127 bewaart de oorspronkelijke biologische hypothese, onderscheidt taxonomie/orthologie/folds/reacties/spectra en beschrijft zes voorgestelde M4-features. 39.929.585 is het aantal mogelijke compound-pathwayparen, geen aantal bevestigde relaties.
- De oorspronkelijke auteurscode vereist pandas 2.2.3/RDKit 2023.03.3. Zij is niet uitgevoerd; huidige native structuurverwerking is geen volledige reproductie van hun ML-resultaten.

## Uitvoering

Dagritme Europe/Amsterdam: onderzoek 07:00, releasecontrole 16:00, paper 21:00. Doel maximaal één nieuwe gecontroleerde inzending per UTC-dag door deze worker, binnen gezamenlijke quota. Exacte versie, onafhankelijke GO, claim, gedeelde node2-lock, outputgrens, broncontrole en dry-run blijven verplicht. Geen belofte van een dagelijkse scorewinst of receipt zonder daadwerkelijke platformbevestiging.

De aansturing draait in de eigen clone `/Users/develuse/Kaggle/CASMI/CASMI2026_daily`, met gewone Codex-workspace-write-sandbox. Model/data-experimenten blijven remote. Mac moet aan blijven; caffeinate voorkomt alleen idle sleep. Deadline is via Kaggle-API geverifieerd: 14 december 2026 23:59 UTC.
