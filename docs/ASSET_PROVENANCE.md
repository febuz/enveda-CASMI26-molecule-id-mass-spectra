# Herkomstregister van assets (zero-trust)

Besluit van de eigenaar op 21-11: een inzending bevat alleen eigen code, modellen die wij zelf op wedstrijddata hebben getraind, en datasets die wij zelf uit primaire, openbare bronnen hebben gebouwd, met vastgelegde licentie en hashes.

Elke externe component is een **boobytrap totdat elk detail is verklaard en zelf opnieuw gebouwd**. Dit register wordt vóór elke inzending nagelopen.

## Context: regels van de host

De onderstaande regels komen uit een forumbericht en moeten nog op de regelspagina worden geverifieerd:

- Voorgetrainde gewichten zijn alleen toegestaan als zowel hun trainingscode als hun trainingsdata zijn toegestaan.
- Inhoud die van NIST is afgeleid, is verboden.
- Forks delen elkaars risico op diskwalificatie en bewegen op het private klassement als één inzending.

## Status per asset

| Asset | Bron | Licentie | Gebouwd door | NIST | Status |
|---|---|---|---|---|---|
| Wedstrijddata (`train.parquet`, `test.parquet`) | host | wedstrijdregels; verduidelijking van de host in discussie 745072 | host | n.v.t. | **toegestaan** |
| Referentiebibliotheek, 1,02 mln spectra (`casmi26-library-asset`) | `train.parquet` (wedstrijddata) | als wedstrijddata | wij (`build_library_asset.py`) | uitgesloten | **eigen** |
| COCONUT-catalogus (`coconut_catalog.parquet`) | coconut.s3.uni-jena.de, nov 2026, sha256 `81f3edc1…` | CC0-1.0 | wij | n.v.t. | **eigen, primaire bron** |
| Trainingscatalogus, referenties | `train.parquet` | als wedstrijddata | wij | uitgesloten | **eigen** |
| Bevroren productierangschikker (`experimental_ranker.txt`, sha256 `e82e3775…`) | wedstrijddata | MIT (code) | wij en Codex | n.v.t. | **eigen** |
| Structuurcache (`casmi26-canonical-structure-cache`) | RDKit 2026.03.3 op de catalogus | MIT | wij | n.v.t. | **eigen** |
| FPNet productie en foldveilig | wedstrijddata | MIT | wij (`fpnet_train.py`) | n.v.t. | **eigen** |
| Rangschikkers R, R+fp (`casmi26-audit-v4-analysis`) | panels uit wedstrijddata en COCONUT | MIT | wij | n.v.t. | **eigen** |
| NP-uitbreiding (`casmi26-np-expansion`) | COCONUT (CC0) | CC0-afgeleid | wij | n.v.t. | **eigen** |
| RDKit-wielen | PyPI | BSD-3 | RDKit | n.v.t. | **toegestaan** (software) |
| **Documentatieprior en PubChem-laag** (`dmitriigluzdov/casmi26-pubchem-popularity-prior`) | afgeleid van PubChem door een derde | PubChem is publiek domein; de afleiding komt van een derde | derde | onbekend | **⚠ boobytrap: zelf herbouwen uit PubChem FTP**. Gebruikt in V5/V5b. |
| **Natuurproductkennistabel** (`dmitriigluzdov/casmi26-natural-product-knowledge-table`) | LOTUS, NPAtlas, via een derde | CC0 / CC BY 4.0 | derde | onbekend | **⚠ boobytrap: zelf herbouwen** uit LOTUS (Zenodo) en NPAtlas. Nu alleen gebruikt in de taxonomieprior en de uitbreiding v2 (onderzoek). |
| Publieke notebooks en checkpoints (heliosli: FRIGID, pxv2, joint ranker; GLACIER; sanpier; fold-safe FPNet van derden) | derden | onbekend | derden | onbekend | **⛔ niet in inzendingen**; alleen als referentie om te leren |
| **Onderzoek-only (owner 28-11: "Houd het gescheiden tot de call dat het acceptabel is van mij en/of het risico genomen wordt")**: `samartalwar/casmi-2026-spectral-library-massbankharmonized` (139.744 spectra, 18.316 identiteiten, 7.915 nieuw t.o.v. train; MassBank, 18 instellingen, licentie per record) en `taeyangg4/casmi26-extlib-gnps-full` (198.581 spectra, 147.414 identiteiten, 142.527 nieuw; 98% MULTIPLEX-SYNTHESIS, gepropageerde annotaties; 117 rijen GNPS-NIST14-MATCHES) | derden, afgeleid van MassBank/GNPS | Kaggle-set CC BY-NC-SA 4.0; onderliggend per record (MassBank CC BY/BY-SA/BY-NC, GNPS CC0) | derden | MassBank: 0 gevonden; GNPS: 117 NIST14-MATCHES (uitgesloten in onderzoek) | **⛔ gescheiden onderzoek** op node2 (`/mnt/pmem0/casmi26/research_ext/`, tag b1x); niet in registry, datasets of notebooks tot het besluit van de eigenaar |
| Fusienotebook `casmi26-fusion-helios496` | fork van het publieke notebook | – | – | – | **⛔ verwijderd op 21-11**; code en bewijslog bewaard als onderzoeksmateriaal |

## Herbouwplan, in volgorde van belang

1. **PubChem uit de primaire bron** (FTP van NCBI, publiek domein). Uit `CID-SMILES`, `CID-Mass`, `CID-InChI-Key`, `CID-SID` en `CID-PMID` bouwen we twee dingen:
   - een eigen structuurlaag: per verbindingsblok van de InChIKey een representatieve CID, een stereovrije SMILES en de monoisotopische massa, gesorteerd op massa;
   - een eigen documentatieprior: ln(1 + substantierecords) + ln(1 + PubMed), met de stereovarianten samengevoegd.

   Daarna controleren we dat de eigen prior de V5-uitkomst reproduceert, of verklaren we het verschil. Een Kaggle-notebook met internet mag dit doen, omdat het een datasetbouw is en geen inzending.
2. **LOTUS en NPAtlas uit de primaire bron**, voor de taxonomieprior en extra ouders voor de uitbreiding.
3. **Fusie van eigen motoren** in plaats van de fork: de catalogusmotor R+fp+pop, het eigen PubChem-kanaal en de eigen NP-uitbreiding, gecombineerd met de vooraf vastgelegde regel voor reciproque-rangfusie.
4. **Vóór elke inzending:** dit register nalopen. Elk bestand dat het notebook laadt, moet de status *eigen* of *toegestaan* hebben.
