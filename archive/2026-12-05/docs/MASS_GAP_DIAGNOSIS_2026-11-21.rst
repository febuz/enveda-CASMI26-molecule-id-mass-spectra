Massa- en adductdiagnose van 23 NP-DEV-kandidaatmissers
=======================================================

**Status:** post-hoc foutanalyse op het geopende NP-DEV-paneel; geen
modelverbetering, geen onafhankelijke score en geen officiële inzending.
De gereserveerde HOLDOUT bleef gesloten.

Onderzoeksvraag
--------------

De huidige massavenstergenerator mist 23 van 300 natuurlijke-product-
identiteiten. Kan een tweede bronstructuur, een andere formule of een
bekend adduct dit binnen hetzelfde 30-ppm- of 3-mDa-venster herstellen?

Methode
-------

Voor iedere identiteit is de eerder bevroren, zonder label
gereconstrueerde querymassa gebruikt. Daarna is *uitsluitend voor de
foutanalyse* de minimale massa-afwijking over alle bron-SMILES en
bronformules berekend. Ook is de dichtstbijzijnde uit bron-precursor
en bronadduct herleide neutrale massa gerapporteerd. Dezelfde regel
gold voor alle 300 identiteiten. De waarheid is niet gebruikt om de
zoekregel, kandidaatgenerator of een voorspelling aan te passen.

Resultaat
---------

* Alle 23 ontbrekende doelen liggen met iedere beschikbare
  bronstructuur- én formulemassa buiten het huidige venster.
* De mediane minimale afwijking is 533,006 ppm voor zowel SMILES
  als formule. Geen van de 23 heeft meer dan één bron-SMILES-variant.
* Dichtstbijzijnde bronadduct: 13 ``[M+H]+`` en 10 ``[M-H]-``.
  De gevallen komen uit RIKEN (11), GNPS (5), MassBank (6) en MoNA (1).

Deze telling verwerpt de hypothese dat enkel een grotere
structuurcatalogus binnen hetzelfde massavenster de 23 doelen
terughaalt. Zij bewijst *niet* dat de adductannotaties fout zijn.
Een bronstructuur, bronformule, precursorselectie, zout-/solvaatvorm,
isotoop, in-source-fragment of neutralisatieregel kan uiteenlopen.
Het zijn te toetsen oorzaken, geen reeds gevonden correcties.

Vervolgexperiment, vooraf vast te leggen
---------------------------------------

1. Verzamel per geval de oorspronkelijke precursor m/z, lading,
   ionisatiemodus, adductstring, gemelde precursorfout en alle
   beschikbare spectra, zonder het antwoord in de generator te lezen.
2. Vergelijk vooraf vastgelegde neutrale-massahypothesen voor
   gangbare adducten en ladingen. Stel per hypothese een fysische
   foutband op uit instrumentmetadata, geen band op maat van het label.
3. Gebruik MS/MS-precursoroverleving, isotopenpatroon en eventueel
   dezelfde verbinding in andere ionisatiemodi om een alternatieve
   hypothese te ondersteunen of te verwerpen.
4. Kies een *label-blinde* poort voor een tweede massavenster. Toets
   eerst op nieuw, identiteit- en skeletdisjunct ontwikkelmateriaal;
   houd de 200 CONFIRM-identiteiten gesloten tot de regel bevroren is.
5. Meet niet alleen doelherstel, maar ook extra kandidaten, latency,
   top-1- en MRR@25-verandering, per bron en per afwijkingsklasse.

De dataset ``reports/mass_gap_diagnosis/mass_gap_per_identity.parquet``
is voor interne audit; deze mag niet dienen als lookup tijdens
wedstrijdinference. Broncode: ``experiments/mass_gap_diagnosis/audit.py``.
Kaggle-run: https://www.kaggle.com/code/develuse/casmi26-mass-gap-diagnosis .
