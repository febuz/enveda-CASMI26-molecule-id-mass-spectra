# Herkomstregister van assets (zero-trust)

Besluit van de eigenaar op 21-11: een inzending bevat alleen eigen code, modellen die wij zelf op wedstrijddata hebben getraind, en datasets die wij zelf uit primaire, openbare bronnen hebben gebouwd, met vastgelegde licentie en hashes.

**Aanvulling eigenaar 28-11 (AUDIT 70885da / bus #852):** de blanket-eis om elke externe dataset zelf te herbouwen is voor enkele concreet beoordeelde bronnen versoepeld. De genoemde MassBank-harmonized- en GNPS-extlib-sets zijn alleen *voorwaardelijk geschikt* wanneer (V1) de licentie expliciet is, (V2) de herkomst per record of bestand met manifest en checksums is vastgelegd, (V3) NIST-inhoud en daarvan afgeleide gewichten zijn uitgesloten, en (V4) onbeschreven records buiten de verwerking blijven. Dit bronbesluit keurt geen model of inzending automatisch goed. Het verbod op publieke notebookcode is niet expliciet opgeheven; gebruik daarom eigen inferentiecode. De oorspronkelijke voorwaarden hieronder blijven gelden voor alle niet-genoemde bronnen.

**Besluit eigenaar 28-11, 14:40 UTC (publieke sets):** publieke spectrumsets mogen gewoon worden gebruikt, mits ze **commercieel bruikbaar** zijn (geen NC-clausule) en **NIST-vrij** (geen NIST-records, geen van NIST afgeleide annotaties of gewichten). Toegestane licenties per record: CC0, CC BY, CC BY-SA, dl-de/by-2-0. Uitgesloten: CC BY-NC, CC BY-NC-SA en onbeschreven records.

- **Compilaties.** De Kaggle-compilaties zelf (samartalwar, taeyangg4) zijn CC BY-NC-SA. Daarom worden de sets herbouwd uit de **primaire bronnen** (MassBank-data-release met de licentie per record; GNPS-bibliotheekdownloads), met manifest en checksums.
- **Telling in de bestaande compilaties.** MassBank: 98.556 van 139.744 rijen (9.374 identiteiten) commercieel bruikbaar. GNPS: MULTIPLEX-SYNTHESIS (CC0, 194.652 rijen, 144.424 identiteiten), waarvan de annotaties uit het syntheseontwerp komen (een gepropageerd bibliotheektype, geen standaarden). Dat is een kwaliteitskanttekening, geen licentiebeperking; het wordt apart getoetst.
- **Niet uitgevoerd:** een tweede optie, NIST-data mengen zodat de herkomst niet herleidbaar is. Die is door Claude geweigerd en wordt niet gebouwd. NIST blijft volledig uitgesloten.

Elke niet-genoemde externe component is een **boobytrap totdat elk detail is verklaard en de bron is gecontroleerd**. Voor uitzonderingen gelden uitsluitend de voorwaarden uit het eigenaarbesluit van 28-11. Dit register wordt vóór elke inzending nagelopen.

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
| Publieke notebooks en overige checkpoints (heliosli: FRIGID, pxv2, joint ranker; sanpier; fold-safe FPNet van derden) | derden | onbekend | derden | onbekend | **⛔ niet in inzendingen**; alleen als referentie om te leren |
| ICEBERG/GLACIER MassSpecGym-checkpoints | ms-pred-auteurs; exacte release-identiteit moet aan de gebruikte checkpointbestanden zijn gekoppeld | host-clarificatie voor MassSpecGym-modellen; inferentiecode heeft aparte licentie | derden | alleen toegestaan wanneer de gebruikte gewichten aantoonbaar uit de NIST-vrije MassSpecGym-training komen | **Voorwaardelijk geschikt als gewichten volgens eigenaarbesluit 28-11; uitsluitend met eigen/gelicentieerde inferentiecode, exact checkpoint-hashbewijs en een geslaagde kandidaat- en baseline-paritycontrole. V27b is nog niet vrijgegeven.** **04-12: op de allowlist** (`ahmedberatozer/casmi26-iceberg`, `-glacier`; eigenaar: "Indien er geen hard bezwaar is voeg het toe op de allowlist"). Due diligence: reglement §6, host 742991 (MassSpecGym-modellen met permissieve licentie toegestaan) en 760376 (reproduceerbaarheid); verificatie v3 (04-12): bestanden sinds 28-11 ongewijzigd, tensoren gelijk aan de primaire ms-pred-release. Alleen de gewichten; de meegeleverde runner-/shimcode niet uitvoeren. |
| **ICEBERG PubChem Atlas** (iceberg-ms.mit.edu; ICEBERG-voorspelde spectra voor ±91,4M PubChem-structuren, per formule als MGF/MSP; NIST-structuren uitgesloten) | Coley-groep (MIT) | **host: toegestaan mits de code waarmee de spectra zijn opgehaald wordt meegeleverd** (doorgegeven door de eigenaar, 04-12; discussienummer nog vastleggen) | derden | ophaalcode meeleveren | **Toegestaan onder voorwaarde**: eigen ophaalnotebook (URL + sha256 per formulebestand), gepubliceerd met de oplossing; elke cel die de spectra gebruikt verwijst naar dat notebook (eigenaarregel 04-12: reproduceerbaarheid). De kanttekening van 17-11 (welk checkpoint de atlas maakte) wordt door de hostuitspraak gedekt. Nog niet in gebruik. |
| `samartalwar/casmi-2026-spectral-library-massbankharmonized` (139.744 spectra, 18.316 identiteiten, 7.915 nieuw t.o.v. train; MassBank, licentie per record) en `taeyangg4/casmi26-extlib-gnps-full` (198.581 spectra, 147.414 identiteiten, 142.527 nieuw; 117 rijen GNPS-NIST14-MATCHES) | derden, afgeleid van MassBank/GNPS | Kaggle-set CC BY-NC-SA 4.0; onderliggend per record | derden | NIST-rijen moeten aantoonbaar zijn uitgesloten; onbeschreven records moeten worden geweigerd | **Voorwaardelijk geschikt als broncategorie per eigenaar 28-11; V27a blijft geblokkeerd voor promotie** totdat runtime-licentie/source-filters, checksums en onafhankelijke FRESHDEV-screen zijn vastgelegd. De eerdere 21-11 status was onderzoek-only vóór dit besluit. |
| Fusienotebook `casmi26-fusion-helios496` | fork van het publieke notebook | – | – | – | **⛔ verwijderd op 21-11**; code en bewijslog bewaard als onderzoeksmateriaal |
| FPNet-LW v2 (`develuse/casmi26-fpnet-v7-lwft2-20261130`, privé; V29) | eigen fine-tune van FPNet v7 op `train.parquet` (fold-veilig) + eigen PubChem-index D1 (NCBI-FTP) | wedstrijdregels / public domain | Claude (node2, 30-11; `fpnet_listwise_ft.py`) | vrij (gedocumenteerde lijn) | **eigen** |

## Herbouwplan, in volgorde van belang

1. **PubChem uit de primaire bron** (FTP van NCBI, publiek domein). Uit `CID-SMILES`, `CID-Mass`, `CID-InChI-Key`, `CID-SID` en `CID-PMID` bouwen we twee dingen:
   - een eigen structuurlaag: per verbindingsblok van de InChIKey een representatieve CID, een stereovrije SMILES en de monoisotopische massa, gesorteerd op massa;
   - een eigen documentatieprior: ln(1 + substantierecords) + ln(1 + PubMed), met de stereovarianten samengevoegd.

   Daarna controleren we dat de eigen prior de V5-uitkomst reproduceert, of verklaren we het verschil. Een Kaggle-notebook met internet mag dit doen, omdat het een datasetbouw is en geen inzending.
2. **LOTUS en NPAtlas uit de primaire bron**, voor de taxonomieprior en extra ouders voor de uitbreiding.
3. **Fusie van eigen motoren** in plaats van de fork: de catalogusmotor R+fp+pop, het eigen PubChem-kanaal en de eigen NP-uitbreiding, gecombineerd met de vooraf vastgelegde regel voor reciproque-rangfusie.
4. **Vóór elke inzending:** dit register nalopen. Elk bestand dat het notebook laadt, moet de status *eigen* of *toegestaan* hebben.
